# TemporalGuard ICICC 2027 — Supplementary Scalability & Certificate Validation

## Environment & Dependencies
- Python 3.11+ (recorded on Python 3.14.7)
- Required package: `numpy` (plus standard library)

## Reproduction Command
Extract this archive preserving directory structure, then run from the extracted root:
```bash
PYTHONPATH=. python experiments/supplementary_icicc2027/run_supplementary.py
```

## Expected Output
- Writes `experiments/supplementary_icicc2027/supplementary_results.json`
- Executes 60 verification runs ($m \in \{2,3,4,5\}$, 5 Class H instances per $m$, 3 algorithms: `TG-EXACT`, `TG-ENV-BASIC`, `TG-ENV-JOINT`, 1,000-state budget)
- Validates all 20/20 `TG-ENV-JOINT` `SafetyCertificate` objects via `CertificateChecker.check_certificate`
