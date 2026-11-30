from __future__ import annotations
import subprocess
import sys
import json
from pathlib import Path


def test_cli_validate_success():
    res = subprocess.run(
        [sys.executable, "src/temporalguard/cli.py", "validate", "scenarios/s01/initial.yaml"],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert "SUCCESS: Manifest valid" in res.stdout


def test_cli_verify_s01_unsafe():
    output_json = Path("reports/verification/cli_test_s01.json")
    res = subprocess.run(
        [
            sys.executable,
            "src/temporalguard/cli.py",
            "verify",
            "--scenario",
            "scenarios/s01",
            "--model",
            "m1",
            "--output",
            str(output_json),
        ],
        capture_output=True,
        text=True,
    )
    # Return code 3 indicates UNSAFE_WITHIN_MODEL detected
    assert res.returncode == 3
    assert output_json.exists()
    data = json.loads(output_json.read_text(encoding="utf-8"))
    assert data["status"] == "UNSAFE_WITHIN_MODEL"
    assert data["counterexample"]["invariant_id"] == "SEC-001"
