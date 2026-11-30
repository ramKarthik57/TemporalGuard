# TemporalGuard — Limitations & Threat to Validity (Revised)

## 1. Supported Scope & Threat Model Boundaries
- **Workload Identifiers**: Fixed pod and namespace sets during an individual transition. Dynamic pod creation, termination, migration, or label mutations during the rollout are outside the initial formal model.
- **Protocol & Ports**: Restricted to Layer 4 TCP connectivity with explicit numeric destination ports or wildcard port permissions. Named ports, port ranges, UDP, SCTP, and ICMP require explicit semantic extensions.
- **Network Scope**: East-West pod-to-pod traffic within the cluster. External CIDRs (`ipBlock`), egress to Internet, NodePort, and HostNetwork workloads require dedicated modeling.
- **Connection Tracking**: Focuses on new TCP connection establishment. Existing long-lived TCP connections governed by conntrack tables are not severed by NetworkPolicy additions in standard Linux conntrack unless explicit resets or Cilium conntrack eviction occurs.
- **Adversary & Infrastructure Assumptions**: Trusted Kubernetes API server and control plane; non-compromised CNI daemons and Linux kernels. TemporalGuard verifies configuration transitions against unintended connectivity or isolation loss, not resistance against active kernel or container escape exploits.

---

## 2. Abstraction Boundaries & Overapproximation Risks
- **Spurious Counterexamples in Conservative Models**: Overapproximated models (such as conservative asynchronous products $M_2$) may admit interleavings that are physically impossible in specific CNI implementations due to internal serialization (e.g., Cilium's serial event queue per endpoint). A violation found only in $M_2$ must be qualified as an abstract hazard until confirmed in $M_3$ or experimentally on the cluster.
- **Bound Looseness in ICEP**: In densely coupled workloads where almost all policies overlap on common selectors, conservative bounds $MayAllow$ and $MustAllow$ may remain inconclusive ($MayAllow = \text{true}, MustAllow = \text{false}$), forcing fallback to explicit state exploration.
- **POR Cycle Provisos & Acyclicity**: The initial transition system assumes finite update sequences without infinite retry cycles. If cyclic transition models are enabled, cycle provisos (e.g., the C3 condition in ample-set reduction) must be enforced to prevent livelock or unsound pruning.

---

## 3. Laboratory & Measurement Limitations
- **Probe Resolution vs. Transient Duration**: Physical eBPF datapath map updates in Cilium often complete within 5 to 50 milliseconds. Discrete active TCP probing at intervals of 10–50 ms may experience probe aliasing (missing ultra-short transient states). Controlled delay mechanisms or high-frequency Hubble ring-buffer event capture are required to observe transient windows.
- **Cluster Observability**: Policy revision counters (`cilium-dbg policy wait`) confirm that an agent has recomputed rules, but do not provide a global distributed snapshot across multi-node topologies without clock synchronization correlation.
