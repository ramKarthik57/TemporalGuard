# TemporalGuard — Feature Support Matrix

This matrix formalizes the operational status of all network policy attributes within the TemporalGuard verification and planning engine.

| Feature Category | Attribute / Capability | Verification Status | Operational Handling in Engine |
|---|---|---|---|
| **API Version** | `networking.k8s.io/v1` | **Fully Supported** | Parsed, normalized, and validated. |
| **API Version** | `extensions/v1beta1`, `networking.k8s.io/v1alpha1` | **Unsupported** | Rejected (`UnsupportedFeatureError`). |
| **API Version** | `cilium.io/v2` (`CiliumNetworkPolicy`) | **Unsupported** | Rejected (`UnsupportedFeatureError`). |
| **Topology** | Namespaces ($\mathcal{N}$) | **Fully Supported** | Deterministic string identifiers and label maps. |
| **Topology** | Pods ($\mathcal{P}$) | **Fully Supported** | Static discrete inventory with immutable labels. |
| **Traffic Scope** | Pod-to-Pod (East-West) | **Fully Supported** | Evaluates source egress and destination ingress. |
| **Traffic Scope** | Pod-to-External (`ipBlock`) | **Unsupported** | Rejected with descriptive error. |
| **Traffic Scope** | HostNetwork Pods | **Unsupported** | Rejected if pod inventory contains `hostNetwork: true`. |
| **Protocols** | TCP | **Fully Supported** | Modeled as discrete connection attempts. |
| **Protocols** | UDP / SCTP | **Unsupported** | Rejected (`UnsupportedFeatureError`). |
| **Ports** | Explicit Numeric Ports ($1..65535$) | **Fully Supported** | Exact integer match against flow destination. |
| **Ports** | Wildcard Ports (omitted `ports` field) | **Fully Supported** | Matches all destination ports. |
| **Ports** | Named Ports (`port: "http"`) | **Unsupported** | Rejected with error explaining container spec requirement. |
| **Ports** | Port Ranges (`endPort`) | **Under Investigation** | Documented for future interval expansion. |
| **Selectors** | `matchLabels` | **Fully Supported** | Exact key-value label subset matching. |
| **Selectors** | `matchExpressions` (`In`, `NotIn`) | **Fully Supported** | Set membership over label values. |
| **Selectors** | `matchExpressions` (`Exists`, `DoesNotExist`) | **Fully Supported** | Label key presence/absence evaluation. |
| **Peer Selectors** | `podSelector` (intra-namespace) | **Fully Supported** | Scoped to policy's enclosing namespace. |
| **Peer Selectors** | `namespaceSelector` | **Fully Supported** | Matches all pods in selected namespaces. |
| **Peer Selectors** | Combined `namespaceSelector` + `podSelector` | **Fully Supported** | Conjunction: pod must match podSelector inside namespace matching namespaceSelector. |
| **Peer Selectors** | Multiple `from`/`to` peers | **Fully Supported** | Disjunction (additive union across peers). |
| **Isolation** | Directional Ingress Default | **Fully Supported** | Default-allow if unselected; isolated if selected. |
| **Isolation** | Directional Egress Default | **Fully Supported** | Default-allow if unselected; isolated if selected. |
| **Policy Types** | `policyTypes: ["Ingress"]` | **Fully Supported** | Isolates ingress only; egress remains unmanaged. |
| **Policy Types** | `policyTypes: ["Egress"]` | **Fully Supported** | Isolates egress only; ingress remains unmanaged. |
| **Policy Types** | `policyTypes: ["Ingress", "Egress"]` | **Fully Supported** | Isolates both ingress and egress directions. |
| **Policy Types** | Omitted `policyTypes` | **Fully Supported** | Normalized per K8s defaulting (Ingress always; Egress added if egress rules exist). |
| **Lifecycle** | Empty Ingress/Egress Rule List (`ingress: []`) | **Fully Supported** | Isolates direction and permits **zero** flows (Default Deny). |
| **Lifecycle** | Empty Peer List (`from: []` / omitted `from`) | **Fully Supported** | Allows from **all** pods within the cluster. |
| **State Models** | $M_0$ (Atomic / Final Snapshot) | **Fully Supported** | Evaluates target converged configuration. |
| **State Models** | $M_1$ (Sequential API Updates) | **Fully Supported** | Intermediate configurations with barrier convergence. |
| **State Models** | $M_2$ (Asynchronous Endpoint Views) | **Fully Supported** | Models divergent endpoint-local policy views. |
| **State Models** | $M_3$ (Cilium-Informed Operational Model) | **Provisional** | Calibrated against Cilium agent lifecycle. |
| **State Models** | $M_4$ (Controlled Synchronization Model) | **Fully Supported** | Verified barriers between update phases. |
| **Invariants** | Forbidden Connectivity ($I_{forbidden}$) | **Fully Supported** | Enforces $\neg Allowed(s, f)$ across all $s \in Reach(T)$. |
| **Invariants** | Required Connectivity ($I_{required}$) | **Fully Supported** | Enforces $Allowed(s, f)$ across all $s \in Reach(T)$. |
| **Pruning** | Invariant Connectivity Envelopes (ICEP) | **Fully Supported** | Directional bounds ($MustAllow, MayAllow$). |
| **Pruning** | Invariant Partial-Order Reduction (IPOR) | **Fully Supported** | Ample/persistent sets with invariant invisibility. |
