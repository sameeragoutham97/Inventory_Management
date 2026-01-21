# PDF Converter - Vultr VPS Deployment Guide

This guide walks you through deploying the PDF Converter application on a Vultr Cloud Compute (VPS) instance.

## Prerequisites

- A Vultr account ([Sign up here](https://www.vultr.com/))
- A domain name (optional, but recommended for SSL)
- Your DocStrange API key

## Recommended VPS Specifications

| Plan | vCPUs | RAM | Storage | Monthly Cost |
|------|-------|-----|---------|--------------|
| **Minimum** | 1 | 1 GB | 25 GB SSD | ~$6/month |
| **Recommended** | 1 | 2 GB | 55 GB SSD | ~$12/month |
| **Production** | 2 | 4 GB | 80 GB SSD | ~$24/month |

> The 2GB RAM plan is recommended for smooth PDF processing operations.

## Step 1: Create Vultr VPS Instance

1. Log in to [Vultr Dashboard](https://my.vultr.com/)
2. Click **Deploy New Server**
3. Choose:
   - **Server Type**: Cloud Compute - Shared CPU
   - **Location**: Choose closest to your users
   - **Image**: Ubuntu 22.04 LTS x64
   - **Plan**: At least 1GB RAM (2GB recommended)
   - **Additional Features**: Enable IPv6 (optional)
4. Add your SSH key or note the root password
5. Click **Deploy Now**

## Step 2: Initial Server Setup

SSH into your new server:

```bash
ssh root@YOUR_SERVER_IP
```

### Option A: Automated Deployment (Recommended)

1. Clone the repository:
```bash
git clone https://github.com/YOUR_USERNAME/PDF_convertor_Excel.git /tmp/pdf-converter
cd /tmp/pdf-converter
```

2. Run the deployment script:
```bash
chmod +x deploy.sh
./deploy.sh
```

3. Edit the environment file:
```bash
nano /opt/pdf-converter/.env.production
```

4. Start the application:
```bash
systemctl start pdf-converter
```

### Option B: Manual Deployment

1. Update the system:
```bash
apt update && apt upgrade -y
```

2. Install Docker:
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
```

3. Install Docker Compose:
```bash
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose
```

4. Clone and configure:
```bash
git clone https://github.com/YOUR_USERNAME/PDF_convertor_Excel.git /opt/pdf-converter
cd /opt/pdf-converter
cp .env.production.example .env.production
nano .env.production  # Edit with your values
```

5. Start the application:
```bash
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d
```

## Step 3: Configure Environment Variables

Edit `/opt/pdf-converter/.env.production` with your values:

```bash
# REQUIRED - Generate a secure key
SECRET_KEY=$(openssl rand -hex 32)

# REQUIRED - Your DocStrange API key
DOCSTRANGE_API_KEY=your-api-key-here

# REQUIRED - Change default credentials
DEFAULT_USER_EMAIL=admin@yourdomain.com
DEFAULT_USER_PASSWORD=YourSecurePassword123!

# OPTIONAL - Update CORS for your domain
CORS_ORIGINS=https://yourdomain.com
```

## Step 4: Configure DNS (If Using Domain)

1. In your DNS provider, add an **A Record**:
   - **Host**: `@` (or your subdomain)
   - **Points to**: Your Vultr server IP
   - **TTL**: 300 (or default)

2. Wait for DNS propagation (usually 5-30 minutes)

## Step 5: Setup SSL Certificate (Optional but Recommended)

Once DNS is configured:

```bash
cd /opt/pdf-converter
DOMAIN=yourdomain.com ./setup-ssl.sh
```

This will:
- Obtain a Let's Encrypt SSL certificate
- Configure nginx for HTTPS
- Set up automatic certificate renewal

## Step 6: Configure Firewall

The deployment script configures UFW automatically. To verify:

```bash
ufw status
```

Should show:
```
Status: active
To                         Action      From
--                         ------      ----
22/tcp                     ALLOW       Anywhere
80/tcp                     ALLOW       Anywhere
443/tcp                    ALLOW       Anywhere
```

## Managing the Application

### Service Commands

```bash
# Start the application
systemctl start pdf-converter

# Stop the application
systemctl stop pdf-converter

# Restart the application
systemctl restart pdf-converter

# Check status
systemctl status pdf-converter

# Enable auto-start on boot
systemctl enable pdf-converter
```

### Docker Commands

```bash
cd /opt/pdf-converter

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# View specific service logs
docker-compose -f docker-compose.prod.yml logs -f backend
docker-compose -f docker-compose.prod.yml logs -f frontend
docker-compose -f docker-compose.prod.yml logs -f nginx

# Restart a specific service
docker-compose -f docker-compose.prod.yml restart backend

# Rebuild and restart (after code updates)
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d --build

# Stop all services
docker-compose -f docker-compose.prod.yml down

# Stop and remove volumes (WARNING: deletes data)
docker-compose -f docker-compose.prod.yml down -v
```

### Updating the Application

```bash
cd /opt/pdf-converter
git pull origin main
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d --build
```

## Accessing the Application

| Service | URL |
|---------|-----|
| **Frontend** | `http://YOUR_IP` or `https://yourdomain.com` |
| **API Docs** | `http://YOUR_IP/docs` or `https://yourdomain.com/docs` |
| **Health Check** | `http://YOUR_IP/health` |

### Default Login
- **Email**: Value of `DEFAULT_USER_EMAIL` in `.env.production`
- **Password**: Value of `DEFAULT_USER_PASSWORD` in `.env.production`

## Monitoring & Maintenance

### Check Application Health

```bash
curl http://localhost/health
```

### View Resource Usage

```bash
docker stats
```

### Backup Data

```bash
# Backup the data volume
docker run --rm -v pdf-converter_backend-data:/data -v $(pwd):/backup alpine tar cvf /backup/data-backup.tar /data

# Backup database specifically
docker exec pdf-converter-backend cat /app/data/app.db > backup.db
```

### View Disk Usage

```bash
df -h
docker system df
```

### Clean Up Docker

```bash
# Remove unused images and containers
docker system prune -a

# Remove unused volumes (be careful!)
docker volume prune
```

## Troubleshooting

### Application Won't Start

1. Check Docker status:
```bash
systemctl status docker
```

2. Check container logs:
```bash
docker-compose -f docker-compose.prod.yml logs
```

3. Verify environment file:
```bash
cat /opt/pdf-converter/.env.production
```

### 502 Bad Gateway

1. Check if backend is running:
```bash
docker-compose -f docker-compose.prod.yml ps
```

2. Check backend logs:
```bash
docker-compose -f docker-compose.prod.yml logs backend
```

### SSL Certificate Issues

1. Check certificate status:
```bash
certbot certificates
```

2. Manually renew:
```bash
certbot renew --force-renewal
```

### Out of Memory

1. Check memory usage:
```bash
free -h
docker stats
```

2. Consider upgrading VPS plan or adding swap:
```bash
fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

## Security Recommendations

1. **Change default credentials immediately**
2. **Use a strong SECRET_KEY** (generate with `openssl rand -hex 32`)
3. **Enable SSL** for production use
4. **Keep system updated**: `apt update && apt upgrade -y`
5. **Monitor logs** regularly for suspicious activity
6. **Set up automated backups** for the data volume
7. **Consider Vultr Firewall** for additional network-level protection

## Cost Optimization

- Use Vultr's **hourly billing** - only pay for what you use
- Start with 1GB plan and upgrade if needed
- Enable **automatic backups** (~20% additional cost)
- Consider **reserved instances** for long-term savings

## Architecture Overview

```
                    ┌─────────────────────────────────────────┐
                    │              Vultr VPS                  │
                    │                                         │
    Internet ──────►│  ┌─────────────────────────────────┐   │
                    │  │           Nginx                  │   │
                    │  │    (Port 80/443 - Reverse Proxy) │   │
                    │  └──────────┬──────────────────────┘   │
                    │             │                           │
                    │    ┌────────┴────────┐                 │
                    │    │                 │                 │
                    │    ▼                 ▼                 │
                    │  ┌─────────┐   ┌───────────┐          │
                    │  │Frontend │   │  Backend  │          │
                    │  │ (React) │   │ (FastAPI) │          │
                    │  │ :80     │   │   :8000   │          │
                    │  └─────────┘   └─────┬─────┘          │
                    │                      │                 │
                    │                      ▼                 │
                    │              ┌───────────────┐         │
                    │              │    SQLite     │         │
                    │              │   Database    │         │
                    │              └───────────────┘         │
                    │                                         │
                    └─────────────────────────────────────────┘
```

## Support

For issues with the application, check the logs first:
```bash
docker-compose -f docker-compose.prod.yml logs -f
```

For Vultr-specific issues, refer to [Vultr Documentation](https://www.vultr.com/docs/).
