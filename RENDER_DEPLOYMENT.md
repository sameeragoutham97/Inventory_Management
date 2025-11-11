# Render.com Deployment Guide

This guide will help you deploy the PDF Converter Excel application to Render.com for free.

## Prerequisites

- A GitHub account (to host your code)
- A Render.com account (free - no credit card required)
- Your code pushed to a GitHub repository

## What Gets Deployed

This application consists of two services:

1. **Backend API** (FastAPI) - Handles PDF processing and data storage
2. **Frontend Web App** (React) - User interface served as static files

## Step-by-Step Deployment


### 1. Sign Up for Render.com

1. Go to https://render.com
2. Click "Get Started for Free"
3. Sign up with your GitHub account (recommended)
4. Authorize Render to access your repositories

### 3. Deploy Using Blueprint (Easiest Method)

#### Option A: Deploy via Render Dashboard

1. **Go to Render Dashboard**: https://dashboard.render.com
2. **Click "New +" button** (top right)
3. **Select "Blueprint"**
4. **Connect your GitHub repository**:
   - Search for "PDF_convertor_Excel"
   - Select the repository
5. **Configure Blueprint**:
   - Branch: Select `deploy-production` or `19-release-v-100`
   - Blueprint file: `render.yaml` (auto-detected)
6. **Set Environment Variables**:
   - Click on the backend service configuration
   - Add `DOCSTRANGE_API_KEY`: `959ef5a8-87ed-11f0-ba2d-2ebbabb9cbf8`
   - All other variables are auto-configured
7. **Click "Apply"**

Render will now:
- Create both backend and frontend services
- Build Docker images
- Deploy your application
- Assign public URLs

#### Option B: Deploy via Render CLI (Alternative)

```bash
# Install Render CLI
npm install -g @render/cli

# Login to Render
render login

# Deploy from project root
render blueprint launch
```

### 4. Access Your Application

After deployment completes (5-10 minutes):

1. **Backend API**:
   - URL: `https://pdf-converter-backend.onrender.com`
   - Health Check: `https://pdf-converter-backend.onrender.com/health`
   - API Docs: `https://pdf-converter-backend.onrender.com/docs`

2. **Frontend Web App**:
   - URL: `https://pdf-converter-frontend.onrender.com`
   - This is your main application URL to share with users

3. **Default Login Credentials**:
   - Email: `user@example.com`
   - Password: `Secure11`

## ⚠️ CRITICAL: SQLite Data Persistence on Free Tier

### How It Works on Free Tier

**IMPORTANT**: Render's free tier does NOT support persistent disks. Your SQLite database will be **EPHEMERAL** (temporary).

**What This Means**:
- ❌ **Data will be LOST** when service restarts or redeploys
- ❌ **Data will be LOST** after each deployment update
- ✅ Data WILL persist during active runtime
- ⚠️ Free tier services sleep after 15 minutes of inactivity (cold start: 30-60 seconds)

**When Data Gets Reset**:
- Every time you deploy a new version
- When Render restarts your service (maintenance, crashes, etc.)
- If you manually restart the service
- When you change environment variables

### This Is Only Suitable For:
- Demo purposes
- Testing and development
- Proof of concept
- Applications where data loss is acceptable

### Solutions for Data Persistence

#### Option 1: Upgrade to Paid Plan ($7/month) ⭐ RECOMMENDED
- Enables persistent disks
- SQLite data survives restarts
- Always-on (no cold starts)
- Better performance (512MB RAM → 2GB RAM)

**To enable persistent disk on paid plan**:
1. Upgrade service to "Starter" plan ($7/month)
2. Go to service → "Disks" tab
3. Add disk: Name `pdf-converter-data`, Mount `/app/data`, Size 1GB
4. Redeploy service

#### Option 2: Use PostgreSQL (FREE + Persistent) ⭐ BEST FREE OPTION
Render provides free PostgreSQL with persistence:
- ✅ Free tier available
- ✅ Data persists across restarts
- ✅ 90-day data retention
- ✅ Better for production

**Setup PostgreSQL**:
1. In Render Dashboard: "New +" → "PostgreSQL"
2. Create database: `pdf-converter-db`
3. Update `render.yaml` backend service:
   ```yaml
   - key: DATABASE_URL
     fromDatabase:
       name: pdf-converter-db
       property: connectionString
   ```
4. Update backend code to use PostgreSQL (need to install `psycopg2-binary`)
5. Redeploy

#### Option 3: External Database Service (FREE)
Use free database hosting:
- **Supabase** (free PostgreSQL: 500MB)
- **PlanetScale** (free MySQL: 5GB)
- **Neon** (free PostgreSQL: 512MB)

Connect by setting `DATABASE_URL` environment variable.

#### Option 4: Accept Ephemeral Storage (Current Setup)
If you're okay with data loss on restarts:
- Use for demos and testing only
- Data resets to default state on each deploy
- Default user (`user@example.com`) will always exist
- Good for showcasing the app functionality

### Current Configuration

Your current deployment uses **ephemeral SQLite** (Option 4):
- Database Location: `/app/data/app.db` (in container filesystem)
- Resets on every restart/redeploy
- Default demo user recreated automatically
- Best for demonstrations and testing

## Configuration

### Environment Variables

All environment variables are pre-configured in `render.yaml`. You only need to set:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DOCSTRANGE_API_KEY` | Yes | - | API key for document processing |
| `SECRET_KEY` | Auto-generated | - | JWT secret (Render generates) |

### Updating Environment Variables

1. Go to Render Dashboard
2. Select `pdf-converter-backend` service
3. Go to "Environment" tab
4. Add/Edit variables
5. Click "Save Changes"
6. Service will auto-redeploy

### CORS Configuration

The backend is configured to accept requests from any origin (`CORS_ORIGINS=*`).

For production security, update `render.yaml` to restrict CORS:

```yaml
- key: CORS_ORIGINS
  value: https://pdf-converter-frontend.onrender.com
```

## Service Management

### Viewing Logs

**Backend Logs**:
```bash
# Via CLI
render logs pdf-converter-backend

# Via Dashboard
Dashboard → pdf-converter-backend → Logs
```

**Frontend Logs**:
```bash
# Via CLI
render logs pdf-converter-frontend

# Via Dashboard
Dashboard → pdf-converter-frontend → Logs
```

### Restarting Services

**Via Dashboard**:
1. Go to service page
2. Click "Manual Deploy" → "Clear build cache & deploy"

**Via CLI**:
```bash
render services restart pdf-converter-backend
render services restart pdf-converter-frontend
```

### Monitoring

**Backend Health Check**:
- Endpoint: `/health`
- Render automatically monitors this
- Service restarts if health check fails

**Free Tier Limitations**:
- Services sleep after 15 minutes of inactivity
- 750 hours/month compute time (across all services)
- Cold starts: 30-60 seconds after sleep

## Deployment Updates

### Automatic Deployments

Render automatically deploys when you push to your configured branch:

```bash
# Make changes
git add .
git commit -m "Update feature"
git push origin deploy-production

# Render automatically detects and deploys
```

### Manual Deployments

**Via Dashboard**:
1. Go to service page
2. Click "Manual Deploy"
3. Select branch/commit
4. Click "Deploy"

**Via CLI**:
```bash
render services deploy pdf-converter-backend
render services deploy pdf-converter-frontend
```

## Custom Domain (Optional)

### Adding a Custom Domain

1. **Go to Frontend Service** → "Settings" → "Custom Domains"
2. **Add your domain**: `www.yourapp.com`
3. **Update DNS**:
   - Type: `CNAME`
   - Name: `www`
   - Value: `pdf-converter-frontend.onrender.com`
4. **Wait for SSL**: Render auto-provisions SSL certificates

## Troubleshooting

### Service Won't Start

**Check Logs**:
```bash
render logs pdf-converter-backend --tail
```

**Common Issues**:
- Missing `DOCSTRANGE_API_KEY`
- Docker build failures
- Port conflicts

### Cold Starts (Slow First Request)

**Expected Behavior**:
- Free tier services sleep after 15 minutes
- First request takes 30-60 seconds

**Solutions**:
- Upgrade to paid plan ($7/month) for always-on
- Use a uptime monitor (like UptimeRobot) to ping every 10 minutes
- Accept cold starts for low-traffic apps

### Database Not Persisting

**Expected Behavior on Free Tier**:
- ⚠️ Data loss is NORMAL on free tier (no persistent disks)
- Database resets on every restart/redeploy
- This is a limitation of Render's free tier, not a bug

**Solutions**:
1. **Upgrade to Paid Plan** ($7/month):
   - Go to service → "Settings" → "Plan"
   - Upgrade to "Starter" plan
   - Then add persistent disk:
     - Dashboard → Backend Service → "Disks" tab
     - Click "Add Disk"
     - Name: `pdf-converter-data`, Mount: `/app/data`, Size: 1GB
     - Save and redeploy
2. **Use Free PostgreSQL** (recommended free option):
   - See "Option 2: Use PostgreSQL" section above
3. **Accept Ephemeral Storage**:
   - Data resets are expected behavior on free tier

### Frontend Can't Connect to Backend

**Check Environment Variable**:
1. Dashboard → Frontend Service → "Environment"
2. Verify `REACT_APP_API_URL` points to backend URL
3. Should be: `https://pdf-converter-backend.onrender.com`

**CORS Issues**:
- Check backend logs for CORS errors
- Verify `CORS_ORIGINS` includes frontend URL

### Build Failures

**Backend Build Fails**:
- Check `backend/requirements.txt` is valid
- Verify Dockerfile syntax
- Check build logs for missing system dependencies

**Frontend Build Fails**:
- Verify `package.json` has `build` script
- Check for missing dependencies
- Ensure Node version compatibility (using Node 20)

## Cost Breakdown

### Free Tier Includes

| Resource | Limit | Usage |
|----------|-------|-------|
| Web Services | 750 hours/month | Backend + Frontend = ~375 hours each |
| Static Sites | Unlimited | Frontend (if using static) |
| Disk Storage | ❌ Not available | Ephemeral storage only |
| PostgreSQL Database | 90 days | Free persistent DB alternative |
| Bandwidth | 100GB/month | Traffic |
| Build Minutes | 500 minutes/month | Deployments |

### When You'll Need to Upgrade

**Upgrade to Individual Plan ($7/month per service) if**:
- You need always-on services (no cold starts)
- **You need persistent disks (for SQLite)**
- Need more than 750 hours/month
- Require >512MB RAM
- Need faster build times

## Production Checklist

Before sharing your app publicly:

- [ ] Set a strong `SECRET_KEY` (Render auto-generates)
- [ ] Change default user password (`DEFAULT_USER_PASSWORD`)
- [ ] Restrict CORS to your frontend domain
- [ ] Set up database backups
- [ ] Monitor service health
- [ ] Configure custom domain (optional)
- [ ] Set up uptime monitoring
- [ ] Test cold start behavior
- [ ] Review and set appropriate `MAX_UPLOAD_SIZE`

## Monitoring & Uptime

### Free Uptime Monitoring

Use these free services to monitor your app:

1. **UptimeRobot** (https://uptimerobot.com)
   - Ping your app every 5 minutes
   - Prevents cold starts
   - Email alerts on downtime

2. **Better Uptime** (https://betteruptime.com)
   - Free tier: 10 monitors
   - Status page included

**Setup**:
1. Sign up for UptimeRobot
2. Add monitor:
   - URL: `https://pdf-converter-backend.onrender.com/health`
   - Interval: 10 minutes
3. This keeps your app "warm" and prevents sleeping

## Support & Resources

- **Render Documentation**: https://render.com/docs
- **Render Community**: https://community.render.com
- **Render Status**: https://status.render.com

## Next Steps

After successful deployment:

1. **Test Your Application**:
   - Visit your frontend URL
   - Upload a test PDF
   - Verify export functionality

2. **Share Your App**:
   - Share the frontend URL: `https://pdf-converter-frontend.onrender.com`
   - Users can access it publicly

3. **Monitor Usage**:
   - Check Render dashboard for metrics
   - Monitor build times and deployments

4. **Set Up Backups**:
   - Schedule regular database downloads
   - Store backups in cloud storage (Google Drive, Dropbox, etc.)

## Switching from SQLite to PostgreSQL (Recommended for Production)

If you decide to use PostgreSQL instead:

1. **Create PostgreSQL Database** on Render (free tier available)
2. **Update `render.yaml`**:
   ```yaml
   - key: DATABASE_URL
     fromDatabase:
       name: pdf-converter-db
       property: connectionString
   ```
3. **Update backend code** (if needed for PostgreSQL compatibility)
4. **Redeploy**

PostgreSQL advantages:
- Better data persistence
- No disk management needed
- Better for concurrent users
- Free 90-day retention

---

**You're all set!** Your application is now deployed and accessible to anyone with the URL.

For questions or issues, check Render documentation or open an issue in the GitHub repository.
