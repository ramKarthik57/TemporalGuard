# TemporalGuard — Master Development Plan

## 1. Project Roadmap Overview
This document formalizes the phased research engineering roadmap for **TemporalGuard: Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes**, targeting the 10th International Conference on Innovative Computing and Communication (ICICC 2027).

```
Phase 1: Foundations & Scientific Framing (Stages 1–4)
  ├── S1: Environment Inspection & Dependency Planning [COMPLETE]
  ├── S2: Prior-Art Investigation & Literature Review [IN PROGRESS]
  ├── S3: Formal Architecture, Threat Model & Scope Specification
  └── S4: Mathematical Algorithm Specification & Complexity Analysis

Phase 2: Core Semantic Engine & Verification Baselines (Stages 5–6)
  ├── S5: Policy Semantic Engine & Reference Exhaustive Verifier (TG-EXACT)
  └── S6: State-Space Reduction Mechanisms (POR, Invariant-Guided, Envelopes)

Phase 3: Robust Planning & Laboratory Validation (Stages 7–8)
  ├── S7: Safe Update Sequence Synthesis & Barrier Planning
  └── S8: Local Kubernetes (Kind + Cilium) Integration & Observation Validation

Phase 4: Research Evaluation, Reporting & Paper Support (Stages 9–12)
  ├── S9: Visualization, Transition Graph Export & Reporting
  ├── S10: Comprehensive Testing (Unit, Property, Differential, Regression)
  ├── S11: Rigorous Benchmarks, Ablation Studies & Scalability Analysis
  └── S12: Research Paper Supporting Package & Final Scientific Audit
```

---

## 2. Stage-by-Stage Objectives & Gating Criteria

### Stage 1: Environment Inspection & Workspace Setup
- **Objective**: Audit hardware, software toolchains, operating systems, and agent permissions.
- **Deliverables**: `docs/environment_report.md`, `docs/dependency_plan.md`.
- **Exit Gate**: Environment constraints and boundaries confirmed; zero global host pollution.

### Stage 2: Research Investigation & Literature Review
- **Objective**: Conduct rigorous prior-art survey across Kubernetes policy verification (Kano, Verikube, NPV), consistent network updates (Reitblatt, Netsynth, AllSynth), and partial-order reduction (Flanagan & Godefroid).
- **Deliverables**: `research/literature_review.md`, `research/prior_art_matrix.csv`, `research/references.bib`, `research/novelty_assessment.md`, `research/search_log.md`.
- **Exit Gate**: Checkpoint C2 — Defensible scientific distinction established with explicit non-claims.

### Stage 3: Architecture & Formal Specification
- **Objective**: Formalize entities, directional isolation semantics, state-transition systems ($M_0, M_1, M_2, M_3, M_4$), and temporal security invariants ($AG\ I$).
- **Deliverables**: `research/formal_model.md`, `docs/threat_model.md`, `docs/scope.md`, `docs/support_matrix.md`, `docs/architecture.md`.
- **Exit Gate**: Mathematical state representation and transition relation approved (Checkpoint C3).

### Stage 4: Mathematical Algorithm Design
- **Objective**: Formulate the invariant-guided state-space reduction, conservative connectivity bounds (ICEP), and partial-order reduction (POR).
- **Deliverables**: `research/algorithm_specification.md`, `research/correctness_arguments.md`, `research/complexity_analysis.md`.
- **Exit Gate**: Proof obligations O1–O11 formally recorded with stated lemmas and boundaries.

### Stage 5: Core Semantic & Verification Engine
- **Objective**: Implement Kubernetes NetworkPolicy v1 parser, canonical normalizer, selector matcher, directional isolation evaluator, and reference exhaustive verifier (`TG-EXACT`).
- **Deliverables**: `src/temporalguard/models/`, `src/temporalguard/semantics/`, `src/temporalguard/parser/`, `src/temporalguard/verification/exhaustive.py`, unit test suite.
- **Exit Gate**: 100% agreement on upstream Kubernetes semantic conformance test cases.

### Stage 6: State-Space Reduction Mechanisms
- **Objective**: Implement canonical state caching, semantic action footprints, persistent/ample set POR (`TG-POR`), conservative connectivity envelopes (`TG-ENV`), invariant-guided dependency closure (`TG-IG`), and hybrid engine (`TG-HYBRID`).
- **Deliverables**: Verification engines, reduction certificates, differential testing harness.
- **Exit Gate**: Differential testing over thousands of generated cases shows 0 false positives and 0 false negatives against the exhaustive oracle.

### Stage 7: Safe Update Planning
- **Objective**: Synthesize robust deployment sequences with minimal synchronization barriers under asynchronous enforcement.
- **Deliverables**: `src/temporalguard/planning/sequential_planner.py`, `robust_planner.py`, `barrier_model.py`.
- **Exit Gate**: Robust plans guarantee safety under all interleavings; proper reporting when no safe plan exists.

### Stage 8: Kubernetes Laboratory Integration (Approval-Gated: Checkpoint C4)
- **Objective**: Multi-node Kind cluster in WSL2 with Cilium CNI. Execute update sequences, observe policy revisions, and correlate real eBPF datapath behavior with model predictions.
- **Deliverables**: Laboratory runner, probe manager, observation collector, model discrepancy report.
- **Exit Gate**: Empirical observation of transient violations or confirmation of synchronization barriers on Cilium.

### Stage 9: Reporting & Research Visualization
- **Objective**: Machine-readable JSON reports, transition graph export (DOT/SVG), and CLI commands.
- **Deliverables**: `src/temporalguard/reporting/`, CLI commands `verify`, `compare`, `plan`.

### Stage 10: Comprehensive Testing & Quality Assurance
- **Objective**: Unit, integration, property-based (Hypothesis), regression, and differential test execution.
- **Deliverables**: Automated test reports, coverage analysis (>90% target for core semantics/verification).

### Stage 11: Experimental Benchmarking & Ablation
- **Objective**: Scalability sweeps (operation count, pod count, dependency density), ablation matrices (A0–A7), runtime and memory profiling.
- **Deliverables**: Raw CSV/JSON benchmarks, processed tables, publication-ready figures.

### Stage 12: Research Paper Support & Final Audit
- **Objective**: Formal paper support package for ICICC 2027 and critical scientific audit.
- **Deliverables**: `paper_support/`, `reports/final_research_audit.md`.
