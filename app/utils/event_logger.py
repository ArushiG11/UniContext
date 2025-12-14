import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

LOG_DIR = Path("logs")
EVENT_LOG_PATH = LOG_DIR / "events.jsonl"

LOG_DIR.mkdir(parents=True, exist_ok=True)


def log_event(event: Dict[str, Any]) -> None:
    """
    Append a structured event as one JSON line.
    We always add timestamp and version fields.
    """
    event = dict(event)  # shallow copy
    if "timestamp" not in event:
        event["timestamp"] = datetime.now(timezone.utc).isoformat()
    if "version" not in event:
        event["version"] = 1

    with EVENT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
