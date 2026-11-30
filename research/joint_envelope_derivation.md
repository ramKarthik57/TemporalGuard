# Invariant-Guided Joint Connectivity Envelope Derivation & Exhaustive Validation

## 1. Executive Mathematical Summary

This report establishes the formal derivation, proof of soundness, precision dominance, and exhaustive empirical verification of the **Invariant-Guided Joint Connectivity Envelope (`TG-ENV-JOINT`)** compared to the baseline envelope formulation (`TG-ENV-BASIC`).

### Theorems Validated
- **Theorem J1 (Soundness)**: $\forall s \in Reach(M), JointLower(s, f) \implies \forall s' \in Reach(s), Allowed(s', f)$.
- **Theorem J2 (Product Domain Exactness)**: Over any independent product version domain $\prod_{k=1}^K \mathcal{V}_k$, $JointLower$ is the necessary and sufficient condition for universal directional allowance:
  $$\left(\forall \mathbf{v} \in \prod_{k=1}^K \mathcal{V}_k, Allowed(\mathbf{v}, f)\right) \iff JointLower(\mathbf{V}, f)$$
- **Theorem J3 (Precision Dominance)**: $BasicLower(\mathbf{V}, f) \implies JointLower(\mathbf{V}, f)$, with strictly superior pruning power ($JointLower \land \neg BasicLower$) on non-trivial rollouts.

---

## 2. Mathematical Formulations

Let $\mathcal{K} = \{1, \dots, K\}$ denote the set of relevant policies affecting an endpoint in a given direction (Ingress or Egress).
For each policy $k \in \mathcal{K}$, let $\mathcal{V}_k$ denote the set of candidate versions active across remaining transitions.

For a flow $f = (src, dst, TCP, port)$, each version $v \in \mathcal{V}_k$ exhibits one of three valid semantic behaviors $b(v) = (Select(v, f), Permit(v, f))$:
1. $(0, 0)$: Unselected (Default Pass).
2. $(1, 0)$: Selected but not permitted ($Block(v, f) = 1$).
3. $(1, 1)$: Selected and permitted ($Permit(v, f) = 1$).

*(Note: $(0, 1)$ is semantically impossible under standard Kubernetes semantics because an unselected policy cannot contain a matching rule that grants isolated permission).*

Therefore, each policy version domain $\mathcal{V}_k$ maps to a non-empty subset of $\{(0, 0), (1, 0), (1, 1)\}$, yielding $2^3 - 1 = 7$ possible version domain behaviors.

### Exact Universal Permission ($TrueLower$)
A configuration $\mathbf{v} = (v_1, \dots, v_K) \in \prod_{k=1}^K \mathcal{V}_k$ permits flow $f$ iff:
$$Allowed(\mathbf{v}, f) \triangleq \left(\neg \bigvee_{k=1}^K Select(v_k, f)\right) \lor \left(\bigvee_{k=1}^K Permit(v_k, f)\right)$$
Universal allowance requires:
$$TrueLower \triangleq \forall \mathbf{v} \in \prod_{k=1}^K \mathcal{V}_k, Allowed(\mathbf{v}, f)$$

### Baseline Envelope Bound (`TG-ENV-BASIC`)
Separately abstracts selection and permission:
- $MaySelect \triangleq \bigvee_{k=1}^K \exists v \in \mathcal{V}_k, Select(v, f)$
- $MustPermit \triangleq \bigvee_{k=1}^K \forall v \in \mathcal{V}_k, Permit(v, f)$
- $BasicLower \triangleq \neg MaySelect \lor MustPermit$

### Joint Envelope Bound (`TG-ENV-JOINT`)
Couples selection and non-permission into an atomic blocking predicate:
- $Block(v, f) \triangleq Select(v, f) \land \neg Permit(v, f)$
- $MayBlock \triangleq \bigvee_{k=1}^K \exists v \in \mathcal{V}_k, Block(v, f)$
- $MustPermit \triangleq \bigvee_{k=1}^K \forall v \in \mathcal{V}_k, Permit(v, f)$
- $JointLower \triangleq MustPermit \lor \neg MayBlock$

---

## 3. Combinatorial Exhaustive Verification Results

To verify the mathematical correctness and absence of false safety across all possible multi-policy rollout domains up to $K = 4$ policies, an exhaustive differential test was executed over all 2,801 Cartesian product combinations:

$$\sum_{K=0}^4 7^K = 1 + 7 + 49 + 343 + 2401 = 2,801 \text{ configurations}$$

| Metric | Target / Claim | Empirical Executed Result | Verification Status |
| :--- | :--- | :--- | :--- |
| **Total Configurations** | 2,801 | **2,801** | PASSED |
| **Soundness Discrepancies ($JointLower \land \neg TrueLower$)** | 0 | **0** | PASSED (Theorem J1) |
| **Soundness Discrepancies ($BasicLower \land \neg TrueLower$)** | 0 | **0** | PASSED |
| **Exact Agreement ($JointLower \equiv TrueLower$)** | 2,801 / 2,801 | **2,801 / 2,801 (100.0%)** | PASSED (Theorem J2) |
| **Strict Precision Dominance ($JointLower \land \neg BasicLower$)** | Exactly 26 | **Exactly 26** | PASSED (Theorem J3) |

### Breakdown of the 26 Strict Improvements by Policy Count $K$:
- **$K = 0$**: $0$ improvements ($BasicLower = JointLower = True$).
- **$K = 1$**: **1 improvement**. Domain: $\{(0, 0), (1, 1)\}$.
  - *Context*: A policy transitioning between absent and allowing.
  - *BasicLower*: $MaySelect = 1, MustPermit = 0 \implies False$.
  - *JointLower*: $MayBlock = 0, MustPermit = 0 \implies \neg MayBlock = True$ (Captures that neither state can block!).
- **$K = 2$**: **3 improvements**.
- **$K = 3$**: **7 improvements**.
- **$K = 4$**: **15 improvements**.
- **Total**: $1 + 3 + 7 + 15 = \mathbf{26}$.

Generated evidence artifact: `reports/tests/joint_envelope_validation.json`.
Automated test suite: `tests/differential/test_joint_envelope_exhaustive.py`.
