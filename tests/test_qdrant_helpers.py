import unittest

from ingestion.index_qdrant import build_embedding_text, event_id_to_uuid


class TestQdrantIndexingHelpers(unittest.TestCase):
    def test_build_embedding_text_omits_none_fields(self):
        doc = {
            "event_id": "abc123",
            "match": "MATCH001",
            "team": "Team A",
            "player": "Player 1",
            "role": None,
            "event": "six hit",
            "runs": 6,
            "over": 10,
            "status": "verified",
            "venue": None,
            "weather": "overcast",
            "commentary": "Player 1 hit a six.",
        }
        text = build_embedding_text(doc)
        self.assertNotIn("None", text)
        self.assertNotIn("Venue:", text)
        self.assertIn("Weather: overcast", text)
        self.assertIn("Commentary: Player 1 hit a six.", text)

    def test_event_id_to_uuid_is_deterministic(self):
        self.assertEqual(event_id_to_uuid("fe0a4d8f1f82351d"), event_id_to_uuid("fe0a4d8f1f82351d"))
        self.assertNotEqual(event_id_to_uuid("fe0a4d8f1f82351d"), event_id_to_uuid("0000000000000000"))


if __name__ == "__main__":
    unittest.main()
