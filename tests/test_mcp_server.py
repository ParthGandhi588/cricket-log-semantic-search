import unittest
from unittest.mock import Mock, patch

from mcp_server.server import ask_cricket_rag, check_api_health, search_cricket_logs


class TestMCPServerTools(unittest.TestCase):
    @patch("mcp_server.server.requests.get")
    def test_check_api_health(self, mock_get):
        mock_resp = Mock()
        mock_resp.json.return_value = {"status": "healthy"}
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        result = check_api_health()
        self.assertEqual(result["status"], "healthy")

    @patch("mcp_server.server.requests.post")
    def test_search_cricket_logs_with_filters(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = {"count": 1, "results": [{"team": "Team A"}]}
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        result = search_cricket_logs(query="six hit", top_k=3, team="Team A")
        self.assertEqual(result["count"], 1)
        sent_json = mock_post.call_args.kwargs["json"]
        self.assertEqual(sent_json["filters"], {"team": "Team A"})

    @patch("mcp_server.server.requests.post")
    def test_ask_cricket_rag(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = {"answer": "Player 9 had an LBW.", "sources": []}
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        result = ask_cricket_rag(question="Who got LBW?", top_k=4)
        self.assertIn("answer", result)


if __name__ == "__main__":
    unittest.main()
