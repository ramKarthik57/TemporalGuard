# Barrier-Minimal Robust Update Planning (BMRUP)

## 1. Algorithm Overview & Formal Mechanism

Given a fixed, dependency-valid sequence of administrative policy operations:
$$\mathcal{O}_{seq} = \langle o_1, o_2, \dots, o_n \rangle$$
the **Barrier-Minimal Robust Update Planning (BMRUP)** problem seeks to partition $\mathcal{O}_{seq}$ into the minimum number of batches $m$ (and thus the minimum number of intermediate synchronization barriers $m - 1$) such that every intermediate batch is robustly safe and complete under asynchronous CNI propagation ($M_4$).

---

## 2. Deployment Boundary Graph ($G_{BMRUP}$)

### Definition 2.1 (Boundary Vertices)
Let $V = \{0, 1, \dots, n\}$ be the set of boundary configurations.
Vertex $i \in V$ represents the fully converged, synchronized cluster configuration $\mathbf{C}_i$ resulting from the execution of the prefix $\langle o_1, \dots, o_i \rangle$.
- Vertex $0$: Initial converged configuration $s_0$.
- Vertex $n$: Final converged target configuration $\mathbf{C}_{target}$.

### Definition 2.2 (Candidate Batch $B(i, j)$)
For $0 \le i < j \le n$, the contiguous sub-sequence:
$$B(i, j) \triangleq \langle o_{i+1}, o_{i+2}, \dots, o_j \rangle$$
defines a candidate execution batch starting at converged boundary $\mathbf{C}_i$ and terminating with a synchronization barrier into boundary $\mathbf{C}_j$.

### Definition 2.3 (Batch Validity Predicate)
A directed edge $(i, j)$ exists in $G_{BMRUP}$ with unit weight $w(i, j) = 1$ iff:
$$BatchValid(i, j) \iff BatchSafetyVerified(i, j) \land BatchCompletionVerified(i, j)$$
Where:
1. $BatchSafetyVerified(i, j)$: All states reachable from $\mathbf{C}_i$ while submitting $B(i, j)$ and resolving pending events satisfy security invariant $I$.
2. $BatchCompletionVerified(i, j)$: Every maximal execution from $\mathbf{C}_i$ under batch $B(i, j)$ successfully drains $\mathbf{Q}_{pending}$ and converges into $\mathbf{C}_j$ without deadlock.

---

## 3. Dynamic Programming Formulation

Since edges only point forward ($i < j$), the boundary graph $G_{BMRUP}$ is a Directed Acyclic Graph (DAG) with $n+1$ vertices and at most $\frac{n(n+1)}{2}$ candidate edges.

The minimum-batch deployment plan corresponds to finding the shortest path from vertex $0$ to vertex $n$ in $G_{BMRUP}$:

### Recurrence Relation:
$$DP[0] = 0$$
$$DP[j] = \min_{0 \le i < j} \Big( DP[i] + 1 \;\Big|\; BatchValid(i, j) = \text{true} \Big), \quad \text{for } j \in \{1, \dots, n\}$$

### Plan Reconstruction:
- Let $pred[j]$ store the argmin predecessor $i$.
- If $DP[n] < \infty$, the optimal batch partition is reconstructed by backtracking from $n$ to $0$:
  $$\pi^* = \langle B(pred[n], n), \dots, B(0, pred[\dots]) \rangle$$
- Optimal internal barrier count:
  $$Barriers^*(\pi^*) = DP[n] - 1$$
- If $DP[n] = \infty$, the algorithm reports `NO_SAFE_PLAN_WITHIN_MODEL` for the fixed order $\mathcal{O}_{seq}$.

---

## 4. Formal Proof of Optimality & Batch Composition

### Theorem 4.1 (Batch Concatenation Soundness)
If $BatchValid(i, k)$ and $BatchValid(k, j)$ hold for boundaries $i < k < j$, then the sequential composition of batch $B(i, k)$ followed by barrier $\text{SYNC}_k$ followed by batch $B(k, j)$ is robustly safe and terminates in $\mathbf{C}_j$.

*Proof*:
1. By definition of $BatchValid(i, k)$, all states along every execution of $B(i, k)$ satisfy $I$.
2. By $BatchCompletionVerified(i, k)$, all executions drain $\mathbf{Q}_{pending}$ and converge to $\mathbf{C}_k$.
3. At boundary $k$, synchronization barrier $\text{SYNC}_k$ ensures $\mathbf{Q}_{pending} = \emptyset$ and effective datapath views match $\mathbf{C}_k$.
4. The post-barrier state is identical to the initial boundary of $B(k, j)$.
5. Since $BatchValid(k, j)$ guarantees safety and convergence to $\mathbf{C}_j$ from $\mathbf{C}_k$, the concatenated execution satisfies $I$ globally and converges to $\mathbf{C}_j$. $\blacksquare$

### Theorem 4.2 (Fixed-Order Minimum Barrier Optimality)
Let $\Pi(\mathcal{O}_{seq})$ denote the set of all robustly safe, globally synchronized deployment plans conforming to the fixed sequence $\mathcal{O}_{seq}$. If $DP[n] < \infty$, then the plan $\pi^*$ reconstructed by BMRUP achieves the strictly minimum intermediate barrier count:
$$|\text{Barriers}(\pi^*)| = \min_{\pi \in \Pi(\mathcal{O}_{seq})} |\text{Barriers}(\pi)|$$

*Proof*:
Every plan $\pi \in \Pi(\mathcal{O}_{seq})$ partitions $\{1, \dots, n\}$ into $m$ contiguous intervals $[i_0, i_1], [i_1, i_2], \dots, [i_{m-1}, i_m]$ with $0 = i_0 < i_1 < \dots < i_m = n$.
By Theorem 4.1, each interval $[i_{k-1}, i_k]$ must satisfy $BatchValid(i_{k-1}, i_k) = \text{true}$, meaning $(i_{k-1}, i_k)$ is a valid edge in $G_{BMRUP}$.
Thus, every valid plan $\pi$ is in one-to-one correspondence with a valid path from $0$ to $n$ in $G_{BMRUP}$ with length equal to the number of batches $m$.
Because $G_{BMRUP}$ is a DAG with positive edge weights ($w=1$), the dynamic program computes the exact shortest path from $0$ to $n$. Hence, $DP[n]$ is the global minimum number of batches, and $DP[n] - 1$ is the global minimum intermediate barrier count. $\blacksquare$

---

## 5. Handling Incomplete Edge Verification (Three-Valued Logic)

When resource limits (time or states) are exceeded during batch evaluation, $VerifyBatch(i, j)$ returns `UNKNOWN`:
1. **Verified Boundary Graph ($G_{verified}$)**: Contains only confirmed `VALID` edges. Shortest path yields a guaranteed *upper bound* $Cost_{UB}$.
2. **Optimistic Boundary Graph ($G_{optimistic}$)**: Contains `VALID` and `UNKNOWN` edges. Shortest path yields a theoretical *lower bound* $Cost_{LB}$.
3. **Optimality Classification**:
   - If $Cost_{UB} = Cost_{LB} < \infty$: The plan is **provably optimal** despite unverified edges!
   - If $Cost_{LB} < Cost_{UB} < \infty$: The plan is **valid but optimality is unproven** (`VALID_PLAN_OPTIMALITY_UNPROVEN`).
   - If $Cost_{UB} = \infty$ and $Cost_{LB} < \infty$: The planner reports `PLAN_SEARCH_INCOMPLETE`.
   - If $Cost_{UB} = Cost_{LB} = \infty$: The planner reports `NO_SAFE_PLAN_WITHIN_MODEL`.

---

## 6. Computational Complexity Analysis

1. **Candidate Batch Count**:
   $$N_{batches} = \sum_{k=1}^n (n - k + 1) = \frac{n(n + 1)}{2} = \mathcal{O}(n^2)$$
2. **Verification per Batch**:
   Evaluating batch $B(i, j)$ on Model $M_4$ explores state space of size $\mathcal{O}((j - i)! \cdot e^{j - i})$ in the worst case under unpruned explicit interleaving.
3. **ICEP Acceleration**:
   When `TG-ENV-JOINT` certifies an intermediate boundary $\mathbf{C}_i$ directly, the batch verification runtime drops to $\mathcal{O}(|\mathcal{P}| \cdot |\mathcal{K}|)$, reducing total planning time exponentially.
4. **Graph DP Runtime**:
   DAG shortest path takes $\mathcal{O}(V + E) = \mathcal{O}(n^2)$ operations, which is negligible compared to the underlying state verification.
