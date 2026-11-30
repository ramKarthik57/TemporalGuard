# TemporalGuard — Formal Threat Model

## 1. System Context & Overview
TemporalGuard models the distributed enforcement of declarative network policies in a Kubernetes cluster during configuration transitions. The threat model addresses unintended network connectivity (security violations) and unintended connection drops (availability regressions) that manifest transiently during asynchronous policy rollouts.

---

## 2. Adversary Model & Assumptions

### 2.1 Trust Assumptions (Out-of-Scope Adversaries)
1. **Control Plane Integrity**: The Kubernetes API server, `etcd` persistence engine, and admission controllers are trusted and operate according to documented API specifications. Compromised API servers or forged admission webhooks are out of scope.
2. **Cluster Administrator**: The cluster administrator issuing NetworkPolicy changes is authorized and non-malicious. Transitions are legitimate policy migrations.
3. **Node & Kernel Integrity**: The underlying host Linux kernel, eBPF verifier, container runtime, and physical network fabric are trusted. Privilege escalation, container breakouts, kernel memory corruption, and hardware-level network tampering are outside the verification scope.
4. **CNI Agent Integrity**: Node-local CNI daemons (e.g., `cilium-agent`) correctly compile declared policies into local eBPF maps or iptables rules without malicious modification.

### 2.2 Threat Capabilities (In-Scope Risks)
1. **Curious or Compromised Workload**: A pod running inside an authorized cluster namespace attempts network communication with another pod during a policy migration window. The workload does not need elevated privileges; it simply sends standard Layer 4 TCP packets.
2. **Asynchronous Propagation Exploitation**: Because policy updates are delivered via asynchronous API server watch notifications and compiled independently on each node, different endpoints may temporarily enforce mismatched policy revisions.
   - Example Hazard: Pod $A$ may apply an updated egress policy permitting egress to Pod $B$, while Pod $B$ has not yet applied the corresponding ingress policy, causing connection failure.
   - Example Hazard: An isolating policy for Pod $B$ is deleted before a replacing policy is created, temporarily returning Pod $B$ to default-allow and exposing sensitive services to unauthorized workloads.
3. **Availability Regression**: Authorized, business-critical workloads experience temporary disconnection during a policy update due to unintended isolation flips or ordering hazards.

---

## 3. Security Invariant Classes

### 3.1 Forbidden Connectivity ($I_{forbidden}$)
Ensures that no communication is permitted between restricted workload sets at any point during the transition:
$$\forall s \in Reach(T), \quad \neg Allowed(s, f) \quad (\forall f \in \mathcal{F}_{forbidden})$$
*Security Objective*: Prevent unauthorized data exfiltration, lateral movement, or exposure of isolated microservices.

### 3.2 Required Connectivity ($I_{required}$)
Ensures that essential communication channels remain continuously authorized throughout the rollout:
$$\forall s \in Reach(T), \quad Allowed(s, f) \quad (\forall f \in \mathcal{F}_{required})$$
*Availability Objective*: Prevent service outage or broken dependencies during rolling configuration migrations.

### 3.3 Temporal Invariant Formulation
The composite invariant $I(s)$ is:
$$I(s) = \left(\bigwedge_{f \in \mathcal{F}_{forbidden}} \neg Allowed(s, f)\right) \land \left(\bigwedge_{g \in \mathcal{F}_{required}} Allowed(s, g)\right)$$
TemporalGuard verifies the restricted temporal safety property:
$$AG\ I \iff \forall s \in Reach(T, s_{initial}), \ I(s) = \text{true}$$
