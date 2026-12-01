# ModelM0 Target-Policy Defect & Campaign Rerun Reconciliation

**Protocol Amendment ID:** `TG-AMEND-C6-01`  
**Affected Experiment:** `E1` (`run_e1_detection` in `experiments/runners/run_main_campaign.py`)  
**Original Failing Task:** `task-1925` (prior to `f69ab28`)  
**Corrected Commit:** `f69ab28`

---

## 1. Defect Description & Root Cause
- **Original Behavior**: In the initial Stage 11 runner (`run_e1_detection`), `ModelM0(init_pols, ops, pods)` was called by passing `ops` (`Sequence[PolicyOperation]`) as the second positional argument.
- **Root Cause**: `ModelM0.__init__(initial_policies, target_policies, pods)` expects converged `PolicyVersion` objects (`target_policies`), not `PolicyOperation` objects, causing `AttributeError: 'PolicyOperation' object has no attribute 'version_id'` during `E1` execution.
- **Affected Semantics**: Only `E1` (`ModelM0` atomic initial-to-target check) was affected. `E0` and `E8` (which completed prior to the `E1` crash) used `evaluate_connectivity` and `ModelM2` respectively, neither of which uses `ModelM0`.

## 2. Corrective Action & Rerun Provenance
- **Fix Applied**: `run_e1_detection` was updated to compute the converged `target_pols` dictionary by sequentially applying `CREATE`, `REPLACE`, and `DELETE` operations from `ops` onto `init_pols`, then instantiating `ModelM0(init_pols, target_pols, pods)`.
- **Full Rerun**: After the fix, the entire main campaign (`E0`, `E8`, `E1`, `E2/E3/E6/E11`, `E4`, `E7`, `E9/E10/E12`) was executed from scratch in `task-1935` and committed at `f69ab28`. Zero partial or pre-fix measurements were mixed into the final `9,390`-run dataset.
- **Semantic Distinction Preserved**:
  - `Final-State-Only` (`23` unsafe): Evaluates only static initial and target states.
  - `M0_ATOMIC` (`23` unsafe): Single atomic transition from initial to target.
  - `M1_SEQUENTIAL` (`34` unsafe): Sequential converged operation orderings.
  - `M2_ASYNCHRONOUS` (`59` unsafe): Asynchronous endpoint-view interleavings.
