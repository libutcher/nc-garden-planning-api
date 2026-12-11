"""Check that published JSON examples match the live response contract."""
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

REFERENCE = Path(__file__).resolve().parents[1] / "docs" / "api.md"


class ReferenceTests(unittest.TestCase):
    def test_documented_request_response_pairs(self):
        text = REFERENCE.read_text(encoding="utf-8")
        pairs = re.findall(
            r'curl "\$BASE_URL([^"]+)"\n```\s+```json\s+(.*?)\s+```',
            text, flags=re.DOTALL,
        )
        self.assertEqual(len(pairs), 2)
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "reference.db")
        )) as client:
            for path, example in pairs:
                with self.subTest(path=path):
                    response = client.get(path)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json(), json.loads(example))

    def test_harvest_error_contract(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(
            os.getenv("TEST_DATABASE_URL", ""), str(Path(directory) / "schema.db")
        )) as client:
            schema = client.get("/openapi.json").json()
            models = schema["paths"]["/harvest-estimate"]["get"]["responses"]["422"][
                "content"]["application/json"]["schema"]["anyOf"]
            self.assertEqual({m["$ref"].split("/")[-1] for m in models},
                             {"Error", "ValidationErrorResponse"})

    def test_openapi_descriptions_and_examples(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(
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
