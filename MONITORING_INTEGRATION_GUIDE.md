# Monitoring Integration Guide

**AI Elite Trades Platform - System Monitoring & Performance Tracking**

---

## Overview

This guide documents the complete monitoring infrastructure for the AI Elite Trades platform, including service heartbeat tracking, cache performance statistics, and real-time dashboard integration. The monitoring system provides comprehensive visibility into system health, worker performance, and cache efficiency.

---

## Architecture

### Components

The monitoring system consists of four main components working together to provide real-time system visibility:

**1. Data Models** - Database schemas for storing monitoring data
- `ServiceHeartbeat` - Tracks service health and uptime
- `CacheStatistic` - Records Redis performance metrics

**2. Service Layer** - Business logic for aggregating and analyzing monitoring data
- `MonitoringService` - Centralized service for all monitoring operations

**3. API Layer** - FastAPI endpoints exposing monitoring data
- 9 REST endpoints under `/api/admin/monitoring`

**4. Dashboard Integration** - Frontend components for real-time visualization
- Service status cards
- Cache hit rate charts
- Worker health indicators

---

## Data Models

### ServiceHeartbeat Model

Tracks the health and status of all system services and workers.

**Schema:**

| Field | Type | Description |
|-------|------|-------------|
| `id` | Integer | Primary key |
| `service_name` | String(100) | Unique service identifier |
| `status` | String(50) | Current status (HEALTHY, DEGRADED, DOWN, UNKNOWN) |
| `last_heartbeat_at` | DateTime | Timestamp of last heartbeat |
| `last_error` | Text | Last error message (if any) |
| `meta_json` | JSON | Additional metadata |
| `created_at` | DateTime | Service registration time |
| `updated_at` | DateTime | Last update time |

**Indexes:**
- `ix_service_heartbeats_service_name` - Fast lookups by service name
- `ix_service_heartbeats_status` - Filter by status

**Status Values:**
- `HEALTHY` - Service operating normally
- `DEGRADED` - Service experiencing issues but functional
- `DOWN` - Service not responding
- `UNKNOWN` - Status not yet determined

**Health Check Logic:**

A service is considered healthy if:
1. Status is "HEALTHY" or "running"
2. Last heartbeat was within the last 5 minutes
3. No critical errors reported

---

### CacheStatistic Model

Records Redis cache performance metrics for trend analysis and optimization.

**Schema:**

| Field | Type | Description |
|-------|------|-------------|
| `id` | Integer | Primary key |
| `snapshot_at` | DateTime | Snapshot timestamp |
| `cache_type` | String(50) | Cache type (redis, memcached, etc.) |
| `total_keys` | Integer | Total keys in cache |
| `keyspace_hits` | Integer | Number of successful key lookups |
| `keyspace_misses` | Integer | Number of failed key lookups |
| `hit_rate_percent` | Float | Calculated hit rate percentage |
| `used_memory_bytes` | Integer | Memory usage in bytes |
| `used_memory_human` | String(50) | Human-readable memory (e.g., "12.5M") |
| `max_memory_bytes` | Integer | Maximum memory limit |
| `memory_fragmentation_ratio` | Float | Memory fragmentation ratio |
| `connected_clients` | Integer | Number of connected clients |
| `blocked_clients` | Integer | Number of blocked clients |
| `total_commands_processed` | Integer | Total commands processed |
| `instantaneous_ops_per_sec` | Integer | Current operations per second |
| `evicted_keys` | Integer | Number of evicted keys |
| `expired_keys` | Integer | Number of expired keys |
| `meta_json` | JSON | Additional Redis INFO data |
| `created_at` | DateTime | Record creation time |

**Indexes:**
- `ix_cache_statistics_snapshot_at` - Time-series queries
- `ix_cache_statistics_cache_type` - Filter by cache type

**Calculated Properties:**

```python
@property
def hit_rate(self) -> float:
    """Calculate hit rate from hits and misses."""
    total = self.keyspace_hits + self.keyspace_misses
    if total == 0:
        return 0.0
    return (self.keyspace_hits / total) * 100

@property
def miss_rate(self) -> float:
    """Calculate miss rate from hits and misses."""
    return 100.0 - self.hit_rate
```

---

## MonitoringService

The `MonitoringService` class provides a comprehensive API for accessing and analyzing monitoring data.

### Initialization

```python
from app.services.monitoring_service import MonitoringService
from app.core.database import get_db

db = next(get_db())
monitoring = MonitoringService(db)
```

### Service Heartbeat Methods

#### get_all_heartbeats()

Get all service heartbeats with current status.

```python
heartbeats = monitoring.get_all_heartbeats()
# Returns: List[Dict[str, Any]]
```

**Response Structure:**

```python
[
    {
        "id": 1,
        "service_name": "ingestion",
        "status": "HEALTHY",
        "last_heartbeat_at": "2025-01-04T10:30:00",
        "last_error": null,
        "meta_json": {"version": "1.0.0"},
        "created_at": "2025-01-01T00:00:00",
        "updated_at": "2025-01-04T10:30:00",
        "is_healthy": true,
        "uptime_seconds": 259200
    },
    ...
]
```

#### get_heartbeat_by_service(service_name)

Get heartbeat for a specific service.

```python
heartbeat = monitoring.get_heartbeat_by_service("ingestion")
# Returns: Optional[Dict[str, Any]]
```

#### get_system_health_summary()

Get overall system health summary.

```python
health = monitoring.get_system_health_summary()
# Returns: Dict[str, Any]
```

**Response Structure:**

```python
{
    "overall_status": "HEALTHY",  # HEALTHY, DEGRADED, DOWN, UNKNOWN
    "total_services": 7,
    "healthy_services": 7,
    "degraded_services": 0,
    "down_services": 0,
    "last_updated": "2025-01-04T10:30:00"
}
```

**Status Determination Logic:**

- `DOWN` - If any service is down
- `DEGRADED` - If any service is degraded (but none down)
- `HEALTHY` - If all services are healthy
- `UNKNOWN` - Otherwise

### Cache Statistics Methods

#### get_latest_cache_stats()

Get the most recent cache statistics snapshot.

```python
stats = monitoring.get_latest_cache_stats()
# Returns: Optional[Dict[str, Any]]
```

**Response Structure:**

```python
{
    "id": 1234,
    "snapshot_at": "2025-01-04T10:30:00",
    "cache_type": "redis",
    "total_keys": 15420,
    "keyspace_hits": 125000,
    "keyspace_misses": 5000,
    "hit_rate_percent": 96.15,
    "used_memory_bytes": 52428800,
    "used_memory_human": "50.0M",
    "max_memory_bytes": 104857600,
    "memory_fragmentation_ratio": 1.05,
    "connected_clients": 12,
    "blocked_clients": 0,
    "total_commands_processed": 500000,
    "instantaneous_ops_per_sec": 120,
    "evicted_keys": 0,
    "expired_keys": 1200,
    "meta_json": {
        "redis_version": "7.0.0",
        "uptime_in_seconds": 259200,
        "role": "master"
    },
    "created_at": "2025-01-04T10:30:00"
}
```

#### get_cache_stats_history(hours, limit)

Get cache statistics history for trend analysis.

```python
history = monitoring.get_cache_stats_history(hours=24, limit=100)
# Returns: List[Dict[str, Any]]
```

**Parameters:**
- `hours` - Number of hours to look back (default: 24)
- `limit` - Maximum number of records (default: 100)

#### get_cache_hit_rate_trend(hours)

Get cache hit rate trend data for charting.

```python
trend = monitoring.get_cache_hit_rate_trend(hours=24)
# Returns: Dict[str, Any]
```

**Response Structure:**

```python
{
    "timestamps": [
        "2025-01-04T09:00:00",
        "2025-01-04T09:30:00",
        "2025-01-04T10:00:00",
        ...
    ],
    "hit_rates": [95.2, 96.1, 94.8, ...],
    "average_hit_rate": 95.5,
    "min_hit_rate": 92.0,
    "max_hit_rate": 98.0
}
```

#### capture_cache_snapshot()

Manually capture a cache statistics snapshot.

```python
snapshot = monitoring.capture_cache_snapshot()
# Returns: Optional[CacheStatistic]
```

This method:
1. Connects to Redis
2. Retrieves INFO stats
3. Calculates hit rate
4. Stores snapshot in database
5. Returns created record

### Worker Statistics Methods

#### get_worker_statistics()

Get aggregated statistics for all Celery workers.

```python
stats = monitoring.get_worker_statistics()
# Returns: Dict[str, Any]
```

**Response Structure:**

```python
{
    "workers": [
        {
            "name": "ingestion",
            "status": "HEALTHY",
            "is_healthy": true,
            "last_heartbeat": "2025-01-04T10:30:00",
            "meta": {"tasks_processed": 1500}
        },
        ...
    ],
    "total_workers": 6,
    "healthy_workers": 6
}
```

**Tracked Workers:**
1. `ingestion` - RapidAPI sync
2. `signal_engine` - Signal detection
3. `market_data` - Market data fetching
4. `gpt_decision` - AI decision making
5. `trade_monitor` - Trade monitoring
6. `telegram_dispatcher` - Message dispatch

### Dashboard Summary Methods

#### get_dashboard_summary()

Get comprehensive dashboard summary with all monitoring data.

```python
summary = monitoring.get_dashboard_summary()
# Returns: Dict[str, Any]
```

**Response Structure:**

```python
{
    "system_health": {
        "overall_status": "HEALTHY",
        "total_services": 7,
        "healthy_services": 7,
        "degraded_services": 0,
        "down_services": 0,
        "last_updated": "2025-01-04T10:30:00"
    },
    "cache_stats": {
        "total_keys": 15420,
        "hit_rate_percent": 96.15,
        ...
    },
    "worker_stats": {
        "total_workers": 6,
        "healthy_workers": 6,
        ...
    },
    "timestamp": "2025-01-04T10:30:00"
}
```

---

## FastAPI Endpoints

All monitoring endpoints are under `/api/admin/monitoring` and require admin authentication.

### GET /api/admin/monitoring/heartbeats

Get all service heartbeats.

**Response:**

```json
{
    "success": true,
    "data": [...],
    "count": 7
}
```

### GET /api/admin/monitoring/heartbeats/{service_name}

Get heartbeat for a specific service.

**Parameters:**
- `service_name` (path) - Name of the service

**Response:**

```json
{
    "success": true,
    "data": {
        "service_name": "ingestion",
        "status": "HEALTHY",
        ...
    }
}
```

### GET /api/admin/monitoring/system-health

Get overall system health summary.

**Response:**

```json
{
    "success": true,
    "data": {
        "overall_status": "HEALTHY",
        "total_services": 7,
        "healthy_services": 7,
        ...
    }
}
```

### GET /api/admin/monitoring/cache-stats

Get latest cache statistics.

**Response:**

```json
{
    "success": true,
    "data": {
        "total_keys": 15420,
        "hit_rate_percent": 96.15,
        ...
    }
}
```

### GET /api/admin/monitoring/cache-stats/history

Get cache statistics history.

**Query Parameters:**
- `hours` (optional, default: 24) - Number of hours to look back (1-168)
- `limit` (optional, default: 100) - Maximum number of records (1-1000)

**Response:**

```json
{
    "success": true,
    "data": [...],
    "count": 48
}
```

### GET /api/admin/monitoring/cache-stats/trend

Get cache hit rate trend over time.

**Query Parameters:**
- `hours` (optional, default: 24) - Number of hours to analyze (1-168)

**Response:**

```json
{
    "success": true,
    "data": {
        "timestamps": [...],
        "hit_rates": [...],
        "average_hit_rate": 95.5,
        "min_hit_rate": 92.0,
        "max_hit_rate": 98.0
    }
}
```

### POST /api/admin/monitoring/cache-stats/capture

Manually capture a cache statistics snapshot.

**Response:**

```json
{
    "success": true,
    "data": {...},
    "message": "Cache snapshot captured successfully"
}
```

### GET /api/admin/monitoring/workers

Get aggregated worker statistics.

**Response:**

```json
{
    "success": true,
    "data": {
        "workers": [...],
        "total_workers": 6,
        "healthy_workers": 6
    }
}
```

### GET /api/admin/monitoring/dashboard-summary

Get comprehensive dashboard summary.

**Response:**

```json
{
    "success": true,
    "data": {
        "system_health": {...},
        "cache_stats": {...},
        "worker_stats": {...},
        "timestamp": "2025-01-04T10:30:00"
    }
}
```

---

## Usage Examples

### Backend Integration

#### Capturing Cache Snapshots (Scheduled Task)

```python
from celery import Celery
from app.core.database import get_db
from app.services.monitoring_service import MonitoringService

@celery_app.task(name="monitoring.capture_cache_snapshot")
def capture_cache_snapshot_task():
    """Capture cache snapshot every 5 minutes."""
    db = next(get_db())
    monitoring = MonitoringService(db)
    
    snapshot = monitoring.capture_cache_snapshot()
    if snapshot:
        logger.info(f"Cache snapshot captured: {snapshot.hit_rate_percent:.2f}% hit rate")
    else:
        logger.error("Failed to capture cache snapshot")
```

**Celery Beat Schedule:**

```python
beat_schedule = {
    "capture-cache-snapshot": {
        "task": "monitoring.capture_cache_snapshot",
        "schedule": 300.0,  # Every 5 minutes
    },
}
```

#### Checking System Health

```python
from app.services.monitoring_service import MonitoringService

def check_system_health(db):
    """Check if system is healthy."""
    monitoring = MonitoringService(db)
    health = monitoring.get_system_health_summary()
    
    if health["overall_status"] == "DOWN":
        # Send alert
        send_alert("System is DOWN!")
    elif health["overall_status"] == "DEGRADED":
        # Send warning
        send_warning("System is DEGRADED")
    
    return health["overall_status"] == "HEALTHY"
```

### Frontend Integration

#### Fetching Dashboard Summary

```typescript
// TypeScript/Next.js example
import axios from 'axios';

async function fetchDashboardSummary() {
    const response = await axios.get('/api/admin/monitoring/dashboard-summary', {
        headers: {
            'Authorization': `Bearer ${token}`
        }
    });
    
    return response.data.data;
}

// Usage in React component
const [summary, setSummary] = useState(null);

useEffect(() => {
    const interval = setInterval(async () => {
        const data = await fetchDashboardSummary();
        setSummary(data);
    }, 5000); // Refresh every 5 seconds
    
    return () => clearInterval(interval);
}, []);
```

#### Rendering Service Status Cards

```tsx
function ServiceStatusCard({ service }) {
    const statusColor = service.is_healthy ? 'green' : 'red';
    
    return (
        <div className="status-card">
            <h3>{service.service_name}</h3>
            <div className={`status-indicator ${statusColor}`}>
                {service.status}
            </div>
            <p>Last heartbeat: {service.last_heartbeat_at}</p>
            <p>Uptime: {formatUptime(service.uptime_seconds)}</p>
        </div>
    );
}
```

#### Rendering Cache Hit Rate Chart

```tsx
import { Line } from 'react-chartjs-2';

function CacheHitRateChart({ trend }) {
    const data = {
        labels: trend.timestamps.map(t => new Date(t).toLocaleTimeString()),
        datasets: [{
            label: 'Hit Rate (%)',
            data: trend.hit_rates,
            borderColor: 'rgb(75, 192, 192)',
            tension: 0.1
        }]
    };
    
    return <Line data={data} />;
}
```

---

## Monitoring Best Practices

### Service Heartbeat Management

**1. Update heartbeats regularly**

Each worker should update its heartbeat every 30-60 seconds:

```python
from app.models.system import ServiceHeartbeat
from datetime import datetime

def update_heartbeat(db, service_name: str, status: str = "HEALTHY"):
    """Update service heartbeat."""
    heartbeat = db.query(ServiceHeartbeat).filter(
        ServiceHeartbeat.service_name == service_name
    ).first()
    
    if heartbeat:
        heartbeat.status = status
        heartbeat.last_heartbeat_at = datetime.utcnow()
        heartbeat.last_error = None
    else:
        heartbeat = ServiceHeartbeat(
            service_name=service_name,
            status=status,
            last_heartbeat_at=datetime.utcnow()
        )
        db.add(heartbeat)
    
    db.commit()
```

**2. Handle errors gracefully**

```python
try:
    # Worker logic
    process_task()
    update_heartbeat(db, "ingestion", "HEALTHY")
except Exception as e:
    logger.error(f"Worker error: {e}", exc_info=True)
    update_heartbeat_with_error(db, "ingestion", "DEGRADED", str(e))
```

**3. Monitor stale heartbeats**

Services with no heartbeat in 5+ minutes should be investigated:

```python
def check_stale_heartbeats(db):
    """Check for stale heartbeats."""
    threshold = datetime.utcnow() - timedelta(minutes=5)
    
    stale = db.query(ServiceHeartbeat).filter(
        ServiceHeartbeat.last_heartbeat_at < threshold
    ).all()
    
    for service in stale:
        logger.warning(f"Stale heartbeat detected: {service.service_name}")
        # Send alert
```

### Cache Statistics Management

**1. Capture snapshots regularly**

Capture cache statistics every 5 minutes for trend analysis:

```python
# In Celery Beat schedule
beat_schedule = {
    "capture-cache-snapshot": {
        "task": "monitoring.capture_cache_snapshot",
        "schedule": 300.0,  # Every 5 minutes
    },
}
```

**2. Monitor hit rate trends**

Alert if hit rate drops below threshold:

```python
def check_cache_hit_rate(db):
    """Check cache hit rate and alert if low."""
    monitoring = MonitoringService(db)
    stats = monitoring.get_latest_cache_stats()
    
    if stats and stats["hit_rate_percent"] < 80.0:
        logger.warning(f"Low cache hit rate: {stats['hit_rate_percent']:.2f}%")
        # Send alert
```

**3. Clean up old snapshots**

Retain only recent snapshots to prevent database bloat:

```python
def cleanup_old_cache_stats(db, days: int = 30):
    """Delete cache statistics older than N days."""
    threshold = datetime.utcnow() - timedelta(days=days)
    
    deleted = db.query(CacheStatistic).filter(
        CacheStatistic.snapshot_at < threshold
    ).delete()
    
    db.commit()
    logger.info(f"Deleted {deleted} old cache statistics")
```

### Dashboard Integration

**1. Use polling for real-time updates**

```typescript
// Poll every 5 seconds
const POLL_INTERVAL = 5000;

useEffect(() => {
    const interval = setInterval(fetchData, POLL_INTERVAL);
    return () => clearInterval(interval);
}, []);
```

**2. Show loading states**

```tsx
{loading ? (
    <Spinner />
) : (
    <ServiceStatusCard service={service} />
)}
```

**3. Handle errors gracefully**

```typescript
try {
    const data = await fetchDashboardSummary();
    setSummary(data);
    setError(null);
} catch (err) {
    setError("Failed to fetch monitoring data");
    console.error(err);
}
```

---

## Performance Optimization

### Database Queries

**1. Use indexes effectively**

All monitoring queries use indexed fields:
- `service_name` - Fast service lookups
- `snapshot_at` - Time-series queries
- `status` - Filter by health status

**2. Limit result sets**

Always use `limit` for historical queries:

```python
stats = db.query(CacheStatistic).order_by(
    desc(CacheStatistic.snapshot_at)
).limit(100).all()
```

**3. Cache frequently accessed data**

```python
from functools import lru_cache

@lru_cache(maxsize=1)
def get_cached_system_health(timestamp: int):
    """Cache system health for 30 seconds."""
    db = next(get_db())
    monitoring = MonitoringService(db)
    return monitoring.get_system_health_summary()

# Usage
health = get_cached_system_health(int(time.time() / 30))
```

### API Response Times

**Target Response Times:**
- `/heartbeats` - < 100ms
- `/system-health` - < 50ms
- `/cache-stats` - < 50ms
- `/cache-stats/history` - < 200ms
- `/dashboard-summary` - < 150ms

**Optimization Techniques:**
1. Database connection pooling
2. Query result caching
3. Pagination for large datasets
4. Async database queries (if needed)

---

## Troubleshooting

### Common Issues

**1. Stale heartbeats**

**Symptom:** Services showing as DOWN despite being active

**Cause:** Worker not updating heartbeat

**Solution:**
```python
# Ensure workers update heartbeat in main loop
while True:
    try:
        process_tasks()
        update_heartbeat(db, service_name, "HEALTHY")
    except Exception as e:
        update_heartbeat_with_error(db, service_name, "DEGRADED", str(e))
    time.sleep(60)
```

**2. Low cache hit rate**

**Symptom:** Hit rate below 80%

**Causes:**
- TTL too short
- Cache eviction due to memory limits
- High volume of unique queries

**Solutions:**
- Increase TTL for stable data
- Increase Redis max memory
- Review caching strategy

**3. Missing cache statistics**

**Symptom:** No cache statistics in database

**Cause:** Snapshot task not running

**Solution:**
```bash
# Check Celery Beat is running
docker-compose ps celery-beat

# Check task schedule
docker-compose exec celery-beat celery -A app.workers.celery_app inspect scheduled

# Manually capture snapshot
curl -X POST http://localhost:8000/api/admin/monitoring/cache-stats/capture \
  -H "Authorization: Bearer $TOKEN"
```

**4. Slow API responses**

**Symptom:** Monitoring endpoints taking > 500ms

**Causes:**
- Missing database indexes
- Large result sets without pagination
- Database connection issues

**Solutions:**
- Verify indexes exist: `SHOW INDEX FROM service_heartbeats;`
- Add `limit` to queries
- Check database connection pool

---

## Security Considerations

### Authentication

All monitoring endpoints require admin authentication:

```python
@router.get("/heartbeats")
def get_all_heartbeats(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),  # ← Admin required
):
    ...
```

### Authorization

Only admins with appropriate roles can access monitoring data:

```python
def require_admin(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """Require admin authentication."""
    payload = verify_jwt_token(token)
    admin = get_admin_by_id(db, payload["sub"])
    
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    return admin
```

### Sensitive Data

Cache statistics may contain sensitive information:
- Do not expose to public endpoints
- Log access to monitoring endpoints in audit log
- Sanitize error messages before storing

---

## Deployment Checklist

### Database Migrations

```bash
# Create migration for new models
docker-compose exec api alembic revision --autogenerate -m "Add monitoring models"

# Apply migration
docker-compose exec api alembic upgrade head
```

### Celery Beat Configuration

```python
# In celery_app.py
beat_schedule = {
    "capture-cache-snapshot": {
        "task": "monitoring.capture_cache_snapshot",
        "schedule": 300.0,  # Every 5 minutes
    },
}
```

### Environment Variables

```bash
# .env
REDIS_URL=redis://redis:6379/0
DATABASE_URL=postgresql://user:pass@postgres:5432/elitetrades
```

### Health Check Endpoints

```bash
# Test monitoring endpoints
curl http://localhost:8000/api/admin/monitoring/system-health \
  -H "Authorization: Bearer $TOKEN"
```

---

## Monitoring Metrics

### Key Performance Indicators (KPIs)

**System Health:**
- Overall system status (HEALTHY/DEGRADED/DOWN)
- Number of healthy services
- Service uptime percentage

**Cache Performance:**
- Hit rate percentage (target: > 90%)
- Memory usage (target: < 80% of max)
- Operations per second

**Worker Performance:**
- Number of healthy workers
- Task processing rate
- Error rate

### Alerting Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| System Status | DEGRADED | DOWN |
| Cache Hit Rate | < 85% | < 75% |
| Service Uptime | < 99% | < 95% |
| Memory Usage | > 80% | > 95% |
| Worker Health | < 5/6 | < 4/6 |

---

## Summary

The monitoring integration provides comprehensive visibility into the AI Elite Trades platform with:

✅ **Service Heartbeat Tracking** - Real-time health monitoring for all services
✅ **Cache Performance Metrics** - Redis statistics and trend analysis
✅ **Worker Statistics** - Aggregated worker health and performance
✅ **Dashboard Integration** - Real-time data for admin dashboard
✅ **API Endpoints** - 9 REST endpoints for monitoring data
✅ **Automated Snapshots** - Scheduled cache statistics capture
✅ **Health Checks** - Automated system health assessment

The system is production-ready and provides the foundation for comprehensive system monitoring and alerting.

---

**Next Steps:**

1. Implement frontend dashboard pages with real-time updates
2. Add alerting system for critical thresholds
3. Create monitoring dashboard with charts and visualizations
4. Implement automated health check notifications
5. Add performance profiling for slow queries

---

*Generated by Manus AI - AI Elite Trades Platform*
