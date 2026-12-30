import sqlite3
from contextlib import closing
from pathlib import Path

from masoniteorm.connections import ConnectionResolver

DATABASE_PATH = Path(__file__).resolve().parent.parent / "meetings.sqlite3"

DATABASES = {
    "default": "sqlite",

    "sqlite": {
        "driver": "sqlite",
        "database": str(DATABASE_PATH),
    }
}

DB = ConnectionResolver().set_connection_details(DATABASES)


def ensure_meetings_columns():
    if not DATABASE_PATH.exists():
        raise FileNotFoundError(f"SQLite database not found: {DATABASE_PATH}")

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(meetings)")
        }

        if not columns:
            raise RuntimeError("The SQLite meetings table does not exist")

        missing_columns = {
            "title": "TEXT NOT NULL DEFAULT 'Untitled meeting'",
            "description": "TEXT",
            "start_time_utc": "TEXT",
            "end_time_utc": "TEXT",
            "created_by": "INTEGER",
            "status": "TEXT NOT NULL DEFAULT 'scheduled'",
        }
        for column, definition in missing_columns.items():
            if column not in columns:
                connection.execute(
                    f"ALTER TABLE meetings ADD COLUMN {column} {definition}"
                )
                connection.commit()