# TemporalGuard — System Scope Specification

## 1. Core Research Scope (Supported Features)
The initial research release of TemporalGuard targets East-West microsegmentation transitions in Kubernetes clusters:

1. **Standard Kubernetes Resource Specification**:
   - `networking.k8s.io/v1` `NetworkPolicy`.
2. **Workload Model**:
   - Discrete, finite set of pods $\mathcal{P}$ distributed across a finite set of namespaces $\mathcal{N}$.
   - Fixed pod labels $L(p)$ and namespace labels $NL(n)$ during any single verified update plan.
   - Workload identity mapping: $p \mapsto (NS(p), L(p))$.
3. **Traffic Classes**:
   - East-West pod-to-pod communication.
   - Protocol: Layer 4 TCP.
   - Ports: Explicit numeric destination ports ($1 \le port \le 65535$) and wildcard destination ports (all ports).
   - Connection Phase: Initial TCP connection establishment (SYN handshake).
4. **Policy Transition Operations**:
   - `CREATE_POLICY`: Addition of a new `NetworkPolicy` version.
   - `REPLACE_POLICY`: Modification/update of an existing `NetworkPolicy`.
   - `DELETE_POLICY`: Complete removal of a `NetworkPolicy`.
5. **Policy Semantics**:
   - Namespace-scoped policies.
   - Pod selectors (`matchLabels`, `matchExpressions` with operators `In`, `NotIn`, `Exists`, `DoesNotExist`).
   - Ingress and egress rules with `podSelector`, `namespaceSelector`, and combined peer clauses.
   - Additive permission unions (disjunction of allow rules).
   - Directional isolation defaults (default-allow when unisolated; default-deny with additive exceptions when isolated).
6. **Security Invariant Specifications**:
   - Forbidden connectivity invariants ($I_{forbidden}$).
   - Required connectivity invariants ($I_{required}$).

---

## 2. Unsupported & Excluded Features
The following features are **explicitly unsupported** in the initial formal model. Input manifests containing these fields are detected by the parser and rejected with an explicit `UnsupportedFeatureError`:

| Feature | Justification & Architectural Boundary |
|---|---|
| **Named Ports** | Port resolution requires Kubernetes Service/Container spec introspection; numeric ports decouple policy verification from container spec states. |
| **Port Ranges** (`endPort`) | Introduces interval arithmetic; deferred until the scalar port verifier is fully validated. |
| **External CIDRs / `ipBlock`** | North-South external traffic involves cluster edge routing, BGP, and node IP tables; scope is East-West pod-to-pod. |
| **UDP & SCTP** | Connectionless datagram tracking differs fundamentally from TCP connection initiation semantics. |
| **Connection Tracking (Conntrack)** | Established connections persist across policy updates until timeout or RST; TemporalGuard models *new* connection initiation. |
| **Service ClusterIP / NodePort / Ingress** | Kube-proxy / CNI NAT rewriting occurs prior to policy evaluation; direct pod-to-pod flow modeling isolates policy logic. |
| **Host-Networked Pods** | Bypass standard veth / CNI datapath isolation chains. |
| **Dynamic Pod Lifecycle during Rollout** | Pod creation, deletion, or rescheduling during an ongoing update requires joint scheduler-network verification. |
| **Cilium Custom Resources (`CiliumNetworkPolicy`)** | L7 DNS, HTTP, Kafka rules; focus is standard upstream Kubernetes NetworkPolicy semantics. |
| **Multi-Cluster Networking** | Cluster mesh routing and cross-cluster service discovery are out of scope. |
