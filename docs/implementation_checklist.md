# TemporalGuard — Implementation Checklist & Deliverables Matrix

## 1. Acceptance Criteria Status Matrix

| ID | Acceptance Criterion | Target Stage | Verification Method | Status |
|---|---|---|---|---|
| **AC1** | Research Foundation & Literature Review | Stage 2 | Systematic literature survey & prior-art matrix | In Progress |
| **AC2** | Formal Mathematical Specification | Stage 3 | Mathematical documentation ($M_0..M_4, AG\ I$) | Pending |
| **AC3** | Semantic Engine & Edge-Case Coverage | Stage 5 | Differential & Kubernetes conformance tests | Pending |
| **AC4** | Reference Exhaustive Verification | Stage 5 | Exact search state verification & counterexample replay | Pending |
| **AC5** | Sound State-Space Reduction | Stage 6 | Differential testing against exhaustive oracle | Pending |
| **AC6** | Original Research Algorithm & Complexity | Stage 4, 6 | Formal proofs, pseudocode, asymptotic analysis | Pending |
| **AC7** | Robust Safe Update Planning | Stage 7 | Interleaving-robust plan synthesis & verification | Pending |
| **AC8** | Kubernetes & Cilium Laboratory | Stage 8 | Kind + Cilium eBPF probe observations (WSL2) | Gated (C4) |
| **AC9** | Rigorous Automated Test Suite | Stage 10 | Unit, property-based (Hypothesis), integration | Pending |
| **AC10**| Comprehensive Experimental Benchmarks | Stage 11 | Scalability, ablation (A0–A7), negative results | Pending |
| **AC11**| Technical & Reproducibility Documentation | Stage 12 | Makefile, scripts, environment locks | Pending |
| **AC12**| Evidence Integrity & Scientific Truthfulness | All Stages | Zero fabrication, verified ground truth | Enforced |

---

## 2. Deliverables Tracking (D01–D48)

- [ ] **D01**: Complete modular source code (`src/temporalguard/`)
- [x] **D02**: Environment inspection report (`docs/environment_report.md`)
- [x] **D03**: Dependency and installation plan (`docs/dependency_plan.md`)
- [ ] **D04**: Literature review (`research/literature_review.md`)
- [ ] **D05**: Verified academic references (`research/references.bib`)
- [ ] **D06**: Prior-art comparison matrix (`research/prior_art_matrix.csv`)
- [ ] **D07**: Research novelty assessment (`research/novelty_assessment.md`)
- [ ] **D08**: Threat model (`docs/threat_model.md`)
- [ ] **D09**: Supported-feature matrix (`docs/support_matrix.md`)
- [ ] **D10**: System architecture (`docs/architecture.md`)
- [ ] **D11**: Formal mathematical model (`research/formal_model.md`)
- [ ] **D12**: Research algorithm specification (`research/algorithm_specification.md`)
- [ ] **D13**: Algorithm pseudocode (`research/algorithm_specification.md`)
- [ ] **D14**: Correctness arguments and proof obligations (`research/correctness_arguments.md`)
- [ ] **D15**: Computational complexity analysis (`research/complexity_analysis.md`)
- [ ] **D16**: Kubernetes NetworkPolicy parser (`src/temporalguard/parser/`)
- [ ] **D17**: Effective connectivity engine (`src/temporalguard/semantics/`)
- [ ] **D18**: State-transition engine (`src/temporalguard/transitions/`)
- [ ] **D19**: Exhaustive reference verifier (`src/temporalguard/verification/exhaustive.py`)
- [ ] **D20**: Validated state-space reduction mechanism (`src/temporalguard/verification/partial_order.py`)
- [ ] **D21**: Invariant-guided verification mechanism (`src/temporalguard/verification/invariant_guided.py`)
- [ ] **D22**: Counterexample generator and replay (`src/temporalguard/verification/counterexample.py`)
- [ ] **D23**: Safe update planner (`src/temporalguard/planning/sequential_planner.py`)
- [ ] **D24**: Robust plan validator (`src/temporalguard/planning/robust_planner.py`)
- [ ] **D25**: Local Kubernetes integration (`src/temporalguard/laboratory/cluster_manager.py`)
- [ ] **D26**: Cilium observation adapter (`src/temporalguard/laboratory/cilium_adapter.py`)
- [ ] **D27**: Controlled connectivity probe system (`src/temporalguard/laboratory/probe_manager.py`)
- [ ] **D28**: Automated test suite (`tests/`)
- [ ] **D29**: Test execution reports (`reports/tests/`)
- [ ] **D30**: Reproducible scenario corpus (`scenarios/`)
- [ ] **D31**: Seeded scenario generator (`experiments/generators/`)
- [ ] **D32**: Benchmark framework (`experiments/runners/`)
- [ ] **D33**: Raw experimental data (`experiments/raw/`)
- [ ] **D34**: Baseline comparison (`experiments/analysis/`)
- [ ] **D35**: Ablation study (`experiments/analysis/ablation.py`)
- [ ] **D36**: Scalability evaluation (`experiments/analysis/scalability.py`)
- [ ] **D37**: Correctness evaluation (`experiments/analysis/correctness.py`)
- [ ] **D38**: Publication-quality charts (`experiments/figures/`)
- [ ] **D39**: Verified experimental tables (`experiments/tables/`)
- [ ] **D40**: Command-line interface (`src/temporalguard/cli.py`)
- [ ] **D41**: Verification report generator (`src/temporalguard/reporting/`)
- [ ] **D42**: Optional research dashboard (`frontend/` or interactive reporter)
- [ ] **D43**: Technical documentation (`docs/usage.md`, `docs/installation.md`)
- [ ] **D44**: Reproducibility instructions (`docs/reproducibility.md`, `Makefile`)
- [ ] **D45**: Known limitations and unresolved issues (`research/limitations.md`)
- [ ] **D46**: Research-paper supporting package (`paper_support/`)
- [ ] **D47**: Architecture decision records (`docs/decisions/`)
- [ ] **D48**: Final acceptance-criteria report (`reports/final_research_audit.md`)
