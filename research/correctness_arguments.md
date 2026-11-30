# TemporalGuard — Formal Correctness Arguments & Lemmas

This document details the formal proofs, lemmas, and mathematical arguments supporting the soundness of TemporalGuard's verification and pruning algorithms.

---

## 1. Lemma 1: Monotonicity of Additive Allow Rules
**Lemma Statement**: Let $\mathcal{C}$ be an effective policy configuration where pod $p$ is isolated in direction $dir$. Adding a new allow rule $r$ to $\mathcal{C}$ without altering the isolation status of $p$ can only expand or preserve permitted flows:
$$\forall f \in \mathcal{F}, \quad Permit_{dir}(\mathcal{C}, f) \implies Permit_{dir}(\mathcal{C} \cup \{r\}, f)$$
*Proof*:
In standard Kubernetes, $Permit_{dir}(\mathcal{C}, f) \iff \bigvee_{pol \in \mathcal{C}} RuleAllows_{dir}(pol, f)$.
Since disjunction over finite boolean terms is monotonically non-decreasing with respect to the addition of disjuncts, adding rule $r$ satisfies:
$$\left(\bigvee_{pol \in \mathcal{C}} RuleAllows_{dir}(pol, f)\right) \lor RuleAllows_{dir}(r, f) \ge \bigvee_{pol \in \mathcal{C}} RuleAllows_{dir}(pol, f)$$
Thus, existing permitted flows remain permitted. $\blacksquare$

---

## 2. Lemma 2: Non-Monotonicity of Directional Isolation Shifts
**Lemma Statement**: Introducing a policy $pol$ to an unisolated endpoint $p$ does **not** satisfy monotonicity for all flows.
*Proof by Counterexample*:
Suppose pod $p$ has no active ingress policies ($Select_{ingress}(\mathcal{C}, p) = \text{false}$). Then for all incoming flows $f$ destined to $p$:
$$DirectionAllowed_{ingress}(\mathcal{C}, f) = \neg Select_{ingress}(\mathcal{C}, p) \lor Permit_{ingress}(\mathcal{C}, f) = \text{true} \lor \dots = \text{true}$$
Now let policy $pol_{new}$ be created selecting $p$ with an empty ingress rule list ($ingress: []$).
Then $Select_{ingress}(\mathcal{C} \cup \{pol_{new}\}, p) = \text{true}$, while $Permit_{ingress}(\mathcal{C} \cup \{pol_{new}\}, f) = \text{false}$.
Hence:
$$DirectionAllowed_{ingress}(\mathcal{C} \cup \{pol_{new}\}, f) = \text{false} \lor \text{false} = \text{false}$$
The permitted flow $f$ was revoked by adding a policy. Therefore, isolation shifts are non-monotonic, establishing the requirement that any action causing an $IsolationFlip$ must be classified as dependent with all directional flows. $\blacksquare$

---

## 3. Theorem 1: Soundness of Directional Connectivity Bounds (ICEP)
**Theorem Statement**: For any state $s$, any concrete reachable future state $t \in Reach(s)$, any direction $dir$, and any flow $f$:
$$DirectionLower_{dir}(s, f) \implies DirectionAllowed_{dir}(t, f) \implies DirectionUpper_{dir}(s, f)$$

*Proof*:
Recall the definition: $DirectionAllowed_{dir}(t, f) = \neg Select_{dir}(t, endpoint(f)) \lor Permit_{dir}(t, f)$.

1. **Lower Bound ($DirectionLower \implies Allowed$)**:
   $DirectionLower_{dir}(s, f) = \neg MaySelect_{dir}(s, p) \lor MustPermit_{dir}(s, f)$.
   - Case A: $\neg MaySelect_{dir}(s, p)$ holds. By definition of $MaySelect$, no policy version in $\mathcal{V}_{domain}(s, p)$ can isolate $p$. Since $t \in Reach(s)$, its active policies are drawn from $\mathcal{V}_{domain}$. Thus $Select_{dir}(t, p) = \text{false}$, which implies $\neg Select_{dir}(t, p) = \text{true}$, making $DirectionAllowed_{dir}(t, f) = \text{true}$.
   - Case B: $MustPermit_{dir}(s, f)$ holds. By definition of $MustPermit$, there exists a policy $k$ present in all reachable states of $\mathcal{R}(s)$ that grants an allow rule covering $f$. Thus $Permit_{dir}(t, f) = \text{true}$, making $DirectionAllowed_{dir}(t, f) = \text{true}$.
   In both cases, $DirectionAllowed_{dir}(t, f)$ is guaranteed true.

2. **Upper Bound ($Allowed \implies DirectionUpper$)**:
   We prove the contrapositive: $\neg DirectionUpper_{dir}(s, f) \implies \neg DirectionAllowed_{dir}(t, f)$.
   $\neg DirectionUpper_{dir}(s, f) = MustSelect_{dir}(s, p) \land \neg MayPermit_{dir}(s, f)$.
   - $MustSelect_{dir}(s, p) \implies Select_{dir}(t, p) = \text{true} \implies \neg Select_{dir}(t, p) = \text{false}$.
   - $\neg MayPermit_{dir}(s, f) \implies$ no available policy version in $t$ grants an allow rule covering $f \implies Permit_{dir}(t, f) = \text{false}$.
   Therefore, $DirectionAllowed_{dir}(t, f) = \text{false} \lor \text{false} = \text{false}$.
   Thus $Allowed \implies DirectionUpper$. $\blacksquare$

---

## 4. Theorem 2: Safe-Region Pruning Correctness
**Theorem Statement**: If state $s$ satisfies the safe-region pruning certificate:
$$(\forall f \in \mathcal{F}_{forbidden}, \ MayAllow(s, f) = \text{false}) \land (\forall g \in \mathcal{F}_{required}, \ MustAllow(s, g) = \text{true})$$
Then every reachable state $t \in Reach(s)$ satisfies the temporal invariant $I(t) = \text{true}$.

*Proof*:
Let $t \in Reach(s)$. By Theorem 1:
$$\forall f \in \mathcal{F}, \quad MustAllow(s, f) \implies Allowed(t, f) \implies MayAllow(s, f)$$
1. For any forbidden flow $f \in \mathcal{F}_{forbidden}$:
   $MayAllow(s, f) = \text{false}$. Since $Allowed(t, f) \implies MayAllow(s, f)$, by modus tollens $Allowed(t, f) = \text{false}$. Thus $I_{forbidden}(t) = \text{true}$.
2. For any required flow $g \in \mathcal{F}_{required}$:
   $MustAllow(s, g) = \text{true}$. Since $MustAllow(s, g) \implies Allowed(t, g)$, it follows that $Allowed(t, g) = \text{true}$. Thus $I_{required}(t) = \text{true}$.
Since both conjunctions hold for arbitrary $t \in Reach(s)$, $I(t) = \text{true}$ for all $t$. Pruning the sub-tree rooted at $s$ cannot prune any invariant-violating state. $\blacksquare$

---

## 5. Theorem 3: Counterexample Preservation under IPOR
**Theorem Statement**: Under conditions C0, C1, C2, and C3, the reduced transition graph $T_{red}$ contains a reachable state violating invariant $I$ iff the full transition graph $T$ contains a reachable violating state.

*Proof Sketch*:
Standard ample-set reduction preserves the reachability of any state property evaluated over visible actions (Peled 1993, Clarke et al. 1999). Condition C3 explicitly classifies any transition altering the truth value of any flow in $\mathcal{F}_I$ as visible. Therefore, any state violating $I_{forbidden}$ or $I_{required}$ is distinguishable by at least one visible transition along the execution path. By condition C1 and C2, representative paths containing visible transitions cannot be omitted, guaranteeing counterexample preservation. $\blacksquare$
