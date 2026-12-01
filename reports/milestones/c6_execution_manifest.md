# Checkpoint C6 Frozen Execution Manifest

**Campaign ID:** `TG-C6-MAIN-2026`  
**Frozen Git Commit:** `b397bf9`  
**Configuration Path:** `experiments/configs/main/main_config.json`  
**Configuration SHA256:** `4790a0cdaa436ea852c5bf504450ed785433f87a6f6d3076238c70aa1d540f7a`  
**Conservative Deadline:** 2026-12-05  

## Frozen Search & Instrumentation Semantics
- **Search Strategy**: Breadth-First Search (`BFS`) with deterministic successor ordering.
- **Invariant Evaluation Timing**: Eager check on every generated successor (`eager_on_successor`).
- **Termination Objective**: `first_unsafe_witness_or_exhaustive_safe`.
- **State Metric Definitions**: `states_discovered` (unique states entered `visited`, including `s0` and first witness), `states_expanded` (states popped from queue), `states_evaluated` (states checked against invariants).
- **Resource Limits**: `timeout_seconds = 30.0`, `max_states = 50,000`, `max_transitions = 250,000`, `concurrent_workers = 1`.
- **Eligible Algorithms**: `FINAL_STATE_ONLY` (detection baseline), `TG-EXACT`, `TG-ENV-BASIC`, `TG-ENV-JOINT`, `TG-POR`, `TG-IPOR`, `TG-HYBRID`, `BMRUP`.
