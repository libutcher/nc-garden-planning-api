"""Exercise the catalog job independently of the running API."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from app.db import DATA, Database


class CatalogJobTests(unittest.TestCase):
    def test_command_seeds_database_and_requires_url_in_production(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.db"
            env = {**os.environ, "DATABASE_URL": "", "SQLITE_PATH": str(path)}
            command = [sys.executable, "-m", "scripts.refresh_catalog"]
            missing_url = subprocess.run(command + ["--require-postgres"], env=env,
                                         capture_output=True, text=True)
            self.assertNotEqual(missing_url.returncode, 0)
            self.assertIn("DATABASE_URL is required", missing_url.stderr)
            self.assertFalse(path.exists())

            for _ in range(2):
                result = subprocess.run(command, env=env, check=True,
                                        capture_output=True, text=True)
                self.assertIn("Refreshed 11 crops.", result.stdout)
                self.assertEqual(len(Database("", str(path)).crops()), 11)

    @unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "PostgreSQL test database not configured")
    def test_postgres_command(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unused.db"
            url = os.environ["TEST_DATABASE_URL"]
            env = {**os.environ, "DATABASE_URL": url, "SQLITE_PATH": str(path)}
            result = subprocess.run(
                [sys.executable, "-m", "scripts.refresh_catalog", "--require-postgres"],
                env=env, check=True, capture_output=True, text=True,
            )
            self.assertIn("Refreshed 11 crops.", result.stdout)
            self.assertFalse(path.exists())
            self.assertEqual(len(Database(url, str(path)).crops()), 11)

    def test_failed_refresh_preserves_previous_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Database(os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "test.db"))
            db.refresh_catalog()
            before = db.crops()
            crops = json.loads(DATA.read_text(encoding="utf-8"))
            crops[0]["name"] = "Changed crop"
            crops[-1]["planting_windows"][0]["start_slot"] = 0
            invalid = Path(directory) / "invalid.json"
            invalid.write_text(json.dumps(crops), encoding="utf-8")
            with patch("app.db.DATA", invalid):
                with self.assertRaises(Exception):
                    db.refresh_catalog()
            self.assertEqual(db.crops(), before)
