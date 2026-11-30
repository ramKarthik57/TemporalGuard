# TemporalGuard — Comprehensive Literature Review

## 1. Introduction & Research Context
The deployment and maintenance of microsegmentation in cloud-native container orchestrators such as Kubernetes rely on declarative network policies (`networking.k8s.io/v1`). While existing research has made considerable progress in static verification of network policies, contemporary production environments frequently execute continuous policy rollouts and migrations. During these updates, changes to multiple policies do not take effect simultaneously across all nodes and endpoints. 

This literature review examines three converging bodies of work:
1. Cloud-native static network policy verification.
2. Consistent network updates in Software-Defined Networks (SDN).
3. State-space reduction and partial-order reduction in formal verification.

---

## 2. Cloud-Native Network Policy Verification

### 2.1 Kano: Efficient Cloud Native Network Policy Verification (Li et al., IEEE TNSM 2022)
- **Methodology**: Kano builds a reachability matrix using pod and namespace labels and normalizes NetworkPolicy objects. To address the $O(n^2)$ complexity of calculating end-to-end reachability across $n$ endpoints, Kano introduces a **prefiltration algorithm** that filters out irrelevant policy pairs before matrix generation, achieving near $O(n)$ verification on realistic configurations. It also supports incremental recomputation when policies change.
- **Limitation relative to TemporalGuard**: Kano operates exclusively under an **atomic snapshot paradigm**. It evaluates either the initial configuration $C_{initial}$ or the final configuration $C_{target}$. Kano does not model the distributed transition relation $C_{initial} \rightsquigarrow C_{target}$ where intermediate, non-atomic policy views exist across endpoints.

### 2.2 Verikube: Automatic and Efficient Verification for Container Network Policies (Kang & Shin, IEICE 2022)
- **Methodology**: Verikube represents container network policies using a specialized graph model to conserve memory, translating policy logic into first-order logic formulas solved via SMT (Z3). Notably, Verikube extends support beyond basic Kubernetes NetworkPolicy to Layer 4–7 Cilium Network Policies.
- **Limitation relative to TemporalGuard**: Like Kano, Verikube evaluates individual static configurations in isolation. It lacks any notion of temporal states, execution schedules, or transient security invariant checking during policy migration.

### 2.3 NPV: Fast Network Policy Verification for Cloud-Native Networking (Dong et al., IEEE ICDCS 2024)
- **Methodology**: NPV addresses extreme-scale Kubernetes deployments (exceeding 100,000 pods) by introducing policy-label bitwise compression and a namespace divide-and-conquer strategy. It demonstrates speedups of 139x to 651x over Kano and Verikube.
- **Limitation relative to TemporalGuard**: NPV focuses purely on accelerating static snapshot query latency. It does not model asynchronous event delivery, endpoint policy revision divergence, or the reachability of unsafe transient configurations.

---

## 3. Consistent Network Update Research (SDN Foundations)

### 3.1 Two-Phase Updates and Packet Consistency (Reitblatt et al., ACM SIGCOMM 2012)
- **Methodology**: Reitblatt et al. introduced the foundational abstractions of *per-packet consistency* (every packet is processed by either the old policy or the new policy, never an inconsistent mix) and *per-flow consistency*. This is implemented via a two-phase commit protocol utilizing version tagging in packet headers at ingress switches.
- **Applicability & Gap in Kubernetes**: Kubernetes datapaths (implemented via eBPF or iptables in CNI plugins) do **not** support packet version tagging across standard IP fabrics. Distributed CNI agents independently watch the Kubernetes API server and regenerate node-local BPF maps asynchronously. Two-phase packet tagging cannot be retrofitted into standard Kubernetes without replacing the underlying network infrastructure.

### 3.2 Update Scheduling & Algorithmic Complexity (Foerster et al., IEEE COMST 2018)
- **Methodology**: Foerster et al. survey the theoretical landscape of consistent network updates in SDNs where packet tagging is prohibited or resource-constrained. The survey details update scheduling, wherein switch flow-table modifications are ordered across discrete rounds. Transient policy compliance under such models is known to be NP-complete for general graph routing invariants.
- **Applicability & Gap in Kubernetes**: In SDNs, updates consist of discrete rule additions or modifications to ordered OpenFlow match-action tables with explicit priorities. In Kubernetes, NetworkPolicies possess **additive semantics** without priority levels, combined with **directional default-isolation shifts** (where introducing an empty or initial policy abruptly shifts a pod from default-allow to default-deny). These non-monotonic semantics require a specialized cloud-native transition model.

### 3.3 Network Update Synthesis (McClurg et al., PLDI 2015; Schmid et al., Computer Networks 2023)
- **Methodology**: *Netsynth* (PLDI 2015) uses model checking and Counterexample-Guided Inductive Synthesis (CEGIS) to synthesize safe update sequences for OpenFlow switches. *AllSynth* (2023) utilizes Binary Decision Diagrams (BDDs) for symbolic update synthesis.
- **Applicability & Gap in Kubernetes**: Both tools target flow-table rules in switches. They do not model the interaction between Kubernetes API operations (Create, Replace, Delete), watch notifications, and node-local endpoint regeneration in CNI daemons like Cilium.

---

## 4. Partial-Order Reduction & Formal Verification

### 4.1 Dynamic Partial-Order Reduction (Flanagan & Godefroid, ACM POPL 2005)
- **Methodology**: DPOR dynamically discovers dependencies between concurrently enabled transitions during state-space exploration of concurrent software, constructing persistent or sleep sets to avoid exploring interleaved execution paths that yield stuttering-equivalent states.
- **Adaptation in TemporalGuard**: In asynchronous policy updates, operations affecting disjoint pod selectors and namespaces commute in their datapath effects. However, naive POR that checks only final commutativity is unsound for safety properties: two commuting sequences may yield identical final states while one sequence traverses an unsafe transient configuration. TemporalGuard adapts POR by incorporating **invariant property visibility** into the independence relation: two transitions are independent only if they commute and neither transition alters any flow valuation referenced by the active security invariants.

---

## 5. Synthesis: Scientific Niche of TemporalGuard

| Dimension | Existing Cloud-Native Verifiers (Kano, Verikube, NPV) | Existing Consistent Update Synthesizers (Netsynth, AllSynth) | TemporalGuard (Proposed Contribution) |
|---|---|---|---|
| **Target Infrastructure** | Kubernetes / Container CNI | OpenFlow / SDN Hardware Switches | Kubernetes (`networking.k8s.io/v1`) & Cilium CNI |
| **System State Model** | Static snapshot ($C$) | Switch flow tables ($S_1, \dots, S_k$) | Asynchronous endpoint-view transition model ($M_1..M_4$) |
| **Policy Semantics** | Additive unions, label selectors | Match-action tables with integer priorities | Additive unions, directional isolation shifts, label selectors |
| **Verification Scope** | Static reachability ($C \models I$) | Transient loops & blackholes during switch updates | Temporal invariant safety ($AG\ I$) across asynchronous rollouts |
| **State Reduction** | Static prefiltration / bitwise compression | SMT / BDD symbolic exploration | Invariant-Guided Connectivity Envelopes (ICEP) + Invariant POR |
| **Deployment Planning** | None (advisory only) | Round-based switch update sequences | Barrier-minimal robust update sequence synthesis |
