# TemporalGuard — Research Algorithm Specification

## 1. Overview of Verification Algorithms
TemporalGuard defines four distinct verification engines to support systematic ablation, correctness verification, and performance evaluation:
1. **TG-EXACT**: Reference exhaustive canonical-state verifier (correctness oracle).
2. **TG-ENV**: Verifier incorporating Invariant-Guided Connectivity Envelope Pruning (ICEP).
3. **TG-POR**: Verifier incorporating Invariant-Sensitive Partial-Order Reduction (IPOR).
4. **TG-HYBRID**: Integrated verifier applying ICEP safe-region pruning first, with IPOR ample-set expansion for unpruned states.

---

## 2. TG-EXACT — Reference Exhaustive Canonical Verifier

### 2.1 Algorithm Pseudocode
```python
def verify_exact(initial_state, transition_model, invariant_set, limits):
    """
    Exhaustive canonical state-space verifier.
    Acts as the authoritative correctness oracle.
    """
    if not invariant_set.evaluate(initial_state):
        witness = reconstruct_counterexample(initial_state, parent_map={})
        return VerificationResult(status="UNSAFE_WITHIN_MODEL", counterexample=witness)
    
    frontier = deque([initial_state])
    visited = set([initial_state])
    parent_map = {} # state -> (parent_state, action)
    metrics = SearchMetrics()
    
    while frontier:
        if limits.exceeded(metrics):
            return VerificationResult(status="UNKNOWN", reason="RESOURCE_LIMIT_EXCEEDED", metrics=metrics)
            
        current = frontier.popleft()
        metrics.expanded_states += 1
        
        enabled_actions = transition_model.get_enabled_actions(current)
        for action in enabled_actions:
            successors = transition_model.generate_successors(current, action)
            for succ in successors:
                metrics.generated_transitions += 1
                
                # Invariant Evaluation
                metrics.invariant_evaluations += 1
                if not invariant_set.evaluate(succ):
                    parent_map[succ] = (current, action)
                    witness = reconstruct_counterexample(succ, parent_map)
                    return VerificationResult(status="UNSAFE_WITHIN_MODEL", counterexample=witness, metrics=metrics)
                
                if succ not in visited:
                    visited.add(succ)
                    parent_map[succ] = (current, action)
                    frontier.append(succ)
                    metrics.unique_states += 1
                    
    return VerificationResult(status="SAFE_WITHIN_MODEL", metrics=metrics)
```

---

## 3. ICEP — Invariant-Guided Connectivity Envelope Pruning

### 3.1 Mathematical Foundation
Let $s$ be a search state. Let $\mathcal{R}(s)$ denote the conservative future state region representing all concrete states $t$ reachable from $s$ via the remaining pending update actions:
$$Reach(s) \subseteq \mathcal{R}(s)$$

For each endpoint $p \in \mathcal{P}$ and policy identity $k \in \mathcal{K}$, we define the **version domain** $\mathcal{V}_{domain}(s, p, k) \subseteq \mathcal{V}(k)$ as the set of all policy versions that could potentially be active on endpoint $p$ in any future state $t \in \mathcal{R}(s)$:
$$\mathcal{V}_{domain}(s, p, k) = \{\mathbf{E}_{views}(s, p, k)\} \cup \{v \mid (p, k, v) \in \mathbf{Q}_{pending}(s)\} \cup \{v \mid op(k, v) \in UnsubmittedOps(s)\}$$

### 3.2 Directional Bound Construction
For any directional flow $(p, peer, dir, dport)$ and active policy subset:
1. **$MaySelect_{dir}(s, p)$**: True iff at least one possible policy version in $\mathcal{V}_{domain}$ selects pod $p$ for direction $dir$:
   $$MaySelect_{dir}(s, p) \iff \exists k \in \mathcal{K}, \exists v \in \mathcal{V}_{domain}(s, p, k) \setminus \{\bot\} \text{ s.t. } [Match(v, p) \land dir \in Types(v)]$$
2. **$MustSelect_{dir}(s, p)$**: True iff there exists at least one policy identity $k$ such that **every** version in its future domain isolates pod $p$:
   $$MustSelect_{dir}(s, p) \iff \exists k \in \mathcal{K} \text{ s.t. } [\bot \notin \mathcal{V}_{domain}(s, p, k) \land \forall v \in \mathcal{V}_{domain}(s, p, k), (Match(v, p) \land dir \in Types(v))]$$
3. **$MayPermit_{dir}(s, f)$**: True iff some possible policy version in the domain grants an allow rule covering $f$:
   $$MayPermit_{dir}(s, f) \iff \exists k \in \mathcal{K}, \exists v \in \mathcal{V}_{domain}(s, peer(f), k) \setminus \{\bot\} \text{ s.t. } RuleAllows_{dir}(v, f)$$
4. **$MustPermit_{dir}(s, f)$**: True iff there exists a policy $k$ where **every** version in its future domain grants an allow rule covering $f$:
   $$MustPermit_{dir}(s, f) \iff \exists k \in \mathcal{K} \text{ s.t. } [\bot \notin \mathcal{V}_{domain}(s, peer(f), k) \land \forall v \in \mathcal{V}_{domain}(s, peer(f), k), RuleAllows_{dir}(v, f)]$$

### 3.3 Candidate Directional Bounds
Under the standard Kubernetes semantics ($DirectionAllowed = \neg Select \lor Permit$):
$$DirectionLower_{dir}(s, f) \triangleq \neg MaySelect_{dir}(s, endpoint(f)) \lor MustPermit_{dir}(s, f)$$
$$DirectionUpper_{dir}(s, f) \triangleq \neg MustSelect_{dir}(s, endpoint(f)) \lor MayPermit_{dir}(s, f)$$

### 3.4 End-to-End Connectivity Bounds
For flow $f = (src, dst, TCP, dport)$:
$$MustAllow(s, f) \triangleq DirectionLower_{egress}(s, f) \land DirectionLower_{ingress}(s, f)$$
$$MayAllow(s, f) \triangleq DirectionUpper_{egress}(s, f) \land DirectionUpper_{ingress}(s, f)$$

### 3.5 Safe-Region Certificate Pruning Condition
A state $s$ produces a valid `SafetyCertificate` pruning its entire future transition sub-tree iff:
$$(\forall f \in \mathcal{F}_{forbidden}, \ MayAllow(s, f) = \text{false}) \land (\forall g \in \mathcal{F}_{required}, \ MustAllow(s, g) = \text{true})$$

---

## 4. IPOR — Invariant-Sensitive Partial-Order Reduction

### 4.1 Ample-Set Conditions for Kubernetes Transitions
Let $Enabled(s)$ be the set of valid transitions in state $s$. IPOR selects a subset $Ample(s) \subseteq Enabled(s)$ satisfying the following classical ample-set conditions specialized with invariant visibility:

1. **Condition C0 (Non-emptiness)**:
   $$Ample(s) = \emptyset \iff Enabled(s) = \emptyset$$
2. **Condition C1 (Independence along alternative paths)**:
   Along every execution path in the full transition system starting from $s$, an action that is dependent on an action in $Ample(s)$ cannot be executed without an action in $Ample(s)$ being executed first.
3. **Condition C2 (Cycle Proviso / Stuttering Condition)**:
   If state $s$ is not fully expanded ($Ample(s) \neq Enabled(s)$), no action in $Ample(s)$ can lead to a state on the current search call-stack (preventing cycle-induced omission).
4. **Condition C3 (Invariant Property Visibility)**:
   If an action $a \in Enabled(s)$ modifies the permission or isolation state of any flow in $\mathcal{F}_I$ (the invariant flow set), then $a$ is classified as **visible**. If $Ample(s) \neq Enabled(s)$, all actions in $Ample(s)$ must be **invisible** with respect to $\mathcal{F}_I$.

### 4.2 Semantic Action Footprints & Dependency Extraction
For an action $a$, its semantic footprint $\mathcal{FP}(a)$ is computed as:
$$\mathcal{FP}(a) = \left(ReadRes(a), WriteRes(a), TargetPods(a), AffectedDirections(a), IsolationFlip(a), FlowsModified(a)\right)$$

Where:
- $IsolationFlip(a) = \text{true}$ if action $a$ adds the first isolating policy or deletes the last isolating policy for any pod $p \in TargetPods(a)$. An isolation flip conservatively marks **all** flows incident to pod $p$ in that direction as potentially modified.
- Two actions $a$ and $b$ are dependent ($Dep(a, b)$) if:
  1. $WriteRes(a) \cap (ReadRes(b) \cup WriteRes(b)) \neq \emptyset$, or
  2. $TargetPods(a) \cap TargetPods(b) \neq \emptyset \land AffectedDirections(a) \cap AffectedDirections(b) \neq \emptyset$, or
  3. Either action causes an $IsolationFlip$, or
  4. Both actions modify at least one shared invariant flow $f \in \mathcal{F}_I$.

### 4.3 Conservative Fallback
If candidate ample set generation fails to satisfy conditions C1, C2, or C3, the engine triggers **conservative fallback**:
$$Ample(s) \leftarrow Enabled(s)$$
Ensuring that reduction can never compromise verification soundness.
