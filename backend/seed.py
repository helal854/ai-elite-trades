"""
Seed script to populate initial data.
Run: python seed.py
"""
import asyncio
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.security import Admin, AdminRole
from app.models.plugins import Plugin, PluginType, ExternalAPI, AuthType
from app.models.billing import Plan
from app.models.messaging import MessageTemplate

async def seed_database():
    """Seed initial database data."""
    async with AsyncSessionLocal() as db:
        print("🌱 Seeding database...")
        
        # 1. Create default OWNER admin
        result = await db.execute(select(Admin).where(Admin.email == "admin@elitetrades.com"))
        if not result.scalar_one_or_none():
            owner = Admin(
                email="admin@elitetrades.com",
                password_hash=get_password_hash("admin123"),
                role=AdminRole.OWNER,
                is_active=True
            )
            db.add(owner)
            print("✓ Created default OWNER admin (admin@elitetrades.com / admin123)")
        
        # 2. Seed plugins
        plugins_data = [
            {"plugin_code": "rapidapi_devnullzero_leaderboard", "name": "RapidAPI Binance Leaderboard", "type": PluginType.DATA_SOURCE, "is_enabled": True},
            {"plugin_code": "market_multi_source_binance_okx", "name": "Binance + OKX Market Data", "type": PluginType.DATA_SOURCE, "is_enabled": True},
            {"plugin_code": "strategy_ta_prefilter", "name": "TA Prefilter Strategy", "type": PluginType.STRATEGY, "is_enabled": True},
            {"plugin_code": "openai_gpt4o_decision_engine", "name": "GPT-4o Decision Engine", "type": PluginType.STRATEGY, "is_enabled": True},
            {"plugin_code": "telegram_notifier", "name": "Telegram Notifier", "type": PluginType.NOTIFIER, "is_enabled": True},
            {"plugin_code": "nowpayments_gateway", "name": "NOWPayments Gateway", "type": PluginType.BILLING, "is_enabled": True},
            {"plugin_code": "telegram_access_control", "name": "Telegram Access Control", "type": PluginType.ACCESS_CONTROL, "is_enabled": True},
            {"plugin_code": "analytics_core", "name": "Analytics Core", "type": PluginType.ANALYTICS, "is_enabled": True},
        ]
        
        for plugin_data in plugins_data:
            result = await db.execute(select(Plugin).where(Plugin.plugin_code == plugin_data["plugin_code"]))
            if not result.scalar_one_or_none():
                plugin = Plugin(**plugin_data)
                db.add(plugin)
        print("✓ Seeded 8 plugins")
        
        # 3. Seed external APIs
        apis_data = [
            {"name": "RapidAPI DevNullZero", "provider": "RapidAPI", "base_url": "https://binance-futures-leaderboard1.p.rapidapi.com", "auth_type": AuthType.API_KEY, "is_enabled": True},
            {"name": "Binance Futures API", "provider": "Binance", "base_url": "https://fapi.binance.com", "auth_type": AuthType.NONE, "is_enabled": True},
            {"name": "OKX API", "provider": "OKX", "base_url": "https://www.okx.com", "auth_type": AuthType.NONE, "is_enabled": True},
            {"name": "OpenAI API", "provider": "OpenAI", "base_url": "https://api.openai.com/v1", "auth_type": AuthType.BEARER, "is_enabled": True},
            {"name": "NOWPayments API", "provider": "NOWPayments", "base_url": "https://api.nowpayments.io", "auth_type": AuthType.API_KEY, "is_enabled": True},
        ]
        
        for api_data in apis_data:
            result = await db.execute(select(ExternalAPI).where(ExternalAPI.name == api_data["name"]))
            if not result.scalar_one_or_none():
                api = ExternalAPI(**api_data)
                db.add(api)
        print("✓ Seeded 5 external APIs")
        
        # 4. Seed subscription plans
        plans_data = [
            {"name": "Basic", "name_ar": "أساسي", "price_usd": 29.99, "duration_days": 30, "is_active": True, "sort_order": 1},
            {"name": "Pro", "name_ar": "احترافي", "price_usd": 59.99, "duration_days": 30, "is_active": True, "sort_order": 2},
            {"name": "VIP", "name_ar": "VIP", "price_usd": 99.99, "duration_days": 30, "is_active": True, "sort_order": 3},
        ]
        
        for plan_data in plans_data:
            result = await db.execute(select(Plan).where(Plan.name == plan_data["name"]))
            if not result.scalar_one_or_none():
                plan = Plan(**plan_data)
                db.add(plan)
        print("✓ Seeded 3 subscription plans")
        
        # 5. Seed message templates
        templates_data = [
            {"event_type": "SIGNAL_OPEN", "name": "إشارة فتح جديدة", "template_html": "<b>🔔 إشارة جديدة</b>", "required_variables": ["symbol", "side"], "is_active": True},
            {"event_type": "TELEGRAM_SCALE_IN", "name": "تعزيز المركز", "template_html": "<b>♻️ تعزيز</b>", "required_variables": ["symbol"], "is_active": True},
            {"event_type": "TELEGRAM_CLOSE", "name": "إغلاق المركز", "template_html": "<b>✅ إغلاق</b>", "required_variables": ["symbol"], "is_active": True},
        ]
        
        for template_data in templates_data:
            result = await db.execute(select(MessageTemplate).where(MessageTemplate.event_type == template_data["event_type"]))
            if not result.scalar_one_or_none():
                template = MessageTemplate(**template_data)
                db.add(template)
        print("✓ Seeded 3 message templates")
        
        await db.commit()
        print("✅ Database seeding completed successfully!")

if __name__ == "__main__":
    asyncio.run(seed_database())
