# TemporalGuard — Computational Complexity Analysis

## 1. Parameters & Notation

| Parameter | Definition | Typical Range |
|---|---|---|
| $n$ | Total number of policy-update operations in the plan | $2 \le n \le 20$ |
| $p$ | Total number of policy identities ($|\mathcal{K}|$) | $2 \le p \le 50$ |
| $e$ | Number of relevant workloads/endpoints ($|\mathcal{P}|$) | $3 \le e \le 200$ |
| $f$ | Number of invariant-relevant communication flow classes ($|\mathcal{F}_I|$) | $1 \le f \le 50$ |
| $v$ | Maximum number of versions per policy identity | $2 \le v \le 4$ |
| $d$ | Dependency density ($0 \le d \le 1$, ratio of dependent operation pairs) | $0.0 \le d \le 1.0$ |
| $r$ | Number of reachable canonical states | Model-dependent |

---

## 2. State-Space Size Comparison: Schedules vs. Canonical States

### 2.1 Unreduced Execution Schedules ($B_1$)
For $n$ independent update operations, the number of distinct execution schedules (permutations) is:
$$|\text{Schedules}| = n!$$
For $n = 10$, $n! \approx 3.6 \times 10^6$. For $n = 20$, $n! \approx 2.4 \times 10^{18}$ (computationally intractable for naive enumeration).

### 2.2 Canonical State Space under Model $M_1$ ($B_2$ / TG-EXACT)
In Model $M_1$ (sequential API configurations with immediate convergence), each canonical state is uniquely identified by the subset of completed operations and current policy versions.
The number of reachable canonical states is bounded by:
$$|\mathcal{S}_{M_1}| \le 2^n$$
For $n = 10$, $2^{10} = 1,024$ states. For $n = 16$, $2^{16} = 65,536$ states. Memoized canonical-state exploration reduces search space by multiple orders of magnitude over factorial schedule enumeration.

### 2.3 State Space under Asynchronous Endpoint Model $M_2$
In Model $M_2$, endpoints observe updates asynchronously. If $e$ endpoints can independently lag or advance across $n$ operations:
$$|\mathcal{S}_{M_2}| \le 2^n \times v^{e \cdot p}$$
In the worst case (unconstrained asynchronous products with zero barriers), the state space grows exponentially in the number of endpoints. This theoretical upper bound highlights the necessity of:
1. Pruning safe regions early via ICEP.
2. Exploiting operational constraints (e.g., node-level serialization in $M_3$).
3. Synthesizing synchronization barriers ($M_4$) to collapse the product dimension.

---

## 3. Algorithmic Complexity Breakdown

### 3.1 Single State Semantic Evaluation
- **Selector Matching**: Matching pod and namespace selectors across $e$ endpoints takes $O(e \cdot |MatchExpressions|)$.
- **Flow Decision**: Evaluating direction permissions for $f$ invariant flows against $p$ active policies takes $O(f \cdot p \cdot |Rules|)$.
- **Per-State Cost**: $O(f \cdot p)$.

### 3.2 ICEP Connectivity Bound Construction
For a state $s$:
- Finding the future version domain $\mathcal{V}_{domain}(s, p, k)$ takes $O(n)$ where $n$ is the remaining pending operations.
- Computing $MaySelect, MustSelect, MayPermit, MustPermit$ across $f$ invariant flows takes $O(f \cdot p \cdot v)$.
- Total bound evaluation time per state: $O(f \cdot p \cdot v)$.
- **Pruning Payoff**: If an envelope certifies safety at depth $k$ of an $n$-step plan, it prunes a sub-tree of size $O(2^{n-k})$, saving $O(2^{n-k} \cdot f \cdot p)$ evaluations.

### 3.3 IPOR Dependency & Ample-Set Computation
- Computing action footprints $\mathcal{FP}(a)$ for $|Enabled(s)| \le n$ actions takes $O(n \cdot e \cdot p)$ at the root of the search, and $O(1)$ lookups per state.
- Ample set filtering against invariant flows $\mathcal{F}_I$ takes $O(n \cdot f)$.
- Total per-state POR overhead: $O(n \cdot f)$.

---

## 4. Worst-Case Scenarios & Negative Results (E12)
1. **Fully Coupled Workload ($d = 1.0$)**: When every operation modifies policies selecting all pods and all invariant flows $F_I$, no pair of transitions is independent, and conservative bounds remain inconclusive ($MayAllow = \text{true}, MustAllow = \text{false}$).
   - In this worst case, both ICEP and IPOR fall back to full expansion, incurring an $O(f \cdot p)$ overhead per state with $0\%$ reduction.
2. **Early Unsafe State**: If an invariant violation occurs at depth 1 or 2, exhaustive search discovers it almost instantly, whereas pre-computing dependencies introduces minor initial overhead.
   - TemporalGuard explicitly reports these negative trade-offs in accordance with research mandate AC10.
