# TemporalGuard — Final Threats to Validity

**Project:** TemporalGuard | **Target:** ICICC 2027

---

## 1. Internal Validity
- **Shared Data Models**: `IndependentSemanticOracle` shares immutable dataclasses (`Pod`, `PolicyVersion`, `Flow`) with the primary engine, though its selector/rule evaluation logic is implemented independently.
- **Instrumentation Consistency**: Historical Stage 6 reported `29` vs `12` states on `S31` due to lazy vs eager invariant checking; Stage 11–12 froze eager successor checking uniformly across all verifiers.
- **ModelM0 Defect & Rerun**: An argument-type defect in `E1` (`run_e1_detection`) was fixed before `f69ab28`, and the entire `9,390`-run campaign was rerun cleanly.

## 2. Construct Validity
- **Modeled Connectivity vs TCP Execution**: `evaluate_connectivity` models L4 TCP admission semantics; real connections also depend on DNS, conntrack state, and kernel socket timeouts.
- **Traced Heap vs Process RSS**: Memory metrics in `E3` (`6.24 KB` vs `878.29 KB`) reflect Python `tracemalloc` peak heap allocations, not total OS process RSS (~35–151 MB).
- **Mathematical Barriers vs Revision Wait**: `M4` assumes global synchronous realization across all agents, whereas live `cilium-dbg policy wait` (`REVISION_WAIT_COMPLETED`, `1,020 ms`) only confirms local agent revision progression.

## 3. External Validity
- **Supported NetworkPolicy Subset**: Excludes `ipBlock`, named ports, `endPort`, UDP/SCTP, and dynamic pod churn.
- **Synthetic Workloads**: `E0`, `E2–E4`, `E7–E12` evaluate generated policy-transition structures; real production manifests may exhibit different selector overlap distributions.
- **Legacy Laboratory**: `temporalguard-lab` runs `Kind v0.27.0 / K8s v1.32.2 / Cilium v1.17.0` on a single WSL2 host (`LEGACY_VERSION_DEVELOPMENT_PILOT`) with 10 natural trials under low load.

## 4. Conclusion Validity
- **Targeted Challenge Class (`H_JOINT_ICEP_PRECISION`)**: The `970x` speedup of Joint ICEP over Basic ICEP is specific to configurations where policies conditionally select and permit; on general `A_SAFE` instances both variants achieve `1` state.
- **Negative Results**: Early-unsafe and POR-deferred unsafe instances exhibit slowdowns (`0.20x–0.82x`); these are preserved in `T10`.

## 5. Research Originality
- Established foundations (explicit-state model checking, abstract interpretation, Peled ample-set POR, DAG shortest-path DP) are explicitly separated from TemporalGuard's domain-specific contributions (asynchronous endpoint-view modeling, Joint ICEP bounds under additive semantics, zero-trust certificates, and ICEP-assisted BMRUP).
