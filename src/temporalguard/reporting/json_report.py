from __future__ import annotations
import json
from pathlib import Path
from temporalguard.models.result import VerificationResult


class JsonReportGenerator:
    """Generates machine-readable JSON verification reports."""

    @classmethod
    def to_json(cls, result: VerificationResult, indent: int = 2) -> str:
        return json.dumps(result.to_dict(), indent=indent)

    @classmethod
    def save_report(cls, result: VerificationResult, output_path: str | Path) -> None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(cls.to_json(result))
