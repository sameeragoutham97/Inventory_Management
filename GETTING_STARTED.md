# Getting Started with Inventory Management

## The Fastest Way to Run Everything (IntelliJ Users)

### Step 1: Prerequisites
1. ✅ Docker Desktop installed and running
2. ✅ Create `.env` file in project root:
   ```
   DOCSTRANGE_API_KEY=your_api_key_here
   ```

### Step 2: Run Everything with One Click

1. **Open IntelliJ IDEA**
2. **Look at the top right** for the run configuration dropdown
3. **Select**: "Docker: Start All Services"
4. **Click**: The green ▶️ button (or press Shift+F10)

That's it! Wait 1-2 minutes for everything to start.

### Step 3: Access Your Application

Open your browser to:
- **Frontend**: http://localhost:3000 ← Start here!
- **Backend API Docs**: http://localhost:8000/docs
- **Database Browser**: http://localhost:8080

### Step 4: Test It

1. Go to http://localhost:3000
2. Click "Get Started"
3. Drag and drop a PDF invoice (or click to browse)
4. Click "Process"
5. See extracted invoice data!
6. Download results as JSON

### Step 5: Stop Everything

**Option A**: Press `Ctrl+C` in the terminal showing logs

**Option B**: 
1. Select "Docker: Stop All Services" from dropdown
2. Click ▶️

---

## Alternative: Command Line

```bash
# Start everything
docker-compose up --build

# Stop everything (Ctrl+C, then:)
docker-compose down
```

---

## What's Running?

When you start with "Docker: Start All Services", you get:

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | React web interface |
| Backend | http://localhost:8000 | FastAPI server |
| API Docs | http://localhost:8000/docs | Interactive API documentation |
| Database | http://localhost:8080 | SQLite browser to inspect data |
| Health Check | http://localhost:8000/health | Server status |

---

## All Available IntelliJ Configurations

### 🐳 Docker Commands (Easiest!)
- **Docker: Start All Services** ⭐ Use this!
- **Docker: Start All Services (Detached)** - Background mode
- **Docker: Stop All Services**
- **Docker: Restart All Services**
- **Docker: View Logs (Backend)**
- **Docker: View Logs (Frontend)**

### 🔧 Development Configurations (For Debugging)
- **Backend (FastAPI)** - Debug Python code locally
- **Backend (FastAPI Debug)** - With verbose logging
- **Backend (Docker Remote Debug)** - Debug in container
- **Frontend (React Dev Server)** - Run React locally
- **Frontend (Build)** - Production build
- **Frontend (Tests)** - Run tests

---

## Troubleshooting

### "Cannot connect" or "Port already in use"
```bash
# Stop any running containers
docker-compose down

# Restart
docker-compose up --build
```

### "DOCSTRANGE_API_KEY not found"
- Make sure `.env` file exists in project root
- Contains: `DOCSTRANGE_API_KEY=your_key_here`

### Docker not starting
- Ensure Docker Desktop is running
- Check if it's in the system tray (Windows) or menu bar (Mac)

### Still having issues?
See detailed guides:
- **CLAUDE.md** - Full architecture and debugging info
- **DEBUG_SETUP.md** - Comprehensive debugging scenarios
- **.idea/runConfigurations/README.md** - IntelliJ config details

---

## What Next?

### For Users
- Upload your PDF invoices at http://localhost:3000
- Customize the invoice schema in `backend/templates/invoice_template.json`

### For Developers
- **Backend Code**: `backend/app/`
- **Frontend Code**: `frontend/src/`
- **Set Breakpoints**: Use debugging configurations
- **View Logs**: Use "Docker: View Logs" configurations

---

**Need Help?** Check the documentation files listed above or review the project README.md
