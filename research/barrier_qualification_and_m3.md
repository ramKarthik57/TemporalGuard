# Operational Synchronization Barrier Qualification & Model M3 Refinement Study

**Project:** TemporalGuard  
**Document ID:** TG-RESEARCH-BARRIER-M3  
**Target Submission:** ICICC 2027  
**Date:** 2026-11-30  

---

## 1. Operational Synchronization Barrier Qualification (Stage 8K)

In TemporalGuard's operational model $M_4$ (`M4-BARRIER`), the mathematical clearance precondition for barrier action $\text{WAIT\_SYNC}$ requires:
$$\mathbf{Q}_{pending} = \emptyset \quad \wedge \quad \forall p \in \text{Pods}, \; \mathbf{E}_{views}(p, k) = \mathbf{C}_{desired}(k)$$
In an actual Kubernetes cluster running Cilium, internal in-flight queues cannot be directly read from userspace. An operational synchronization adapter must therefore establish proxy observable evidence.

### 1.1 Qualification Analysis of the Revision-Wait Mechanism
In `scripts/run_planned_s31_trial.sh`, the operational adapter implemented:
1. `cilium-dbg policy get` to obtain the latest repository revision $\text{Rev}$.
2. `cilium-dbg policy wait <Rev>` across all cluster agents.

**Limitations & Potential Failure Modes**:
1. **Unrelated Revision Advancement**: Revision counters increment for any cluster policy change (e.g. Cilium internal host policies, namespace updates). Waiting on a polled revision does not cryptographically prove that the specific Kubernetes NetworkPolicy was ingested.
2. **Race Window Between Query and Apply**: If queried prematurely, the revision may reflect an earlier policy state.
3. **Endpoint Realization vs BPF Map Flush**: `policy wait` ensures endpoint regeneration has completed, but does not confirm that stale connection tracking entries (conntrack tables) have been invalidated.

### 1.2 Formal Barrier Status Classification
TemporalGuard defines the operational barrier hierarchy:
- `BARRIER_QUALIFIED_WITHIN_ASSUMPTIONS`: The policy revision was verified to match the specific Kubernetes resource generation across all nodes.
- `REVISION_WAIT_COMPLETED`: `cilium-dbg policy wait` successfully exited code 0 (The status achieved in `s31_planned_001` with duration **1,020 ms**).
- `BARRIER_EVIDENCE_INCOMPLETE`: Multi-agent realization could not be confirmed for all endpoints.
- `BARRIER_TIMEOUT`: Regeneration exceeded `--max-wait-time`.
- `BARRIER_FAILED`: Endpoint regeneration failed in agent daemonset.

---

## 2. Cilium-Informed Operational Model $M_3$ Refinement

Model $M_2$ is an unconstrained asynchronous product system: any endpoint can commit any pending event non-deterministically. Live cluster observations show that Cilium's architecture imposes stricter internal ordering.

### 2.1 Proposed Candidate Assumptions for Model $M_3$

| Assumption ID | Model $M_2$ Behavior | Proposed Model $M_3$ Behavior | Empirical & Source Evidence (Cilium v1.17) |
| :--- | :--- | :--- | :--- |
| **A-M3-01 (Agent Sequential Queue)** | Events across policies on the same endpoint commit out of order. | Events originating from the same node agent are processed sequentially in arrival order. | `pkg/k8s/watchers/watcher.go` workqueue maintains FIFO order per resource controller. |
| **A-M3-02 (Endpoint Snapshot Realization)** | Endpoints commit policy updates one policy identity at a time. | Endpoints regenerate against an immutable snapshot of the entire node policy repository. | `pkg/endpoint/bpf.go:regenerateBPF()` compiles BPF maps atomically from `PolicyRepository.GetSnapshot()`. |
| **A-M3-03 (Superseded Update Coalescing)** | Every queued event must produce a distinct datapath transition. | If a policy is replaced before regeneration completes, the older version is coalesced into the new revision. | Observed in S31 where overlapping rules never exposed default-allow. |

### 2.2 Formal Status
Because full formal proof of $M_3$ across all multi-node race conditions requires extensive kernel tracing under high CPU contention, $M_3$ is formally classified as **`M3_PROVISIONAL`**. Model $M_2$ remains the authoritative conservative verification oracle, ensuring that safety certificates proven under $M_2$ remain sound for all possible real-world schedules.
