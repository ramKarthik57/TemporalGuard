# TemporalGuard — Research Novelty Assessment & Contribution Hierarchy (Revised)

## 1. Candidate Research Gap Formulation
> "The investigated cloud-native network-policy verification approaches primarily address configuration-level connectivity correctness and efficient re-verification. TemporalGuard investigates the verification of security invariants across asynchronous endpoint enforcement states arising during policy transitions."

---

## 2. Approved Contribution Hierarchy

### Primary Candidate Contribution: Invariant-Guided Connectivity Envelope Pruning (ICEP)
- **Core Concept**: A conservative abstract interpretation and bound-pruning mechanism designed specifically for Kubernetes policy updates.
- **Mechanism**: Given a transition state $s$ with a set of pending or future policy updates, ICEP computes directional lower bounds ($DirectionalLower$) and upper bounds ($DirectionalUpper$), deriving sound end-to-end connectivity bounds:
  $$\forall t \in Region(s), \forall f \in \mathcal{F}_I, \quad MustAllow(s, f) \implies Allowed(t, f) \implies MayAllow(s, f)$$
- **Safe-Region Pruning**: If all forbidden flows are guaranteed denied ($MayAllow = \text{false}$) and all required flows are guaranteed permitted ($MustAllow = \text{true}$), the entire future transition sub-tree rooted at $s$ is certified safe and pruned without path enumeration.
- **Scientific Foundation**: Builds upon principles of abstract interpretation, may/must reachability analysis, and three-valued model checking, specialized to Kubernetes additive permissions and directional isolation semantics.

### Secondary Contribution: Invariant-Sensitive Partial-Order Reduction (IPOR)
- **Core Concept**: A domain-specific adaptation of established partial-order reduction theory (ample/stubborn sets) to Kubernetes policy transitions.
- **Theoretical Grounding**: Transition commutativity, enabledness preservation, and property visibility are established formal methods techniques. TemporalGuard does **not** claim novelty in general POR theory.
- **Domain-Specific Distinction**: The novelty lies in the **Kubernetes-specific semantic dependency analysis**:
  - Semantic action footprints capturing pod/namespace selector intersections, directional isolation flips, and additive rule unions.
  - Directional isolation shift dependencies (detecting when adding the first or deleting the last isolating policy alters default isolation for an entire endpoint).
  - Invariant-sensitive noninterference: ensuring transitions are independent only if they preserve mutual enablement, commute, and do not alter any flow referenced by the active security invariants ($F_I$).

### Supporting Contributions
1. **Asynchronous Endpoint-View Transition Modeling ($M_1..M_4$)**: Finite-state transition systems capturing decoupled Kubernetes API admission, watch propagation, and endpoint-local CNI datapath enforcement.
2. **Robust Safe Update Planning**: Synthesis of barrier-minimal deployment sequences that guarantee invariant satisfaction across all permitted asynchronous interleavings.
3. **Counterexample Reconstruction & Replay**: Minimal diagnostic traces replaying exact transition sequences leading to security invariant violations.
4. **Empirical Model Validation**: Experimental observation and correlation against real Kubernetes and Cilium eBPF datapath behavior.

---

## 3. Explicit Non-Claims & Scientific Boundaries
In adherence to Section 5 of the research mandate, TemporalGuard explicitly makes **no claims** that:
- It is the "world's first" solution to network verification or update synthesis.
- Combining Kubernetes, NetworkX, and Z3 automatically constitutes an original contribution.
- Kano, Verikube, or NPV are purely static snapshot verifiers without qualification (Kano explicitly performs incremental re-verification of static configurations).
- Standard Kubernetes datapaths fundamentally cannot be modified to support packet version tagging (rather, standard `networking.k8s.io/v1` and typical CNI deployments do not employ two-phase packet tagging).
- IPOR is an independently novel model-checking theory (it is an adaptation of established ample/stubborn-set POR to Kubernetes policy semantics).
- ICEP universally outperforms exhaustive search (in dense, highly overlapping policy topologies, conservative bounds may remain inconclusive, requiring explicit exploration).

---

## 4. Demarcation Matrix: Prior Art vs. TemporalGuard

| Research Dimension | Prior Art / Established Knowledge | TemporalGuard Specific Contribution |
|---|---|---|
| **Cloud-Native Verification** | Static configuration verification & incremental re-verification (Kano, Verikube, NPV). | Verification of security invariants ($AG\ I$) across asynchronous endpoint enforcement states ($M_1..M_4$). |
| **Consistent Network Updates** | Two-phase packet version tagging in OpenFlow SDNs (Reitblatt) or switch rule scheduling (Netsynth, AllSynth). | Update synthesis tailored to Kubernetes additive policies, non-monotonic directional isolation, and CNI watch reconciliation. |
| **Partial-Order Reduction** | Ample sets, persistent sets, stubborn sets, DPOR (Flanagan & Godefroid, Peled, Valmari). | Semantic action footprints capturing Kubernetes selector overlaps, directional isolation flips, and invariant-flow noninterference. |
| **Conservative Bound Pruning** | Abstract interpretation, may/must reachability, 3-valued model checking. | Directional connectivity bounds (ICEP) exploiting additive allow-rule unions and isolation defaults to prune safe transition sub-trees. |
