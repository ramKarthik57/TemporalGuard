# TemporalGuard — Dependency Plan

## 1. Principles of Dependency Management
1. **Minimalist & Auditable**: Every third-party library must serve a strictly justified mathematical, validation, or orchestration purpose.
2. **Deterministic & Pinned**: Exact versions must be recorded in `pyproject.toml` and lock files to guarantee reproducible execution across independent research laboratories.
3. **Pure-Python Offline Core**: The core verification engine (`src/temporalguard/semantics`, `src/temporalguard/transitions`, `src/temporalguard/verification`, `src/temporalguard/planning`) has zero CNI, kernel, or daemon dependencies.
4. **Zero Global Mutation**: Dependencies will be managed within a local `.venv` inside `c:\Users\Ram\Desktop\TemporalGuard\.venv`.

---

## 2. Core Dependencies Specification

| Dependency | Target Version | Justification & Architectural Role | License |
|---|---|---|---|
| `pydantic` | `>=2.10.0,<3.0.0` | Strict schema validation, immutability (`frozen=True`), and typing for Kubernetes manifests and invariant definitions. | MIT |
| `pyyaml` | `>=6.0.0,<7.0.0` | Safe YAML deserialization (`yaml.safe_load`) with explicit resource-tag protection. | MIT |
| `networkx` | `>=3.4.0,<4.0.0` | Graph representation for state-space transition graphs, dependency cones, and cycle provisos. | BSD-3-Clause |
| `z3-solver` | `>=4.13.0,<6.0.0` | SMT constraint solving for conservative connectivity bound refinement and fallback verification. | MIT |
| `typer` | `>=0.15.0,<1.0.0` | Deterministic, typed command-line interface with subcommands, structured error reporting, and exit code control. | MIT |
| `rich` | `>=13.9.0,<14.0.0` | Terminal formatting, structured tables, and verification summary presentation. | MIT |

---

## 3. Testing & Property-Based Validation Dependencies

| Dependency | Target Version | Justification & Architectural Role | License |
|---|---|---|---|
| `pytest` | `>=8.3.0,<10.0.0` | Unit, integration, regression, and differential testing framework. | MIT |
| `pytest-cov` | `>=6.0.0,<7.0.0` | Line and branch coverage reporting across semantic and verification modules. | MIT |
| `hypothesis` | `>=6.120.0,<7.0.0` | Property-based fuzzing and invariant testing (monotonicity, canonicalization, order-independence). | MPL-2.0 |

---

## 4. Benchmark & Data Science Dependencies

| Dependency | Target Version | Justification & Architectural Role | License |
|---|---|---|---|
| `pandas` | `>=2.2.0,<3.0.0` | Benchmark metrics structuring, statistical aggregation, and ablation analysis. | BSD-3-Clause |
| `numpy` | `>=2.0.0,<3.0.0` | Numerical calculations, statistical confidence intervals, and matrix operations. | BSD-3-Clause |
| `matplotlib` | `>=3.9.0,<4.0.0` | Publication-ready figure generation (SVG/PDF/PNG) for ICICC 2027 paper support. | PSF |

---

## 5. Development Quality & Linting Dependencies

| Dependency | Target Version | Justification & Architectural Role | License |
|---|---|---|---|
| `ruff` | `>=0.9.0` | Ultra-fast linter and code formatter ensuring PEP 8 and static security hygiene. | MIT |
| `mypy` | `>=1.14.0` | Strict static type checking (`strict = true`) to prevent runtime type errors in state-space models. | MIT |

---

## 6. Optional Laboratory Dependencies (Stage 8, Approval-Gated)

| Tool | Deployment Target | Role |
|---|---|---|
| `kind` | WSL2 Ubuntu `/usr/local/bin/kind` | Provisioning local multi-node test clusters. |
| `kubectl` | WSL2 Ubuntu `/usr/local/bin/kubectl` | Kubernetes API interaction and resource application. |
| `cilium-cli` | WSL2 Ubuntu `/usr/local/bin/cilium` | Cilium installation, status inspection, and eBPF datapath diagnostics. |
