# TemporalGuard Reproduction Guide

**Supported Python Version:** Python 3.11+ (validated on Python 3.14.7)  
**Core Reproduction Requirement:** Zero Kubernetes/Docker dependencies required for all CPU-only modes.

---

## 1. Reproduction Modes

### `CORE_REPRODUCTION` (Fresh Isolated Environment)
```bash
python -m venv .venv_repro
.venv_repro\Scripts\activate
pip install --no-build-isolation --no-deps -e .
pip install pyyaml pytest hypothesis
temporalguard validate scenarios/s31/initial.yaml
temporalguard verify --scenario scenarios/s31 --model m2 --algorithm env-joint
pytest -ra
```

### `CPU_BENCHMARK_REPRODUCTION`
```bash
pytest tests/differential/test_large_differential_suite.py
pytest tests/differential/test_joint_envelope_exhaustive.py
pytest tests/differential/test_planner_validation_comprehensive.py
```

### `REPORT_REPRODUCTION`
Regenerates all publication figures from processed CSV evidence without modifying raw files:
```bash
python -c "from pathlib import Path; from temporalguard.reporting.evidence_loader import EvidenceLoader; from temporalguard.reporting.figure_exporter import FigureExporter; el=EvidenceLoader(Path('.')); fe=FigureExporter('experiments/figures'); fe.plot_conformance_summary(el.load_conformance_matrix()); fe.plot_probe_sampling_jitter(el.load_trial_summaries()); fe.plot_planner_runtime(el.load_planner_benchmarks())"
```

### `DASHBOARD_REPRODUCTION` (Localhost-Only)
```bash
streamlit run src/temporalguard/dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

### `LABORATORY_REPRODUCTION` (Optional, Requires Explicit Authorization & Kind/Cilium)
Bounded to `temporalguard-lab` (`LEGACY_VERSION_DEVELOPMENT_PILOT`, Kind v0.27.0, K8s v1.32.2, Cilium v1.17.0) using dedicated kubeconfig and `ContextGuard` enforcement.
