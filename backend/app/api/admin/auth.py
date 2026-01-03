"""Admin authentication endpoints."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.core.auth import get_current_admin
from app.models.security import Admin, AdminRole

router = APIRouter()

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin: dict

@router.post("/login", response_model=LoginResponse)
async def login(credentials: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Admin login endpoint."""
    result = await db.execute(select(Admin).where(Admin.email == credentials.email))
    admin = result.scalar_one_or_none()
    
    if not admin or not verify_password(credentials.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    
    if not admin.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin account is inactive")
    
    admin.last_login_at = datetime.utcnow()
    await db.commit()
    
    access_token = create_access_token(data={"sub": admin.id})
    
    return LoginResponse(access_token=access_token, admin={"id": admin.id, "email": admin.email, "role": admin.role.value})

@router.get("/me")
async def get_current_admin_info(admin: Admin = Depends(get_current_admin)):
    """Get current admin information."""
    return {"id": admin.id, "email": admin.email, "role": admin.role.value, "is_active": admin.is_active}
