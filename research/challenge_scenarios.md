# TemporalGuard — Mandatory Correctness Challenge Scenarios (S1–S15)

This document formalizes the 15 mandatory correctness challenge scenarios required by Section 8 of the Stage 3 directive. These scenarios mathematically define edge-case behaviors and establish expected verification outcomes against which all verification engines are rigorously evaluated.

---

### Scenario S01: Deletion of Last Isolating Policy Creates Transient Security Violation
- **Workloads**: Frontend ($p_{fe}$), Backend ($p_{be}$), Database ($p_{db}$).
- **Invariant**: Forbidden: $p_{fe} \to p_{db}$ (Port 5432).
- **Initial State**: $p_{db}$ isolated by policy $Pol_A$ (allowing only $p_{be}$). Initial state is safe.
- **Target State**: $p_{db}$ isolated by policy $Pol_B$ (allowing only $p_{be}$). Target state is safe.
- **Update Plan**: $Op_1 = DELETE(Pol_A)$, $Op_2 = CREATE(Pol_B)$.
- **Transition Behavior**: After $Op_1$, $p_{db}$ has zero active ingress policies ($Select_{ingress}(p_{db}) = \text{false}$). $p_{db}$ reverts to default-allow. $p_{fe} \to p_{db}$ becomes permitted.
- **Expected Verdict**: `UNSAFE_WITHIN_MODEL` (Transient violation detected at intermediate state $s_1$).
- **Relevant Obligation**: O1, O9.

---

### Scenario S02: Creation of First Isolating Policy Blocks Required Connectivity
- **Workloads**: Frontend ($p_{fe}$), Backend ($p_{be}$).
- **Invariant**: Required: $p_{fe} \to p_{be}$ (Port 8080).
- **Initial State**: No policies exist; $p_{be}$ is unisolated (default-allow). Invariant satisfied.
- **Target State**: Policy $Pol_{allow}$ isolates $p_{be}$ and permits $p_{fe}$ on 8080. Invariant satisfied.
- **Intermediate State**: Policy $Pol_{deny\_all}$ (isolates ingress, empty rules) is applied before $Pol_{allow}$.
- **Transition Behavior**: $Select_{ingress}(p_{be}) = \text{true}$ while $Permit_{ingress}(p_{be}) = \text{false}$. $p_{fe} \to p_{be}$ is blocked.
- **Expected Verdict**: `UNSAFE_WITHIN_MODEL` (Transient availability violation).
- **Relevant Obligation**: O1, O8.

---

### Scenario S03: Two Additive Policies Grant Overlapping Permissions
- **Workloads**: Client ($p_{cl}$), Service ($p_{svc}$).
- **Initial State**: $Pol_1$ allows $p_{cl} \to p_{svc}:80$. $Pol_2$ allows $p_{cl} \to p_{svc}:80$.
- **Operation**: $DELETE(Pol_1)$.
- **Transition Behavior**: In standard Kubernetes additive semantics, $Permit = RuleAllows(Pol_1) \lor RuleAllows(Pol_2)$. Removing $Pol_1$ leaves $Pol_2$ active.
- **Expected Verdict**: `SAFE_WITHIN_MODEL`; communication remains uninterrupted.
- **Relevant Obligation**: O1, Lemma 1.

---

### Scenario S04: Removing One Additive Policy Does Not Revoke Shared Permission
- **Workloads**: Admin ($p_{adm}$), Worker ($p_{wrk}$), Storage ($p_{st}$).
- **Initial State**: $Pol_A$ allows $p_{adm} \to p_{st}:443$; $Pol_B$ allows $p_{adm} \to p_{st}:443$ and $p_{wrk} \to p_{st}:443$.
- **Operation**: $DELETE(Pol_A)$.
- **Transition Behavior**: $p_{adm} \to p_{st}:443$ remains permitted through $Pol_B$.
- **Expected Verdict**: `SAFE_WITHIN_MODEL`.
- **Relevant Obligation**: O1, Lemma 1.

---

### Scenario S05: Adversarial Commuting Operations with Different Intermediate Invariant Outcomes
- **Workloads**: $p_1, p_2, p_3$.
- **Invariant**: Forbidden: $p_1 \to p_3$.
- **Initial State**: Safe. Target State: Safe.
- **Operations**: $Op_A$ (temporarily opens $p_1 \to p_3$), $Op_B$ (independent update on $p_2$).
- **Commutativity**: $Apply(Apply(s_0, A), B) = Apply(Apply(s_0, B), A) = s_{target}$.
- **Transition Behavior**: Schedule $A \to B$ visits intermediate state $s_A$ where $p_1 \to p_3$ is violated. Schedule $B \to A$ visits $s_B$ which is safe, then reaches $s_A'$ which is unsafe.
- **POR Challenge**: A naive POR algorithm using only final-state commutativity might mistakenly prune the search branch. Under IPOR condition C3 (Invariant Visibility), $Op_A$ modifies an invariant flow and is classified as **visible**, forcing full exploration.
- **Expected Verdict**: `UNSAFE_WITHIN_MODEL` (Counterexample discovered).
- **Relevant Obligation**: O5, O6.

---

### Scenario S06: Two States with Identical Connectivity but Different Pending Events
- **Setup**:
  - State $s_1$: Connectivity matrix $M$; Pending events: $[COMMIT(p_1, pol_{deny})]$.
  - State $s_2$: Connectivity matrix $M$; Pending events: $[COMMIT(p_2, pol_{allow})]$.
- **Canonicalization Challenge**: Merging $s_1$ and $s_2$ based on identical connectivity matrix $M$ is unsound.
- **Expected Behavior**: Structural state hashing preserves distinct identities $s_1 \not\equiv s_2$. Future transitions diverge.
- **Relevant Obligation**: O4.

---

### Scenario S07: Ingress and Egress Asynchronously Updated at Different Times
- **Workloads**: Client ($p_{cli}$), Server ($p_{srv}$).
- **Invariant**: Required: $p_{cli} \to p_{srv}:9000$.
- **Initial State**: No policies (both unisolated).
- **Target State**: Both endpoints isolated; $p_{cli}$ has egress rule to $p_{srv}:9000$; $p_{srv}$ has ingress rule from $p_{cli}:9000$.
- **Transition Behavior**: Under $M_2$, $p_{srv}$ commits its isolating ingress policy before $p_{cli}$ commits its egress policy. If $p_{cli}$ is simultaneously isolated without egress allow, egress is blocked.
- **Expected Verdict**: `UNSAFE_WITHIN_MODEL`.
- **Relevant Obligation**: O1, O2.

---

### Scenario S08: Independent Policy Updates Outside Invariant Workloads
- **Setup**: Invariant monitors $p_{db} \to p_{cache}$. Update operations modify policies on completely unrelated workloads $p_{web1}, p_{web2}$ in namespace `marketing`.
- **POR & ICEP Behavior**: Footprints do not intersect with invariant flows ($F_I$). ICEP computes constant envelope; IPOR groups independent transitions into singleton ample sets.
- **Expected Verdict**: `SAFE_WITHIN_MODEL` with exponential state-space reduction.
- **Relevant Obligation**: O6, O7, O8.

---

### Scenario S09: Abstraction Contains Possible but Unreachable Unsafe Configuration
- **Setup**: A conservative product-of-views model ($M_2$) allows an endpoint to lag indefinitely, creating an abstract unsafe state that cannot happen under serialized FIFO watch queues ($M_3$).
- **Expected Behavior**: In $M_2$, emitted as `UNSAFE_WITHIN_MODEL` (with flag `evidence_type: "abstract_overapproximation"`). In $M_3$, correctly recognized as unreachable.
- **Relevant Obligation**: O2, O3.

---

### Scenario S10: Inconclusive Connectivity Envelopes Fall Back to Explicit Exploration
- **Setup**: Policies heavily overlap; bounds return $MayAllow = \text{true}$ and $MustAllow = \text{false}$ for an invariant flow.
- **Expected Behavior**: ICEP does not emit a pruning certificate; the engine falls back to explicit state expansion without unsound pruning.
- **Relevant Obligation**: O8.

---

### Scenario S11: Safe Existential Ordering Exists but No Robust Plan Exists
- **Setup**: Under a particular sequence of operations, if operations are executed without synchronization barriers, asynchronous propagation allows an unsafe interleaving. There is a single "lucky" schedule $\sigma_{safe}$, but non-deterministic enforcement permits an unsafe schedule $\sigma_{unsafe}$.
- **Expected Planner Behavior**: The planner rejects the plan as not robust under asynchronous execution, reporting `NO_SAFE_PLAN_WITHIN_MODEL` unless a synchronization barrier ($M_4$) is introduced.
- **Relevant Obligation**: O10.

---

### Scenario S12: Target Convergence Impossible (Deadlock / Incomplete Plan)
- **Setup**: An update plan has circular prerequisites or missing creation steps.
- **Expected Behavior**: Verified as `SAFE_WITHIN_MODEL` for invariant compliance, but planner explicitly marks `TARGET_CONVERGENCE_FAILED`.
- **Relevant Obligation**: O10.

---

### Scenario S13: Invariant Selector Matches No Workloads (Vacuous Truth)
- **Setup**: Invariant defines source selector `role: non-existent-database`.
- **Expected Behavior**: Engine raises a warning or error `VacuousInvariantWarning: Invariant SEC-001 selector matches zero workloads`, preventing false confidence.
- **Relevant Obligation**: O1.

---

### Scenario S14: Unsupported NetworkPolicy Feature Supplied
- **Setup**: Manifest includes `port: "http"` (named port) or `ipBlock: {cidr: "10.0.0.0/8"}`.
- **Expected Behavior**: Immediate validation rejection with `UnsupportedFeatureError`, outputting verdict `UNSUPPORTED_FEATURE`.
- **Relevant Obligation**: O11.

---

### Scenario S15: Verification Resource Limit Reached Before Completion
- **Setup**: Search state frontier exceeds `max_states = 100` on a large combinatorial space.
- **Expected Behavior**: Verifier halts exploration and returns status `UNKNOWN` with `reason: "RESOURCE_LIMIT_EXCEEDED"`. Never returns `SAFE`.
- **Relevant Obligation**: O11.
