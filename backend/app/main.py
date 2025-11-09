import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import routes, auth
from .core.database import create_tables, get_db_info
from .core.config import settings
from .models.invoice import Invoice, InvoiceItem
from .models.user import User  # Import User model to register with Base

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)

app.include_router(routes.router)
app.include_router(auth.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    """Initialize database tables on startup"""
    from .core.init_db import init_database

    create_tables()
    print("Database tables created successfully")

    # Initialize database with default data (default user, etc.)
    init_database()

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/db-info")
def database_info():
    """Get database connection info and table count"""
    return get_db_info()
