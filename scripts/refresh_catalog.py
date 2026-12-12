"""Initialize or refresh the crop catalog independently of the API server."""
import argparse
import os

from app.db import Database


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-postgres", action="store_true",
                        help="Fail if DATABASE_URL is not set instead of using SQLite.")
    args = parser.parse_args()
    url = os.getenv("DATABASE_URL")
    if args.require_postgres and not url:
        parser.error("DATABASE_URL is required for the deployed catalog refresh")

    db = Database(url, os.getenv("SQLITE_PATH", "garden.db"))
    count = db.refresh_catalog()
    print(f"Refreshed {count} crops.")


if __name__ == "__main__":
    main()
