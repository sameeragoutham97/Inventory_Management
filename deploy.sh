#!/bin/bash

# PDF Converter - Vultr VPS Deployment Script
# This script sets up the application on a fresh Vultr Ubuntu VPS

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    log_error "Please run as root (sudo ./deploy.sh)"
    exit 1
fi

# Configuration
APP_DIR="/opt/pdf-converter"
APP_USER="pdfconverter"
DOMAIN="${DOMAIN:-}"

log_info "Starting PDF Converter deployment on Vultr VPS..."

# Update system
log_info "Updating system packages..."
apt-get update && apt-get upgrade -y

# Install required packages
log_info "Installing required packages..."
apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    git \
    ufw \
    fail2ban

# Install Docker
if ! command -v docker &> /dev/null; then
    log_info "Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
    systemctl enable docker
    systemctl start docker
else
    log_info "Docker already installed"
fi

# Install Docker Compose
if ! command -v docker-compose &> /dev/null; then
    log_info "Installing Docker Compose..."
    curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    chmod +x /usr/local/bin/docker-compose
else
    log_info "Docker Compose already installed"
fi

# Create application user
if ! id "$APP_USER" &>/dev/null; then
    log_info "Creating application user..."
    useradd -r -s /bin/bash -m -d /home/$APP_USER $APP_USER
    usermod -aG docker $APP_USER
fi

# Create application directory
log_info "Setting up application directory..."
mkdir -p $APP_DIR
mkdir -p $APP_DIR/nginx/ssl
mkdir -p $APP_DIR/data
mkdir -p $APP_DIR/logs

# Copy application files (assumes this script is run from repo root)
if [ -f "docker-compose.prod.yml" ]; then
    log_info "Copying application files..."
    cp -r . $APP_DIR/
else
    log_error "docker-compose.prod.yml not found. Run this script from the repository root."
    exit 1
fi

# Set permissions
chown -R $APP_USER:$APP_USER $APP_DIR

# Configure firewall
log_info "Configuring firewall..."
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow http
ufw allow https
ufw --force enable

# Configure fail2ban
log_info "Configuring fail2ban..."
systemctl enable fail2ban
systemctl start fail2ban

# Create environment file if not exists
if [ ! -f "$APP_DIR/.env.production" ]; then
    log_warn "Creating .env.production template. Please edit with your settings!"
    cat > $APP_DIR/.env.production << 'EOF'
# PDF Converter Production Environment
# IMPORTANT: Update these values before starting the application

# Application
APP_NAME=PDF Converter API
APP_VERSION=1.0.1

# Security - CHANGE THESE!
SECRET_KEY=CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING
DEFAULT_USER_EMAIL=admin@yourdomain.com
DEFAULT_USER_PASSWORD=CHANGE_ME_TO_SECURE_PASSWORD

# API Keys
DOCSTRANGE_API_KEY=your-docstrange-api-key

# CORS - Update with your domain
CORS_ORIGINS=https://yourdomain.com

# Frontend API URL (leave empty if using nginx proxy on same domain)
REACT_APP_API_URL=

# Logging
LOG_LEVEL=INFO

# File uploads
MAX_UPLOAD_SIZE=50000000

# JWT Configuration
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
EOF
fi

# Create systemd service
log_info "Creating systemd service..."
cat > /etc/systemd/system/pdf-converter.service << EOF
[Unit]
Description=PDF Converter Application
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
ExecStart=/usr/local/bin/docker-compose -f docker-compose.prod.yml --env-file .env.production up -d
ExecStop=/usr/local/bin/docker-compose -f docker-compose.prod.yml down
ExecReload=/usr/local/bin/docker-compose -f docker-compose.prod.yml --env-file .env.production up -d --build

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable pdf-converter

# SSL Setup instructions
if [ -z "$DOMAIN" ]; then
    log_warn "No domain configured. SSL setup skipped."
    log_info "To set up SSL later, run: DOMAIN=yourdomain.com ./setup-ssl.sh"
else
    log_info "Setting up SSL for $DOMAIN..."
    # Install certbot
    apt-get install -y certbot

    # Get certificate (standalone mode - requires port 80 available)
    certbot certonly --standalone -d $DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN

    # Copy certificates
    cp /etc/letsencrypt/live/$DOMAIN/fullchain.pem $APP_DIR/nginx/ssl/
    cp /etc/letsencrypt/live/$DOMAIN/privkey.pem $APP_DIR/nginx/ssl/
    chown -R $APP_USER:$APP_USER $APP_DIR/nginx/ssl

    # Set up auto-renewal
    echo "0 0 1 * * root certbot renew --quiet && cp /etc/letsencrypt/live/$DOMAIN/*.pem $APP_DIR/nginx/ssl/ && docker-compose -f $APP_DIR/docker-compose.prod.yml restart nginx" > /etc/cron.d/certbot-renewal
fi

log_info "=========================================="
log_info "Deployment setup complete!"
log_info "=========================================="
echo ""
log_info "Next steps:"
echo "1. Edit the environment file: nano $APP_DIR/.env.production"
echo "2. Update the SECRET_KEY with a secure random string"
echo "3. Set your DOCSTRANGE_API_KEY"
echo "4. Update DEFAULT_USER_PASSWORD"
echo "5. If using a domain, update nginx/nginx.conf with your domain"
echo "6. Start the application: systemctl start pdf-converter"
echo "7. Check status: systemctl status pdf-converter"
echo "8. View logs: docker-compose -f $APP_DIR/docker-compose.prod.yml logs -f"
echo ""
if [ -z "$DOMAIN" ]; then
    log_warn "For SSL setup, set DOMAIN environment variable and run setup-ssl.sh"
fi
