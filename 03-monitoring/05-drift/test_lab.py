"""Run after preparing bundle with python -m unittest -q."""
import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

import app


class TestLab(unittest.TestCase):
    @patch("app.publish")
    def test_window(self, publish):
        client = TestClient(app.app)
        app.window.clear()
        self.assertEqual(client.post("/predict", content=b"x").status_code, 400)
        self.assertEqual(client.get("/report").status_code, 409)
        for i in range(50):
            data = io.BytesIO()
            Image.new("L", (32, 32), 200 + i % 10).save(data, "PNG")
            result = client.post("/predict", content=data.getvalue()).json()
            self.assertEqual(result["run_id"], app.model["run_id"])
            self.assertEqual(result["flagged"], result["score"] > app.model["threshold"])
        self.assertEqual(publish.call_count, 50)
        self.assertIn("ad_drift", client.get("/metrics/").text)
        self.assertIn("html", client.get("/report").text.lower())
