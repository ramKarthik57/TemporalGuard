# Compact Figure & Table Selection (6-Page Budget)

## Selected Figures (2–3 compact figures max for 6 pages)
1. **Fig. 1 (Conceptual)**: *Asynchronous Policy Transition Hazard (S31) & Joint ICEP Safe-Region Pruning Workflow* — clearly labeled as a conceptual illustration.
2. **Fig. 2 (Empirical)**: *Comparative Discovered States & Paired Speedup on `SAFE_120` vs `UNSAFE_80` (Historical `f69ab28`)* — sourced from `experiments/figures/main/F02_explored_states.pdf` and `F03_runtime_distributions.pdf` (with negative `0.75x` unsafe result visible).
3. **Fig. 3 (Empirical, Optional if space permits)**: *Joint vs. Basic ICEP Precision on `E11` Class H (`3,410` $\to$ `1` state)* — sourced from `cert_validated_e11_benchmark.json` / `F06_icep_precision.pdf`.

## Selected Tables (3 compact tables for 6 pages)
1. **Table 1**: *Comparison with Prior Work* (Kano, Verikube, NPV, Reitblatt/AllSynth, TemporalGuard).
2. **Table 2**: *Historical Campaign (`f69ab28`) Verification Performance (`SAFE_120` vs `UNSAFE_80`, median states, ms, paired speedup, `KiB` traced heap)*.
3. **Table 3**: *Post-Fix `1dc8f59` Class H Precision Benchmark (Search+Cert-Create vs Separate Joint Certificate Validation) & Historical Lab Summary (`E5`)*.
