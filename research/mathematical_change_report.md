# TemporalGuard — Mathematical Change Report (Stage 4 Refinements)

## 1. Overview
In accordance with the Stage 4 Refinement Directive, this report details the mathematical and architectural corrections applied to TemporalGuard's formal model, directional semantics, operational transition systems, and connectivity envelope pruning mechanisms.

---

## 2. Itemized Mathematical Modifications

### Change MCR-01: Explicit Ingress/Egress Argument Signatures & View Scoping
- **Original Specification**: Directional decision functions $EgressAllowed$ and $IngressAllowed$ relied on a global configuration parameter $\mathcal{C}$ without explicitly formalizing endpoint-local view derivation in asynchronous models.
- **Identified Problem**: Under asynchronous propagation ($M_2$), the source endpoint and destination endpoint enforce different local datapath views ($\mathbf{E}_{views}(src) \neq \mathbf{E}_{views}(dst)$). Using a global configuration $\mathcal{C}$ conflates API server desired state with local datapath enforcement.
- **Corrected Specification**:
  $$EgressAllowed(s, f) = \neg EgressSelect(SourceView(s, f), f) \lor EgressPermit(SourceView(s, f), f)$$
  $$IngressAllowed(s, f) = \neg IngressSelect(DestinationView(s, f), f) \lor IngressPermit(DestinationView(s, f), f)$$
  $$Allowed(s, f) = EgressAllowed(s, f) \land IngressAllowed(s, f)$$
  Where $SourceView(s, f) = \mathbf{E}_{views}(s, src)$ and $DestinationView(s, f) = \mathbf{E}_{views}(s, dst)$.
- **Mathematical Justification**: Conforms to standard distributed CNI datapath execution where source node eBPF programs enforce egress and destination node eBPF programs enforce ingress independently.
- **Affected Modules**: `temporalguard.semantics.connectivity`, `temporalguard.semantics.ingress`, `temporalguard.semantics.egress`.

### Change MCR-02: Top-Level Pod Selector Namespace Scoping
- **Original Specification**: Pod selector matching did not explicitly assert namespace containment.
- **Identified Problem**: In Kubernetes, a `NetworkPolicy` residing in namespace $ns_k$ can only select pods within $ns_k$. If namespace scoping is omitted, a top-level selector could erroneously match pods in other namespaces with identical labels.
- **Corrected Specification**:
  $$Applicable(pol, p, dir) \iff [NS(p) = Namespace(pol)] \land [MatchPod(Selector(pol), p)] \land [dir \in Types(pol)]$$
- **Affected Modules**: `temporalguard.semantics.selectors`, `temporalguard.semantics.policy`.

### Change MCR-03: Unique Pending Event Identities in Model $M_2$
- **Original Specification**: In-flight events were represented as $(p, k, v)$.
- **Identified Problem**: Recreating policy $k$ or submitting rapid updates $(p, k, v_1)$ and $(p, k, v_2)$ collapsed events or lost delivery ordering in set representations.
- **Corrected Specification**:
  $$PendingEvent = (event\_id, op\_id, endpoint\_id, policy\_id, generation, version)$$
  Where $event\_id$ provides deterministic global ordering and $generation$ tracks resource lifecycle incarnation.
- **Affected Modules**: `temporalguard.models.state`, `temporalguard.transitions.asynchronous_model`.

### Change MCR-04: Finite Model Acyclicity & Strictly Decreasing Ranking Function
- **Original Specification**: Acyclicity was assumed without a formal ranking function.
- **Identified Problem**: While finite state spaces prevent infinite distinct states, they do not prevent cycles unless transitions strictly decrease a well-founded ranking.
- **Corrected Specification**: Formalized ranking function:
  $$Rank(s) = (e + 1) \cdot (n - |completed\_ops(s)|) + |\mathbf{Q}_{pending}(s)| + W_{sync} \cdot (B_{max} - sync\_stage(s))$$
  Proved strictly decreasing ($\Delta Rank < 0$) on all transitions in `research/formal_model.md`.
- **Affected Modules**: `temporalguard.transitions`, proof obligations O2, O3.

### Change MCR-05: Refined Joint-Predicate Connectivity Envelopes (`TG-ENV-JOINT`)
- **Original Specification**: `BasicLower = NOT MaySelect OR MustPermit`.
- **Identified Problem**: Decoupled $MaySelect$ and $MustPermit$ lose the local correlation between isolation and permission within the same policy version. In a policy transition where a policy is either absent ($\bot$: unisolated) or present and permitting ($v_{allow}$: isolated & permitted), $MaySelect = \text{true}$ and $MustPermit = \text{false}$, causing $BasicLower$ to falsely return $\text{false}$ even though every version universally permits the flow.
- **Corrected Specification**:
  $$Block_k(v, f) = Select_k(v, f) \land \neg Permit_k(v, f)$$
  $$JointLower_{dir}(s, f) = MustPermit_{dir}(s, f) \lor \neg MayBlock_{dir}(s, f)$$
  Proved lower-bound soundness (Theorem J1), product-abstraction exactness (Theorem J2), and precision dominance $BasicLower \implies JointLower$ (Theorem J3).
- **Affected Modules**: `temporalguard.verification.connectivity_bounds`, `tests/differential/test_envelope_oracle.py`.

### Change MCR-06: Restoration of Master Proof Obligations (O1–O11)
- **Original Specification**: Previous summary conflated some proof-obligation IDs.
- **Corrected Specification**: Restored 1:1 mapping with the master prompt (O1 to O11) with explicit formal statuses in `research/proof_obligations.md`.
