# Run: .venv\Scripts\python -m app.database_manager.create_db

import sqlite3
from pathlib import Path

from .schema import INDEXES, TABLES

DATABASE_PATH = Path(__file__).resolve().parents[2] / "crm.db"


def create_database():
    if DATABASE_PATH.exists():
        DATABASE_PATH.unlink()

    conn = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = conn.cursor()

        cursor.execute("PRAGMA foreign_keys = ON")

        for _, sql in TABLES:
            cursor.execute(sql)

        for sql in INDEXES:
            cursor.execute(sql)

        conn.commit()

        print("Database created successfully.")
        print(f"Location: {DATABASE_PATH}")
        print("Tables:")

        cursor.execute(
            "SELECT name "
            "FROM sqlite_master "
            "WHERE type = 'table' "
            "ORDER BY name"
        )

        for table in cursor.fetchall():
            print(f"  - {table[0]}")

        for table_name, _ in TABLES:
            print(f"{table_name}:")

            cursor.execute(
                f"PRAGMA table_info({table_name})"
            )

            for column in cursor.fetchall():
                print(column)

    finally:
        conn.close()


if __name__ == "__main__":
    create_database()