"""
Database initialization utilities
Creates default users and data on startup
"""
import os
import sqlite3
from sqlalchemy.orm import Session
from .database import SessionLocal, DATABASE_DIR
from .auth import get_password_hash
from ..models.user import User


def migrate_db():
    """
    Apply lightweight column-level migrations for SQLite.
    SQLAlchemy's create_all won't add columns to existing tables, so we
    do it manually here on every startup (idempotent — skips existing columns).
    """
    db_path = os.path.join(DATABASE_DIR, "app.db")
    if not os.path.exists(db_path):
        return  # Nothing to migrate yet; create_all will build it fresh

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Columns to ensure exist on the users table
    new_user_columns = [
        ("inventory_api_subscription_key_encrypted", "TEXT"),
        ("inventory_api_key_encrypted", "TEXT"),
        ("is_admin", "INTEGER DEFAULT 0"),
    ]

    cursor.execute("PRAGMA table_info(users)")
    existing = {row[1] for row in cursor.fetchall()}

    for col_name, col_type in new_user_columns:
        if col_name not in existing:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
            print(f"  DB migration: added column users.{col_name}")

    conn.commit()
    conn.close()


def create_default_user(db: Session):
    """
    Create a default user for testing/demo purposes
    Only creates if user doesn't already exist
    """
    # Get credentials from environment or use defaults
    default_email = os.getenv("DEFAULT_USER_EMAIL", "user@example.com")
    default_password = os.getenv("DEFAULT_USER_PASSWORD", "Secure11")
    default_name = os.getenv("DEFAULT_USER_NAME", "Demo User")

    # Check if user already exists
    existing_user = db.query(User).filter(User.email == default_email).first()

    if existing_user:
        # Ensure the demo user always has admin privileges
        if not existing_user.is_admin:
            existing_user.is_admin = True
            db.commit()
            print(f"  Granted admin privileges to existing user '{default_email}'.")
        else:
            print(f"Default user '{default_email}' already exists. Skipping creation.")
        return existing_user

    # Create the default user as admin
    hashed_password = get_password_hash(default_password)
    default_user = User(
        email=default_email,
        hashed_password=hashed_password,
        full_name=default_name,
        is_active=True,
        is_verified=True,
        is_admin=True,
    )

    db.add(default_user)
    db.commit()
    db.refresh(default_user)

    print(f"✓ Created default admin user: {default_email}")
    print(f"  Password: {default_password}")
    print(f"  Name: {default_name}")

    return default_user


def init_database():
    """
    Initialize database with default data
    Called on application startup
    """
    # Run column migrations before anything else
    migrate_db()

    db = SessionLocal()
    try:
        print("Initializing database with default data...")
        create_default_user(db)
        print("Database initialization complete!")
    except Exception as e:
        print(f"Error initializing database: {e}")
        db.rollback()
    finally:
        db.close()
