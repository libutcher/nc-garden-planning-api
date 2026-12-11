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
