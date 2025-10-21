import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import routes, auth
from .core.database import create_tables, get_db_info
from .models.invoice import Invoice, InvoiceItem
from .models.user import User  # Import User model to register with Base

app = FastAPI(title="Inventory Management API")

app.include_router(routes.router)
app.include_router(auth.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    """Initialize database tables on startup"""
    create_tables()
    print("Database tables created successfully")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/db-info")
def database_info():
    """Get database connection info and table count"""
    return get_db_info()
