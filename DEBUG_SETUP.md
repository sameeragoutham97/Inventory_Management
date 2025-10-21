# Debugging Setup Guide

This project now includes comprehensive debugging configurations for both **IntelliJ IDEA** and **VSCode**.

## What's Been Added

### IntelliJ IDEA Configurations (`.idea/runConfigurations/`)

✅ **7 Pre-configured Run/Debug Configurations**:

1. `Docker_Compose__All_Services.xml` - Run full stack in Docker
2. `Backend__FastAPI_.xml` - Local backend with debugging
3. `Backend__FastAPI_Debug_.xml` - Local backend with verbose logging
4. `Backend__Docker_Remote_Debug_.xml` - Remote debugging for Dockerized backend
5. `Frontend__React_Dev_Server_.xml` - React dev server
6. `Frontend__Build_.xml` - Production build
7. `Frontend__Tests_.xml` - Run frontend tests

### VSCode Configurations

✅ **Enhanced `.vscode/launch.json`** with 5 configurations:
- Full Stack compound configuration
- Backend Docker remote debug
- Backend local FastAPI (normal & debug logging)
- Frontend Chrome/Edge debugging

✅ **New `.vscode/tasks.json`** with 12 tasks:
- Docker: Start/Stop services, View logs
- Frontend: Install, Start, Build, Test
- Backend: Install dependencies, Run server

## Quick Start Guide

### IntelliJ IDEA Users

1. Open the project in IntelliJ IDEA
2. Look for the run configuration dropdown (top right, next to Run/Debug buttons)
3. Select any configuration and click Run (▶️) or Debug (🐛)

**Recommended for beginners**: Start with **"Backend (FastAPI)"** for backend work or **"Docker Compose: All Services"** for full-stack.

### VSCode Users

1. Open the project in VSCode
2. **Run Tasks**: Press `Ctrl+Shift+P` → Type "Tasks: Run Task" → Select a task
3. **Debug**: Press `F5` or go to Run and Debug panel (Ctrl+Shift+D) → Select configuration

**Recommended for beginners**:
- Run Task: **"Docker: Start All Services"**
- Then Debug: **"Full Stack: Backend + Frontend"**

## Common Debugging Scenarios

### Scenario 1: Debug Backend API Endpoint

**IntelliJ**:
1. Open `backend/app/api/routes.py`
2. Set breakpoint by clicking left margin (line 16 - inside `upload_pdf`)
3. Select **"Backend (FastAPI)"** from dropdown
4. Click Debug (🐛)
5. Upload a PDF via http://localhost:3000
6. Debugger will pause at breakpoint

**VSCode**:
1. Open `backend/app/api/routes.py`
2. Set breakpoint (click left of line number)
3. Press `F5` → Select **"Backend (Local FastAPI)"**
4. Upload a PDF
5. Debugger pauses at breakpoint

### Scenario 2: Debug Frontend React Component

**Both IDEs**:
1. Start frontend dev server
   - IntelliJ: Run **"Frontend (React Dev Server)"**
   - VSCode: Task → **"Frontend: Start Dev Server"**
2. Set breakpoints in browser DevTools (Sources tab)
3. Interact with the UI
4. Debugger pauses in browser

**VSCode Extra**:
1. Press `F5` → **"Frontend (Chrome)"**
2. Set breakpoints in `.js`/`.jsx` files in VSCode
3. Breakpoints work in both VSCode and browser

### Scenario 3: Debug Full Stack (Backend + Frontend)

**IntelliJ**:
1. Run **"Docker Compose: All Services"**
2. Wait for services to start
3. Open browser: http://localhost:3000
4. Use API docs: http://localhost:8000/docs

**VSCode**:
1. Run Task → **"Docker: Start All Services"**
2. Press `F5` → **"Full Stack: Backend + Frontend"**
3. Both debuggers attach automatically

### Scenario 4: Debug Backend in Docker Container

**IntelliJ**:
1. Start Docker backend: `docker-compose up backend`
2. Select **"Backend (Docker Remote Debug)"**
3. Click Debug
4. Set breakpoints in Python files
5. Upload a PDF

**VSCode**:
1. Run Task → **"Docker: Start Backend Only"**
2. Press `F5` → **"Backend (Docker Remote Debug)"**
3. Set breakpoints
4. Upload a PDF

## Environment Setup

### Required Before Local Debugging

1. **Create `.env` file** in project root:
   ```
   DOCSTRANGE_API_KEY=your_api_key_here
   ```

2. **For Python/Backend**:
   - Python 3.11 installed
   - Install deps: `cd backend && pip install -r requirements.txt`

3. **For Node.js/Frontend**:
   - Node.js installed
   - Install deps: `cd frontend && npm install`

4. **For Docker**:
   - Docker Desktop running
   - Docker Compose installed

## Troubleshooting

### IntelliJ: "Python Interpreter Not Configured"
- Go to: File → Project Structure → SDKs → Add Python 3.11
- Edit run configuration to use this SDK

### VSCode: "debugpy not found"
- Run: `cd backend && pip install -r requirements.txt`
- Ensure `.env` file exists

### "Cannot connect to port 5678"
- Docker remote debug requires backend running first
- Start: `docker-compose up backend`
- Then attach debugger

### "Port 3000/8000 already in use"
- Stop existing processes: `docker-compose down`
- Or kill process using the port

## Tips for Effective Debugging

1. **Use Breakpoints**: Click line numbers to set/remove breakpoints
2. **Step Through Code**: Use Step Over (F8), Step Into (F7), Step Out (Shift+F8)
3. **Inspect Variables**: Hover over variables or use Variables/Watch panels
4. **Debug Console**: Execute code in the current context (e.g., test expressions)
5. **Conditional Breakpoints**: Right-click breakpoint → Add condition (e.g., `file.name == "invoice.pdf"`)
6. **Hot Reload**: Both backend and frontend support hot reload - edit code while debugging

## Additional Resources

- Full documentation: See `CLAUDE.md`
- IntelliJ configs: See `.idea/runConfigurations/README.md`
- FastAPI docs: http://localhost:8000/docs (when running)
- React DevTools: Install browser extension for component inspection

## Getting Help

If you encounter issues:
1. Check logs: `docker-compose logs -f backend` or `docker-compose logs -f frontend`
2. Verify `.env` file exists with `DOCSTRANGE_API_KEY`
3. Ensure ports 3000, 8000, 8080 are not in use
4. Try restarting Docker: `docker-compose down && docker-compose up --build`
