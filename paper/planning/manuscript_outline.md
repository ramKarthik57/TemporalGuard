# Manuscript Outline (6-Page ICICC 2027 Springer LNNS)

1. **Title & Abstract**: *Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes*. Summarizes asynchronous CNI rollout hazards, Joint ICEP ($L_{\mathrm{Joint}} = \mathrm{MustPermit} \lor \neg\mathrm{MayBlock}$), `99.86%`–`99.97%` state reduction, and bounded L4 TCP scope.
2. **Introduction**: Motivating example (S31 same-endpoint migration: safe under `M0`/`M1`, unsafe under `M2`). States RQs and contributions (Primary: Joint ICEP; Supporting: zero-trust certificates, `M2` semantics; Experimental: `IPOR`/`Hybrid`/`BMRUP`).
3. **Related Work**: Compares static/incremental K8s verifiers (Kano, Verikube, NPV), SDN consistent-update synthesis (Reitblatt et al., AllSynth, McClurg et al.), and formal abstractions (Cousot & Cousot abstract interpretation, Peled/Flanagan-Godefroid POR). Includes **Table 1 (Related-Work Comparison)**.
4. **Problem Definition & Asynchronous Model (`M2`)**: Formalizes L4 TCP `NetworkPolicy` connectivity (egress $\land$ ingress, directional isolation, additive permission), `CanonicalState`, and `Model M2` submission/commit transitions.
5. **Joint ICEP Methodology**:
   - Conservative `FutureVersionDomainBuilder` (Theorem T2).
   - $\mathrm{Block}_k = \mathrm{Select}_k \land \neg\mathrm{Permit}_k$, $L_{\mathrm{Joint}} = \mathrm{MustPermit} \lor \neg\mathrm{MayBlock}$, $U = \neg\mathrm{MustSelect} \lor \mathrm{MayPermit}$ (Theorem T3 exactness over independent product domains, Theorem T4 precision dominance $L_{\mathrm{Basic}} \implies L_{\mathrm{Joint}}$).
   - Safe-region pruning & zero-trust `CertificateChecker`. Includes **Fig. 1 (Basic vs. Joint ICEP & Architecture)**.
6. **Experimental Evaluation**:
   - Correctness (`E0` `1,000/1,000`, `E8` `6,000/6,000` runs `0` disagreements, `2,801` Boolean tuples, `89` local / `83` independent tests).
   - Detection (`E1`: `36` `M0`-safe/`M2`-unsafe cases).
   - Performance (`E2/E3` historical `f69ab28`: `120` safe `986.40x` median paired speedup, `80` unsafe `0.75x`, `6.24 KiB` vs `878.29 KiB` `tracemalloc` heap; `E7` `9/10` `UNKNOWN` for `TG-EXACT`).
   - Targeted Precision (`E11` post-fix `1dc8f59`: `3,410` $\to$ `1` state, `99.97%` reduction; `0.457 ms` local / `0.332 ms` independent search + `0.201 ms` / `0.061 ms` validation).
   - Historical Lab Note (`E5`: `24/24` conformance, `10` natural trials `NO_VIOLATION_OBSERVED`). Includes **Tables 2–3** and **Fig. 2**.
7. **Limitations & Conclusion**: Scope limits, negative unsafe-workload slowdowns, `BMRUP` experimental status, finite lab sampling, and summary.
