# TemporalGuard — User Guide & CLI Reference

## 1. CLI Commands Overview
TemporalGuard provides a streamlined research CLI implemented in `temporalguard.cli`.

### 1.1 Manifest Validation
Validates Kubernetes NetworkPolicy YAML manifests against Kubernetes v1 schemas and detects unsupported features:
```bash
python src/temporalguard/cli.py validate <path/to/manifest.yaml>
```

### 1.2 Manifest Normalization
Parses and prints the normalized canonical structure of a NetworkPolicy:
```bash
python src/temporalguard/cli.py normalize <path/to/manifest.yaml>
```

### 1.3 Scenario Verification
Executes temporal verification over a scenario containing `workloads.yaml`, `initial.yaml`, `updates.yaml`, and `invariants.yaml`:
```bash
python src/temporalguard/cli.py verify \
  --scenario scenarios/s01 \
  --model m1 \
  --timeout 60.0 \
  --output reports/verification/s01_result.json
```
- Supported models:
  - `m0`: Atomic baseline migration.
  - `m1`: Sequential API operations with immediate convergence.
  - `m2`: Asynchronous endpoint-view transition model.

### 1.4 Exit Codes
- `0`: `SAFE_WITHIN_MODEL`
- `2`: `INVALID_INPUT` or `UNSUPPORTED_FEATURE`
- `3`: `UNSAFE_WITHIN_MODEL` (violation detected with counterexample)
- `4`: `UNKNOWN` (resource limit or timeout exceeded)
- `1`: Unexpected execution error
