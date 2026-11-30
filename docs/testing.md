# TemporalGuard — Testing Strategy & Automated Test Suite

## 1. Overview
TemporalGuard enforces a rigorous, multi-tiered testing strategy comprising unit tests, differential tests against independent oracles, property-based generative testing via Hypothesis, regression tests over challenge scenarios, and end-to-end integration tests.

---

## 2. Test Suite Architecture

| Test Suite | Directory | Scope & Purpose |
|---|---|---|
| **Unit Tests** | `tests/unit/` | Tests individual components: immutable data models, hashing, YAML parsing, feature detection, Kubernetes NetworkPolicy semantics (edge cases 1–18), and resource limits. |
| **Differential Tests** | `tests/differential/` | Cross-validates main semantic engine against `IndependentSemanticOracle` and compares connectivity envelope formulas against the Cartesian product oracle. |
| **Property-Based Tests** | `tests/property/` | Uses Hypothesis to fuzz invariants: order independence of additive rules, monotonicity of allow additions (Lemma 1), and bound containment (Theorem 1). |
| **Regression Tests** | `tests/regression/` | Validates known edge-case scenarios (S01–S30) and prevents regression of discovered defects. |
| **Integration Tests** | `tests/integration/` | End-to-end verification via the CLI (`temporalguard validate`, `verify`), verifying JSON reports and exit codes. |

---

## 3. Running the Test Suite
From the repository root:
```bash
# Execute entire test suite
.\.venv\Scripts\pytest.exe -v tests/

# Execute with JUnit XML report generation
.\.venv\Scripts\pytest.exe -v --junitxml=reports/tests/pytest_report.xml tests/
```
