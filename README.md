# TemporalGuard

**Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes**  
Target Conference: ICICC 2027 (*Innovative Communication Networks and Security*)

---

## Overview

TemporalGuard is a formal verification and robust update-planning research system for detecting transient connectivity and isolation violations that arise during asynchronous Kubernetes `NetworkPolicy` rollouts.

### What TemporalGuard Establishes (and What It Does Not)
- **Establishes**: Exact and ICEP-pruned safety verification (`SAFE_WITHIN_MODEL`, `UNSAFE_WITHIN_MODEL`, `UNKNOWN`) over finite asynchronous endpoint-view transition models (`M0`, `M1`, `M2`, `M4`) for the supported Layer 4 TCP `networking.k8s.io/v1` subset, plus fixed-order barrier-minimal planning (`BMRUP`).
- **Does Not Establish**: Universal real-world Kubernetes/Cilium safety, absence of sub-sampling exposure windows in live clusters, or support for `ipBlock`, named ports, `endPort`, UDP/SCTP, or dynamic pod churn.

## Installation (Python 3.11+, validated on 3.14.7)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[test]"
```

## Quick Start (Verified CLI Commands)

```bash
# Validate a NetworkPolicy manifest
temporalguard validate scenarios/s31/initial.yaml

# Normalize and inspect a policy
temporalguard normalize scenarios/s31/initial.yaml

# Verify S31 under asynchronous Model M2 with Joint ICEP
temporalguard verify --scenario scenarios/s31 --model m2 --algorithm env-joint --output s31_report.json

# Run the CPU-only automated test suite
python -m pytest -ra
```

## Main Experiments & Dashboard Reproduction

```bash
# Reproduce the frozen C6 CPU main campaign (E0-E12)
python -m experiments.runners.run_main_campaign
python -m experiments.runners.postprocess_main

# Launch the local offline research dashboard (localhost-only)
streamlit run src/temporalguard/dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

## Supported Verification-Model Compatibility Matrix

| Model | `TG-EXACT` | `TG-ENV-BASIC` / `TG-ENV-JOINT` | `TG-POR` / `TG-IPOR` / `TG-HYBRID` | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `M0_ATOMIC` | Supported | Supported (fixed in S12-R2) | Supported | Atomic initial $\to$ target transition |
| `M1_SEQUENTIAL` | Supported | Supported | Supported | Converged sequential operations |
| `M2_ASYNCHRONOUS` | Supported | Supported | Supported | Principal asynchronous endpoint-view model |
| `M4_BARRIER` | Supported (via `ExactPlanValidator`) | Domain builder supported | Experimental | Synchronized batch execution |

## Release Archive Extraction & Laboratory Restrictions
- **Archive Extraction**: The three release archives (`TemporalGuard_Core_Artifact.zip`, `TemporalGuard_Experimental_Evidence.zip`, `TemporalGuard_Paper_Support.zip`) **must be extracted into a common project root directory** so relative paths to `src/`, `experiments/`, `reports/`, and `paper_support/` resolve consistently.
- **Laboratory Safety**: Live Kubernetes mutations remain disabled unless `ContextGuard` validates an authorized local laboratory context; `ContextGuard` checks kubeconfig existence and context name, not remote cluster UUID identity.

## Documentation & Research Artifacts
- Final Factsheet: `reports/final/research_factsheet.md`
- S12-R Final Review: `reports/milestones/s12_r_final_acceptance_review.md`
- Proof Package: `paper_support/theory/theorems_and_proofs.md`
- Threats to Validity: `research/threats_to_validity.md`
- Limitations: `research/limitations.md`
