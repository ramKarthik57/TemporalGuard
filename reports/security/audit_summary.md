# Stage 10P Security & Dependency Audit Summary

**Project:** TemporalGuard  
**Date:** 2026-12-01  
**Audit Scope:** `src/temporalguard/`, `scripts/`, `scenarios/`, `reports/`, `docs/`

---

## 1. Static Application Security Testing (Bandit v1.9.4)
- **Command**: `python -m bandit -r src/temporalguard -f json -o reports/security/bandit_report.json`
- **Lines Scanned**: 5,250
- **Findings**:
  - **HIGH**: 0
  - **MEDIUM**: 0
  - **LOW**: 1 (`B404`: `import subprocess` in `src/temporalguard/laboratory/context_guard.py:3`, unused at runtime).

## 2. Credential & Secret Redaction Scan
- **Scope**: All `.py`, `.yaml`, `.yml`, `.sh`, `.md`, `.csv`, `.json` files in workspace (excluding `.venv` / `.git`).
- **Findings**: **0** hardcoded passwords, API tokens, or private keys.

## 3. Input Validation & Parsing Safety
- **YAML Parsing**: Zero calls to unsafe `yaml.load(...)`; all manifests parsed exclusively via `yaml.safe_load(...)`.
- **Unsupported Feature Rejection**: `FeatureDetector.inspect_document` rejects non-NetworkPolicy kinds, `ipBlock`, named ports, `endPort`, and SCTP.
- **Resource Exhaustion Bounds**: All verifiers (`ExactVerifier`, `EnvelopePruningVerifier`, `PartialOrderVerifier`, `HybridVerifier`) enforce positive `timeout_seconds`, non-negative `max_states`, and non-negative `max_transitions`, returning `UNKNOWN` or `INVALID_INPUT` rather than hanging or falsely claiming `SAFE`.

## 4. Infrastructure & Dashboard Isolation
- **Kubeconfig & Context Containment**: `ContextGuard` strictly validates kubeconfig existence, expected context (`kind-temporalguard-lab`), and allowed namespaces (`temporalguard-lab`, `default`, `kube-system`, `cilium-test`, `tg-*`), rejecting unauthorized clusters/namespaces with `SecurityContextViolation`.
- **Dashboard Network Binding**: Streamlit research console binds strictly to `127.0.0.1` (localhost-only) and loads local static evidence without executing shell commands from user inputs.

## 5. Dependency Audit
- **Direct Runtime Dependency**: `PyYAML==6.0.3` (`pyyaml>=6.0`).
- **Reporting / UI Optional Dependencies**: `streamlit==1.67.0`, `matplotlib==3.11.2`, `plotly==7.2.0`, `pandas==3.1.0`, `networkx==3.7`.
- **Test / Verification Tooling**: `pytest==9.2.0`, `pytest-cov==7.1.0`, `hypothesis==6.170.14`, `bandit==1.9.4`.
- **Note**: Offline `pip-audit` vulnerability database query was not run against an external NVD feed in this isolated audit; dependency versions are pinned in `reports/security/dependency_inventory.json`.
