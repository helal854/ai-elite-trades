# AI Elite Trades Platform

Production-ready mirror trading platform with FastAPI backend, Next.js admin dashboard (Arabic RTL, Dark Mode), PostgreSQL, Redis, Celery workers, RapidAPI integration, Telegram Forum Topics, GPT-4o signal filtering, and NOWPayments subscriptions.

## 🏗️ Architecture

### Backend (FastAPI + Celery)
- **FastAPI API**: Admin endpoints + webhooks
- **7 Celery Workers**:
  - `ingestion_worker`: RapidAPI trader/position sync
  - `signal_engine_worker`: OPEN/SCALE-IN/CLOSE detection
  - `market_data_worker`: Binance + OKX data fetching
  - `gpt_decision_worker`: GPT-4o gate evaluation
  - `trade_monitor_worker`: TP/SL/BE/Trailing monitoring
  - `telegram_dispatcher_worker`: Outbox event dispatch

### Frontend (Next.js 14)
- **Arabic RTL** interface
- **Fixed Dark Mode** theme
- **Admin Dashboard** with 15+ pages

### Infrastructure
- **PostgreSQL**: Primary database (20+ tables)
- **Redis**: Cache + Celery broker
- **Nginx**: Reverse proxy
- **Docker Compose**: Full orchestration

## 📦 Database Schema

### Core Tables
- `system_settings`, `service_heartbeats`
- `admins`, `audit_logs`
- `plugins`, `external_apis`, `api_endpoints`

### Trading Tables
- `traders`, `telegram_topics`, `position_snapshots`
- `signals`, `signal_events`, `market_snapshots`
- `ai_decisions`

### Messaging Tables
- `outbox_events` (Outbox pattern with idempotency)
- `telegram_messages`, `message_templates`

### Billing Tables
- `users`, `plans`, `orders`
- `nowpayments_invoices`, `nowpayments_payments`
- `subscriptions`, `telegram_invites`

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### 1. Clone Repository
```bash
git clone <repository-url>
cd elite_trades
```

### 2. Configure Environment
Create `.env` file in root directory with required variables:

```env
# Application
APP_ENV=production
APP_SECRET=your-secret-key-min-32-chars
FERNET_KEY=your-fernet-key-generate-with-cryptography
BASE_URL=https://yourdomain.com

# Database
DATABASE_URL=postgresql+psycopg://elite_user:elite_password@postgres:5432/elite_trades

# Redis
REDIS_URL=redis://redis:6379/0

# Telegram
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_ADMIN_CHAT_ID=your-admin-chat-id
TELEGRAM_GROUP_CHAT_ID=your-group-chat-id
TELEGRAM_TOPICS_ENABLED=true

# RapidAPI
RAPIDAPI_KEY=your-rapidapi-key
RAPIDAPI_HOST=binance-futures-leaderboard1.p.rapidapi.com

# OpenAI
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o
OPENAI_MIN_CONFIDENCE=0.85

# NOWPayments
NOWPAYMENTS_API_KEY=your-nowpayments-api-key
NOWPAYMENTS_IPN_SECRET=your-ipn-secret
```

### 3. Generate Encryption Key
```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 4. Start Services
```bash
docker-compose up -d
```

### 5. Run Migrations
```bash
docker-compose exec api alembic upgrade head
```

### 6. Seed Initial Data
```bash
docker-compose exec api python seed.py
```

### 7. Access Dashboard
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/api/docs
- **Default Admin**: admin@elitetrades.com / admin123

## 📋 Services

| Service | Port | Description |
|---------|------|-------------|
| Frontend | 3000 | Next.js admin dashboard |
| API | 8000 | FastAPI backend |
| PostgreSQL | 5432 | Database |
| Redis | 6379 | Cache + broker |
| Nginx | 80/443 | Reverse proxy |

## 🔧 Development

### Backend Development
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### Run Celery Workers Locally
```bash
celery -A app.workers.celery_app worker -l info
celery -A app.workers.celery_app beat -l info
```

## 📝 API Endpoints

### Admin Endpoints
- `POST /api/admin/auth/login` - Admin login
- `GET /api/admin/auth/me` - Current admin info
- `GET /api/admin/traders` - List traders
- `GET /api/admin/signals` - List signals
- `GET /api/admin/outbox` - List outbox events
- `GET /api/admin/plugins` - List plugins
- `GET /api/admin/apis` - List external APIs
- `GET /api/admin/templates` - List message templates
- `GET /api/admin/settings` - List system settings

### Webhook Endpoints
- `POST /api/webhooks/nowpayments` - NOWPayments IPN
- `POST /api/webhooks/telegram` - Telegram bot updates

## 🔐 Security Features

- **RBAC**: 4 roles (OWNER, OPS, FINANCE, SUPPORT)
- **JWT Authentication**: Secure token-based auth
- **Encrypted Secrets**: Fernet encryption for API keys
- **Audit Logging**: Immutable log of all admin actions
- **Signature Verification**: NOWPayments webhook validation

## 🎯 Key Features

### Outbox Pattern
- **Idempotency**: Unique `event_key` prevents duplicates
- **Retry Logic**: Exponential backoff with configurable max retries
- **Dead Letter**: DEAD state after max retries
- **Atomic Claiming**: DB leases prevent worker conflicts

### Signal Detection
- **OPEN**: New position detected
- **SCALE-IN**: Position size increase (qty/entry/notional thresholds)
- **CLOSE**: Position closed or direction flip

### TA Prefilter + GPT-4o Gate
- **TA Prefilter**: RSI + EMA200 + ATR volatility check
- **GPT-4o Gate**: Minimum confidence 0.85 required
- **Fail-Closed**: Reject on timeout/error
- **Circuit Breaker**: Auto-disable on repeated failures

### Telegram Forum Topics
- **One Topic Per Trader**: Dedicated thread for each trader
- **Message Threading**: Reply-to for signal updates
- **Inline Keyboards**: Binance profile, trade details, TradingView links

### NOWPayments Integration
- **BTC/USDT Support**: Multiple crypto payment options
- **Webhook Verification**: HMAC signature validation
- **Auto Invite Links**: Generate and send on payment confirmation
- **Subscription Management**: Auto-kick expired members

## 📊 Monitoring

### Service Heartbeats
All workers report heartbeat to `service_heartbeats` table:
- Status: HEALTHY, DEGRADED, DOWN, UNKNOWN
- Last heartbeat timestamp
- Error tracking

### Admin Dashboard
- Overview: KPIs + heartbeat + kill switch
- Services: Health monitoring
- Outbox: Pending/failed/sent/dead events
- AI Decisions: Approve/reject/confidence/replay

## 🧪 Testing

### Run Tests
```bash
cd backend
pytest
```

### Test Coverage
```bash
pytest --cov=app --cov-report=html
```

## 📚 Documentation

### Runbook
See `RUNBOOK.md` for operational procedures:
- Start/stop/restart services
- Troubleshooting
- Outbox recovery
- GPT circuit breaker handling
- NOWPayments webhook debugging

### API Documentation
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

## 🌐 Deployment (DigitalOcean)

### 1. Create Droplet
- Ubuntu 22.04 LTS
- 4 GB RAM minimum
- Install Docker & Docker Compose

### 2. Clone & Configure
```bash
git clone <repository-url>
cd elite_trades
nano .env  # Configure all environment variables
```

### 3. Setup SSL (Let's Encrypt)
```bash
sudo apt install certbot
sudo certbot certonly --standalone -d yourdomain.com
```

### 4. Update Nginx Config
Update `docker/nginx/nginx.conf` with SSL certificates.

### 5. Deploy
```bash
docker-compose up -d
docker-compose exec api alembic upgrade head
docker-compose exec api python seed.py
```

### 6. Monitor Logs
```bash
docker-compose logs -f
```

## 🔄 Maintenance

### Backup Database
```bash
docker-compose exec postgres pg_dump -U elite_user elite_trades > backup.sql
```

### Restore Database
```bash
docker-compose exec -T postgres psql -U elite_user elite_trades < backup.sql
```

### Update Application
```bash
git pull
docker-compose build
docker-compose up -d
docker-compose exec api alembic upgrade head
```

## 📞 Support

For issues or questions, contact the development team.

## 📄 License

Proprietary - All rights reserved
