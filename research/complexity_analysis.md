# TemporalGuard — Computational Complexity Analysis (Refined)

## 1. Parameters & Mathematical Notation

| Parameter | Definition | Typical Range |
|---|---|---|
| $n$ | Total number of API policy-update operations in the plan | $2 \le n \le 20$ |
| $k$ | Total number of distinct policy identities ($|\mathcal{K}|$) | $2 \le k \le 50$ |
| $e$ | Total number of enforcement endpoints ($|\mathcal{P}|$) | $3 \le e \le 200$ |
| $v$ | Maximum number of versions per policy identity (including absence $\bot$) | $2 \le v \le 4$ |
| $f$ | Number of invariant-relevant communication flow classes ($|\mathcal{F}_I|$) | $1 \le f \le 50$ |
| $b$ | Maximum number of synchronization stages | $0 \le b \le n$ |
| $m$ | Maximum number of uniquely identified pending events in flight ($m \le e \cdot n$) | $0 \le m \le 200$ |
| $r$ | Number of reachable canonical states | Model-dependent |
| $t$ | Number of generated transitions | Model-dependent |

---

## 2. State-Space Bounds across Operational Models

### 2.1 Model $M_1$ (Sequential API Updates)
In Model $M_1$, operations are executed in discrete steps with immediate cluster-wide convergence. Under deterministic update sequences with fixed prerequisites:
- The completed-operation subset uniquely determines the API desired configuration: $|\mathbf{C}_{desired}| \le 2^n$.
- All endpoints enforce the current desired configuration: $\forall p, \mathbf{E}_{views}(p) = \mathbf{C}_{desired}$.
- $\mathbf{Q}_{pending} = \emptyset$.
- Upper bound on reachable canonical states:
  $$|\mathcal{S}_{M_1}| \le 2^n$$
  For $n = 10$, $|\mathcal{S}_{M_1}| \le 1,024$. For $n = 16$, $|\mathcal{S}_{M_1}| \le 65,536$.

### 2.2 Model $M_2$ (Asynchronous Endpoint Views)
In Model $M_2$, update notifications propagate asynchronously to individual endpoints:
- Completed API operations: $2^n$ subsets.
- Desired policy configurations: $v^k$.
- Effective endpoint configurations: $v^{e \cdot k}$ combinations.
- Pending events: each operation generates at most $e$ pending events ($m \le e \cdot n$). As a set, there are up to $2^m$ pending event combinations.
- Synchronization stages: $(b + 1)$ stages.
- Theoretical state-space counting bound:
  $$|\mathcal{S}_{M_2}| \le 2^n \times v^{k \cdot (e + 1)} \times 2^m \times (b + 1)$$
  This worst-case exponential bound underscores why unconstrained asynchronous state spaces explode combinatorially, and why **ICEP region pruning** and **robust barrier synthesis ($M_4$)** are essential.

---

## 3. Algorithmic Operation Complexity

### 3.1 Semantic Flow Decision ($Eval(\mathcal{C}, f)$)
- **Selector Matching**: Matching pod and namespace selectors across $e$ endpoints takes $O(e \cdot |MatchExpressions|)$.
- **Directional Isolation**: Checking if an endpoint is selected takes $O(k)$.
- **Directional Permission**: Evaluating active allow rules for a flow $f$ takes $O(k \cdot |Rules|)$.
- **Per-State Cost for $f$ Invariant Flows**: $O(f \cdot k \cdot |Rules|)$.

### 3.2 Refined ICEP Joint Envelope Construction (`TG-ENV-JOINT`)
For state $s$:
- Traversal of version domains: For each of the $k$ policies and each of the $v$ versions in $\mathcal{V}_{domain}(p, k)$, compute $Select_k(v, f)$, $Permit_k(v, f)$, and $Block_k(v, f)$.
- Number of predicate evaluations per flow: $O(k \cdot v)$.
- Total envelope construction time across $f$ invariant flows:
  $$\mathcal{T}_{ICEP} = O(f \cdot k \cdot v)$$
- **Pruning Advantage**: If an envelope certifies safety at depth $j$ of an $n$-step plan, it prunes a sub-tree of size up to $O(2^{n-j})$ in $M_1$ (and even larger in $M_2$), replacing exponential path traversal with a single $O(f \cdot k \cdot v)$ certificate check.

### 3.3 IPOR Dependency & Ample-Set Computation
- Action footprint extraction $\mathcal{FP}(a)$ for $|Enabled(s)| \le n + m$ actions takes $O((n + m) \cdot e \cdot k)$ initialized once per scenario, and $O(1)$ lookups during search.
- Invariant visibility checking across $f$ invariant flows takes $O(|Ample(s)| \cdot f)$.
- Total per-state POR overhead: $O(|Enabled(s)| \cdot f)$.

---

## 4. Empirical Evaluation Trade-Offs (Negative Results E12)
1. **Fully Coupled Workload ($d = 1.0$)**: When every operation affects all endpoints and all invariant flows $\mathcal{F}_I$, no actions are independent, and envelopes remain inconclusive ($MayAllow = \text{true}, MustAllow = \text{false}$). Both ICEP and IPOR fall back to full expansion, incurring $O(f \cdot k \cdot v)$ bound overhead per state with $0\%$ pruning.
2. **Immediate Violation Discovery**: If an invariant violation occurs at depth 1 or 2, exhaustive search discovers it within milliseconds, whereas computing dependency graphs incurs minor fixed overhead.
   - TemporalGuard transparently measures and reports these overhead boundaries.
