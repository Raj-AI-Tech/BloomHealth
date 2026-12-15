"""Model and intelligence evaluation helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def load_evaluation_summary(model_dir: Path) -> Dict[str, Any]:
    """Read the persisted ML evaluation report JSON, returning empty dict if absent."""
    report_path = model_dir / "evaluation_report.json"
    if not report_path.exists():
        return {}
    return json.loads(report_path.read_text(encoding="utf-8"))
