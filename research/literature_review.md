# TemporalGuard — Comprehensive Literature Review (Revised)

## 1. Introduction & Research Context
The deployment and maintenance of microsegmentation in cloud-native container orchestrators such as Kubernetes rely on declarative network policies (`networking.k8s.io/v1`). While existing research has made considerable progress in static verification and incremental re-verification of network policies, contemporary production environments frequently execute continuous policy rollouts and migrations. During these updates, changes to multiple policies do not take effect simultaneously across all nodes and endpoints. 

This literature review examines three converging bodies of work:
1. Cloud-native network policy verification (static and incremental).
2. Consistent network updates and update synthesis in Software-Defined Networks (SDN).
3. State-space reduction and partial-order reduction in formal verification.

### Candidate Research Gap Statement
> **The investigated cloud-native network-policy verification approaches primarily address configuration-level connectivity correctness and efficient re-verification. TemporalGuard investigates the verification of security invariants across asynchronous endpoint enforcement states arising during policy transitions.**

---

## 2. Cloud-Native Network Policy Verification

### 2.1 Kano: Efficient Cloud Native Network Policy Verification (Li et al., IEEE TNSM 2022)
- **Methodology**: Kano models Kubernetes NetworkPolicies using reachability matrices across pod and namespace labels. To address the $O(n^2)$ complexity of calculating end-to-end reachability across $n$ endpoints, Kano introduces a **prefiltration algorithm** that filters out irrelevant policy pairs before matrix generation, achieving near $O(n)$ verification on realistic configurations.
- **Incremental Verification Support**: Kano explicitly supports **incremental re-verification** and partial-update techniques. When a NetworkPolicy is added, updated, or deleted, Kano updates the corresponding reachability sub-matrices rather than recomputing the entire global matrix from scratch.
- **Distinction from TemporalGuard**: Kano verifies that each specific static configuration snapshot (or incrementally updated configuration snapshot) satisfies security constraints. However, Kano operates under a **configuration-level atomicity assumption**: it evaluates the initial configuration $C_{initial}$ and subsequent configurations $C_1, C_2, \dots, C_{target}$ as complete, converged system states. Kano does not model or verify the **asynchronous distributed transition states** ($C \rightsquigarrow C'$) wherein individual nodes and CNI endpoint agents temporarily hold divergent, non-atomic policy views during the rollout process.

### 2.2 Verikube: Automatic and Efficient Verification for Container Network Policies (Kang & Shin, IEICE 2022)
- **Methodology**: Verikube represents container network policies using a specialized graph model to conserve memory, translating policy logic into first-order logic formulas solved via SMT (Z3). Notably, Verikube extends support beyond basic Kubernetes NetworkPolicy to Layer 4–7 Cilium Network Policies.
- **Distinction from TemporalGuard**: Verikube evaluates individual static configurations in isolation. It lacks any representation of temporal transition systems, interleaved execution schedules, or transient security invariant checking during multi-policy migrations.

### 2.3 NPV: Fast Network Policy Verification for Cloud-Native Networking (Dong et al., IEEE ICDCS 2024)
- **Methodology**: NPV addresses extreme-scale Kubernetes deployments (exceeding 100,000 pods) by introducing policy-label bitwise compression and a namespace divide-and-conquer strategy, demonstrating speedups of 139x to 651x over Kano and Verikube.
- **Distinction from TemporalGuard**: NPV focuses purely on accelerating static snapshot query latency across namespaces. It does not model asynchronous event delivery, endpoint policy revision divergence, or the reachability of unsafe transient configurations during updates.

---

## 3. Consistent Network Update Research (SDN Foundations)

### 3.1 Two-Phase Updates and Packet Consistency (Reitblatt et al., ACM SIGCOMM 2012)
- **Methodology**: Reitblatt et al. introduced the foundational abstractions of *per-packet consistency* (every packet is processed by either the old policy or the new policy, never an inconsistent mix) and *per-flow consistency*. In OpenFlow networks, this is implemented via a two-phase commit protocol utilizing version tagging in packet headers at ingress switches.
- **Comparison with Kubernetes CNI Model**:
  - In OpenFlow SDN, a centralized controller installs versioned flow-table rules with explicit priority values and instructs border switches to stamp packets with configuration version bits.
  - In standard Kubernetes, network policy enforcement is decentralized across node-local CNI agents (e.g., Cilium, Calico). Standard Kubernetes `networking.k8s.io/v1` operates without packet-header versioning protocols. CNI agents watch the API server asynchronously and recompute node-local eBPF maps or iptables chains independently. While eBPF datapaths can theoretically be programmed to encapsulate custom metadata, standard Kubernetes networking does not provide a global two-phase commit mechanism for declarative NetworkPolicies.

### 3.2 Update Scheduling & Algorithmic Complexity (Foerster et al., IEEE COMST 2018)
- **Methodology**: Foerster et al. survey the theoretical landscape of consistent network updates in SDNs where packet tagging is prohibited or resource-constrained. The survey details update scheduling, wherein switch flow-table modifications are ordered across discrete rounds. Transient policy compliance under such models is known to be NP-complete for general graph routing invariants.
- **Comparison with Kubernetes Policy Semantics**: In SDNs, updates consist of discrete rule additions or modifications to ordered OpenFlow match-action tables with explicit priorities. In Kubernetes:
  - NetworkPolicies possess **additive semantics** without priority levels (permissions are the union of all applicable allow rules).
  - Directional isolation exhibits **non-monotonic shifts**: introducing an empty or initial isolating policy abruptly shifts an endpoint from default-allow to default-deny, while adding subsequent rules expands permissions. These semantics require a specialized cloud-native transition model.

### 3.3 Network Update Synthesis (McClurg et al., PLDI 2015; Schmid et al., Computer Networks 2023)
- **Methodology**: *Netsynth* (PLDI 2015) uses model checking and Counterexample-Guided Inductive Synthesis (CEGIS) to synthesize safe update sequences for OpenFlow switches. *AllSynth* (2023) utilizes Binary Decision Diagrams (BDDs) for symbolic update synthesis.
- **Comparison with TemporalGuard**: Both tools target flow-table rules in switches. TemporalGuard investigates update planning specifically for Kubernetes declarative resources, accounting for asynchronous API notification delivery, endpoint-view divergence, and barrier-based synchronization in CNI environments.

---

## 4. Partial-Order Reduction & Formal Verification

### 4.1 Foundations of Partial-Order Reduction (Flanagan & Godefroid, POPL 2005; Peled, 1993; Valmari, 1991)
- **Methodology**: Partial-Order Reduction (POR) methods—including persistent sets, ample sets, stubborn sets, and dynamic partial-order reduction (DPOR)—reduce the state space explored during model checking by exploring only representative interleavings of independent concurrent operations.
- **Established Principles**: Transition commutativity, enabledness preservation, and property visibility are long-established formal methods principles.
- **TemporalGuard Adaptation (IPOR)**: IPOR is a **domain-specific adaptation** of established POR theory to Kubernetes network policy transitions. Rather than claiming novelty in the underlying POR theory, TemporalGuard focuses on:
  1. Deriving conservative semantic action footprints from Kubernetes NetworkPolicy specifications (tracking selector overlaps, directional isolation shifts, and additive permission modifications).
  2. Defining an invariant-sensitive independence relation where transitions are independent only if they commute, preserve mutual enablement, and do not alter any flow referenced by the active security invariant set ($F_I$).
  3. Proving that intermediate invariant violations ($AG\ I$) are preserved under the reduced search graph.

---

## 5. Synthesis: Detailed Comparative Taxonomy

| System / Methodology | Verification Scope | Target Infrastructure | State Model | Handling of Asynchronous Rollouts | State Reduction Mechanism |
|---|---|---|---|---|---|
| **Kano** (IEEE TNSM 2022) | Static reachability & incremental re-verification | Kubernetes NetworkPolicies | Static reachability matrix (snapshot) | None (Assumes instantaneous atomic configuration change) | Prefiltration algorithm ($O(n^2) \to O(n)$) |
| **Verikube** (IEICE 2022) | Static policy constraints & L4–L7 rules | Kubernetes & Cilium policies | Policy graph & SMT encoding | None (Evaluates isolated static configurations) | Graph contraction & SMT solving |
| **NPV** (IEEE ICDCS 2024) | Static reachability at massive scale | Kubernetes NetworkPolicies | Compressed bitsets & namespace partitions | None (Evaluates static snapshots across namespaces) | Bitwise compression & namespace divide-and-conquer |
| **Reitblatt et al.** (ACM SIGCOMM 2012) | Per-packet & per-flow consistency | OpenFlow / SDN switches | Switch flow tables with packet version tags | Synchronized via 2-phase packet version tagging | Packet tagging avoids exploring intermediate combinations |
| **Netsynth** (ACM PLDI 2015) | Transient routing loops & blackholes | OpenFlow switches | Switch flow-table update sequences | Ordered discrete switch update rounds | LTL model checking & CEGIS synthesis |
| **AllSynth** (Computer Networks 2023) | Temporal safety during updates | SDN switches | Symbolic BDD state transition system | Discrete asynchronous switch updates | BDD-based symbolic state exploration |
| **TemporalGuard** (ICICC 2027) | Temporal invariant safety ($AG\ I$) | Kubernetes `networking.k8s.io/v1` & Cilium CNI | Asynchronous endpoint-view transition models ($M_1..M_4$) | Explicitly models non-atomic API watches & endpoint views | Invariant-Guided Connectivity Envelopes (ICEP) + Invariant-Sensitive POR |
