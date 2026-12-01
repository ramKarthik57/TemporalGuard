# TemporalGuard — Publication-Oriented Algorithm Pseudocode

### Algorithm 1: `TG-EXACT` (Eager Canonical-State BFS)
1. Initialize `visited = {s0}`, `queue = [s0]`.
2. Check invariants on `s0`; if violated, return `UNSAFE_WITHIN_MODEL` with empty witness.
3. While `queue` non-empty and within `(timeout, max_states, max_transitions)`:
   - Pop `s` from `queue`; for each `act` in `model.get_enabled_actions(s)` and `succ` in `model.generate_successors(s, act)`:
     - Evaluate invariants on `succ`; if violated, reconstruct trace and return `UNSAFE_WITHIN_MODEL`.
     - If `succ not in visited`: add `succ` to `visited` and `queue`.
4. Return `SAFE_WITHIN_MODEL`.

### Algorithm 2: `FutureVersionDomainBuilder`
1. Given state `s`, collect all `PolicyIdentity` keys from `model._operations` and `model._policy_registry`.
2. For each endpoint `e` and policy `k`:
   - `Domain(s, e, k) = {current_view(s, e, k)} U {evt.version for evt in pending_events(s) on (e,k)} U {op.target_version for op in uncompleted_ops(s) on k}`.

### Algorithm 3: `DirectionalConnectivityBounds` (Joint ICEP)
1. For each policy `k` in `Domain(s, e)`:
   - Compute `MaySelect_k`, `MustSelect_k`, `MayPermit_k`, `MustPermit_k`, and `MayBlock_k = any(Select(v) and not Permit(v) for v in D_k)`.
2. `JointLower = any(MustPermit_k) or not any(MayBlock_k)`.
3. `Upper = not any(MustSelect_k) or any(MayPermit_k)`.
4. Return `(JointLower, Upper)`.

### Algorithm 4: `EnvelopePruningVerifier` (`TG-ENV-JOINT` / `TG-ENV-BASIC`)
1. Run `TG-EXACT` BFS loop, but upon popping `s` from `queue`:
   - Build `D(s)` via Algorithm 2 and compute `(low, up)` via Algorithm 3 for each invariant flow.
   - If all forbidden flows have `up == False` and all required flows have `low == True`:
     - Emit `SafetyCertificate(s)` and `continue` (prune descendants of `s`).

### Algorithm 5: `CertificateChecker` (Zero-Trust Validation)
1. Verify SHA-256 content digest, `state_hash`, `model_name`, and `certified_invariants` completeness.
2. Recompute `D(s)` (Alg. 2) and `(low, up)` (Alg. 3) from scratch; reject if any bound mismatches or fails invariant safety.

### Algorithm 6: `BMRUP` (`BarrierOptimizer`)
1. Compute converged boundary configurations $C_0, \dots, C_n$ for fixed operation sequence $\langle o_1, \dots, o_n \rangle$.
2. For $0 \le i < j \le n$, verify batch $(i, j)$ from $C_i$ under `ModelM2` (with ICEP/cache) $\to$ edge validity $\in \{\text{VALID}, \text{INVALID}, \text{UNKNOWN}\}$.
3. Run DAG shortest-path DP over `VALID` edges (`cost_ub`) and `VALID U UNKNOWN` edges (`cost_lb`).
4. If `cost_ub` is None: return `PLAN_SEARCH_INCOMPLETE` if `cost_lb` exists else `NO_SAFE_PLAN_WITHIN_MODEL`.
5. Reconstruct plan and validate via `ExactPlanValidator`; return `ROBUST_SAFE_PLAN_FOUND` iff valid.

### Algorithm 7: `PartialOrderVerifier` / `HybridVerifier` (`TG-POR`, `TG-IPOR`, `TG-HYBRID`)
1. In `TG-HYBRID`, first attempt Algorithm 4 safe-region certification upon popping `s`.
2. Otherwise compute `ample(s)`: select invisible `COMMIT_ENDPOINT` actions on a single endpoint `ep` if `has_future_dependent_op` is False and all actions in `ample(s)` are independent of `enabled(s) \ ample(s)`; else fall back to `enabled(s)`.
