"""Check that published JSON examples match the live response contract."""
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from datetime import date

from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app

DOCS = Path(__file__).resolve().parents[1] / "docs"


def seeded_app(url, path):
    Database(url, path).refresh_catalog()
    return create_app(url, path)


class ReferenceTests(unittest.TestCase):
    def test_documented_request_response_pairs(self):
        pairs = []
        for name in ("quickstart.md", "tutorial.md"):
            text = (DOCS / name).read_text(encoding="utf-8")
            pairs.extend(re.findall(
                r'curl( -i)? "\$BASE_URL([^"]+)"\s*```(?:(?!```).)*?```json\s+(.*?)\s+```',
                text, flags=re.DOTALL,
            ))
        self.assertEqual(len(pairs), 5)
        with tempfile.TemporaryDirectory() as directory, TestClient(seeded_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "reference.db")
        )) as client:
            for headers, path, example in pairs:
                with self.subTest(path=path):
                    response = client.get(path)
                    self.assertEqual(response.status_code, 422 if headers else 200)
                    self.assertEqual(response.json(), json.loads(example))

    def test_harvest_error_contract(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(seeded_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "schema.db")
        )) as client:
            schema = client.get("/openapi.json").json()
            models = schema["paths"]["/harvest-estimate"]["get"]["responses"]["422"][
                "content"]["application/json"]["schema"]["anyOf"]
            self.assertEqual({m["$ref"].split("/")[-1] for m in models},
                             {"Error", "ValidationErrorResponse"})

    def test_openapi_descriptions_and_examples(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(seeded_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "schema.db")
        )) as client:
            schema = client.get("/openapi.json").json()
            components = schema["components"]["schemas"]
            for path, ops in schema["paths"].items():
                for param in ops["get"].get("parameters", []):
                    with self.subTest(path=path, parameter=param["name"]):
                        self.assertTrue(param.get("description"))
                        self.assertTrue(param["schema"].get("examples"))
            for name, model in components.items():
                for field, prop in model.get("properties", {}).items():
                    with self.subTest(model=name, field=field):
                        referenced = components.get(prop.get("$ref", "").split("/")[-1], {})
                        self.assertTrue(prop.get("description") or referenced.get("description"))

            for path, name in [
                ("/crops/{crop_id}", "Crop"),
                ("/crops", "Crop"),
                ("/calendar", "CalendarEntry"),
                ("/harvest-estimate", "HarvestEstimate"),
            ]:
                params = {}
                actual_path = path
                for param in schema["paths"][path]["get"]["parameters"]:
                    value = param["schema"]["examples"][0]
                    if param["in"] == "path":
                        actual_path = actual_path.replace("{" + param["name"] + "}", str(value))
                    else:
                        params[param["name"]] = value
                with self.subTest(path=path):
                    response = client.get(actual_path, params=params)
                    self.assertEqual(response.status_code, 200)
                    actual = response.json()
                    for example in components[name]["examples"]:
                        if isinstance(actual, list):
                            self.assertIn(example, actual)
                        else:
                            self.assertEqual(example, actual)

            overview = client.get("/").json()
            for name, field in components["ServiceOverview"]["properties"].items():
                self.assertEqual(field["examples"][0], overview[name])
            self.assertEqual(components["Health"]["properties"]["status"]["examples"][0],
                             client.get("/health").json()["status"])

    def test_generated_reference_matches_openapi(self):
        from scripts.generate_reference import render_reference

        with tempfile.TemporaryDirectory() as directory, TestClient(seeded_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "schema.db")
        )) as client:
            self.assertEqual(
                (DOCS / "api.md").read_text(encoding="utf-8"),
                render_reference(client.get("/openapi.json").json()),
            )

    def test_tutorial_schedule_matches_api(self):
        text = (DOCS / "tutorial.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory, TestClient(seeded_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "schedule.db")
        )) as client:
            for crop_id in ("radishes", "summer-squash", "sweet-corn"):
                with self.subTest(crop_id=crop_id):
                    crop = client.get(f"/crops/{crop_id}").json()
                    response = client.get("/harvest-estimate", params={
                        "crop_id": crop_id, "planting_date": "2027-04-15", "method": "seed"
                    })
                    self.assertEqual(response.status_code, 200)
                    estimate = response.json()
                    start = date.fromisoformat(estimate["earliest_harvest"])
                    end = date.fromisoformat(estimate["latest_harvest"])
                    spacing = crop["spacing_inches_min"]
                    self.assertEqual(spacing, crop["spacing_inches_max"])
                    unit = "inch" if spacing == 1 else "inches"
                    harvest = f"{start:%B} {start.day}–{end.day}, {end.year}"
                    self.assertEqual(start.month, end.month)
                    self.assertIn(
                        f"| {crop['name']} | Direct sowing | {spacing} {unit} | April 15, 2027 | {harvest} |",
                        text,
                    )
