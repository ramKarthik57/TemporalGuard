# TemporalGuard — Limitations & Threat to Validity

## 1. Supported Scope & Threat Model Boundaries
- **Workload Identifiers**: Fixed pod and namespace sets during an individual transition. Pod creation, termination, migration, or label mutations during the rollout are outside the initial formal model.
- **Protocol & Ports**: Restricted to Layer 4 TCP connectivity with explicit destination ports. UDP, SCTP, ICMP, and port ranges require explicit extensions.
- **Network Scope**: East-West pod-to-pod traffic within the cluster. External CIDRs (`ipBlock`), egress to Internet, NodePort, and HostNetwork workloads require dedicated modeling.
- **Connection Tracking**: Focuses on new TCP connection establishment. Existing long-lived TCP connections governed by conntrack tables are not severed by NetworkPolicy additions in standard Linux conntrack unless explicit resets or Cilium conntrack eviction occurs.

---

## 2. Abstraction Boundaries & Overapproximation Risks
- **Spurious Counterexamples in Conservative Models**: Overapproximated models (such as conservative asynchronous products $M_2$) may admit interleavings that are physically impossible in specific CNI implementations due to internal serialization (e.g., Cilium's serial event queue per endpoint). A violation found only in $M_2$ must be qualified as an abstract hazard until confirmed in $M_3$ or experimentally on the cluster.
- **Bound Looseness in ICEP**: In densely coupled workloads where almost all policies overlap on common selectors, conservative bounds $MayAllow$ and $MustAllow$ may remain inconclusive ($MayAllow = \text{true}, MustAllow = \text{false}$), forcing fallback to explicit state exploration.

---

## 3. Laboratory & Measurement Limitations
- **Probe Resolution vs. Transient Duration**: Physical eBPF datapath map updates in Cilium often complete within 5 to 50 milliseconds. Discrete active TCP probing at intervals of 10–50 ms may experience probe aliasing (missing ultra-short transient states). Controlled delay mechanisms or high-frequency Hubble ring-buffer event capture are required to observe transient windows.
