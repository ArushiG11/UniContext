import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Any

from app.utils.event_logger import EVENT_LOG_PATH


def read_events():
    if not EVENT_LOG_PATH.exists():
        return []

    events = []
    with EVENT_LOG_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                # skip bad line
                continue
    return events


def compute_stats() -> Dict[str, Any]:
    events = read_events()

    qa_events = [e for e in events if e.get("type") == "qa"]
    ingest_events = [e for e in events if e.get("type", "").startswith("ingest")]

    stats: Dict[str, Any] = {}

    # --- QA stats ---
    total_qa = len(qa_events)
    stats["qa_total"] = total_qa

    qa_per_course = Counter(e.get("course_id") for e in qa_events)
    stats["qa_per_course"] = qa_per_course

    guardrail_triggers = sum(1 for e in qa_events if e.get("guardrail_triggered"))
    stats["qa_guardrail_trigger_rate"] = (
        guardrail_triggers / total_qa if total_qa > 0 else 0.0
    )

    # average latency
    latencies = [e.get("latency_ms") for e in qa_events if e.get("latency_ms") is not None]
    stats["qa_avg_latency_ms"] = sum(latencies) / len(latencies) if latencies else None

    # average best distance
    distances = [e.get("best_distance") for e in qa_events if e.get("best_distance") is not None]
    stats["qa_avg_best_distance"] = sum(distances) / len(distances) if distances else None

    # --- Ingest stats ---
    total_ingests = len(ingest_events)
    stats["ingest_total"] = total_ingests

    ingests_per_course = Counter(e.get("course_id") for e in ingest_events)
    stats["ingest_per_course"] = ingests_per_course

    chunks_per_course = defaultdict(int)
    for e in ingest_events:
        chunks_per_course[e.get("course_id")] += e.get("inserted", 0)
    stats["chunks_per_course"] = chunks_per_course

    return stats
