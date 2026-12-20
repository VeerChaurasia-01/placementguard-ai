"""Persistent storage for eligibility check history and dashboard metrics."""

import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from config import settings
from core.schemas import EligibilityResult


def _ensure_ids(history: List[dict]) -> List[dict]:
    """Ensure every history entry has a stable unique ID without losing existing data."""
    changed = False
    for idx, item in enumerate(history):
        if not item.get("id"):
            ts = str(item.get("timestamp", "")).replace(" ", "").replace(":", "").replace("-", "")
            item["id"] = f"chk_{ts or idx}_{uuid.uuid4().hex[:6]}"
            changed = True
    if changed:
        settings.HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return history


def load_history() -> List[dict]:
    if not settings.HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(settings.HISTORY_FILE.read_text(encoding="utf-8"))
        return _ensure_ids(data) if isinstance(data, list) else []
    except Exception:
        return []


def get_history_entry(entry_id: str) -> Optional[dict]:
    for item in load_history():
        if item.get("id") == entry_id:
            return item
    return None


def append_history(result: EligibilityResult, evidence_notes: Dict[str, str] | None = None) -> dict:
    history = load_history()
    entry = {
        "id": f"chk_{uuid.uuid4().hex[:10]}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "result": result.model_dump(),
        "evidence_notes": evidence_notes or {},
    }
    history.insert(0, entry)
    history = history[:200]
    settings.HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return entry


def clear_history() -> None:
    if settings.HISTORY_FILE.exists():
        settings.HISTORY_FILE.unlink()


def compute_metrics(history: List[dict]) -> Dict[str, int]:
    total = len(history)
    eligible = 0
    ineligible = 0
    insufficient = 0
    for item in history:
        decision = item.get("result", {}).get("decision", "")
        if decision == "eligible":
            eligible += 1
        elif decision == "ineligible":
            ineligible += 1
        elif decision == "insufficient_info":
            insufficient += 1
    return {
        "total_checks": total,
        "eligible": eligible,
        "ineligible": ineligible,
        "insufficient_info": insufficient,
    }
