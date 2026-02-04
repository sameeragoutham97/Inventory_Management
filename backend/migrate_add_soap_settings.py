"""
Migration script to add SOAP settings columns to the users table.
Run this script once to update existing databases.
"""

import sqlite3
import os

# Database path (adjust if needed)
DB_PATH = os.environ.get('DATABASE_PATH', '/app/data/app.db')

# For local development, try common paths
if not os.path.exists(DB_PATH):
    local_paths = [
        './data/app.db',
        '../data/app.db',
        'app.db',
        './app/data/app.db'
    ]
    for path in local_paths:
        if os.path.exists(path):
            DB_PATH = path
            break


def migrate():
    """Add SOAP settings columns to users table if they don't exist."""
    print(f"Connecting to database: {DB_PATH}")

    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}. Migration not needed for new databases.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check existing columns
    cursor.execute("PRAGMA table_info(users)")
    columns = {col[1] for col in cursor.fetchall()}
    print(f"Existing columns: {columns}")

    # Columns to add
    new_columns = [
        ("soap_wsdl_url", "TEXT"),
        ("soap_username", "TEXT"),
        ("soap_password_encrypted", "TEXT"),
        ("soap_client_id", "TEXT"),
    ]

    for col_name, col_type in new_columns:
        if col_name not in columns:
            print(f"Adding column: {col_name}")
            cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
        else:
            print(f"Column {col_name} already exists, skipping")

    conn.commit()
    conn.close()
    print("Migration completed successfully!")


if __name__ == "__main__":
    migrate()
