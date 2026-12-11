import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sqlite_path = str(Path(self.tmp.name) / "test.db")
        self.url = os.getenv("TEST_DATABASE_URL", "")
        self.db = Database(self.url, self.sqlite_path)
        self.db.refresh_catalog()
        self.client = TestClient(create_app(self.url, self.sqlite_path))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def test_health_and_reference(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/harvest-estimate", response.json()["paths"])
        self.assertEqual(self.client.get("/docs").status_code, 200)

    def test_portfolio_cors(self):
        origin = "https://libutcher.github.io"
        response = self.client.get("/crops/arugula", headers={"Origin": origin})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], origin)
        self.assertNotIn("access-control-allow-credentials", response.headers)

        denied = self.client.get("/crops/arugula", headers={"Origin": "https://unrelated.example"})
        self.assertNotIn("access-control-allow-origin", denied.headers)

        allowed = self.client.options("/calendar", headers={
            "Origin": origin, "Access-Control-Request-Method": "GET"
        })
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.headers["access-control-allow-origin"], origin)
        denied = self.client.options("/calendar", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST"
        })
        self.assertEqual(denied.status_code, 400)

    def test_service_overview(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["region"], "Central North Carolina")
        self.assertEqual(data["typical_hardiness_zones"], ["7b", "8a"])
        self.assertEqual(data["hardiness_zone_map_year"], 2023)
        self.assertEqual(data["hardiness_zone_source"], "https://planthardiness.ars.usda.gov/")
        self.assertNotEqual(data["source"], data["hardiness_zone_source"])
        self.assertEqual(data["docs"], "/docs")
        self.assertEqual(data["health"], "/health")

    def test_crop_catalog(self):
        response = self.client.get("/crops")
        self.assertEqual(response.status_code, 200)
        crops = response.json()
        self.assertEqual(len(crops), 11)
        self.assertEqual(len({c["id"] for c in crops}), 11)
        arugula = self.client.get("/crops/arugula").json()
        self.assertEqual(arugula["spacing_inches_min"], 6)
        self.assertEqual(arugula["planting_windows"][0]["start"], {"month": 2, "half": 1})
        self.assertEqual(arugula["planting_windows"][1]["end"], {"month": 9, "half": 2})
        self.assertEqual(self.client.get("/crops/not-a-crop").status_code, 404)

    def test_month_and_method_filters(self):
        crops = self.client.get("/crops", params={"month": 4, "method": "seed"}).json()
        ids = {crop["id"] for crop in crops}
        self.assertIn("sweet-corn", ids)
        self.assertNotIn("tomatoes", ids)
        self.assertNotIn("arugula", ids)
        entries = self.client.get("/calendar", params={"month": 4, "method": "transplant"}).json()
        self.assertTrue(entries)
        self.assertIn("tomatoes", {entry["crop_id"] for entry in entries})
        self.assertTrue(all(entry["window"]["method"] == "transplant" for entry in entries))
        self.assertEqual(self.client.get("/calendar?month=1").json(), [])
        self.assertEqual(self.client.get("/calendar?month=13").status_code, 422)
        self.assertEqual(self.client.get("/crops?month=13").status_code, 422)
        self.assertEqual(self.client.get("/crops?month=0").status_code, 422)
        self.assertEqual(self.client.get("/calendar?month=4&method=invalid").status_code, 422)
        self.assertEqual(self.client.get("/calendar").status_code, 422)

    def test_harvest_estimate(self):
        response = self.client.get("/harvest-estimate", params={
            "crop_id": "arugula", "planting_date": "2028-02-29", "method": "seed"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["earliest_harvest"], "2028-04-09")
        self.assertEqual(response.json()["latest_harvest"], "2028-04-19")

    def test_method_specific_harvest_days(self):
        def estimate(method):
            return self.client.get("/harvest-estimate", params={
                "crop_id": "cucumbers", "planting_date": "2027-04-15", "method": method
            }).json()
        self.assertEqual(estimate("seed")["earliest_harvest"], "2027-06-10")
        self.assertEqual(estimate("transplant")["earliest_harvest"], "2027-05-13")

    def test_date_boundary_and_errors(self):
        url = "/harvest-estimate?crop_id=tomatoes&method=transplant&planting_date="
        self.assertEqual(self.client.get(url + "2027-04-14").status_code, 422)
        self.assertEqual(self.client.get(url + "2027-04-15").status_code, 200)
        self.assertEqual(self.client.get(url + "2027-08-14").status_code, 200)
        self.assertEqual(self.client.get(url + "2027-08-15").status_code, 422)
        self.assertEqual(self.client.get(url + "2027-02-30").status_code, 422)
        self.assertEqual(self.client.get(
            "/harvest-estimate?crop_id=tomatoes&method=seed&planting_date=2027-04-15"
        ).status_code, 422)
        self.assertEqual(self.client.get(url.replace("tomatoes", "missing") + "2027-04-15").status_code, 404)

    def test_actionable_error_messages(self):
        cases = [
            ("/crops/not-a-crop", 404, "Crop not found. Use GET /crops to find a valid crop ID."),
            ("/harvest-estimate?crop_id=tomatoes&method=seed&planting_date=2027-04-15", 422,
             "The planting method is not recommended for this crop. Use GET /crops/{crop_id} to check its supported methods."),
            ("/harvest-estimate?crop_id=tomatoes&method=transplant&planting_date=2027-04-14", 422,
             "The planting date is outside the recommended windows for this crop and method. Use GET /crops/{crop_id} to check its planting windows."),
        ]
        for path, status, message in cases:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json(), {"detail": message})

    def test_harvest_overflow_error(self):
        with patch("app.main.timedelta", side_effect=OverflowError):
            response = self.client.get(
                "/harvest-estimate?crop_id=tomatoes&method=transplant&planting_date=2027-04-15"
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), {"detail":
            "The estimated harvest date falls outside the supported date range. Enter an earlier planting date."
        })

    def test_refresh_is_idempotent(self):
        before = self.client.get("/crops").json()
        self.db.refresh_catalog()
        self.assertEqual(self.client.get("/crops").json(), before)

    def test_restart_does_not_refresh_catalog(self):
        # Modify a source-managed row; only an explicit refresh should restore it.
        with self.db.connect() as conn:
            self.db.execute(conn, "UPDATE crops SET name = ? WHERE id = ?",
                            ("Changed name", "arugula"))
        try:
            with TestClient(create_app(self.url, self.sqlite_path)) as restarted:
                self.assertEqual(restarted.get("/crops/arugula").json()["name"], "Changed name")
        finally:
            self.db.refresh_catalog()
        self.assertEqual(self.client.get("/crops/arugula").json()["name"], "Arugula")

    def test_uninitialized_database_recovers_without_restart(self):
        path = str(Path(self.tmp.name) / "empty.db")
        # Use an isolated SQLite database even in the PostgreSQL test run.
        with TestClient(create_app("", path)) as client:
            self.assertFalse(Path(path).exists())
            self.assertEqual(client.get("/health").status_code, 503)
            self.assertEqual(client.get("/crops").status_code, 503)
            Database("", path).refresh_catalog()
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.get("/crops/arugula").status_code, 200)


if __name__ == "__main__":
    unittest.main()
