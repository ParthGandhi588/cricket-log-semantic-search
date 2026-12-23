from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from rest_framework.test import APIClient


class SearchAPITests(SimpleTestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_endpoint(self):
        resp = self.client.get("/api/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "healthy")
        self.assertIn("X-Request-ID", resp.headers)
        self.assertIn("X-Latency-Ms", resp.headers)

    def test_search_endpoint_returns_top_k(self):
        resp = self.client.post(
            "/api/search/",
            {"query": "Player hit a six in over 35", "top_k": 3},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["count"], 3)
        self.assertEqual(len(data["results"]), 3)
        self.assertIn("score", data["results"][0])
        self.assertIn("commentary", data["results"][0])

    def test_search_endpoint_with_filter(self):
        resp = self.client.post(
            "/api/search/",
            {"query": "wicket taken", "top_k": 2, "filters": {"team": "Team C"}},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        for item in resp.json()["results"]:
            self.assertEqual(item["team"], "Team C")

    def test_search_rejects_invalid_filter(self):
        resp = self.client.post(
            "/api/search/",
            {"query": "six hit", "filters": {"unknown_field": "x"}},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_metrics_endpoint(self):
        self.client.get("/api/health/")
        resp = self.client.get("/api/metrics/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(data["total_requests"], 1)
        self.assertIn("/api/health/", data["endpoints"])

    @patch("search.rag.requests.post")
    def test_rag_chat_endpoint(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = {"message": {"content": "Player 6 hit a six in over 48."}}
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        resp = self.client.post(
            "/api/chat/",
            {"question": "Who hit a six?", "top_k": 2},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["answer"], "Player 6 hit a six in over 48.")
        self.assertEqual(len(data["sources"]), 2)
        self.assertIn("llm", data["timings_ms"])
