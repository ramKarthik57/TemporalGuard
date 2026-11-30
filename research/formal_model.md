# TemporalGuard — Formal Mathematical Model (Refined)

## 1. Fundamental Entities & Mathematical Notation

### 1.1 Workload Topologies & Labels
- **Namespaces**: $\mathcal{N} = \{n_1, n_2, \dots, n_{|\mathcal{N}|}\}$ is a finite set of unique namespace identifiers.
- **Namespace Labels**: $NL: \mathcal{N} \to 2^{\mathcal{K}_{label} \times \mathcal{V}_{label}}$ maps each namespace to its key-value label set.
- **Pods**: $\mathcal{P} = \{p_1, p_2, \dots, p_{|\mathcal{P}|}\}$ is a finite set of unique pod identifiers.
- **Pod Namespace Mapping**: $NS: \mathcal{P} \to \mathcal{N}$ assigns each pod to its containing namespace.
- **Pod Labels**: $L: \mathcal{P} \to 2^{\mathcal{K}_{label} \times \mathcal{V}_{label}}$ maps each pod to its key-value label set.
- **Workload Identity**: A workload is uniquely identified by the tuple $(NS(p), p, L(p))$. Labels and namespace memberships are immutable throughout any single verified rollout plan.

### 1.2 Policy Identities, Versions, and Lifecycles
- **Policy Identities**: $\mathcal{K} = \{k_1, k_2, \dots, k_{|\mathcal{K}|}\}$ is a finite set of namespace-qualified NetworkPolicy identifiers: $k = (ns_k, name_k)$.
- **Policy Versions**: For each policy identity $k \in \mathcal{K}$, $\mathcal{V}(k) = \{v_0, v_1, \dots, v_{m_k}\} \cup \{\bot\}$ denotes the finite set of valid policy versions, where $\bot$ explicitly denotes **policy absence** (uncreated or deleted).
- **Resource Generation**: $gen \in \mathbb{N}$ tracks the monotonically increasing lifecycle incarnation of policy $k$. Recreating a policy under the same $(ns_k, name_k)$ increments $gen$, ensuring distinct event and state provenance.
- **Policy Specification**: A concrete policy version $pol = (k, gen, v) \in \mathcal{K} \times \mathbb{N} \times (\mathcal{V}(k) \setminus \{\bot\})$ defines:
  - $Namespace(pol) = ns_k$.
  - $Selector(pol)$: Pod selector strictly scoped to $ns_k$. A policy in namespace $ns_k$ **never** selects pods in namespace $ns' \neq ns_k$.
  - $Types(pol) \subseteq \{Ingress, Egress\}$: Explicitly governed policy directions (normalized with Kubernetes defaults).
  - $Rules_{in}(pol)$: Finite sequence of ingress allow rules.
  - $Rules_{eg}(pol)$: Finite sequence of egress allow rules.

### 1.3 Communication Flows
- A communication flow $f \in \mathcal{F}$ represents an individual Layer 4 TCP connection initiation attempt:
  $$f = (src, dst, TCP, dport)$$
  Where $src, dst \in \mathcal{P}$, $src \neq dst$, and $dport \in \{1, \dots, 65535\}$.
- **Active Invariant Flows**: $\mathcal{F}_I \subseteq \mathcal{F}$ denotes the subset of flow classes referenced by the declared security invariant set.

---

## 2. Mathematical NetworkPolicy Directional Semantics

### 2.1 Selector Evaluation
A label selector $Sel = (MatchLabels, MatchExpressions)$ matches an entity with label set $\mathcal{L}$ iff:
1. $\forall (k, v) \in MatchLabels, \quad (k, v) \in \mathcal{L}$.
2. $\forall expr \in MatchExpressions$:
   - $In(k, Vals) \iff \exists v \in Vals \text{ s.t. } (k, v) \in \mathcal{L}$.
   - $NotIn(k, Vals) \iff \forall v \in Vals \text{ s.t. } (k, v) \notin \mathcal{L}$ (satisfied if key $k$ is missing from $\mathcal{L}$).
   - $Exists(k) \iff \exists v \text{ s.t. } (k, v) \in \mathcal{L}$.
   - $DoesNotExist(k) \iff \forall v \text{ s.t. } (k, v) \notin \mathcal{L}$.
3. An empty selector matches all candidate entities within its evaluation scope.

### 2.2 Policy Applicability
A policy version $pol = (k, gen, v)$ is **applicable** to an endpoint $p \in \mathcal{P}$ for direction $dir \in \{Ingress, Egress\}$ iff:
$$Applicable(pol, p, dir) \iff [NS(p) = ns_k] \land [MatchPod(Selector(pol), p)] \land [dir \in Types(pol)]$$
Crucially, $NS(p) = ns_k$ prevents top-level selectors from selecting pods in other namespaces.

### 2.3 Rule and Peer Matching
For a rule $r$ in policy $pol$ and peer pod $peer$:
1. **Peer Pod & Namespace Matching**:
   - Intra-namespace peer (`podSelector` only): Matches $peer$ iff $NS(peer) = ns_k \land MatchPod(r.podSelector, peer)$.
   - Namespace peer (`namespaceSelector` only): Matches $peer$ iff $MatchNamespace(r.namespaceSelector, NS(peer))$.
   - Combined peer (`namespaceSelector` AND `podSelector`): Conjunction — matches $peer$ iff $MatchNamespace(r.namespaceSelector, NS(peer)) \land MatchPod(r.podSelector, peer)$.
   - Empty peer list / omitted `from`/`to`: Matches **all** pods across all namespaces in the cluster.
2. **Port Matching**:
   - Matches $dport$ iff $r.ports$ is empty (wildcard: all ports) OR $\exists p\_rule \in r.ports$ s.t. $p\_rule.protocol = TCP \land p\_rule.port = dport$.

### 2.4 Local Policy Predicates
For a single policy version $v \in \mathcal{V}(k)$ and flow $f = (src, dst, TCP, dport)$:
- For egress from $src$:
  $$EgressSelect_k(v, f) \iff (v \neq \bot) \land Applicable(v, src, Egress)$$
  $$EgressPermit_k(v, f) \iff EgressSelect_k(v, f) \land \left(\bigvee_{r \in Rules_{eg}(v)} PeerMatch_{eg}(r, dst) \land PortMatch(r, dport)\right)$$
- For ingress into $dst$:
  $$IngressSelect_k(v, f) \iff (v \neq \bot) \land Applicable(v, dst, Ingress)$$
  $$IngressPermit_k(v, f) \iff IngressSelect_k(v, f) \land \left(\bigvee_{r \in Rules_{in}(v)} PeerMatch_{in}(r, src) \land PortMatch(r, dport)\right)$$
- When $v = \bot$ (policy absent): $Select_k(\bot, f) = \text{false}$ and $Permit_k(\bot, f) = \text{false}$.
- **Invariant Property**: $Permit_k(v, f) \implies Select_k(v, f)$ holds strictly across all policies and flows.

### 2.5 Directional & End-to-End Connectivity
Let $View(s, p) = \{\mathbf{E}_{views}(s, p, k) \mid k \in \mathcal{K}\} \setminus \{\bot\}$ be the effective policy configuration enforced at endpoint $p$ in state $s$:
- **Source-Side Egress Decision**:
  $$EgressAllowed(s, f) \iff \neg \left(\bigvee_{k \in \mathcal{K}} EgressSelect_k(\mathbf{E}_{views}(s, src, k), f)\right) \lor \left(\bigvee_{k \in \mathcal{K}} EgressPermit_k(\mathbf{E}_{views}(s, src, k), f)\right)$$
- **Destination-Side Ingress Decision**:
  $$IngressAllowed(s, f) \iff \neg \left(\bigvee_{k \in \mathcal{K}} IngressSelect_k(\mathbf{E}_{views}(s, dst, k), f)\right) \lor \left(\bigvee_{k \in \mathcal{K}} IngressPermit_k(\mathbf{E}_{views}(s, dst, k), f)\right)$$
- **End-to-End Pod Connectivity**:
  $$Allowed(s, f) \iff EgressAllowed(s, f) \land IngressAllowed(s, f)$$

---

## 3. Formal Asynchronous Transition Model ($M_2$)

### 3.1 Unique Pending Event Identity
To prevent collapsing distinct operations or losing event causal history, pending update events are uniquely identified:
$$PendingEvent = (event\_id, op\_id, endpoint\_id, policy\_id, generation, version)$$
Where:
- $event\_id \in \mathbb{N}$: Globally unique event sequence identifier.
- $op\_id \in \mathbb{N}$: Originating API update operation index ($1 \le op\_id \le n$).
- $endpoint\_id \in \mathcal{P}$: Recipient pod endpoint.
- $policy\_id \in \mathcal{K}$: Affected policy identity.
- $generation \in \mathbb{N}$: Resource lifecycle incarnation.
- $version \in \mathcal{V}(k)$: New policy version to compile into datapath ($\bot$ indicates deletion).

### 3.2 Canonical State Representation
$$s = (completed\_ops, \mathbf{C}_{desired}, \mathbf{E}_{views}, \mathbf{Q}_{pending}, sync\_stage)$$
Where:
- $completed\_ops \in \{0, 1\}^n$: Bitset tracking submitted and acknowledged API operations.
- $\mathbf{C}_{desired}: \mathcal{K} \to \mathcal{V}(k) \times \mathbb{N}$: API server persisted version and generation for each policy.
- $\mathbf{E}_{views}: \mathcal{P} \times \mathcal{K} \to \mathcal{V}(k) \times \mathbb{N}$: Effective version and generation active at each endpoint.
- $\mathbf{Q}_{pending} \in 2^{PendingEvent}$: Set of in-flight update events awaiting commitment.
- $sync\_stage \in \mathbb{N}$: Barrier synchronization counter.

### 3.3 Explicit Lifecycle Actions & Preconditions
1. **$SUBMIT\_CREATE(k, v)$**:
   - Precondition: $\mathbf{C}_{desired}(k).version = \bot$.
   - Effect: $new\_gen \leftarrow \mathbf{C}_{desired}(k).gen + 1$; $\mathbf{C}_{desired}(k) \leftarrow (v, new\_gen)$; $\forall p \in \mathcal{P}$, generate $(next\_eid(), op\_id, p, k, new\_gen, v) \in \mathbf{Q}_{pending}$.
2. **$SUBMIT\_REPLACE(k, v_{new})$**:
   - Precondition: $\mathbf{C}_{desired}(k).version \neq \bot \land \mathbf{C}_{desired}(k).version \neq v_{new}$.
   - Effect: $cur\_gen \leftarrow \mathbf{C}_{desired}(k).gen$; $\mathbf{C}_{desired}(k) \leftarrow (v_{new}, cur\_gen)$; $\forall p \in \mathcal{P}$, generate $(next\_eid(), op\_id, p, k, cur\_gen, v_{new}) \in \mathbf{Q}_{pending}$.
3. **$SUBMIT\_DELETE(k)$**:
   - Precondition: $\mathbf{C}_{desired}(k).version \neq \bot$.
   - Effect: $cur\_gen \leftarrow \mathbf{C}_{desired}(k).gen$; $\mathbf{C}_{desired}(k) \leftarrow (\bot, cur\_gen)$; $\forall p \in \mathcal{P}$, generate $(next\_eid(), op\_id, p, k, cur\_gen, \bot) \in \mathbf{Q}_{pending}$.
4. **$COMMIT\_ENDPOINT(evt)$**:
   - Precondition: $evt = (eid, op\_id, p, k, gen, v) \in \mathbf{Q}_{pending}$ AND $evt$ is the earliest pending event for $(p, k)$ in FIFO delivery order.
   - Effect: $\mathbf{E}_{views}(p, k) \leftarrow (v, gen)$; $\mathbf{Q}_{pending} \leftarrow \mathbf{Q}_{pending} \setminus \{evt\}$.
5. **$WAIT\_SYNC(stage)$**:
   - Precondition: $\mathbf{Q}_{pending} = \emptyset \land \forall p \in \mathcal{P}, \forall k \in \mathcal{K}, \mathbf{E}_{views}(p, k) = \mathbf{C}_{desired}(k)$.
   - Effect: $sync\_stage \leftarrow sync\_stage + 1$.

### 3.4 Terminal & Deadlock Conditions
- **Goal State ($\mathcal{S}_{goal}$)**:
  $$IsGoal(s) \iff (completed\_ops = \{1\}^n) \land (\mathbf{Q}_{pending} = \emptyset) \land (\forall p, k, \mathbf{E}_{views}(p, k) = \mathbf{C}_{desired}(k) = \mathbf{C}_{target}(k))$$
- **Non-Goal Deadlock**: An unreachability state where $Enabled(s) = \emptyset \land \neg IsGoal(s)$.

### 3.5 Acyclicity Proof & Strictly Decreasing Ranking Function
**Theorem (Finite Model Acyclicity)**: The transition graph of $M_2$ with finite operations $n$, $|\mathcal{P}| = e$ endpoints, and no infinite retry loops is a Directed Acyclic Graph (DAG).
*Proof*:
Define the state ranking function $Rank: \mathcal{S} \to \mathbb{N}$:
$$Rank(s) \triangleq W_{op} \cdot (n - |completed\_ops(s)|) + W_{evt} \cdot |\mathbf{Q}_{pending}(s)| + W_{sync} \cdot (B_{max} - sync\_stage(s))$$
Choose constants: $W_{evt} = 1$, $W_{op} = e + 1$, $W_{sync} = (e + 1) \cdot n + 1$.
1. Executing $COMMIT\_ENDPOINT(evt)$: Decreases $|\mathbf{Q}_{pending}|$ by 1, leaving $completed\_ops$ and $sync\_stage$ unchanged. $\Delta Rank = -1 < 0$.
2. Executing $SUBMIT\_OP$: Increases $|completed\_ops|$ by 1 (contributing $-W_{op} = -(e+1)$), and enqueues at most $e$ pending events (contributing $+e \cdot W_{evt} = +e$). Thus $\Delta Rank \le -(e + 1) + e = -1 < 0$.
3. Executing $WAIT\_SYNC$: Precondition requires $\mathbf{Q}_{pending} = \emptyset$. Increases $sync\_stage$ by 1. $\Delta Rank = -W_{sync} < 0$.
Since every transition strictly decreases $Rank(s)$ and $Rank(s) \ge 0$, no cyclic paths exist. $\blacksquare$

---

## 4. Refined Invariant-Guided Connectivity Envelopes (TG-ENV-JOINT)

### 4.1 Nonempty Policy-Version Domains
For state $s$, endpoint $p$, and policy $k$:
$$\mathcal{V}_{domain}(s, p, k) \triangleq \{\mathbf{E}_{views}(s, p, k).version\} \cup \{evt.version \mid evt \in \mathbf{Q}_{pending}(s), evt.p = p, evt.k = k\} \cup \{v \mid op(k, v) \in UnsubmittedOps(s)\}$$
*Correctness Invariant*: Because $\mathbf{E}_{views}(s, p, k).version$ is always present, $\mathcal{V}_{domain}(s, p, k) \neq \emptyset$ is guaranteed.

### 4.2 Local Blocking Predicate & Joint Envelopes
In standard Kubernetes, a policy $k$ denies traffic only if it isolates the endpoint and does **not** permit the flow. Define the **local blocking predicate**:
$$Block_k(v, f) \triangleq Select_k(v, f) \land \neg Permit_k(v, f)$$

For a policy identity $k$ and domain $\mathcal{V}_{domain}(k)$:
- $MayBlock_k(f) \iff \exists v \in \mathcal{V}_{domain}(k) \text{ s.t. } Block_k(v, f)$.
- $MustPermit_k(f) \iff \bot \notin \mathcal{V}_{domain}(k) \land \forall v \in \mathcal{V}_{domain}(k), Permit_k(v, f)$.
- $MustSelect_k(f) \iff \bot \notin \mathcal{V}_{domain}(k) \land \forall v \in \mathcal{V}_{domain}(k), Select_k(v, f)$.
- $MayPermit_k(f) \iff \exists v \in \mathcal{V}_{domain}(k) \text{ s.t. } Permit_k(v, f)$.

Across all active policies:
$$MayBlock(s, f) \triangleq \exists k \in \mathcal{K} \text{ s.t. } MayBlock_k(f)$$
$$MustPermit(s, f) \triangleq \exists k \in \mathcal{K} \text{ s.t. } MustPermit_k(f)$$
$$MustSelect(s, f) \triangleq \exists k \in \mathcal{K} \text{ s.t. } MustSelect_k(f)$$
$$MayPermit(s, f) \triangleq \exists k \in \mathcal{K} \text{ s.t. } MayPermit_k(f)$$

### 4.3 Directional Bounds Formulation
- **Refined Joint Lower Bound (`TG-ENV-JOINT`)**:
  $$JointLower_{dir}(s, f) \triangleq MustPermit_{dir}(s, f) \lor \neg MayBlock_{dir}(s, f)$$
- **Upper Bound**:
  $$JointUpper_{dir}(s, f) \triangleq \neg MustSelect_{dir}(s, f) \lor MayPermit_{dir}(s, f)$$
- **Baseline Basic Lower Bound (`TG-ENV-BASIC`)**:
  $$BasicLower_{dir}(s, f) \triangleq \neg MaySelect_{dir}(s, f) \lor MustPermit_{dir}(s, f)$$

---

## 5. Formal Theorems on Refined Envelopes

### Theorem J1: Lower-Bound Soundness
If $JointLower_{dir}(s, f) = \text{true}$, then in every concrete configuration $t$ drawn from the version product domain $\prod_{k} \mathcal{V}_{domain}(k)$, $DirectionAllowed_{dir}(t, f) = \text{true}$.
*Proof*:
Directional denial requires:
$$DirectionDenied(t, f) \iff \left(\bigvee_{k} Select_k(t, f)\right) \land \left(\bigwedge_{k} \neg Permit_k(t, f)\right) \iff \exists k \text{ s.t. } [Select_k(t, f) \land \neg Permit_k(t, f)] \land \forall k', \neg Permit_{k'}(t, f)$$
Which is equivalent to: $\exists k, Block_k(t, f) \land \neg (\exists k', Permit_{k'}(t, f))$.
Negating this denial condition yields:
$$DirectionAllowed(t, f) \iff \left(\exists k', Permit_{k'}(t, f)\right) \lor \left(\forall k, \neg Block_k(t, f)\right)$$
If $MustPermit(s, f)$ holds, $\exists k'$ s.t. $\forall v, Permit_{k'}(v, f)$, guaranteeing the first disjunct.
If $\neg MayBlock(s, f)$ holds, $\forall k, \forall v, \neg Block_k(v, f)$, guaranteeing the second disjunct.
Therefore, $JointLower(s, f) \implies DirectionAllowed(t, f)$ for all $t$. $\blacksquare$

### Theorem J2: Product-Abstraction Exactness
Over the unconstrained Cartesian product $\prod_k \mathcal{V}_{domain}(k)$, $JointLower$ is the exact necessary and sufficient condition for universal directional permission:
$$\left(\forall t \in \prod_k \mathcal{V}_{domain}(k), DirectionAllowed(t, f)\right) \iff JointLower(s, f)$$
*Proof*:
By independent choice of versions across policies in the Cartesian product:
$\exists t \text{ denying } f \iff (\exists k, v \in \mathcal{V}_{domain}(k) \text{ with } Block_k(v, f)) \land \forall k', \exists v' \in \mathcal{V}_{domain}(k') \text{ with } \neg Permit_{k'}(v', f)$.
This holds iff $MayBlock(s, f) \land \neg MustPermit(s, f)$. Negating this existential denial condition gives $MustPermit(s, f) \lor \neg MayBlock(s, f) = JointLower(s, f)$. $\blacksquare$

### Theorem J3: Precision Dominance
$$BasicLower_{dir}(s, f) \implies JointLower_{dir}(s, f)$$
Furthermore, there exist valid configurations where $JointLower = \text{true}$ while $BasicLower = \text{false}$.
*Proof*:
$BasicLower = \neg MaySelect \lor MustPermit$.
Since $Block_k(v, f) = Select_k(v, f) \land \neg Permit_k(v, f) \implies Select_k(v, f)$, we have $MayBlock \implies MaySelect$, which implies $\neg MaySelect \implies \neg MayBlock$.
Thus $\neg MaySelect \lor MustPermit \implies \neg MayBlock \lor MustPermit = JointLower$.
*Separation Example*: Consider a single policy $k$ with $\mathcal{V}_{domain}(k) = \{\bot, v_{allow}\}$ where $v_{allow}$ isolates $p$ and permits $f$:
- Version $\bot$: $Select = \text{false}, Permit = \text{false} \implies Block = \text{false}$.
- Version $v_{allow}$: $Select = \text{true}, Permit = \text{true} \implies Block = \text{false}$.
Here, $MaySelect = \text{true}$, $MustPermit = \text{false} \implies BasicLower = \text{false}$.
However, $MayBlock = \text{false} \implies JointLower = \text{true} \lor \text{false} = \text{true}$.
Universal permission is exactly satisfied because in version $\bot$, the endpoint is unisolated (permitted), and in version $v_{allow}$, the flow is explicitly permitted. $JointLower$ captures this exact invariant, whereas $BasicLower$ fails. $\blacksquare$
