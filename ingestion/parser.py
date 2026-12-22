import hashlib
import re
from datetime import datetime
from typing import Any, Optional

LOG_LINE_PATTERN = re.compile(
    r"^\[(?P<timestamp>[^\]]+)\]\s+"
    r"Match:(?P<match>\S+)\s+"
    r"Team:(?P<team>.+?)\s+"
    r"Player:(?P<player>.+?)\s+"
    r"Event:(?P<event>.+?)\s+"
    r"Runs:(?P<runs>\d+)\s+"
    r"Over:(?P<over>\d+)\s+"
    r"Status:(?P<status>.+?)\s+"
    r"Commentary:(?P<commentary>.+)$"
)

ROLE_PATTERN = re.compile(r"Player \d+ \((?P<role>[^)]*)\)")
VENUE_WEATHER_PATTERN = re.compile(r"\bat\s+(?P<venue>[^(]*?)\s*\((?P<weather>[^)]*)\)")


def _clean_optional(value: Optional[str]) -> Optional[str]:
    """Return stripped string or None when empty."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


def _clean_commentary(raw_commentary: str) -> str:
    """Remove empty parenthesis artifacts like 'Player 9 ()' or 'at ()' for cleaner text."""
    text = re.sub(r"\s*\(\s*\)", "", raw_commentary)
    text = re.sub(r"\bat\s*,", ",", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text


def parse_log_line(line: str, line_number: Optional[int] = None) -> dict[str, Any]:
    """Parse a single raw cricket log line into a MongoDB-ready dictionary."""
    stripped = line.strip()
    match = LOG_LINE_PATTERN.match(stripped)
    if not match:
        raise ValueError(f"Line {line_number or '?'} does not match expected log format: {stripped[:80]}")

    data = match.groupdict()
    raw_commentary = data["commentary"].strip()

    role_match = ROLE_PATTERN.search(raw_commentary)
    role = _clean_optional(role_match.group("role")) if role_match else None

    vw_match = VENUE_WEATHER_PATTERN.search(raw_commentary)
    venue = _clean_optional(vw_match.group("venue")) if vw_match else None
    weather = _clean_optional(vw_match.group("weather")) if vw_match else None

    # Deterministic ID so re-running ingestion is idempotent and links MongoDB <-> Qdrant.
    line_hash = hashlib.sha256(f"{line_number}:{stripped}".encode("utf-8")).hexdigest()[:16]

    return {
        "event_id": line_hash,
        "line_number": line_number,
        "timestamp": datetime.strptime(data["timestamp"], "%Y-%m-%d %H:%M:%S"),
        "match": data["match"].strip(),
        "team": data["team"].strip(),
        "player": data["player"].strip(),
        "role": role,
        "event": data["event"].strip(),
        "runs": int(data["runs"]),
        "over": int(data["over"]),
        "status": data["status"].strip(),
        "venue": venue,
        "weather": weather,
        "commentary": _clean_commentary(raw_commentary),
        "raw_commentary": raw_commentary,
    }


def parse_log_file(filepath: str) -> list[dict[str, Any]]:
    """Parse all non-empty lines in a cricket log file."""
    documents: list[dict[str, Any]] = []
    with open(filepath, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, start=1):
            if line.strip():
                documents.append(parse_log_line(line, line_number=idx))
    return documents
