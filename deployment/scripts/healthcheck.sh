#!/bin/bash
# =============================================================================
# AI Elite Trades - Health Check Script
# =============================================================================
# Usage: ./healthcheck.sh [--json] [--alert]
# =============================================================================

set -e

# Configuration
API_URL="${API_URL:-http://localhost:8000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:3000}"
ALERT_WEBHOOK="${ALERT_WEBHOOK:-}"
TIMEOUT=10

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Parse arguments
JSON_OUTPUT=false
SEND_ALERT=false
for arg in "$@"; do
    case $arg in
        --json) JSON_OUTPUT=true ;;
        --alert) SEND_ALERT=true ;;
    esac
done

# Initialize results
declare -A RESULTS
OVERALL_STATUS="healthy"

# =============================================================================
# CHECK FUNCTIONS
# =============================================================================

check_backend() {
    local status="unhealthy"
    local message=""
    local response_time=""
    
    local start=$(date +%s%N)
    if response=$(curl -sf --max-time $TIMEOUT "$API_URL/api/health" 2>&1); then
        local end=$(date +%s%N)
        response_time=$(( (end - start) / 1000000 ))
        status="healthy"
        message="Response time: ${response_time}ms"
    else
        message="Failed to connect"
        OVERALL_STATUS="unhealthy"
    fi
    
    RESULTS["backend"]="$status|$message|$response_time"
}

check_frontend() {
    local status="unhealthy"
    local message=""
    local response_time=""
    
    local start=$(date +%s%N)
    if curl -sf --max-time $TIMEOUT "$FRONTEND_URL" > /dev/null 2>&1; then
        local end=$(date +%s%N)
        response_time=$(( (end - start) / 1000000 ))
        status="healthy"
        message="Response time: ${response_time}ms"
    else
        message="Failed to connect"
        OVERALL_STATUS="unhealthy"
    fi
    
    RESULTS["frontend"]="$status|$message|$response_time"
}

check_postgres() {
    local status="unhealthy"
    local message=""
    
    if docker exec elite_postgres pg_isready -U elite_user > /dev/null 2>&1; then
        status="healthy"
        message="PostgreSQL is ready"
    else
        message="PostgreSQL is not ready"
        OVERALL_STATUS="unhealthy"
    fi
    
    RESULTS["postgres"]="$status|$message|"
}

check_redis() {
    local status="unhealthy"
    local message=""
    
    if docker exec elite_redis redis-cli ping > /dev/null 2>&1; then
        status="healthy"
        message="Redis is responding"
    else
        message="Redis is not responding"
        OVERALL_STATUS="unhealthy"
    fi
    
    RESULTS["redis"]="$status|$message|"
}

check_celery_workers() {
    local status="healthy"
    local message=""
    local workers=("ingestion" "signal_engine" "gpt_decision" "telegram" "market_data" "trade_monitor")
    local running=0
    local total=${#workers[@]}
    
    for worker in "${workers[@]}"; do
        if docker ps --filter "name=elite_celery_$worker" --filter "status=running" -q | grep -q .; then
            ((running++))
        fi
    done
    
    if [ $running -eq $total ]; then
        message="All $total workers running"
    elif [ $running -gt 0 ]; then
        status="degraded"
        message="$running of $total workers running"
        OVERALL_STATUS="degraded"
    else
        status="unhealthy"
        message="No workers running"
        OVERALL_STATUS="unhealthy"
    fi
    
    RESULTS["celery"]="$status|$message|$running"
}

check_celery_beat() {
    local status="unhealthy"
    local message=""
    
    if docker ps --filter "name=elite_celery_beat" --filter "status=running" -q | grep -q .; then
        status="healthy"
        message="Celery Beat is running"
    else
        message="Celery Beat is not running"
        OVERALL_STATUS="degraded"
    fi
    
    RESULTS["celery_beat"]="$status|$message|"
}

check_disk_space() {
    local status="healthy"
    local message=""
    local usage=$(df / | tail -1 | awk '{print $5}' | tr -d '%')
    
    if [ $usage -gt 90 ]; then
        status="critical"
        message="Disk usage: ${usage}%"
        OVERALL_STATUS="unhealthy"
    elif [ $usage -gt 80 ]; then
        status="warning"
        message="Disk usage: ${usage}%"
        if [ "$OVERALL_STATUS" = "healthy" ]; then
            OVERALL_STATUS="degraded"
        fi
    else
        message="Disk usage: ${usage}%"
    fi
    
    RESULTS["disk"]="$status|$message|$usage"
}

check_memory() {
    local status="healthy"
    local message=""
    local usage=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100}')
    
    if [ $usage -gt 90 ]; then
        status="critical"
        message="Memory usage: ${usage}%"
        OVERALL_STATUS="unhealthy"
    elif [ $usage -gt 80 ]; then
        status="warning"
        message="Memory usage: ${usage}%"
        if [ "$OVERALL_STATUS" = "healthy" ]; then
            OVERALL_STATUS="degraded"
        fi
    else
        message="Memory usage: ${usage}%"
    fi
    
    RESULTS["memory"]="$status|$message|$usage"
}

# =============================================================================
# RUN CHECKS
# =============================================================================

check_backend
check_frontend
check_postgres
check_redis
check_celery_workers
check_celery_beat
check_disk_space
check_memory

# =============================================================================
# OUTPUT RESULTS
# =============================================================================

if $JSON_OUTPUT; then
    # JSON output
    echo "{"
    echo "  \"timestamp\": \"$(date -Iseconds)\","
    echo "  \"overall_status\": \"$OVERALL_STATUS\","
    echo "  \"services\": {"
    
    first=true
    for service in "${!RESULTS[@]}"; do
        IFS='|' read -r status message value <<< "${RESULTS[$service]}"
        if ! $first; then echo ","; fi
        first=false
        echo -n "    \"$service\": {\"status\": \"$status\", \"message\": \"$message\""
        if [ -n "$value" ]; then
            echo -n ", \"value\": $value"
        fi
        echo -n "}"
    done
    
    echo ""
    echo "  }"
    echo "}"
else
    # Human-readable output
    echo ""
    echo "=========================================="
    echo "    AI Elite Trades Health Check"
    echo "    $(date '+%Y-%m-%d %H:%M:%S')"
    echo "=========================================="
    echo ""
    
    for service in "backend" "frontend" "postgres" "redis" "celery" "celery_beat" "disk" "memory"; do
        IFS='|' read -r status message value <<< "${RESULTS[$service]}"
        
        case $status in
            healthy)  icon="${GREEN}✓${NC}" ;;
            degraded) icon="${YELLOW}⚠${NC}" ;;
            warning)  icon="${YELLOW}⚠${NC}" ;;
            *)        icon="${RED}✗${NC}" ;;
        esac
        
        printf "  %-15s %b  %s\n" "$service:" "$icon" "$message"
    done
    
    echo ""
    echo "=========================================="
    
    case $OVERALL_STATUS in
        healthy)  echo -e "  Overall Status: ${GREEN}HEALTHY${NC}" ;;
        degraded) echo -e "  Overall Status: ${YELLOW}DEGRADED${NC}" ;;
        *)        echo -e "  Overall Status: ${RED}UNHEALTHY${NC}" ;;
    esac
    
    echo "=========================================="
    echo ""
fi

# =============================================================================
# SEND ALERT
# =============================================================================

if $SEND_ALERT && [ "$OVERALL_STATUS" != "healthy" ] && [ -n "$ALERT_WEBHOOK" ]; then
    alert_message="⚠️ AI Elite Trades Health Alert\n\nStatus: $OVERALL_STATUS\nTime: $(date -Iseconds)\n\n"
    
    for service in "${!RESULTS[@]}"; do
        IFS='|' read -r status message value <<< "${RESULTS[$service]}"
        if [ "$status" != "healthy" ]; then
            alert_message+="• $service: $status - $message\n"
        fi
    done
    
    curl -sf -X POST "$ALERT_WEBHOOK" \
        -H "Content-Type: application/json" \
        -d "{\"text\": \"$alert_message\"}" > /dev/null 2>&1 || true
fi

# Exit with appropriate code
case $OVERALL_STATUS in
    healthy)  exit 0 ;;
    degraded) exit 1 ;;
    *)        exit 2 ;;
esac
