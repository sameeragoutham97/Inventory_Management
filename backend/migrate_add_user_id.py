"""
Migration script to add user_id column to invoices table
"""
import sqlite3
import sys

def migrate():
    try:
        # Connect to the database
        conn = sqlite3.connect('data/app.db')
        cursor = conn.cursor()

        # Check if user_id column already exists
        cursor.execute("PRAGMA table_info(invoices)")
        columns = [column[1] for column in cursor.fetchall()]

        if 'user_id' in columns:
            print("✓ user_id column already exists in invoices table")
            return

        print("Adding user_id column to invoices table...")

        # Add user_id column (nullable initially)
        cursor.execute("ALTER TABLE invoices ADD COLUMN user_id INTEGER;")

        # Set a default user_id for existing records (user with ID 1)
        cursor.execute("UPDATE invoices SET user_id = 1 WHERE user_id IS NULL;")

        conn.commit()
        print("✓ Successfully added user_id column to invoices table")
        print("✓ Set default user_id=1 for existing invoices")

        conn.close()

    except Exception as e:
        print(f"✗ Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    migrate()
