# Stage 12 Statistical Methodology & Estimator Audit

**Dataset:** `experiments/processed/main/final_statistics.json`  
**Script:** `scripts/audit_stage12_evidence.py`

---

## 1. Experimental Units
- **CPU Benchmarks (`E0`, `E1`, `E2/E3/E6/E11`, `E4`, `E8`)**: The **independent generated/corpus scenario** is the experimental unit. Where 5 timing repetitions were collected (first 30 scenarios of `E2/E3`), repetitions were first aggregated to a per-scenario median before computing group medians and 95% bootstrap confidence intervals (`n_boot=1,000` scenario-level resamples).
- **Laboratory Observations (`E5`)**: The **rollout trial** (`10` natural, `1` planned) is the experimental unit, distinct from individual TCP probe attempts (`3,379` forbidden, `5,668` required in natural trials).

## 2. Estimator Reconciliation (`1015.67x` vs `1013.79x` / `1016.81x`)
- **Median of Paired Speedups** ($\text{median}_i(\text{Exact}_i / \text{Joint}_i)$): **`1015.67x`** (95% CI: `[986.40x, 1036.88x]`).
- **Ratio of Aggregate Medians** ($\text{median}(\text{Exact}) / \text{median}(\text{Joint})$): `1226.6815 / 1.2064 = 1016.81x`.
- Both estimators agree within `<0.12%`; Stage 12 standardizes on **median of paired speedups** with 95% bootstrap CIs.

## 3. Unsafe State Reduction (`17` vs `25–27` -> `-37.5%`)
- On the 100 UNSAFE scenarios, `TG-EXACT` has a median of `17.0` discovered states (`16` on `F_LATE_CE`, `17` on `B_ASYNC_RACE`/`E_EARLY_CE`), while `TG-POR`/`TG-IPOR`/`TG-HYBRID` have medians of `25.0–27.0` states (`22` on `F_LATE_CE`).
- Computing the **median of paired reductions** $100 \times (\text{Exact}_i - \text{Opt}_i)/\text{Exact}_i$ yields **`-37.5%`** (95% CI: `[-48.16%, -31.25%]`), accurately reflecting the extra states explored when POR defers violating commits in BFS.

## 4. Memory Metric Definition
- Reported memory (`878.29 KB` for `TG-EXACT` vs `6.24 KB` for `TG-ENV-JOINT` on SAFE_100) measures **Python `tracemalloc` peak traced heap allocations** during the verification call (algorithm-owned objects), **not** total OS process RSS (~35–151 MB).

## 5. Certificate Checking Overhead
- In `EnvelopePruningVerifier` and `HybridVerifier`, runtime includes future-domain construction, directional envelope evaluation, and `SafetyCertificate.create(...)` SHA-256 hashing. Standalone zero-trust `CertificateChecker.check_certificate` cost is measured separately in Stage 10R profiling (`<0.2 ms` per certificate).
