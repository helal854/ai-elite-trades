# 🚀 AI Elite Trades Platform - Deployment Guide

Complete guide for deploying the AI Elite Trades platform to DigitalOcean production server.

---

## 📋 Prerequisites

### 1. DigitalOcean Droplet
- **Minimum Specs:** 4 GB RAM, 2 vCPUs, 80 GB SSD
- **Recommended:** 8 GB RAM, 4 vCPUs, 160 GB SSD
- **OS:** Ubuntu 22.04 LTS

### 2. Domain Name
- Register a domain (e.g., elitetrades.com)
- Point A record to your droplet IP

### 3. Required API Keys
- Telegram Bot Token (from @BotFather)
- OpenAI API Key (from platform.openai.com)
- RapidAPI Key (from rapidapi.com)
- NOWPayments API Key (from nowpayments.io)

---

## 🔧 Server Setup

### Step 1: Connect to Server

```bash
ssh root@68.183.66.251
```

**⚠️ SECURITY WARNING:** Change the root password immediately after first login!

```bash
passwd
```

### Step 2: Install Docker

```bash
# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
apt install docker-compose-plugin -y

# Verify installation
docker --version
docker compose version
```

### Step 3: Install Git

```bash
apt install git -y
```

### Step 4: Clone Repository

```bash
cd /opt
git clone https://github.com/YOUR_USERNAME/elite_trades.git
cd elite_trades
```

---

## ⚙️ Configuration

### Step 1: Create Environment File

```bash
cp .env.production.example .env
nano .env
```

### Step 2: Configure Environment Variables

**CRITICAL: Update these values:**

```bash
# Database
POSTGRES_PASSWORD=YOUR_SECURE_PASSWORD_HERE

# Security
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")
JWT_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")

# Telegram
TELEGRAM_BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN_HERE
TELEGRAM_CHAT_ID=YOUR_TELEGRAM_CHAT_ID_HERE

# OpenAI
OPENAI_API_KEY=YOUR_OPENAI_API_KEY_HERE

# RapidAPI
RAPIDAPI_KEY=YOUR_RAPIDAPI_KEY_HERE

# NOWPayments
NOWPAYMENTS_API_KEY=YOUR_NOWPAYMENTS_API_KEY_HERE
NOWPAYMENTS_IPN_SECRET=YOUR_IPN_SECRET_HERE

# Domain
DOMAIN=your-domain.com
SSL_EMAIL=your-email@example.com

# Frontend
NEXT_PUBLIC_API_URL=https://your-domain.com
```

**⚠️ SECURITY CRITICAL:**
The provided Telegram and OpenAI credentials were shared publicly and MUST be revoked immediately:
1. Revoke Telegram bot token via @BotFather
2. Revoke OpenAI API key at platform.openai.com
3. Generate new credentials and update .env file

---

## 🚀 Deployment

### Step 1: Run Deployment Script

```bash
# First deployment (with seed data)
./deploy.sh --seed

# Subsequent deployments
./deploy.sh
```

### Step 2: Verify Deployment

```bash
# Check all services are running
docker compose ps

# Check logs
docker compose logs -f

# Check specific service
docker compose logs -f api
docker compose logs -f celery_worker
```

### Step 3: Access the Platform

- **Frontend:** https://your-domain.com
- **API Docs:** https://your-domain.com/api/docs
- **Default Admin:** admin@elitetrades.com / admin123

**⚠️ Change default password immediately!**

---

## 🔒 SSL Certificate Setup

### Automatic SSL with Let's Encrypt

The Nginx configuration includes automatic SSL certificate generation using Certbot.

```bash
# Install Certbot
apt install certbot python3-certbot-nginx -y

# Generate certificate
certbot --nginx -d your-domain.com -d www.your-domain.com --email your-email@example.com --agree-tos --no-eff-email

# Auto-renewal is configured automatically
# Test renewal
certbot renew --dry-run
```

---

## 📊 Monitoring & Maintenance

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f api
docker compose logs -f celery_worker
docker compose logs -f telegram_dispatcher

# Last 100 lines
docker compose logs --tail=100
```

### Check Service Health

```bash
# Service heartbeats
docker compose exec api python -c "
from app.core.database import get_db
from app.models.system import ServiceHeartbeat
db = next(get_db())
heartbeats = db.query(ServiceHeartbeat).all()
for h in heartbeats:
    print(f'{h.service_name}: {h.status} at {h.last_seen}')
"

# Outbox statistics
docker compose exec api python -c "
from app.core.database import get_db
from app.services.outbox_service import OutboxService
db = next(get_db())
outbox = OutboxService(db)
print(outbox.get_stats())
"
```

### Database Backup

```bash
# Create backup
docker compose exec postgres pg_dump -U elite_trades_user elite_trades_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore backup
docker compose exec -T postgres psql -U elite_trades_user elite_trades_db < backup_20260104_120000.sql
```

### Update Deployment

```bash
# Pull latest code
git pull origin main

# Rebuild and restart
./deploy.sh
```

---

## 🐛 Troubleshooting

### Service Not Starting

```bash
# Check logs
docker compose logs [service_name]

# Restart specific service
docker compose restart [service_name]

# Rebuild service
docker compose up -d --build [service_name]
```

### Database Connection Issues

```bash
# Check database is running
docker compose ps postgres

# Check database logs
docker compose logs postgres

# Connect to database
docker compose exec postgres psql -U elite_trades_user -d elite_trades_db
```

### Worker Not Processing Tasks

```bash
# Check Celery worker logs
docker compose logs celery_worker

# Check Redis connection
docker compose exec redis redis-cli ping

# Restart workers
docker compose restart celery_worker celery_beat
```

### Telegram Bot Not Responding

```bash
# Check bot token is valid
curl https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getMe

# Check telegram_dispatcher logs
docker compose logs telegram_dispatcher

# Test message sending
docker compose exec api python -c "
from app.services.telegram_service import TelegramService
from app.core.database import get_db
db = next(get_db())
telegram = TelegramService(db)
# Test code here
"
```

---

## 🔐 Security Checklist

- [ ] Changed root password
- [ ] Revoked and regenerated Telegram bot token
- [ ] Revoked and regenerated OpenAI API key
- [ ] Generated secure SECRET_KEY and JWT_SECRET_KEY
- [ ] Changed default admin password
- [ ] Configured firewall (UFW)
- [ ] Enabled SSL certificates
- [ ] Set up database backups
- [ ] Configured log rotation
- [ ] Set up monitoring alerts

---

## 📞 Support

For issues or questions:
- Check logs: `docker compose logs -f`
- Review RUNBOOK.md for operational procedures
- Check documentation in `/docs` directory

---

*Generated by Manus AI - AI Elite Trades Platform*
*Last Updated: January 4, 2026*
