# Stage 12 Statistical Methodology & Estimator Audit (Reconciled S12-R2)

**Dataset:** `experiments/processed/main/final_statistics.json`  
**Script:** `scripts/audit_stage12_evidence.py`

---

## 1. Experimental Units & Uneven Repetition Disclosure
- **CPU Benchmarks (`E2/E3/E6/E11`)**: `200` unique scenario IDs (`120` actual `SAFE_WITHIN_MODEL`, `80` actual `UNSAFE_WITHIN_MODEL` under `TG-EXACT`). The first `30` scenarios received `5` timing repetitions across `6` algorithms (`900` runs); the remaining `170` scenarios received `1` repetition (`1,020` runs), totaling `1,920` shared runs. Repetitions were aggregated to per-scenario medians before computing group medians and 1,000-resample bootstrap 95% CIs.
- **Laboratory Observations (`E5`)**: `10` natural rollout trials (`3,379` forbidden, `5,668` required attempts) + `1` planned trial (`450` forbidden, `756` required attempts), verified against server-side payload receipts.

## 2. Corrected SAFE_120 & UNSAFE_80 Estimators
- **SAFE_120 (`TG-ENV-JOINT`)**: Median discovered states = `1.0` (`99.8628%` paired reduction), median runtime = `1.2293 ms` (vs `1,195.8047 ms` for `TG-EXACT`), **median paired speedup = `986.40x` (95% bootstrap CI: `[945.04x, 1016.64x]`)**.
- **UNSAFE_80 (`TG-POR / TG-IPOR / TG-HYBRID`)**: `TG-EXACT` median = `17.0` states (`6.3886 ms`) vs `TG-POR`/`TG-IPOR` `27.0` states (`-48.16%` median paired reduction, `0.59x–0.61x` speedup) and `TG-HYBRID` `25.0` states (`-42.28%` median paired reduction, `0.38x` speedup).

## 3. Memory & Certificate Overhead Definitions
- Reported memory (`878.29 KB` for `TG-EXACT` vs `6.24 KB` for `TG-ENV-JOINT` on `SAFE_120`) measures **Python `tracemalloc` peak traced heap allocations**, not total OS process RSS (~35–151 MB).
- Historical `E2/E3/E11` runtimes include certificate construction (`SafetyCertificate.create`), while standalone zero-trust validation overhead (`CertificateChecker.check_certificate`) was separately measured in `cert_validated_e11_benchmark.json` (`0.193 ms` median per certificate, `0.549 ms` total end-to-end).
