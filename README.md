# Inventory Management

A full-stack application for **invoice extraction, inventory management, and Retail Express (SOAP) export**. Upload PDF supplier invoices, extract structured data automatically via the DocStrange API, manage your inventory (Excel import or API sync), and push matched products to Retail Express.

> **Version:** 1.0.1 · **Stack:** FastAPI (Python) + React + SQLite + Docker Compose

---

## ✨ Features

- **PDF Invoice Processing** — Drag-and-drop PDF invoices from 11 supported suppliers; structured data is extracted via the DocStrange API and saved per user.
- **Invoice Management** — List, view line items, and delete invoices with full per-user data isolation.
- **Inventory Import (Excel)** — Upload `.xlsx`/`.xls` files with upsert-by-ProductId, import summaries, and batch tracking.
- **Inventory API Sync** — Pull a product catalog from an external inventory API (subscription key + API key, stored encrypted).
- **PO Generation** — Match invoice items to inventory and download a `PO_{supplier}.zip` per supplier.
- **Retail Express (SOAP) Export** — Test connections and push matched products to Retail Express; optional price updates.
- **Live Extract Viewer** — Public DocStrange inspector at `/admin` to compare raw API responses vs. normalized data.
- **Authentication & Roles** — JWT auth (access + refresh tokens), bcrypt password hashing, and admin user management.
- **Logs & Monitoring** — Dozzle log viewer plus admin-only logs API.

---

## 🧱 Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, React Router 6, Material UI, Tailwind CSS, Axios |
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Uvicorn |
| PDF / Extraction | DocStrange API (`extraction-api.nanonets.com`), pdfplumber |
| Export | Retail Express SOAP API (zeep), openpyxl, pandas |
| Auth | JWT (`python-jose`), Passlib/Bcrypt |
| Database | SQLite (`data/app.db`) |
| Containers | Docker / Docker Compose, Nginx (prod) |

---

## 🏗️ Architecture

```
Browser (React)  ──►  Frontend (React Dev Server, :3000)
                          │
                          ▼  REST/JSON (CORS enabled)
                     Backend (FastAPI, :8000)
                          │
        ┌─────────────────┼──────────────────┐
        ▼                 ▼                  ▼
   SQLite (app.db)   DocStrange API      Retail Express
                   (PDF extraction)    (SOAP inventory sync)
```

- The **React frontend** calls the **FastAPI backend** over HTTP.
- The **backend** stores data in **SQLite** (`data/app.db`).
- PDF invoices are processed by the **DocStrange** (Nanonets) extraction API.
- Inventory can be synced with **Retail Express** via a SOAP client (credentials stored encrypted per user).

---

## 🚀 Quick Start (Docker — Recommended)

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- A `.env` file in the project root (see [Configuration](#-configuration))

### 1. Create the `.env` file

```bash
cp .env.production.example .env
```

At minimum, set your **DocStrange API key** (required for PDF extraction):

```dotenv
DOCSTRANGE_API_KEY=your_api_key_here
```

### 2. Start everything

```bash
docker-compose up --build
```

Wait 1–2 minutes, then open:

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | React web interface |
| API Docs | http://localhost:8000/docs | Interactive Swagger documentation |
| Health Check | http://localhost:8000/health | Server status |
| SQLite Browser | http://localhost:8080 | Web database browser |
| Log Viewer (Dozzle) | http://localhost:8081 | Live container logs |

### 3. Default login

On first startup the backend creates a default admin user:

- **Email:** `user@example.com` (configurable via `DEFAULT_USER_EMAIL`)
- **Password:** `Secure11` (configurable via `DEFAULT_USER_PASSWORD`)

### 4. Try it

1. Go to http://localhost:3000 and sign up or log in.
2. Upload a PDF invoice and click **Process** — extracted invoice data appears.
3. Download results as JSON, or continue to inventory import and PO export.

### Common Docker commands

```bash
docker-compose up -d --build     # Start in background
docker-compose logs -f backend   # Follow backend logs
docker-compose restart backend   # Restart a service
docker-compose down              # Stop (keeps data volumes)
docker-compose down -v           # Stop and remove anonymous volumes
```

---

## 💻 Local Development (Without Docker)

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # macOS/Linux
pip install -r requirements.txt
mkdir -p ../data ../logs
export $(grep -v '^#' ../.env | xargs)   # load env vars (macOS/Linux)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm install
npm start
```

The API is at http://localhost:8000 (docs at `/docs`) and the frontend at http://localhost:3000.

---

## ⚙️ Configuration

All backend settings are read from environment variables in [backend/app/core/config.py](./backend/app/core/config.py). Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `DOCSTRANGE_API_KEY` | — | **Required** for PDF extraction |
| `SECRET_KEY` | dev default | JWT signing key — **change in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token TTL |
| `DATABASE_URL` | `sqlite:///app/data/app.db` | SQLAlchemy DB URL |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |
| `MAX_UPLOAD_SIZE` | `10MB` (dev) / `50MB` (prod) | Max upload bytes |
| `DOCSTRANGE_MAX_POLL_ATTEMPTS` | `150` | Max DocStrange poll attempts (≈300s) |
| `DOCSTRANGE_POLL_INTERVAL` | `2` | Seconds between polls |
| `DEFAULT_USER_EMAIL` / `PASSWORD` / `NAME` | `user@example.com` / `Secure11` / `Demo User` | Bootstrap admin user |
| `REACT_APP_API_URL` | `http://localhost:8000` | Frontend → backend base URL |

> **Note:** The DocStrange extraction timeout is `DOCSTRANGE_MAX_POLL_ATTEMPTS × DOCSTRANGE_POLL_INTERVAL`. Free-plan accounts reject PDFs over 50 pages — those files will poll until timeout.

---

## 📁 Project Structure

```
Inventory_Management/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py              # FastAPI app, logging, startup
│       ├── api/                 # Auth, routes, integration endpoints
│       ├── core/                # Config, database, auth, encryption, init_db
│       ├── models/              # SQLAlchemy models (user, invoice, inventory)
│       ├── schemas/             # Pydantic schemas
│       ├── services/            # PDF extraction, inventory, invoice, SOAP, export
│       └── templates/           # invoice_template.json, MassUploadPurchaseOrder.xlsx
├── frontend/
│   ├── Dockerfile / Dockerfile.prod
│   ├── nginx.conf
│   └── src/
│       ├── App.js
│       ├── config/api.js        # Centralized API endpoints
│       ├── contexts/AuthContext.js
│       ├── hooks/useFileUpload.js
│       ├── services/fileProcessor.js
│       ├── components/
│       └── pages/               # Login, Dashboard, Invoices, Inventory, Admin...
├── data/app.db                  # SQLite database
├── logs/                        # backend.log, frontend.log
├── nginx/                       # Prod nginx config + ssl
├── docker-compose.yml           # Dev compose
├── docker-compose.prod.yml      # Prod compose
├── deploy.sh / setup-ssl.sh     # Deployment helpers
└── .env                         # Environment configuration
```

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [GETTING_STARTED.md](./GETTING_STARTED.md) | Fastest end-user walkthrough (incl. IntelliJ run configs) |
| [DEVELOPER.md](./DEVELOPER.md) | Architecture, local setup, debugging, troubleshooting |
| [REQUIREMENTS.md](./REQUIREMENTS.md) | Full functional & non-functional requirements spec |
| [TEST_CASES.md](./TEST_CASES.md) | Manual test flows |
| [DOCSTRANGE_MIGRATION.md](./DOCSTRANGE_MIGRATION.md) | DocStrange migration notes |

---

## 🛠️ Production Deployment

The repo ships with production tooling:

- **Compose:** [docker-compose.prod.yml](./docker-compose.prod.yml)
- **Nginx:** [nginx/nginx.conf](./nginx/nginx.conf) (reverse proxy + TLS)
- **Scripts:** [deploy.sh](./deploy.sh) and [setup-ssl.sh](./setup-ssl.sh)

```bash
cp .env.production.example .env.production
# Set required values (DOCSTRANGE_API_KEY, SECRET_KEY, DEFAULT_USER_PASSWORD, REACT_APP_API_URL...)
./deploy.sh
```

> **Before production:** generate a strong `SECRET_KEY` (`openssl rand -hex 32`), change the default admin password, set real `CORS_ORIGINS` (no `*`), and provide SSL certs under `nginx/ssl/`.

---

## 🔒 Security Notes

- API keys are encrypted at rest (AES via `core/encryption`).
- JWT auth with refresh tokens; bcrypt password hashing.
- Per-user data isolation — cross-user access returns `403`.
- Stored SOAP passwords are never returned by the API.


