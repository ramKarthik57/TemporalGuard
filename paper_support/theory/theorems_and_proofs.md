# TemporalGuard Mathematical Proof Package (Theorems T1–T10)

**Project:** TemporalGuard | **Target:** ICICC 2027

---

### Theorem T1 — Supported Policy Semantics
- **Statement**: Within the supported `networking.k8s.io/v1` TCP subset, `evaluate_connectivity(S_src, S_dst, f, p_src, p_dst, NS)` returns `True` iff `(NOT EgressIsolated(S_src, p_src) OR EgressPermitted(S_src, f)) AND (NOT IngressIsolated(S_dst, p_dst) OR IngressPermitted(S_dst, f))`.
- **Assumptions**: Fixed pod/namespace inventory; no `ipBlock`, `endPort`, or named ports.
- **Implementation**: `src/temporalguard/semantics/connectivity.py` (`egress.py`, `ingress.py`, `policy_rules.py`, `selectors.py`).
- **Evidence**: `1,000/1,000` independent oracle agreements (`E0`), `30/30` edge cases, `24/24` C01–C18 Cilium conformance probes.

### Theorem T2 — Future-Version Domain Containment
- **Statement**: For every reachable state $s$ in `ModelM2`, every descendant $t \in \text{Reach}(s)$, every endpoint $e$, and every policy identity $k$, $\text{EffectiveVersion}(t, e, k) \in \text{Domain}(s, e, k)$.
- **Proof Sketch**: `FutureVersionDomainBuilder.build_future_domains` takes the union of (1) current endpoint view version, (2) all `PendingEvent` versions targeting $(e, k)$, and (3) all uncompleted `PolicyOperation` target versions for $k$. Since `ModelM2` only mutates `endpoint_views[e][k]` by committing a pending event or an uncompleted operation's future event, no other version can be realized.
- **Implementation**: `src/temporalguard/verification/version_domains.py`.
- **Evidence**: `28,224/28,224` exhaustive descendant checks across `196` states (`0` violations).

### Theorem T3 — Joint Directional Envelope Correctness
- **Statement**: Over any nonempty independent product domain $D = \prod_{k} D_{e,k}$ where $\text{Block}_k(v) = \text{Select}_k(v) \land \neg \text{Permit}_k(v)$:
  1. $\text{JointLower}(D) = \text{MustPermit}(D) \lor \neg \text{MayBlock}(D) \iff \forall \pi \in D, \text{DirAllowed}(\pi)$.
  2. $\text{Upper}(D) = \neg \text{MustSelect}(D) \lor \text{MayPermit}(D) \iff \exists \pi \in D, \text{DirAllowed}(\pi)$ (sound upper bound).
- **Proof**: $(\implies)$ If $\text{MustPermit}(D)$ holds, some $k^*$ permits in every $v \in D_{e,k^*}$, so $\text{DirAllowed}(\pi)$ is True. If $\neg\text{MayBlock}(D)$ holds, no $k$ has any $v \in D_{e,k}$ with $\text{Select}_k(v) \land \neg\text{Permit}_k(v)$; hence whenever any $k$ selects, it also permits, so $\text{DirAllowed}(\pi)$ is True. $(\impliedby)$ If both $\neg\text{MustPermit}(D)$ and $\text{MayBlock}(D)$ hold, for every $k$ choose $v_k \in D_{e,k}$ that fails to permit (and for some $k^*$ choose $v_{k^*}$ that selects and fails to permit); this profile $\pi \in D$ isolates without permitting.
- **Implementation**: `src/temporalguard/verification/connectivity_bounds.py`.
- **Evidence**: `2,801/2,801` exhaustive Boolean domain combinations (`0` discrepancies).

### Theorem T4 — Precision Dominance
- **Statement**: $\text{BasicLower}(D) = (\neg \text{MaySelect}(D) \lor \text{MustPermit}(D)) \implies \text{JointLower}(D)$.
- **Proof**: $\neg \text{MaySelect}(D) \implies \neg \text{MayBlock}(D)$ because $\text{Block}_k(v) \implies \text{Select}_k(v)$.
- **Evidence**: `2,801/2,801` combinations (`26` strict improvements where `JointLower = True` and `BasicLower = False`).

### Theorem T5 — End-to-End Connectivity Containment
- **Statement**: For all $t \in \text{Reach}(s)$, $\text{JointLower}_{\text{eg}} \land \text{JointLower}_{\text{in}} \implies \text{Allowed}(t, f) \implies \text{Upper}_{\text{eg}} \land \text{Upper}_{\text{in}}$.
- **Proof**: Follows from Theorems T2 and T3 since the actual tuple of endpoint versions at $t$ is an element of the product domain $D(s)$.

### Theorem T6 — Safe-Region Pruning
- **Statement**: If every forbidden invariant flow satisfies $\text{Upper}_{\text{eg}} \land \text{Upper}_{\text{in}} = \text{False}$ and every required invariant flow satisfies $\text{JointLower}_{\text{eg}} \land \text{JointLower}_{\text{in}} = \text{True}$, then no descendant $t \in \text{Reach}(s)$ violates any invariant.
- **Implementation**: `src/temporalguard/verification/envelope_pruning.py`.

### Theorem T7 — Integrated Verification Correctness
- **Statement**: Under eager successor checking and Theorem T6 pruning, `EnvelopePruningVerifier` returns `SAFE_WITHIN_MODEL` iff `ExactVerifier` returns `SAFE_WITHIN_MODEL` (for complete runs).
- **Evidence**: `6,000` differential runs (`E8`), `0` disagreements.

### Theorem T8 — POR / IPOR Correctness
- **Statement**: Under `ModelM2` DAG acyclicity (C3 satisfied), `DependencyAnalyzer` independence, C1 future-op guard (`has_future_dependent_op`), and conservative monitored-endpoint visibility (C2), `PartialOrderVerifier` preserves reachability of invariant-violating states.
- **Limitation**: `is_action_visible` uses coarse endpoint-level visibility; relies on `ModelM2` acyclicity.

### Theorem T9 — Robust Batch Composition (M4)
- **Statement**: Concatenating contiguous batches $B_1, \dots, B_m$ where each $B_k$ is universally safe from its converged prefix $C_{k-1}$ and terminates at converged $C_k$ yields a universally safe and complete `M4` plan.

### Theorem T10 — Fixed-Order Minimum-Barrier Optimality
- **Statement**: Given fixed operation sequence $\langle o_1, \dots, o_n \rangle$, the shortest path from $0$ to $n$ in the boundary DAG $G_{\text{BMRUP}}$ where $DP[j] = \min_{i < j, (i,j) \in E_{\text{valid}}} (DP[i] + 1)$ yields the exact minimum number of internal barriers $DP[n] - 1$ within the fixed-order global-barrier plan space.
- **Limitation**: Polynomial in $n$ only given batch-verification oracle calls (each batch check can be exponential in worst case); variable-order optimality is not claimed.
