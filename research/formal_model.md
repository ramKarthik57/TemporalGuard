# TemporalGuard — Formal Mathematical Model

## 1. Fundamental Entities & Mathematical Notation

### 1.1 Workload Topologies & Labels
- **Namespaces**: $\mathcal{N} = \{n_1, n_2, \dots, n_{|\mathcal{N}|}\}$ is a finite set of unique namespace identifiers.
- **Namespace Labels**: $NL: \mathcal{N} \to 2^{\mathcal{K}_{label} \times \mathcal{V}_{label}}$ maps each namespace to its key-value label set.
- **Pods**: $\mathcal{P} = \{p_1, p_2, \dots, p_{|\mathcal{P}|}\}$ is a finite set of unique pod identifiers.
- **Pod Namespace Mapping**: $NS: \mathcal{P} \to \mathcal{N}$ assigns each pod to its containing namespace.
- **Pod Labels**: $L: \mathcal{P} \to 2^{\mathcal{K}_{label} \times \mathcal{V}_{label}}$ maps each pod to its key-value label set.
- **Workload Identity**: A workload is uniquely identified by the tuple $(NS(p), p, L(p))$. Labels are immutable throughout any single verified rollout plan.

### 1.2 Policy Identities & Versioning
- **Policy Identities**: $\mathcal{K} = \{k_1, k_2, \dots, k_{|\mathcal{K}|}\}$ is a finite set of namespace-qualified NetworkPolicy identifiers: $k = (ns_k, name_k)$.
- **Policy Versions**: For each identity $k \in \mathcal{K}$, $\mathcal{V}(k) = \{v_0, v_1, \dots, v_{m_k}\} \cup \{\bot\}$ denotes the finite set of valid policy versions, where $\bot$ explicitly denotes **policy absence** (uncreated or deleted).
- **Policy Specification**: A concrete policy version $pol = (k, v) \in \mathcal{K} \times (\mathcal{V}(k) \setminus \{\bot\})$ defines:
  - $Selector(pol)$: Pod selector within namespace $ns_k$.
  - $Types(pol) \subseteq \{Ingress, Egress\}$: Explicitly governed policy directions.
  - $Rules_{in}(pol)$: Finite sequence of ingress allow rules.
  - $Rules_{eg}(pol)$: Finite sequence of egress allow rules.

### 1.3 Communication Flows
- A communication flow $f \in \mathcal{F}$ represents a Layer 4 TCP connection attempt:
  $$f = (src, dst, protocol, dport)$$
  Where $src, dst \in \mathcal{P}$, $src \neq dst$, $protocol = TCP$, and $dport \in \{1, \dots, 65535\}$.
- **Active Invariant Flows**: $\mathcal{F}_I \subseteq \mathcal{F}$ denotes the subset of flow classes referenced by the declared security invariant set.

---

## 2. Directional NetworkPolicy Semantics

### 2.1 Selector Evaluation
A selector $Sel = (MatchLabels, MatchExpressions)$ matches an entity with label set $\mathcal{L}$ iff:
1. $\forall (k, v) \in MatchLabels, \quad (k, v) \in \mathcal{L}$
2. $\forall expr \in MatchExpressions$:
   - $In(k, Vals) \implies \exists v \in Vals \text{ s.t. } (k, v) \in \mathcal{L}$
   - $NotIn(k, Vals) \implies \forall v \in Vals \text{ s.t. } (k, v) \notin \mathcal{L}$
   - $Exists(k) \implies \exists v \text{ s.t. } (k, v) \in \mathcal{L}$
   - $DoesNotExist(k) \implies \forall v \text{ s.t. } (k, v) \notin \mathcal{L}$

### 2.2 Directional Isolation Predicate
Let $\mathcal{C}$ be an effective policy configuration (a set of active policy versions). A pod $p \in \mathcal{P}$ is **directionally isolated** in direction $dir \in \{Ingress, Egress\}$ iff there exists at least one active policy selecting $p$ that governs $dir$:
$$Select_{dir}(\mathcal{C}, p) \iff \exists pol \in \mathcal{C} \text{ s.t. } [MatchPod(Selector(pol), p) \land dir \in Types(pol)]$$

### 2.3 Directional Permission Predicate
Traffic in direction $dir$ for flow $f = (src, dst, TCP, dport)$ is explicitly **permitted** by configuration $\mathcal{C}$ iff there exists at least one applicable policy that grants an allow rule covering $f$:

- **Egress Permission**:
  $$Permit_{egress}(\mathcal{C}, f) \iff \exists pol \in \mathcal{C} \text{ s.t. } [MatchPod(Selector(pol), src) \land Egress \in Types(pol) \land RuleAllows_{eg}(pol, dst, dport)]$$
- **Ingress Permission**:
  $$Permit_{ingress}(\mathcal{C}, f) \iff \exists pol \in \mathcal{C} \text{ s.t. } [MatchPod(Selector(pol), dst) \land Ingress \in Types(pol) \land RuleAllows_{in}(pol, src, dport)]$$

Where $RuleAllows(pol, peer, dport)$ evaluates peer pod selectors, peer namespace selectors, and destination port matching (exact numeric match or wildcard).

### 2.4 Effective Directional & End-to-End Connectivity
In standard Kubernetes, an unisolated direction defaults to **allow**, whereas an isolated direction defaults to **deny** with additive allow exceptions:
$$DirectionAllowed_{egress}(\mathcal{C}, f) \iff \neg Select_{egress}(\mathcal{C}, src) \lor Permit_{egress}(\mathcal{C}, f)$$
$$DirectionAllowed_{ingress}(\mathcal{C}, f) \iff \neg Select_{ingress}(\mathcal{C}, dst) \lor Permit_{ingress}(\mathcal{C}, dst)$$

End-to-end pod-to-pod communication is permitted in effective configuration $\mathcal{C}$ iff both directional decisions permit the flow:
$$Allowed(\mathcal{C}, f) \iff DirectionAllowed_{egress}(\mathcal{C}, f) \land DirectionAllowed_{ingress}(\mathcal{C}, dst)$$

---

## 3. Operational State Models ($M_0, M_1, M_2, M_3, M_4$)

### 3.1 Transition System Formulation
A rollout transition system is defined as a 5-tuple:
$$T = (\mathcal{S}, s_{initial}, \mathcal{A}, \rightarrow, \mathcal{S}_{goal})$$
Where:
- $\mathcal{S}$ is the finite set of canonical states.
- $s_{initial} \in \mathcal{S}$ is the converged initial state.
- $\mathcal{A}$ is the set of transition actions.
- $\rightarrow \subseteq \mathcal{S} \times \mathcal{A} \times \mathcal{S}$ is the transition relation ($s \xrightarrow{a} s'$).
- $\mathcal{S}_{goal} \subseteq \mathcal{S}$ is the set of converged target states.

---

### 3.2 Model $M_0$ — Atomic Configuration Model
- **Concept**: Baseline reference model assuming atomic configuration transformation.
- **State**: Single global configuration $C \in \{C_{initial}, C_{target}\}$.
- **Transitions**: Single step $C_{initial} \xrightarrow{MIGRATE} C_{target}$.
- **Role**: Baseline model reproducing traditional static snapshot verification tools. Cannot model any intermediate state.

---

### 3.3 Model $M_1$ — Sequential API Configuration Model
- **Concept**: Models discrete API operations executed sequentially, where each operation is fully converged across all endpoints before the next operation begins.
- **State**: $s = (completed\_ops, C_{current})$ where $C_{current}$ is the globally enforced policy set.
- **Actions**:
  - $CREATE(k, v)$: Adds $(k, v)$ to $C_{current}$.
  - $REPLACE(k, v_{old}, v_{new})$: Replaces $(k, v_{old})$ with $(k, v_{new})$ atomically.
  - $DELETE(k, v)$: Removes $(k, v)$ from $C_{current}$ (setting version to $\bot$).
- **Role**: Detects configuration-ordering hazards (e.g., delete-before-create exposing endpoints) under idealized sequential enforcement.

---

### 3.4 Model $M_2$ — Asynchronous Endpoint-View Transition Model
- **Concept**: Models distributed, non-atomic propagation where individual endpoints temporarily enforce different policy versions during rollout.
- **State Representation**:
  $$s = (\mathbf{C}_{desired}, \mathbf{E}_{views}, \mathbf{Q}_{pending}, completed\_ops)$$
  Where:
  - $\mathbf{C}_{desired}: \mathcal{K} \to \mathcal{V}(k)$ records the current API server persisted version for each policy identity.
  - $\mathbf{E}_{views}: \mathcal{P} \times \mathcal{K} \to \mathcal{V}(k)$ records the effective policy version currently compiled into endpoint $p$'s datapath for policy $k$.
  - $\mathbf{Q}_{pending} \subseteq \mathcal{P} \times \mathcal{K} \times \mathcal{V}(k)$ denotes pending update events queued for delivery to endpoints.
- **Actions**:
  1. **API Submission**:
     - $SUBMIT\_CREATE(k, v)$: Precondition: $\mathbf{C}_{desired}(k) = \bot$. Effect: $\mathbf{C}_{desired}(k) \leftarrow v$; $\forall p \in \mathcal{P}$, enqueue $(p, k, v)$ in $\mathbf{Q}_{pending}$.
     - $SUBMIT\_REPLACE(k, v_{new})$: Precondition: $\mathbf{C}_{desired}(k) \neq \bot$. Effect: $\mathbf{C}_{desired}(k) \leftarrow v_{new}$; $\forall p \in \mathcal{P}$, enqueue $(p, k, v_{new})$.
     - $SUBMIT\_DELETE(k)$: Precondition: $\mathbf{C}_{desired}(k) \neq \bot$. Effect: $\mathbf{C}_{desired}(k) \leftarrow \bot$; $\forall p \in \mathcal{P}$, enqueue $(p, k, \bot)$.
  2. **Endpoint Datapath Commitment**:
     - $COMMIT\_ENDPOINT(p, k, v)$: Precondition: $(p, k, v) \in \mathbf{Q}_{pending}$.
     - Effect: $\mathbf{E}_{views}(p, k) \leftarrow v$; remove $(p, k, v)$ from $\mathbf{Q}_{pending}$.
- **Effective Connectivity under $M_2$**:
  In state $s$, flow $f = (src, dst, TCP, dport)$ is evaluated using source-local views for egress and destination-local views for ingress:
  $$\mathcal{C}_{src} = \{\mathbf{E}_{views}(src, k) \mid k \in \mathcal{K}\} \setminus \{\bot\}$$
  $$\mathcal{C}_{dst} = \{\mathbf{E}_{views}(dst, k) \mid k \in \mathcal{K}\} \setminus \{\bot\}$$
  $$Allowed_{M_2}(s, f) \iff DirectionAllowed_{egress}(\mathcal{C}_{src}, f) \land DirectionAllowed_{ingress}(\mathcal{C}_{dst}, f)$$

---

### 3.5 Model $M_3$ — Cilium-Informed Operational Model (Provisional)
- **Concept**: Refines $M_2$ with observed Cilium agent execution mechanics:
  - Cilium agents serialize policy regenerations per endpoint via an internal workqueue (`Endpoint.forcePolicyComputation`).
  - Superseded policy versions are coalesced if an endpoint has not yet started regeneration when a newer revision arrives.
  - Endpoint policy revisions advance monotonically.
- **Status**: Provisional; subject to validation via Kind + Cilium eBPF map observation traces in Stage 8.

---

### 3.6 Model $M_4$ — Controlled Synchronization Model
- **Concept**: Models deployment workflows where the administrator executes explicit synchronization barriers between policy changes.
- **Barrier Actions**: $WAIT\_SYNC(k)$ blocks subsequent API submissions until $\forall p \in \mathcal{P}, \mathbf{E}_{views}(p, k) = \mathbf{C}_{desired}(k)$ and $(p, k, *) \notin \mathbf{Q}_{pending}$.
- **Role**: Enables safe deployment planning by inserting minimal barriers to eliminate unsafe interleavings.

---

## 4. Canonical State Representation & State Equivalence

### 4.1 Canonical State Identity
Two states $s, s' \in \mathcal{S}$ are canonically equivalent ($s \equiv s'$) iff their structural representations match exactly:
$$s \equiv s' \iff \left(
  \begin{aligned}
    completed\_ops(s) &= completed\_ops(s') \\
    \land \quad \mathbf{C}_{desired}(s) &= \mathbf{C}_{desired}(s') \\
    \land \quad \mathbf{E}_{views}(s) &= \mathbf{E}_{views}(s') \\
    \land \quad \mathbf{Q}_{pending}(s) &= \mathbf{Q}_{pending}(s') \\
    \land \quad sync\_stage(s) &= sync\_stage(s')
  \end{aligned}
\right)$$

### 4.2 Non-Equivalence of Current Connectivity
> **Crucial Invariant**: Two states $s_1$ and $s_2$ that exhibit identical instantaneous connectivity matrices ($\forall f \in \mathcal{F}, Allowed(s_1, f) = Allowed(s_2, f)$) must **NOT** be merged if their pending operations or desired versions differ. Merging based purely on connectivity is unsound because their future reachable behaviors diverge.

---

## 5. Temporal Safety Property ($AG\ I$)

### 5.1 Invariant Formulations
- **Forbidden Flows**: $\mathcal{F}_{forbidden} \subseteq \mathcal{F}$.
  $$I_{forbidden}(s) \iff \forall f \in \mathcal{F}_{forbidden}, \quad \neg Allowed(s, f)$$
- **Required Flows**: $\mathcal{F}_{required} \subseteq \mathcal{F}$.
  $$I_{required}(s) \iff \forall g \in \mathcal{F}_{required}, \quad Allowed(s, g)$$
- **Composite Security Invariant**:
  $$I(s) \iff I_{forbidden}(s) \land I_{required}(s)$$

### 5.2 Verification Verdict
The model satisfies the temporal safety specification iff:
$$T \models AG\ I \iff \forall s \in Reach(T, s_{initial}), \quad I(s) = \text{true}$$

If $\exists s \in Reach(T, s_{initial})$ such that $I(s) = \text{false}$, the system emits `UNSAFE_WITHIN_MODEL` accompanied by an exact, deterministic counterexample trace $\tau = s_0 \xrightarrow{a_0} s_1 \dots \xrightarrow{a_{k-1}} s_k$ terminating in the violating state $s_k$.
