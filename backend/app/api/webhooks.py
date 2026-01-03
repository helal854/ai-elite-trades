"""Webhook endpoints for external integrations."""
from fastapi import APIRouter, Request, HTTPException
from app.core.config import settings
import hmac
import hashlib

router = APIRouter()

@router.post("/nowpayments")
async def nowpayments_webhook(request: Request):
    """NOWPayments IPN webhook handler."""
    body = await request.body()
    signature = request.headers.get("x-nowpayments-sig", "")
    
    # Verify signature
    expected_sig = hmac.new(
        settings.nowpayments_ipn_secret.encode(),
        body,
        hashlib.sha512
    ).hexdigest()
    
    if not hmac.compare_digest(signature, expected_sig):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # TODO: Process payment webhook
    return {"status": "received"}

@router.post("/telegram")
async def telegram_webhook(request: Request):
    """Telegram bot webhook handler."""
    # TODO: Process Telegram updates
    return {"status": "received"}
