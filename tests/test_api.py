import unittest
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from app.main import create_app


class APIContractTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app("demo"))

    def test_synthetic_provenance_and_source_timestamp(self):
        data = self.client.get("/api/incidents").json()
        self.assertEqual(data["meta"]["mode"], "demo")
        self.assertIn("Synthetic", data["meta"]["source"])
        fetched = datetime.fromisoformat(data["meta"]["fetched_at"])
        self.assertEqual(data["meta"]["stale"], (datetime.now(timezone.utc)-fetched).total_seconds() > 600)
        self.assertTrue(all(i["source_updated_at"] is None for i in data["items"]))

    def test_combined_filters_and_filtered_summary_agree(self):
        query = {"road": "us-101", "type": "construction", "severity": "minor"}
        data = self.client.get("/api/incidents", params=query).json()
        summary = self.client.get("/api/summary", params=query).json()
        self.assertEqual(data["total"], 2)
        self.assertEqual(summary["total"], data["total"])
        self.assertEqual(summary["by_type"], {"construction": 2})
        self.assertEqual(summary["meta"]["snapshot_id"], data["meta"]["snapshot_id"])

    def test_pagination_preserves_total_and_stable_order(self):
        all_items = self.client.get("/api/incidents").json()
        page = self.client.get("/api/incidents?limit=2&offset=2").json()
        self.assertEqual(page["items"], all_items["items"][2:4])
        self.assertEqual(page["total"], all_items["total"])
        self.assertEqual(self.client.get("/api/incidents?offset=999").json()["items"], [])

    def test_invalid_filters_and_pagination(self):
        for query in ["limit=0", "limit=201", "offset=-1", "type=invalid", "severity=critical", "road=" + "x" * 81]:
            with self.subTest(query=query):
                self.assertEqual(self.client.get("/api/incidents?" + query).status_code, 422)

    def test_detail_and_empty_results(self):
        self.assertEqual(self.client.get("/api/incidents/demo-001").json()["item"]["road"], "I-80")
        self.assertEqual(self.client.get("/api/incidents/not-found").status_code, 404)
        self.assertEqual(self.client.get("/api/summary?road=no-match").json()["total"], 0)

    def test_unimplemented_live_mode_never_serves_fixtures(self):
        live = TestClient(create_app("live"))
        self.assertEqual(live.get("/healthz").status_code, 200)
        for path in ["/readyz", "/api/incidents", "/api/summary", "/api/incidents/demo-001"]:
            self.assertEqual(live.get(path).status_code, 503)

    def test_geographic_filter_and_road_summary(self):
        data = self.client.get('/api/incidents?bbox=-122.5,37.7,-122.3,37.82').json()
        self.assertEqual(data['total'], 1)
        self.assertEqual(data['items'][0]['road'], 'US-101')
        summary = self.client.get('/api/summary?road=US-101').json()
        self.assertEqual(summary['by_road'], {'US-101': 2})
        for value in ['nan,0,1,1', '1,1,0,0', '1,2,3', '-181,0,1,1']:
            self.assertEqual(self.client.get('/api/incidents', params={'bbox': value}).status_code, 422)

    def test_instance_identity_and_security_headers(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"HOSTNAME": "traffic-api-test", "APP_VERSION": "test-version"}):
            response = self.client.get("/api/summary")
        self.assertEqual(response.headers["x-traffic-pod"], "traffic-api-test")
        self.assertEqual(response.headers["x-traffic-version"], "test-version")
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")

    def test_frontend_and_health_available(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertIn("Bay Area Traffic", self.client.get("/").text)
        self.assertEqual(self.client.get("/readyz").json()["database_connected"], False)

    def test_metrics_use_route_template_without_incident_ids(self):
        self.client.get("/api/incidents/missing-public-id")
        self.client.get("/api/incidents")
        metrics = self.client.get("/metrics")
        self.assertEqual(metrics.status_code, 200)
        self.assertIn('route="/api/incidents/{incident_id}"', metrics.text)
        self.assertNotIn("missing-public-id", metrics.text)
        self.assertIn("traffic_snapshot_age_seconds", metrics.text)


if __name__ == "__main__":
    unittest.main()
