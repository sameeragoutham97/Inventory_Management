import os
import sqlite3
from sqlalchemy import create_engine, MetaData # type: ignore
from sqlalchemy.ext.declarative import declarative_base # type: ignore
from sqlalchemy.orm import sessionmaker # type: ignore
from sqlalchemy.pool import StaticPool # type: ignore

# Database configuration
DATABASE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
DATABASE_URL = f"sqlite:///{os.path.join(DATABASE_DIR, 'app.db')}"

# Ensure data directory exists
os.makedirs(DATABASE_DIR, exist_ok=True)

# Create engine with SQLite-specific configuration (no aiosqlite needed for basic usage)
engine = create_engine(
    DATABASE_URL,
    poolclass=StaticPool,
    connect_args={
        "check_same_thread": False,  # Allow multiple threads
        "timeout": 30,  # Connection timeout
    },
    echo=False,  # Set to True for SQL query logging
)

# Create sessionmaker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create declarative base
Base = declarative_base()

# Metadata for table reflection if needed
metadata = MetaData()

def get_database():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    """Create all tables"""
    Base.metadata.create_all(bind=engine)

def drop_tables():
    """Drop all tables (use with caution)"""
    Base.metadata.drop_all(bind=engine)

def get_db_info():
    """Get basic database info for health checks"""
    try:
        with sqlite3.connect(os.path.join(DATABASE_DIR, 'app.db')) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            return {"status": "connected", "tables": len(tables)}
    except Exception as e:
        return {"status": "error", "message": str(e)}