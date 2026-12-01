import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_step(cmd: list[str], cwd: str | None = None) -> dict:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return {
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout[-400:] if proc.stdout else "",
        "stderr_tail": proc.stderr[-400:] if proc.stderr else "",
    }


def main():
    tmp_dir = Path(tempfile.mkdtemp(prefix="tg_clean_repro_"))
    venv_dir = tmp_dir / "venv"
    results = []
    try:
        # 1. Create fresh isolated venv
        results.append(run_step([sys.executable, "-m", "venv", str(venv_dir)]))
        py_bin = str(venv_dir / "Scripts" / "python.exe")
        cli_bin = str(venv_dir / "Scripts" / "temporalguard.exe")

        # 2. Install build & runtime deps, then editable package in isolated venv
        results.append(run_step([py_bin, "-m", "pip", "install", "setuptools", "wheel", "pyyaml", "pytest", "hypothesis"]))
        results.append(run_step([py_bin, "-m", "pip", "install", "--no-build-isolation", "--no-deps", "-e", "."]))

        # 3. CLI startup & validate
        results.append(run_step([cli_bin, "--help"]))
        results.append(run_step([cli_bin, "validate", "--scenario", "scenarios/s31"]))

        # 4. Exact & Joint verification via CLI
        out_s31 = tmp_dir / "s31_out.json"
        results.append(run_step([cli_bin, "verify", "--scenario", "scenarios/s31", "--model", "m2", "--algorithm", "env-joint", "--output", str(out_s31)]))

        # 5. Run core CPU-only unit & differential tests
        results.append(run_step([
            py_bin, "-m", "pytest",
            "tests/unit/test_semantics.py",
            "tests/unit/test_planning.py",
            "tests/unit/test_certificates_adversarial_tamper.py",
            "tests/differential/test_joint_envelope_exhaustive.py",
            "-q",
        ]))

        out_dir = Path("reports/reproducibility")
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "reproduction_log.json", "w", encoding="utf-8") as f:
            json.dump({"python_version": sys.version, "venv_path": str(venv_dir), "steps": results}, f, indent=2)

        for r in results:
            print(f"[{r['exit_code']}] {r['command']}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
