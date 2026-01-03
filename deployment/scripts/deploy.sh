#!/bin/bash
# =============================================================================
# AI Elite Trades - Production Deployment Script
# =============================================================================
# Usage: ./deploy.sh [command]
# Commands: setup, deploy, update, rollback, status, logs, backup, restore
# =============================================================================

set -e

# =============================================================================
# CONFIGURATION
# =============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"
DEPLOY_DIR="/opt/elite_trades"
BACKUP_DIR="/opt/backups/elite_trades"
DOCKER_COMPOSE_FILE="$DEPLOY_DIR/deployment/docker/docker-compose.prod.yml"
ENV_FILE="$DEPLOY_DIR/.env.production"
LOG_FILE="/var/log/elite_trades/deploy.log"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${timestamp} [${level}] ${message}" | tee -a "$LOG_FILE"
}

info() { log "INFO" "${BLUE}$@${NC}"; }
success() { log "SUCCESS" "${GREEN}$@${NC}"; }
warn() { log "WARN" "${YELLOW}$@${NC}"; }
error() { log "ERROR" "${RED}$@${NC}"; }

check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This script must be run as root"
        exit 1
    fi
}

check_dependencies() {
    info "Checking dependencies..."
    
    local deps=("docker" "docker-compose" "git" "curl" "openssl")
    for dep in "${deps[@]}"; do
        if ! command -v $dep &> /dev/null; then
            error "$dep is not installed"
            exit 1
        fi
    done
    
    success "All dependencies are installed"
}

check_env_file() {
    if [[ ! -f "$ENV_FILE" ]]; then
        error "Environment file not found: $ENV_FILE"
        error "Please copy .env.production.template to .env.production and fill in values"
        exit 1
    fi
}

# =============================================================================
# SETUP COMMAND
# =============================================================================

cmd_setup() {
    info "Starting initial setup..."
    check_root
    
    # Create directories
    info "Creating directories..."
    mkdir -p "$DEPLOY_DIR"
    mkdir -p "$BACKUP_DIR"
    mkdir -p /var/log/elite_trades
    mkdir -p /opt/elite_trades/nginx/conf.d
    mkdir -p /opt/elite_trades/nginx/webroot
    
    # Install Docker if not present
    if ! command -v docker &> /dev/null; then
        info "Installing Docker..."
        curl -fsSL https://get.docker.com | sh
        systemctl enable docker
        systemctl start docker
    fi
    
    # Install Docker Compose if not present
    if ! command -v docker-compose &> /dev/null; then
        info "Installing Docker Compose..."
        curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
        chmod +x /usr/local/bin/docker-compose
    fi
    
    # Copy project files
    info "Copying project files..."
    rsync -av --exclude='.git' --exclude='node_modules' --exclude='__pycache__' \
        "$PROJECT_ROOT/" "$DEPLOY_DIR/"
    
    # Set permissions
    chown -R root:root "$DEPLOY_DIR"
    chmod 600 "$DEPLOY_DIR/.env.production" 2>/dev/null || true
    
    success "Setup completed successfully!"
    info "Next steps:"
    info "1. Copy .env.production.template to .env.production"
    info "2. Fill in all environment variables"
    info "3. Run: ./deploy.sh deploy"
}

# =============================================================================
# DEPLOY COMMAND
# =============================================================================

cmd_deploy() {
    info "Starting deployment..."
    check_root
    check_dependencies
    check_env_file
    
    cd "$DEPLOY_DIR"
    
    # Create backup before deployment
    cmd_backup
    
    # Pull latest images
    info "Building Docker images..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" build --no-cache
    
    # Stop existing containers
    info "Stopping existing containers..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" down --remove-orphans || true
    
    # Start containers
    info "Starting containers..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" up -d
    
    # Wait for services to be healthy
    info "Waiting for services to be healthy..."
    sleep 30
    
    # Run database migrations
    info "Running database migrations..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" exec -T backend \
        alembic upgrade head || warn "Migration failed or already up to date"
    
    # Check health
    cmd_status
    
    success "Deployment completed successfully!"
}

# =============================================================================
# UPDATE COMMAND
# =============================================================================

cmd_update() {
    info "Starting update..."
    check_root
    check_dependencies
    check_env_file
    
    cd "$DEPLOY_DIR"
    
    # Create backup
    cmd_backup
    
    # Pull latest code
    info "Pulling latest code..."
    git pull origin main || warn "Git pull failed, using local files"
    
    # Rebuild and restart
    info "Rebuilding containers..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" build
    
    info "Restarting containers..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" up -d
    
    # Run migrations
    info "Running database migrations..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" exec -T backend \
        alembic upgrade head || warn "Migration failed or already up to date"
    
    cmd_status
    
    success "Update completed successfully!"
}

# =============================================================================
# ROLLBACK COMMAND
# =============================================================================

cmd_rollback() {
    info "Starting rollback..."
    check_root
    
    local backup_file=$1
    
    if [[ -z "$backup_file" ]]; then
        # Find latest backup
        backup_file=$(ls -t "$BACKUP_DIR"/*.tar.gz 2>/dev/null | head -1)
        if [[ -z "$backup_file" ]]; then
            error "No backup files found in $BACKUP_DIR"
            exit 1
        fi
    fi
    
    info "Rolling back to: $backup_file"
    
    # Stop containers
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" down || true
    
    # Restore files
    cd "$DEPLOY_DIR"
    tar -xzf "$backup_file" -C /
    
    # Restart containers
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" up -d
    
    success "Rollback completed successfully!"
}

# =============================================================================
# STATUS COMMAND
# =============================================================================

cmd_status() {
    info "Checking service status..."
    
    echo ""
    echo "=========================================="
    echo "        AI Elite Trades Status           "
    echo "=========================================="
    echo ""
    
    # Docker containers
    echo "Docker Containers:"
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" ps 2>/dev/null || \
        docker ps --filter "name=elite_" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    
    echo ""
    
    # Health checks
    echo "Health Checks:"
    
    # Backend health
    if curl -sf http://localhost:8000/api/health > /dev/null 2>&1; then
        echo -e "  Backend API:    ${GREEN}✓ Healthy${NC}"
    else
        echo -e "  Backend API:    ${RED}✗ Unhealthy${NC}"
    fi
    
    # Frontend health
    if curl -sf http://localhost:3000 > /dev/null 2>&1; then
        echo -e "  Frontend:       ${GREEN}✓ Healthy${NC}"
    else
        echo -e "  Frontend:       ${RED}✗ Unhealthy${NC}"
    fi
    
    # PostgreSQL health
    if docker exec elite_postgres pg_isready -U elite_user > /dev/null 2>&1; then
        echo -e "  PostgreSQL:     ${GREEN}✓ Healthy${NC}"
    else
        echo -e "  PostgreSQL:     ${RED}✗ Unhealthy${NC}"
    fi
    
    # Redis health
    if docker exec elite_redis redis-cli ping > /dev/null 2>&1; then
        echo -e "  Redis:          ${GREEN}✓ Healthy${NC}"
    else
        echo -e "  Redis:          ${RED}✗ Unhealthy${NC}"
    fi
    
    echo ""
    
    # Disk usage
    echo "Disk Usage:"
    df -h / | tail -1 | awk '{print "  Root: " $5 " used (" $3 " of " $2 ")"}'
    
    echo ""
    
    # Memory usage
    echo "Memory Usage:"
    free -h | grep Mem | awk '{print "  RAM: " $3 " used of " $2}'
    
    echo ""
}

# =============================================================================
# LOGS COMMAND
# =============================================================================

cmd_logs() {
    local service=$1
    local lines=${2:-100}
    
    if [[ -z "$service" ]]; then
        info "Showing logs for all services (last $lines lines)..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" logs --tail=$lines -f
    else
        info "Showing logs for $service (last $lines lines)..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" logs --tail=$lines -f "$service"
    fi
}

# =============================================================================
# BACKUP COMMAND
# =============================================================================

cmd_backup() {
    info "Creating backup..."
    check_root
    
    local timestamp=$(date '+%Y%m%d_%H%M%S')
    local backup_file="$BACKUP_DIR/elite_trades_backup_$timestamp.tar.gz"
    
    mkdir -p "$BACKUP_DIR"
    
    # Backup database
    info "Backing up database..."
    docker exec elite_postgres pg_dump -U elite_user elite_trades > "$BACKUP_DIR/db_$timestamp.sql" 2>/dev/null || \
        warn "Database backup failed (container may not be running)"
    
    # Backup files
    info "Backing up files..."
    tar -czf "$backup_file" \
        -C / \
        opt/elite_trades \
        --exclude='*.pyc' \
        --exclude='__pycache__' \
        --exclude='node_modules' \
        --exclude='.git' \
        2>/dev/null || true
    
    # Cleanup old backups (keep last 10)
    ls -t "$BACKUP_DIR"/*.tar.gz 2>/dev/null | tail -n +11 | xargs -r rm
    ls -t "$BACKUP_DIR"/*.sql 2>/dev/null | tail -n +11 | xargs -r rm
    
    success "Backup created: $backup_file"
}

# =============================================================================
# RESTORE COMMAND
# =============================================================================

cmd_restore() {
    local backup_file=$1
    
    if [[ -z "$backup_file" ]]; then
        error "Usage: ./deploy.sh restore <backup_file>"
        exit 1
    fi
    
    if [[ ! -f "$backup_file" ]]; then
        error "Backup file not found: $backup_file"
        exit 1
    fi
    
    info "Restoring from: $backup_file"
    
    # Stop containers
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" down || true
    
    # Restore files
    tar -xzf "$backup_file" -C /
    
    # Start containers
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" up -d
    
    # Restore database if SQL file exists
    local sql_file="${backup_file%.tar.gz}.sql"
    sql_file="${sql_file/elite_trades_backup/db}"
    if [[ -f "$sql_file" ]]; then
        info "Restoring database..."
        sleep 10  # Wait for PostgreSQL to start
        docker exec -i elite_postgres psql -U elite_user elite_trades < "$sql_file"
    fi
    
    success "Restore completed successfully!"
}

# =============================================================================
# SSL COMMAND
# =============================================================================

cmd_ssl() {
    info "Setting up SSL certificates..."
    check_root
    
    source "$ENV_FILE"
    
    # Install certbot if not present
    if ! command -v certbot &> /dev/null; then
        apt-get update
        apt-get install -y certbot
    fi
    
    # Get certificates
    certbot certonly --standalone \
        --email "$SSL_EMAIL" \
        --agree-tos \
        --no-eff-email \
        -d "$SSL_DOMAIN" \
        -d "$SSL_ADMIN_DOMAIN" \
        -d "$SSL_API_DOMAIN"
    
    # Copy certificates to Docker volume
    mkdir -p /opt/elite_trades/nginx/certs
    cp -L /etc/letsencrypt/live/"$SSL_DOMAIN"/fullchain.pem /opt/elite_trades/nginx/certs/
    cp -L /etc/letsencrypt/live/"$SSL_DOMAIN"/privkey.pem /opt/elite_trades/nginx/certs/
    
    # Restart nginx
    docker-compose -f "$DOCKER_COMPOSE_FILE" --env-file "$ENV_FILE" restart nginx
    
    success "SSL certificates installed successfully!"
}

# =============================================================================
# MAIN
# =============================================================================

main() {
    local command=$1
    shift || true
    
    case "$command" in
        setup)
            cmd_setup "$@"
            ;;
        deploy)
            cmd_deploy "$@"
            ;;
        update)
            cmd_update "$@"
            ;;
        rollback)
            cmd_rollback "$@"
            ;;
        status)
            cmd_status "$@"
            ;;
        logs)
            cmd_logs "$@"
            ;;
        backup)
            cmd_backup "$@"
            ;;
        restore)
            cmd_restore "$@"
            ;;
        ssl)
            cmd_ssl "$@"
            ;;
        *)
            echo "AI Elite Trades - Deployment Script"
            echo ""
            echo "Usage: $0 <command> [options]"
            echo ""
            echo "Commands:"
            echo "  setup     - Initial server setup"
            echo "  deploy    - Full deployment"
            echo "  update    - Update and restart services"
            echo "  rollback  - Rollback to previous version"
            echo "  status    - Show service status"
            echo "  logs      - Show service logs"
            echo "  backup    - Create backup"
            echo "  restore   - Restore from backup"
            echo "  ssl       - Setup SSL certificates"
            echo ""
            exit 1
            ;;
    esac
}

main "$@"
