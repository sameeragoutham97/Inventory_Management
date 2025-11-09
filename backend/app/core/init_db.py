"""
Database initialization utilities
Creates default users and data on startup
"""
import os
from sqlalchemy.orm import Session
from .database import SessionLocal
from .auth import get_password_hash
from ..models.user import User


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
        print(f"Default user '{default_email}' already exists. Skipping creation.")
        return existing_user

    # Create the default user
    hashed_password = get_password_hash(default_password)
    default_user = User(
        email=default_email,
        hashed_password=hashed_password,
        full_name=default_name,
        is_active=True,
        is_verified=True
    )

    db.add(default_user)
    db.commit()
    db.refresh(default_user)

    print(f"✓ Created default user: {default_email}")
    print(f"  Password: {default_password}")
    print(f"  Name: {default_name}")

    return default_user


def init_database():
    """
    Initialize database with default data
    Called on application startup
    """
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
