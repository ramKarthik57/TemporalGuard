# TemporalGuard — ICICC 2027 Paper Support: Abstract, Discussion & Conclusion Points (Reconciled S12-R2)

## Abstract Support
- **Problem**: Kubernetes `NetworkPolicy` updates are enforced asynchronously across distributed CNI agents, creating transient exposure or availability windows invisible to static snapshot verifiers.
- **Method**: TemporalGuard models asynchronous endpoint-view transitions (`M2`), prunes safe sub-trees via Joint-Predicate Connectivity Envelopes (`ICEP`) with zero-trust certificates, and synthesizes barrier-minimal fixed-order plans (`BMRUP`).
- **Key Verified Numbers**: `36/59` M2-unsafe corpus scenarios missed by atomic `M0` verification (`E1`); `0` discrepancies across `6,000` held-out differential runs (`E8`); `99.86%` state reduction & `986.40x` median paired speedup (95% CI `[945.04x, 1016.64x]`) on `120` actual safe instances (`E2/E3`); `0.549 ms` certificate-validated Joint ICEP vs `277.59 ms` Basic ICEP on `20` precision challenge cases (`E11`); `109/109` fixed-order optimality agreement (`E4`).

## Discussion Support
- **Why Safe Workloads Benefit**: Joint ICEP certifies safe prefixes at `s0` without enumerating `3^n` endpoint commit interleavings.
- **Why Early-Unsafe Workloads Slow Down (`E12`)**: When a counterexample lies within 4–17 states, `TG-EXACT` finds it in `~6.4 ms` without envelope/POR overhead, whereas POR/IPOR can defer violating commits (`-48.16%` state penalty, `0.59x–0.61x` speedup).
- **Operational Gap**: `cilium-dbg policy wait` (`REVISION_WAIT_COMPLETED`, `1,020 ms`) is an operational heuristic and not yet equivalent to the mathematical `M4` global barrier.

## Conclusion Support
- TemporalGuard establishes a formally grounded, reproducible framework for verifying and planning asynchronous Kubernetes NetworkPolicy transitions within the supported L4 TCP subset, backed by `9,390` main CPU runs, `84/84` automated tests, and `24/24` live Cilium static conformance checks.
