# AI Elite Trades Platform - Runbook

Operational procedures and troubleshooting guide for production deployment.

## 🚀 Startup Procedures

### Full Stack Start
```bash
docker-compose up -d
```

### Individual Service Start
```bash
docker-compose up -d postgres redis
docker-compose up -d api
docker-compose up -d worker_ingest worker_signal worker_market worker_gpt worker_monitor worker_telegram
docker-compose up -d celery_beat
docker-compose up -d frontend nginx
```

### Verify Services
```bash
docker-compose ps
docker-compose logs -f api
```

## 🛑 Shutdown Procedures

### Graceful Shutdown
```bash
docker-compose stop
```

### Force Stop
```bash
docker-compose down
```

### Stop with Volume Cleanup
```bash
docker-compose down -v  # ⚠️ Deletes all data!
```

## 🔄 Restart Procedures

### Restart All Services
```bash
docker-compose restart
```

### Restart Individual Service
```bash
docker-compose restart api
docker-compose restart worker_telegram
```

### Restart After Code Changes
```bash
docker-compose build api
docker-compose up -d api
```

## 📊 Monitoring

### Check Service Health
```bash
# API health
curl http://localhost:8000/health

# Database connection
docker-compose exec postgres pg_isready -U elite_user

# Redis connection
docker-compose exec redis redis-cli ping
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f worker_telegram

# Last 100 lines
docker-compose logs --tail=100 worker_gpt
```

### Monitor Resource Usage
```bash
docker stats
```

### Check Celery Workers
```bash
docker-compose exec api celery -A app.workers.celery_app inspect active
docker-compose exec api celery -A app.workers.celery_app inspect stats
```

## 🔧 Troubleshooting

### Issue: API Not Responding

**Symptoms:**
- 502 Bad Gateway
- Connection refused errors

**Diagnosis:**
```bash
docker-compose logs api
docker-compose ps api
```

**Solutions:**
1. Check if container is running:
   ```bash
   docker-compose ps api
   ```

2. Restart API:
   ```bash
   docker-compose restart api
   ```

3. Check database connection:
   ```bash
   docker-compose exec api python -c "from app.core.database import get_db; print('DB OK')"
   ```

4. Rebuild if code changed:
   ```bash
   docker-compose build api
   docker-compose up -d api
   ```

### Issue: Celery Worker Not Processing Tasks

**Symptoms:**
- Tasks stuck in PENDING
- No worker logs

**Diagnosis:**
```bash
docker-compose logs worker_telegram
docker-compose exec api celery -A app.workers.celery_app inspect active
```

**Solutions:**
1. Check worker status:
   ```bash
   docker-compose ps | grep worker
   ```

2. Restart specific worker:
   ```bash
   docker-compose restart worker_telegram
   ```

3. Check Redis connection:
   ```bash
   docker-compose exec redis redis-cli ping
   ```

4. Purge stuck tasks:
   ```bash
   docker-compose exec api celery -A app.workers.celery_app purge
   ```

### Issue: Outbox Events Stuck in PENDING

**Symptoms:**
- Events not dispatching
- `status=PENDING` for extended time

**Diagnosis:**
```bash
# Check pending events
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT COUNT(*) FROM outbox_events WHERE status='PENDING';"

# Check locked events
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT * FROM outbox_events WHERE locked_at IS NOT NULL;"
```

**Solutions:**
1. Check telegram dispatcher worker:
   ```bash
   docker-compose logs worker_telegram
   docker-compose restart worker_telegram
   ```

2. Unlock stale locks (if worker crashed):
   ```bash
   docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE outbox_events SET locked_at=NULL, locked_by=NULL WHERE locked_at < NOW() - INTERVAL '5 minutes';"
   ```

3. Manually retry failed events:
   ```bash
   docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE outbox_events SET status='PENDING', retry_count=0 WHERE status='FAILED';"
   ```

### Issue: GPT-4o Gate Rejecting All Signals

**Symptoms:**
- All signals rejected
- `approve=false` in `ai_decisions`

**Diagnosis:**
```bash
# Check recent AI decisions
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT * FROM ai_decisions ORDER BY created_at DESC LIMIT 10;"

# Check GPT worker logs
docker-compose logs worker_gpt
```

**Solutions:**
1. Check OpenAI API key:
   ```bash
   docker-compose exec api python -c "from app.core.config import settings; print(settings.openai_api_key[:10])"
   ```

2. Verify OpenAI API status:
   ```bash
   curl https://status.openai.com/
   ```

3. Temporarily lower confidence threshold (emergency):
   ```bash
   docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE system_settings SET value='0.70' WHERE key='gpt_min_confidence';"
   ```

4. Disable GPT gate temporarily:
   ```bash
   docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE plugins SET is_enabled=false WHERE plugin_code='openai_gpt4o_decision_engine';"
   ```

### Issue: Telegram Messages Not Sending

**Symptoms:**
- Outbox events stuck
- Telegram errors in logs

**Diagnosis:**
```bash
docker-compose logs worker_telegram
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT * FROM outbox_events WHERE event_type LIKE 'TELEGRAM%' AND status='FAILED' ORDER BY created_at DESC LIMIT 10;"
```

**Solutions:**
1. Check Telegram bot token:
   ```bash
   curl https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getMe
   ```

2. Verify bot is admin in group:
   - Go to Telegram group
   - Check bot permissions
   - Ensure "Manage Topics" is enabled

3. Test bot connection:
   ```bash
   docker-compose exec api python -c "from telegram import Bot; bot = Bot('YOUR_TOKEN'); print(bot.get_me())"
   ```

4. Restart Telegram worker:
   ```bash
   docker-compose restart worker_telegram
   ```

### Issue: NOWPayments Webhook Not Working

**Symptoms:**
- Payments not confirming
- No webhook logs

**Diagnosis:**
```bash
docker-compose logs api | grep nowpayments
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT * FROM nowpayments_payments ORDER BY created_at DESC LIMIT 10;"
```

**Solutions:**
1. Check webhook URL in NOWPayments dashboard:
   - Should be: `https://yourdomain.com/api/webhooks/nowpayments`

2. Verify IPN secret:
   ```bash
   docker-compose exec api python -c "from app.core.config import settings; print(settings.nowpayments_ipn_secret[:10])"
   ```

3. Test webhook manually:
   ```bash
   curl -X POST http://localhost:8000/api/webhooks/nowpayments \
     -H "Content-Type: application/json" \
     -H "x-nowpayments-sig: test" \
     -d '{"payment_status":"finished"}'
   ```

4. Check firewall rules:
   ```bash
   sudo ufw status
   sudo ufw allow 80/tcp
   sudo ufw allow 443/tcp
   ```

### Issue: Database Connection Errors

**Symptoms:**
- "Connection refused"
- "Too many connections"

**Diagnosis:**
```bash
docker-compose logs postgres
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT count(*) FROM pg_stat_activity;"
```

**Solutions:**
1. Check PostgreSQL is running:
   ```bash
   docker-compose ps postgres
   ```

2. Check connection limit:
   ```bash
   docker-compose exec postgres psql -U elite_user elite_trades -c "SHOW max_connections;"
   ```

3. Kill idle connections:
   ```bash
   docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state='idle' AND state_change < NOW() - INTERVAL '10 minutes';"
   ```

4. Restart PostgreSQL:
   ```bash
   docker-compose restart postgres
   ```

## 🔐 Security Operations

### Rotate Admin Password
```bash
docker-compose exec api python -c "from app.core.security import get_password_hash; print(get_password_hash('new_password'))"
# Copy hash and update in database
docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE admins SET password_hash='<hash>' WHERE email='admin@elitetrades.com';"
```

### Rotate API Keys
1. Update `.env` file with new keys
2. Restart affected services:
   ```bash
   docker-compose restart api worker_ingest worker_gpt
   ```

### View Audit Logs
```bash
docker-compose exec postgres psql -U elite_user elite_trades -c "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 50;"
```

## 💾 Backup & Recovery

### Backup Database
```bash
# Create backup
docker-compose exec postgres pg_dump -U elite_user elite_trades > backup_$(date +%Y%m%d_%H%M%S).sql

# Compress backup
gzip backup_*.sql
```

### Restore Database
```bash
# Stop services
docker-compose stop api worker_*

# Restore
gunzip backup_20250103_120000.sql.gz
docker-compose exec -T postgres psql -U elite_user elite_trades < backup_20250103_120000.sql

# Restart services
docker-compose start api worker_*
```

### Backup Redis
```bash
docker-compose exec redis redis-cli SAVE
docker cp elite_trades_redis:/data/dump.rdb ./redis_backup_$(date +%Y%m%d_%H%M%S).rdb
```

## 📈 Performance Tuning

### Optimize PostgreSQL
```bash
# Vacuum database
docker-compose exec postgres psql -U elite_user elite_trades -c "VACUUM ANALYZE;"

# Reindex
docker-compose exec postgres psql -U elite_user elite_trades -c "REINDEX DATABASE elite_trades;"
```

### Clear Redis Cache
```bash
docker-compose exec redis redis-cli FLUSHDB
```

### Scale Workers
Edit `docker-compose.yml` to add more worker instances:
```yaml
worker_telegram_2:
  build:
    context: ./backend
  command: celery -A app.workers.celery_app worker -Q telegram_queue -l info -n telegram2@%h
  # ... rest of config
```

## 🚨 Emergency Procedures

### Kill Switch (Stop All Signal Processing)
```bash
docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE system_settings SET value='true' WHERE key='kill_switch_enabled';"
```

### Resume Operations
```bash
docker-compose exec postgres psql -U elite_user elite_trades -c "UPDATE system_settings SET value='false' WHERE key='kill_switch_enabled';"
```

### Emergency Shutdown
```bash
docker-compose down
```

### Disaster Recovery
1. Restore latest database backup
2. Restore Redis backup (if available)
3. Restart all services
4. Verify system health
5. Check recent signals and outbox events

## 📞 Escalation

### Critical Issues
- Database corruption
- Security breach
- Extended downtime (>1 hour)

**Contact:** DevOps team immediately

### Non-Critical Issues
- Individual worker failures
- Temporary API slowness
- Non-urgent configuration changes

**Contact:** Development team during business hours
