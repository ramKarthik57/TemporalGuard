# TemporalGuard — Research Novelty Assessment & Candidate Contribution

## 1. Candidate Research Contribution Statement
TemporalGuard addresses the problem of **transient security invariant violations during non-atomic, asynchronous Kubernetes network-policy updates**.

### Proposed Core Scientific Contribution:
1. **Cloud-Native Transition System ($M_1..M_4$)**: A formal, mathematically defined finite-state transition model that explicitly captures:
   - The decoupled stages of Kubernetes policy operations (API admission, watch notification delivery, CNI endpoint regeneration, and datapath eBPF map commitment).
   - Distributed, divergent endpoint policy views during multi-policy migrations.
   - Non-monotonic directional isolation shifts and additive permission semantics.
2. **Invariant-Guided Connectivity Envelope Pruning (ICEP)**: An abstract interpretation mechanism that derives sound directional lower ($MustAllow$) and upper ($MayAllow$) connectivity bounds over sets of pending update operations. ICEP enables certification of entire future state spaces as invariant-compliant ($AG\ I$) without exhaustive path enumeration.
3. **Invariant-Sensitive Partial-Order Reduction (IPOR)**: A state-space reduction technique tailored to declarative network policies where transition independence strictly enforces both operational commutativity and invariant invisibility.
4. **Robust Update Plan Synthesis**: An algorithm that synthesizes barrier-minimal update sequences guaranteeing security invariant satisfaction across all permitted asynchronous interleavings.

---

## 2. Explicit Non-Claims & Scientific Boundaries
In adherence to Section 5 of the research mandate, TemporalGuard explicitly makes **no claims** that:
- It is the "world's first" network verification or update synthesis system. (The fields of SDN consistent updates and static network verification have extensive histories.)
- Combining Kubernetes NetworkPolicies, NetworkX, and Z3 automatically constitutes an original contribution.
- It proves resistance against compromised control planes, kernel escapes, malicious CNI agents, or Byzantine network infrastructure.
- A verified model guarantees zero violations under arbitrary kernel or CNI crashes.
- The reduction mechanisms are universally guaranteed to outperform exhaustive search across all possible workloads. (Negative results on dense or small workloads will be rigorously measured and documented.)

---

## 3. Demarcation: Prior Art vs. TemporalGuard Innovations

| Research Aspect | Established Knowledge / Prior Art | TemporalGuard Specific Innovation |
|---|---|---|
| **Policy Verification** | Static snapshot reachability (Kano, Verikube, NPV). | Temporal verification across asynchronous rollout transition states. |
| **Consistent Updates** | OpenFlow two-phase packet tagging (Reitblatt) or switch flow-table scheduling (Netsynth, AllSynth). | Additive selector semantics, directional isolation shifts, and CNI endpoint-view convergence without packet tagging. |
| **State Reduction** | Dynamic Partial-Order Reduction (Flanagan & Godefroid). | Invariant-sensitive independence relation combined with conservative connectivity bounds (ICEP). |
| **Deployment Planning** | Round-based SDN switch updates. | Barrier-minimal sequence synthesis under explicit CNI synchronization models ($M_1..M_4$). |

---

## 4. Evaluation of Proposed Mechanisms

### 4.1 Invariant-Guided Connectivity Envelope Pruning (ICEP)
- **Concept**: For a state $s$ with a remaining set of pending policy operations, derive conservative connectivity bounds:
  $$\forall t \in Reach(s), \quad MustAllow(s, f) \implies Allowed(t, f) \implies MayAllow(s, f)$$
- **Certification Condition**: A future sub-tree rooted at $s$ is certified unconditionally safe if:
  $$\forall f \in ForbiddenFlows, MayAllow(s, f) = \text{false} \quad \land \quad \forall g \in RequiredFlows, MustAllow(s, g) = \text{true}$$
- **Feasibility Assessment**: ICEP exploits the monotonic properties of fixed subsets of additive allow rules and directional isolation bounds. It is mathematically sound under fixed workload identities and provides exponential state pruning in weakly coupled subgraphs.

### 4.2 Invariant-Preserving Partial-Order Reduction (IPOR)
- **Independence Relation**: Actions $a$ and $b$ are invariant-independent in state $s$ iff:
  1. Both $a$ and $b$ are enabled in $s$.
  2. Executing $a$ does not disable $b$, and vice versa ($Enablement\ Preservation$).
  3. $Apply(Apply(s, a), b) = Apply(Apply(s, b), a)$ ($Commutativity$).
  4. Neither $a$ nor $b$ modifies any flow decision in $F_I$ (the invariant flow set) across the intermediate states ($Property\ Invisibility$).
- **Soundness**: Condition 4 guarantees that intermediate invariant violations cannot be silently bypassed by commutativity shortcuts.

---

## 5. Formal Research Questions (RQ1–RQ10) & Hypotheses (H1–H7)

### Research Questions
- **RQ1**: Can Kubernetes network-policy updates be represented using a finite, mathematically defined state-transition model?
- **RQ2**: Can intermediate enforcement states violate security invariants even when initial and final configurations are secure?
- **RQ3**: Which properties of network-policy operations determine whether their ordering matters for security verification?
- **RQ4**: Can invariant-specific dependencies reduce unnecessary state-space exploration?
- **RQ5**: Can partial-order reduction preserve the existence of security counterexamples while reducing verification cost?
- **RQ6**: Can conservative connectivity bounds establish that entire regions of the transition state space are safe without individually exploring every state?
- **RQ7**: Can safe policy-update sequences be synthesized under explicit asynchronous enforcement assumptions?
- **RQ8**: How accurately do the modeled transition behaviors correspond to observations from a real Kubernetes cluster using Cilium?
- **RQ9**: Under which conditions does the proposed algorithm outperform existing or conventional verification strategies?
- **RQ10**: Under which conditions does the proposed reduction algorithm provide little or no benefit?

### Falsifiable Hypotheses
- **H1 (Transient Violation Detection)**: A verifier considering intermediate enforcement states identifies violations missed by final-state-only verification.
- **H2 (Verification Correctness)**: The proposed reduced verifier preserves the unsafe-state reachability verdict of exhaustive verification for all supported finite test models.
- **H3 (State-Space Reduction)**: Invariant-guided reduction decreases the number of unique states and transitions explored in suitable update workloads.
- **H4 (Verification Efficiency)**: The proposed algorithm reduces execution time or peak memory compared with exhaustive baselines on selected workload classes.
- **H5 (Safe Update Planning)**: A synthesized deployment plan executed under modeled synchronization assumptions avoids identified security violations.
- **H6 (Operational Model Validity)**: Observed Cilium enforcement behavior corresponds to at least one of TemporalGuard's operational models for tested scenarios.
- **H7 (Invariant-Sensitive Optimization)**: Invariant-specific dependency pruning provides measurable verification benefits over generic conservative reduction.
