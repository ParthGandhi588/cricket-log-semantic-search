import unittest
from datetime import datetime

from ingestion.parser import parse_log_line


class TestCricketLogParser(unittest.TestCase):
    def test_parse_line_with_missing_role(self):
        line = "[2025-09-22 00:23:24] Match:MATCH001 Team:Team B Player:Player 9 Event:LBW given Runs:5 Over:37 Status:pending review Commentary:Player 9 () performed LBW given, adding 5 runs in over 37."
        doc = parse_log_line(line, line_number=1)

        self.assertEqual(doc["timestamp"], datetime(2025, 9, 22, 0, 23, 24))
        self.assertEqual(doc["match"], "MATCH001")
        self.assertEqual(doc["team"], "Team B")
        self.assertEqual(doc["player"], "Player 9")
        self.assertIsNone(doc["role"])
        self.assertEqual(doc["event"], "LBW given")
        self.assertEqual(doc["runs"], 5)
        self.assertEqual(doc["over"], 37)
        self.assertEqual(doc["status"], "pending review")
        self.assertIsNone(doc["venue"])
        self.assertIsNone(doc["weather"])
        self.assertNotIn("()", doc["commentary"])

    def test_parse_line_with_venue_and_weather(self):
        line = "[2025-10-02 16:16:24] Match:MATCH001 Team:Team A Player:Player 2 Event:over completed Runs:3 Over:15 Status:verified Commentary:In over 15 at Stadium 2 (overcast), Player 2 was involved in over completed."
        doc = parse_log_line(line, line_number=11)

        self.assertEqual(doc["venue"], "Stadium 2")
        self.assertEqual(doc["weather"], "overcast")
        self.assertIsNone(doc["role"])

    def test_parse_line_with_missing_venue_and_weather(self):
        line = "[2025-09-28 16:24:24] Match:MATCH001 Team:Team A Player:Player 1 Event:no ball Runs:3 Over:2 Status:confirmed Commentary:In over 2 at (), Player 1 was involved in no ball."
        doc = parse_log_line(line, line_number=19)

        self.assertIsNone(doc["venue"])
        self.assertIsNone(doc["weather"])
        self.assertIsNone(doc["role"])

    def test_parse_line_with_role(self):
        line = "[2025-09-27 07:37:24] Match:MATCH001 Team:Team C Player:Player 7 Event:wicket taken Runs:1 Over:33 Status:verified Commentary:Unexpected wicket taken by Player 7 (all-rounder) altered the flow of the game."
        doc = parse_log_line(line, line_number=2)

        self.assertEqual(doc["role"], "all-rounder")

    def test_parse_invalid_line_raises(self):
        with self.assertRaises(ValueError):
            parse_log_line("invalid log line", line_number=99)


if __name__ == "__main__":
    unittest.main()
