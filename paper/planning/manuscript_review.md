# TemporalGuard — Technical Manuscript Review

1. **Mathematical Consistency:** Definitions of $\mathrm{Select}_d$, $\mathrm{Permit}_d$, $\mathrm{DirAllowed}_d$, $\mathrm{Block}_k$, $\mathrm{JointLower}_d$, and $\mathrm{Upper}_d$ match `connectivity_bounds.py` and `theorems_and_proofs.md`. Theorem 1 explicitly states exactness over nonempty independent product domains $D = \prod_k D_{e,k}$; Theorem 2 distinguishes this from conservative overapproximation over correlated concrete reachable states $\mathrm{Reach}(s) \subseteq D(s)$.
2. **Provenance Separation:** Historical campaign (`f69ab28`, 9,390 CPU runs) is strictly separated from the final corrective release (`1dc8f59`) and independent reproduction.
3. **Timing Separation:** Search+certificate creation (`1,422.120 ms` Basic vs. `0.457 ms` Joint) is reported separately from `CertificateChecker` validation (`0.201 ms`), alongside independent reproduction timings (`308.292 ms` vs. `0.332 + 0.061 = 0.392 ms`).
4. **Negative Results & Limitations:** Preserves `0.75x` UNSAFE\_80 slowdown, `9/10` `TG-EXACT` `UNKNOWN` outcomes in $E_7$, zero observed lab leaks without claiming impossibility or CNI bugs, and all 8 validity threats.
5. **Conference Length Note:** Exact 6-page length satisfies the author's directive; conference-specific confirmation is noted as required because ICICC pages list 10–12 pages (or max 10 pages).
