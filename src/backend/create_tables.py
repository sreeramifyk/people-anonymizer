"""
Database Migration Script

Creates all necessary tables for the People Anonymizer system.
Run this script before starting the backend server.

Usage:
    python create_tables.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from db import init_db, engine, Base
from sqlalchemy import inspect


async def create_all_tables():
    """Create all database tables."""
    print("=" * 60)
    print("People Anonymizer - Database Migration")
    print("=" * 60)
    print()

    # Initialize database
    await init_db()

    # Check what tables were created
    async with engine.begin() as conn:

        def check_tables(connection):
            inspector = inspect(connection)
            return inspector.get_table_names()

        tables = await conn.run_sync(check_tables)

    print(f"\n✓ Created {len(tables)} tables:")
    for table in tables:
        print(f"  - {table}")

    print("\n✓ Database initialization complete!")
    print(f"✓ Database file: data/events.db")
    print()


def main():
    """Main entry point."""
    try:
        asyncio.run(create_all_tables())
    except KeyboardInterrupt:
        print("\nCancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
