import os
import logging
import sys
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import routes, auth
from .core.database import create_tables, get_db_info
from .core.config import settings
from .models.invoice import Invoice, InvoiceItem
from .models.user import User  # Import User model to register with Base


def setup_logging():
    """Configure logging to write to both console and file"""
    # Create logs directory if it doesn't exist
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "backend.log"

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    # Clear existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler with rotation-like behavior (append mode)
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # Also configure uvicorn loggers to use our handlers
    for logger_name in ['uvicorn', 'uvicorn.access', 'uvicorn.error', 'fastapi']:
        uvicorn_logger = logging.getLogger(logger_name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.addHandler(console_handler)
        uvicorn_logger.addHandler(file_handler)

    logging.info(f"Logging configured - writing to {log_file}")


# Setup logging before creating the app
setup_logging()
logger = logging.getLogger(__name__)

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
    expose_headers=["X-Matched-Count", "X-Unmatched-Count"],
)

@app.on_event("startup")
def startup_event():
    """Initialize database tables on startup"""
    from .core.init_db import init_database

    logger.info("Starting PDF Converter API...")
    create_tables()
    logger.info("Database tables created successfully")

    # Initialize database with default data (default user, etc.)
    init_database()
    logger.info("Database initialization complete")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/db-info")
def database_info():
    """Get database connection info and table count"""
    return get_db_info()
