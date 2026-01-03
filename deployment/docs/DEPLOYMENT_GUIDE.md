# AI Elite Trades - Production Deployment Guide

**Version**: 1.0.0  
**Author**: Manus AI  
**Last Updated**: January 2026

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Server Requirements](#server-requirements)
4. [Quick Start](#quick-start)
5. [Detailed Setup](#detailed-setup)
6. [Configuration](#configuration)
7. [SSL Certificates](#ssl-certificates)
8. [Database Setup](#database-setup)
9. [Monitoring](#monitoring)
10. [Backup & Recovery](#backup--recovery)
11. [Troubleshooting](#troubleshooting)
12. [Security Checklist](#security-checklist)

---

## Overview

AI Elite Trades is a production-ready trading signals platform that mirrors top traders from Binance Futures Leaderboard and publishes signals to Telegram. The platform consists of the following components:

| Component | Technology | Port | Purpose |
|-----------|------------|------|---------|
| Backend API | FastAPI | 8000 | REST API for admin dashboard |
| Frontend | Next.js 14 | 3000 | Admin dashboard (Arabic RTL) |
| Database | PostgreSQL 15 | 5432 | Primary data storage |
| Cache | Redis 7 | 6379 | Caching & Celery broker |
| Workers | Celery | - | Background task processing |
| Proxy | Nginx | 80/443 | Reverse proxy with SSL |

The system uses Docker Compose for orchestration, making deployment and scaling straightforward.

---

## Prerequisites

Before beginning the deployment, ensure you have the following:

**Required Accounts & API Keys:**

| Service | Purpose | How to Obtain |
|---------|---------|---------------|
| DigitalOcean | Server hosting | [digitalocean.com](https://digitalocean.com) |
| RapidAPI | Binance Leaderboard data | [rapidapi.com](https://rapidapi.com) |
| OpenAI | GPT-4o for signal evaluation | [platform.openai.com](https://platform.openai.com) |
| Telegram | Bot for signal delivery | [@BotFather](https://t.me/BotFather) |
| NOWPayments | Crypto payment processing | [nowpayments.io](https://nowpayments.io) |

**Required Domain Names:**

| Domain | Purpose |
|--------|---------|
| elitetrades.io | Main website |
| admin.elitetrades.io | Admin dashboard |
| api.elitetrades.io | Backend API |

---

## Server Requirements

The recommended DigitalOcean Droplet specifications are as follows:

| Tier | vCPUs | RAM | Storage | Monthly Cost | Recommended For |
|------|-------|-----|---------|--------------|-----------------|
| **Starter** | 2 | 4 GB | 80 GB SSD | $24/month | Development/Testing |
| **Production** | 4 | 8 GB | 160 GB SSD | $48/month | Production (Recommended) |
| **Enterprise** | 8 | 16 GB | 320 GB SSD | $96/month | High-volume trading |

**Operating System**: Ubuntu 22.04 LTS

---

## Quick Start

For experienced users, here is the quick deployment process:

```bash
# 1. SSH into your server
ssh root@your-server-ip

# 2. Clone the repository
git clone https://github.com/your-org/elite_trades.git /opt/elite_trades
cd /opt/elite_trades

# 3. Run initial setup
chmod +x deployment/scripts/*.sh
./deployment/scripts/deploy.sh setup

# 4. Configure environment
cp deployment/.env.production.template .env.production
nano .env.production  # Fill in all values

# 5. Deploy
./deployment/scripts/deploy.sh deploy

# 6. Setup SSL
./deployment/scripts/deploy.sh ssl

# 7. Verify deployment
./deployment/scripts/deploy.sh status
```

---

## Detailed Setup

### Step 1: Create DigitalOcean Droplet

1. Log in to DigitalOcean and click **Create Droplet**
2. Choose **Ubuntu 22.04 LTS** as the image
3. Select the **Production** plan (4 vCPUs, 8 GB RAM)
4. Choose a datacenter region close to your target audience
5. Add your SSH key for secure access
6. Name the droplet (e.g., `elite-trades-prod`)
7. Click **Create Droplet**

### Step 2: Initial Server Configuration

Connect to your server and run the initial configuration:

```bash
# Update system packages
apt update && apt upgrade -y

# Install essential packages
apt install -y git curl wget htop ufw fail2ban

# Configure firewall
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable

# Configure fail2ban for SSH protection
systemctl enable fail2ban
systemctl start fail2ban
```

### Step 3: Clone Repository and Setup

```bash
# Clone the repository
git clone https://github.com/your-org/elite_trades.git /opt/elite_trades
cd /opt/elite_trades

# Make scripts executable
chmod +x deployment/scripts/*.sh

# Run setup (installs Docker, creates directories)
./deployment/scripts/deploy.sh setup
```

### Step 4: Configure Environment Variables

Copy the template and fill in all values:

```bash
cp deployment/.env.production.template .env.production
nano .env.production
```

**Critical variables to configure:**

```bash
# Database (generate strong passwords)
DB_PASSWORD=$(openssl rand -base64 24)
REDIS_PASSWORD=$(openssl rand -base64 24)

# Security keys
JWT_SECRET=$(openssl rand -hex 32)
ENCRYPTION_KEY=$(openssl rand -base64 32)

# API Keys (from your accounts)
RAPIDAPI_KEY=your_rapidapi_key
OPENAI_API_KEY=sk-your_openai_key
TELEGRAM_BOT_TOKEN=123456:ABC-your_bot_token
TELEGRAM_SUPERGROUP_ID=-100your_group_id
NOWPAYMENTS_API_KEY=your_nowpayments_key
NOWPAYMENTS_IPN_SECRET=your_ipn_secret
```

---

## Configuration

### Environment Variables Reference

The following table describes all environment variables:

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `DB_PASSWORD` | Yes | PostgreSQL password | `randomSecurePassword123` |
| `REDIS_PASSWORD` | Yes | Redis password | `randomSecurePassword456` |
| `JWT_SECRET` | Yes | JWT signing secret (64 hex chars) | `a1b2c3...` |
| `ENCRYPTION_KEY` | Yes | API key encryption (base64) | `base64string==` |
| `RAPIDAPI_KEY` | Yes | RapidAPI key for Binance data | `abc123xyz` |
| `OPENAI_API_KEY` | Yes | OpenAI API key | `sk-...` |
| `TELEGRAM_BOT_TOKEN` | Yes | Telegram bot token | `123456:ABC...` |
| `TELEGRAM_SUPERGROUP_ID` | Yes | Telegram group ID | `-1001234567890` |
| `NOWPAYMENTS_API_KEY` | Yes | NOWPayments API key | `...` |
| `NOWPAYMENTS_IPN_SECRET` | Yes | NOWPayments IPN secret | `...` |
| `GPT_MIN_CONFIDENCE` | No | Minimum GPT confidence (default: 0.85) | `0.85` |
| `LOG_LEVEL` | No | Logging level (default: INFO) | `INFO` |

---

## SSL Certificates

### Automatic SSL with Let's Encrypt

The deployment script includes automatic SSL certificate generation:

```bash
# Generate SSL certificates
./deployment/scripts/deploy.sh ssl
```

This command will:
1. Install Certbot if not present
2. Generate certificates for all domains
3. Configure Nginx to use the certificates
4. Set up automatic renewal

### Manual SSL Setup

If you prefer manual setup:

```bash
# Install Certbot
apt install -y certbot

# Generate certificates
certbot certonly --standalone \
    --email admin@elitetrades.io \
    --agree-tos \
    --no-eff-email \
    -d elitetrades.io \
    -d admin.elitetrades.io \
    -d api.elitetrades.io

# Certificates will be saved to:
# /etc/letsencrypt/live/elitetrades.io/
```

### Certificate Renewal

Certificates are automatically renewed by the Certbot container. To manually renew:

```bash
docker exec elite_certbot certbot renew
```

---

## Database Setup

### Initial Migration

After deployment, run database migrations:

```bash
# Run migrations
docker exec elite_backend alembic upgrade head

# Verify tables were created
docker exec elite_postgres psql -U elite_user -d elite_trades -c "\dt"
```

### Seed Initial Data

To seed the database with initial data:

```bash
# Run seed script
docker exec elite_backend python -m app.scripts.seed_data
```

### Database Backup

Backups are automatically created during deployments. To manually backup:

```bash
# Create backup
./deployment/scripts/deploy.sh backup

# Backups are stored in /opt/backups/elite_trades/
```

---

## Monitoring

### Health Checks

The platform includes comprehensive health checks:

```bash
# Check all services
./deployment/scripts/healthcheck.sh

# JSON output (for monitoring systems)
./deployment/scripts/healthcheck.sh --json

# With alerting
./deployment/scripts/healthcheck.sh --alert
```

### Service Status

To check the status of all services:

```bash
# View status
./deployment/scripts/deploy.sh status

# View logs
./deployment/scripts/deploy.sh logs

# View specific service logs
./deployment/scripts/deploy.sh logs backend 100
```

### Monitoring Endpoints

The following endpoints are available for monitoring:

| Endpoint | Purpose |
|----------|---------|
| `GET /api/health` | Basic health check |
| `GET /api/admin/monitoring/heartbeats` | Service heartbeats |
| `GET /api/admin/monitoring/cache-stats` | Redis cache statistics |

---

## Backup & Recovery

### Backup Strategy

The platform implements the following backup strategy:

| Type | Frequency | Retention | Location |
|------|-----------|-----------|----------|
| Database | Daily | 30 days | `/opt/backups/elite_trades/` |
| Files | Before each deploy | 10 versions | `/opt/backups/elite_trades/` |
| Logs | Continuous | 7 days | Docker volumes |

### Manual Backup

```bash
# Create full backup
./deployment/scripts/deploy.sh backup
```

### Restore from Backup

```bash
# List available backups
ls -la /opt/backups/elite_trades/

# Restore from specific backup
./deployment/scripts/deploy.sh restore /opt/backups/elite_trades/elite_trades_backup_20260103_120000.tar.gz
```

### Rollback Deployment

If a deployment fails:

```bash
# Rollback to previous version
./deployment/scripts/deploy.sh rollback
```

---

## Troubleshooting

### Common Issues

**Issue: Containers not starting**

```bash
# Check container logs
docker-compose -f deployment/docker/docker-compose.prod.yml logs

# Check specific container
docker logs elite_backend
```

**Issue: Database connection failed**

```bash
# Verify PostgreSQL is running
docker exec elite_postgres pg_isready -U elite_user

# Check connection string
echo $DATABASE_URL
```

**Issue: Redis connection failed**

```bash
# Verify Redis is running
docker exec elite_redis redis-cli ping

# Check Redis logs
docker logs elite_redis
```

**Issue: Celery workers not processing**

```bash
# Check worker status
docker exec elite_celery_ingestion celery -A app.celery_app inspect active

# Restart workers
docker-compose -f deployment/docker/docker-compose.prod.yml restart celery_ingestion
```

### Log Locations

| Service | Log Location |
|---------|--------------|
| Nginx | `/var/log/nginx/` |
| Application | Docker logs |
| Deployment | `/var/log/elite_trades/deploy.log` |

---

## Security Checklist

Before going live, ensure the following security measures are in place:

| Item | Status | Command to Verify |
|------|--------|-------------------|
| Firewall enabled | ☐ | `ufw status` |
| SSH key authentication | ☐ | Check `/etc/ssh/sshd_config` |
| Fail2ban active | ☐ | `systemctl status fail2ban` |
| SSL certificates valid | ☐ | `certbot certificates` |
| Strong passwords set | ☐ | Check `.env.production` |
| Environment file secured | ☐ | `ls -la .env.production` (should be 600) |
| Rate limiting enabled | ☐ | Check Nginx config |
| CORS configured | ☐ | Check API responses |
| Audit logging enabled | ☐ | Check database for audit_logs |

### Security Commands

```bash
# Secure environment file
chmod 600 /opt/elite_trades/.env.production

# Verify firewall
ufw status verbose

# Check SSL certificate expiry
certbot certificates

# Test rate limiting
for i in {1..20}; do curl -s -o /dev/null -w "%{http_code}\n" https://api.elitetrades.io/api/health; done
```

---

## Support

For technical support or questions:

- **Documentation**: This guide
- **Issues**: GitHub Issues
- **Email**: support@elitetrades.io

---

**AI Elite Trades** - Production Deployment Guide v1.0.0
