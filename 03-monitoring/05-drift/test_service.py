"""Integration tests for the monitoring API. Run after preparing bundle/ via: python -m unittest -q"""
import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

import app


class TestMonitoringService(unittest.TestCase):
    @patch("app.publish")
    def test_inference_metrics_and_drift_report(self, publish):
        client = TestClient(app.app)
        app.window.clear()
        for key in app.REQUIRED_COLUMNS:
            app.alarm.labels(key).set(-1)

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), app.identity)

        self.assertEqual(client.post("/predict", content=b"invalid").status_code, 400)
        self.assertEqual(client.get("/report").status_code, 409)

        for i in range(app.WINDOW_SIZE):
            data = io.BytesIO()
            Image.new("L", (32, 32), 200 + i % 10).save(data, "PNG")
            response = client.post("/predict", content=data.getvalue())
            self.assertEqual(response.status_code, 200)
            result = response.json()
            self.assertEqual(result["run_id"], app.model["run_id"])
            self.assertEqual(result["flagged"], result["score"] > app.model["threshold"])

        self.assertEqual(publish.call_count, app.WINDOW_SIZE)

        metrics_text = client.get("/metrics/").text
        self.assertIn("ad_requests_total", metrics_text)
        self.assertIn("ad_drift", metrics_text)

        report_resp = client.get("/report")
        self.assertEqual(report_resp.status_code, 200)
        self.assertIn("html", report_resp.text.lower())


if __name__ == "__main__":
    unittest.main()
