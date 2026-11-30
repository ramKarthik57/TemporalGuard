# TemporalGuard — System Architecture Specification

## 1. Architectural Philosophy
TemporalGuard is structured according to strict architectural separation of concerns:
1. **Decoupled Verification Core**: The policy semantic evaluator, state-space generator, reduction engines (ICEP, IPOR), and planner are written in pure, deterministic Python with zero external daemon, kernel, or container runtime dependencies.
2. **Defensive Formal Boundaries**: The transition relation $T = (S, s_{initial}, A, \rightarrow, Goal)$ and invariant checking logic treat CNI observations as empirical validation traces rather than embedding cluster calls into inner verification loops.
3. **Pluggable Operational Models**: Verification engines evaluate safety against parameterized operational models ($M_0..M_4$), enabling systematic ablation and overapproximation comparisons.

---

## 2. High-Level Modular Decomposition

```
+-----------------------------------------------------------------------------------+
|                                PRESENTATION LAYER                                 |
|  CLI Commands (verify, compare, plan) | JSON / DOT Report Generators | Metrics    |
+-----------------------------------------------------------------------------------+
                                          |
+-----------------------------------------------------------------------------------+
|                              SAFE PLANNING LAYER                                  |
|  Sequential Planner | Robust Planner | Barrier Model | Plan Safety Validator     |
+-----------------------------------------------------------------------------------+
                                          |
+-----------------------------------------------------------------------------------+
|                              VERIFICATION LAYER                                   |
|  TG-EXACT (Reference Oracle) | TG-POR (Ample-Set POR) | TG-ENV (ICEP Bounds)     |
|  TG-IG (Dependency Closure)  | TG-HYBRID (Combined)   | Counterexample Replay    |
+-----------------------------------------------------------------------------------+
                                          |
+-----------------------------------------------------------------------------------+
|                           FORMAL STATE MODELING LAYER                             |
|  Canonical State Encoder | Transition Relations (M0-M4) | Dependency Graph       |
+-----------------------------------------------------------------------------------+
                                          |
+-----------------------------------------------------------------------------------+
|                         NETWORK POLICY SEMANTIC LAYER                             |
|  Label & MatchExpression Evaluator | Directional Isolation | Additive Allow Union|
|  Effective Connectivity Engine     | Canonical Normalizer                        |
+-----------------------------------------------------------------------------------+
                                          |
+-----------------------------------------------------------------------------------+
|                           INPUT & VALIDATION LAYER                                |
|  Manifest Loader (PyYAML Safe) | Pydantic Schema Validator | Feature Detector    |
+-----------------------------------------------------------------------------------+
                                          |
+-----------------------------------------------------------------------------------+
|                         KUBERNETES LABORATORY (STAGE 8)                           |
|  Kind Cluster Manager | Cilium Adapter | Probe Manager | Event Observer           |
+-----------------------------------------------------------------------------------+
```

---

## 3. Data Flow Architecture

```mermaid
flowchart TD
    YAML["Kubernetes Manifests & Invariant YAML"] --> Loader["Input & Normalization Engine"]
    Loader --> Norm["Canonical Normalized Configuration"]
    Norm --> Semantics["Policy Semantic Evaluator"]
    Semantics --> StateModel["State Transition Generator (M0-M4)"]
    
    subgraph "Verification Engine"
        StateModel --> Oracle["TG-EXACT (Exhaustive Canonical Search)"]
        StateModel --> POR["TG-POR (Ample-Set Invariant Reduction)"]
        StateModel --> ENV["TG-ENV (ICEP Conservative Envelopes)"]
        StateModel --> HYB["TG-HYBRID (Integrated ICEP + IPOR)"]
    end
    
    Oracle --> Verdict["Verification Result (SAFE / UNSAFE / UNKNOWN)"]
    POR --> Verdict
    ENV --> Verdict
    HYB --> Verdict
    
    Verdict --> CE["Counterexample Trace Replay"]
    Verdict --> Planner["Robust Safe Plan Synthesizer"]
    Planner --> PlanOutput["Barrier-Minimal Execution Sequence"]
    
    PlanOutput -.-> Lab["Kubernetes + Cilium Laboratory (WSL2)"]
    Lab -.-> Telemetry["Observed eBPF Traces & Discrepancies"]
```

---

## 4. Module Interface Specifications

### 4.1 Parser & Normalizer (`temporalguard.parser`)
- **Input**: Raw YAML strings / manifest paths.
- **Output**: Immutable `NormalizedPolicySet`, `WorkloadInventory`, `InvariantSet`.
- **Validation**: Rejects unsupported API versions, named ports, external CIDRs, and protocol extensions via `UnsupportedFeatureError`.

### 4.2 Semantics Engine (`temporalguard.semantics`)
- **Core Functions**:
  - `evaluate_selector(selector: Selector, target_labels: Dict[str, str]) -> bool`
  - `evaluate_directional_isolation(policies: Sequence[Policy], pod: Pod, direction: Direction) -> bool`
  - `evaluate_flow_permission(policies: Sequence[Policy], flow: Flow) -> bool`
  - `evaluate_connectivity(policies: Sequence[Policy], flow: Flow) -> bool`

### 4.3 State Modeling & Transitions (`temporalguard.transitions`)
- **Core Classes**:
  - `CanonicalState`: Immutable tuple with precomputed hash and structural equality.
  - `Action`: Distinct update operation (`CREATE`, `REPLACE`, `DELETE`, `DELIVER`, `SYNC_BARRIER`).
  - `TransitionRelation`: Interface computing `enabled(state) -> List[Action]` and `successors(state, action) -> List[CanonicalState]`.

### 4.4 Verification Engines (`temporalguard.verification`)
- **TG-EXACT**: Reference exhaustive BFS/DFS exploring canonical reachable states.
- **TG-POR**: Computes ample sets $Ample(s) \subseteq Enabled(s)$ preserving invariant visibility.
- **TG-ENV**: Evaluates conservative connectivity envelopes over pending operations; emits `SafetyCertificate` to prune entire safe sub-trees.
- **TG-HYBRID**: Evaluates ICEP safe-region certificates first; if inconclusive, falls back to ample-set POR expansion.
