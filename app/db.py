"""Storage adapters for local SQLite and deployed PostgreSQL."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "crops.json"


class Database:
    def __init__(self, url: str | None, sqlite_path: str):
        self.url = url
        self.sqlite_path = sqlite_path

    @contextmanager
    def connect(self):
        if self.url:
            import psycopg
            from psycopg.rows import dict_row

            conn = psycopg.connect(self.url, row_factory=dict_row, connect_timeout=5)
        else:
            conn = sqlite3.connect(self.sqlite_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def execute(self, conn, sql, params=()):
        return conn.execute(sql.replace("?", "%s") if self.url else sql, params)

    def refresh_catalog(self):
        """Create the schema and refresh source-managed rows in one transaction."""
        crops = json.loads(DATA.read_text(encoding="utf-8"))
        if not crops:
            raise ValueError("Crop catalog must not be empty")
        with self.connect() as conn:
            if not self.url:
                # SQLite does not implicitly begin a transaction for DDL.
                conn.execute("BEGIN")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS crops (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    spacing_inches_min INTEGER NOT NULL,
                    spacing_inches_max INTEGER NOT NULL,
                    CHECK (spacing_inches_min > 0 AND spacing_inches_max >= spacing_inches_min)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS planting_windows (
                    crop_id TEXT NOT NULL REFERENCES crops(id) ON DELETE CASCADE,
                    method TEXT NOT NULL CHECK (method IN ('seed', 'transplant')),
                    start_slot INTEGER NOT NULL CHECK (start_slot BETWEEN 1 AND 24),
                    end_slot INTEGER NOT NULL CHECK (end_slot BETWEEN start_slot AND 24),
                    days_to_harvest_min INTEGER NOT NULL CHECK (days_to_harvest_min > 0),
                    days_to_harvest_max INTEGER NOT NULL CHECK (days_to_harvest_max >= days_to_harvest_min),
                    PRIMARY KEY (crop_id, method, start_slot)
                )
            """)
            for crop in crops:
                self.execute(conn, """
                    INSERT INTO crops (id, name, spacing_inches_min, spacing_inches_max)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT (id) DO UPDATE SET name = excluded.name,
                    spacing_inches_min = excluded.spacing_inches_min,
                    spacing_inches_max = excluded.spacing_inches_max
                """, (crop["id"], crop["name"], crop["spacing_inches_min"], crop["spacing_inches_max"]))
                # Refresh only source-managed windows, atomically.
                self.execute(conn, "DELETE FROM planting_windows WHERE crop_id = ?", (crop["id"],))
                for w in crop["planting_windows"]:
                    self.execute(conn, """
                        INSERT INTO planting_windows VALUES (?, ?, ?, ?, ?, ?)
                    """, (crop["id"], w["method"], w["start_slot"], w["end_slot"],
                          w["days_to_harvest_min"], w["days_to_harvest_max"]))

        return len(crops)

    def crops(self):
        # Read crops and windows in a single statement so concurrent refreshes
        # cannot produce a mixture of old and new rows.
        with self.connect() as conn:
            crops = {}
            for row in conn.execute("""
                SELECT c.id, c.name, c.spacing_inches_min, c.spacing_inches_max,
                       w.method, w.start_slot, w.end_slot,
                       w.days_to_harvest_min, w.days_to_harvest_max
                FROM crops c
                LEFT JOIN planting_windows w ON w.crop_id = c.id
                ORDER BY c.name, c.id, w.start_slot, w.method
            """):
                crop = crops.setdefault(row["id"], {
                    "id": row["id"], "name": row["name"],
                    "spacing_inches_min": row["spacing_inches_min"],
                    "spacing_inches_max": row["spacing_inches_max"],
                    "planting_windows": [],
                })
                if row["method"] is not None:
                    crop["planting_windows"].append({
                        key: row[key] for key in (
                            "method", "start_slot", "end_slot",
                            "days_to_harvest_min", "days_to_harvest_max",
                        )
                    })
        return list(crops.values())
