# Checkpoint C6 Proposal: Main Conference Evaluation Campaign (Revised Stage 10)

**Project:** TemporalGuard  
**Research Title:** Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes  
**Target Conference:** ICICC 2027 (*Innovative Communication Networks and Security*)  
**Conservative Planning Deadline:** December 5, 2026  
**Status:** PENDING EXPLICIT USER AUTHORIZATION (Zero main experiments launched)

---

## 1. Executive Summary & Scope

Following Stage 10 pre-conference validation, all eligible verifier and planner algorithms (`TG-EXACT`, `TG-ENV-BASIC`, `TG-ENV-JOINT`, `TG-POR`, `TG-IPOR`, `TG-HYBRID`, `BMRUP`) achieved **100% verdict agreement (5,000/5,000 runs, 0 discrepancies)** across 1,000 unique synthetic scenarios and **100% fixed-order optimality agreement** on S51–S55.

This revised Checkpoint C6 proposal scopes a realistic, deadline-aware experimental campaign tailored to available laptop resources (15.4 GB RAM, 31.1 GB free disk, 7.6 GB WSL2 RAM).

---

## 2. Algorithm & Baseline Eligibility

### 2.1 Eligible Verification Algorithms & Baselines
- `B0`: Final-state-only verification (non-transition baseline).
- `B1`: Small exhaustive schedule enumeration (for small $n$).
- `B2`: `TG-EXACT` (Principal reference verifier).
- `B3`: `TG-ENV-BASIC` (Basic ICEP).
- `B4`: `TG-ENV-JOINT` (Joint ICEP — primary algorithmic contribution).
- `B5`: `TG-POR` (Established ample-set POR baseline).
- `B6`: `TG-IPOR` (Conservative invariant-sensitive POR).
- `B7`: `TG-HYBRID` (Joint ICEP + IPOR composition).

### 2.2 Eligible Planning Algorithms & Baselines
- `P0`: No intermediate barriers.
- `P1`: Barrier after every operation (note: single-op asynchronous races can still render `P1` unsafe under `M2`).
- `P2`: Exhaustive optimal fixed-order planning.
- `P4`–`P6`: `BMRUP` with Exact / Basic ICEP / Joint ICEP.

---

## 3. Prioritized Experiment Matrix

### Priority Tier A — Essential CPU-Only Evaluation (Mandatory for ICICC 2027)
| Exp ID | Focus | Workload Matrix | Repetitions | Est. CPU Time |
| :--- | :--- | :--- | :--- | :--- |
| **E0 / E8** | Semantic & Differential Correctness | 1,000 unique seeded scenarios + 1,000 semantic oracle cases | 1 (deterministic) | ~15 s |
| **E1** | Transient Violation Detection | Corpus S01–S70 (`M0/M1/M2`) | 3 | ~30 s |
| **E2 / E3** | State-Space Reduction & Runtime | $n \in \{2, 4, 6, 8, 10, 12\}$ ops; $w \in \{4, 8, 16, 32\}$ pods (paired across B2–B7) | 5 | ~12 min |
| **E4** | Robust Safe Update Planning | S31–S70 + 100 synthetic planning instances (`P0–P6`) | 5 | ~8 min |
| **E6 / E11** | Joint ICEP Ablation & Precision | Exhaustive 2,801 domain tuples + paired `B3` vs. `B4` ablation | 3 | ~4 min |
| **E7** | Practical Scalability | $n \in \{4, 8, 12, 16, 20\}$, $w \in \{8, 16, 32, 64, 128\}$ (with 60s timeout) | 3 | ~25 min |

*Note*: During Tier A CPU benchmarks, the Kind Kubernetes cluster will be paused or quiescent to prevent background CPU/memory interference.

### Priority Tier B — Operational Kubernetes/Cilium Validation (If Authorized)
- **E5**: Live Cluster Validation.
  - **Cluster Decision**: **Option B** (Export `temporalguard-lab` legacy reproduction bundle, tear down only `temporalguard-lab-*` containers while preserving `cg-*` ContainerGuard containers, and provision `temporalguard-lab-v2` with **Kind v0.33.0 / Kubernetes v1.36.4 / Cilium v1.20.5**).
  - Requires ~1.8 GB disk (within 31.1 GB free) and ~15 minutes setup.

### Priority Tier C — Extended Analysis (Resource Permitting)
- **E9 / E10 / E12**: Dependency density, invariant relevance, and worst-case negative results.

---

## 4. Resource Budget & Authorization Request

- **Total CPU-Only Runtime (Tier A + C)**: ~60–75 minutes.
- **Disk Footprint**: <2.5 GB (including Option B cluster images and raw JSON/CSV logs).
- **Explicit Authorization Requested**:
  1. Authorize **Tier A CPU-only main experiments (E0–E4, E6–E8, E11)** under the frozen protocol.
  2. Authorize **Option B** sequential replacement of `temporalguard-lab` with `temporalguard-lab-v2` (`Kind v0.33.0`, `K8s v1.36.4`, `Cilium v1.20.5`) for **Tier B (E5)**, or restrict C6 to **Option A** (CPU-only + historical legacy lab evidence).
