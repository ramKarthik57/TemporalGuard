# Novelty Assessment & Contribution Positioning (6-Page Paper)

- **Established Foundations (Explicitly Acknowledged)**:
  - Explicit-state BFS model checking, abstract interpretation / may-must three-valued bounds (Cousot & Cousot 1977), Boolean predicate reasoning, ample-set partial-order reduction (Peled 1993), and consistent SDN update theory (Reitblatt et al. 2012).
- **Primary Novel Contribution — Joint ICEP**:
  - Domain-specific specialization to **Kubernetes additive permission & directional default-isolation semantics**: modeling future-version domains across asynchronous endpoint views (`Model M2`), introducing $\mathrm{Block}_k = \mathrm{Select}_k \land \neg\mathrm{Permit}_k$ and $L_{\mathrm{Joint}} = \mathrm{MustPermit} \lor \neg\mathrm{MayBlock}$, proving exactness over independent product domains and strict precision dominance over $L_{\mathrm{Basic}}$, and pairing safe-region pruning with zero-trust semantic certificates.
- **Scoped Complementary / Experimental Mechanisms**:
  - `TG-IPOR` / `TG-HYBRID` and `BMRUP` are positioned as complementary / experimental supporting mechanisms within their documented assumptions; the 6-page paper centers on **Joint ICEP**.
