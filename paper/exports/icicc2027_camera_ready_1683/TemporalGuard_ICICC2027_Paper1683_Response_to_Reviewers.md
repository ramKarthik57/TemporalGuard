# Point-by-Point Response to Reviewers — ICICC 2027 Paper ID 1683

## Reviewer 1
1. **R1.1 (M2 Novelty):** Added Table I comparing Kano, Verikube, NPV, Kivi, AllSynth, and TemporalGuard, explicitly distinguishing $M_2$ per-endpoint asynchronous rollout skew from snapshot, controller, and SDN verification. Status: **Addressed**.
2. **R1.2 (Joint ICEP Theoretical Justification):** Retained Theorem 1 (product-domain exactness and precision dominance) and added Corollary 1 (global soundness and finite-state completeness vs. abstraction incompleteness and `UNKNOWN` on budget exhaustion). Status: **Addressed**.
3. **R1.3 (Class H Benchmark Generation):** Documented Class H as a targeted synthetic precision-challenge suite (20 instances, 3 pods, 3 ops, seed 3027, 1 policy replacement + 2 irrelevant-policy creations, required-connectivity invariant only). Status: **Addressed**.
4. **R1.4 (Safe-vs-Unsafe Slowdown):** Characterized the 0.75× unsafe-workload slowdown as an algorithmic interpretation supported by early-violation termination under `TG-EXACT` vs. domain-construction overhead in Joint ICEP. Status: **Addressed**.
5. **R1.5 (SOTA Comparisons & Scalability):** Conducted a supplementary scalability sweep ($m \in \{2,3,4,5\}$, Table III) showing `TG-EXACT` and `TG-ENV-BASIC` hit the 1,000-state budget on 5/5 instances for $m \ge 3$ while `TG-ENV-JOINT` certifies safety at 1 state in 0.092–0.126 ms with 20/20 validated certificates. External snapshot/eBPF/controller tools address different models and are compared qualitatively in Table I. Status: **Partially addressed (internal sweep complete; external tool execution left as future work)**.
6. **R1.6 (Manuscript Flow & Literature):** Integrated 5 verified 2024–2026 references across Related Work and Discussion. Status: **Addressed**.

## Reviewer 2
- **R2.1 (Abstract):** Strengthened with quantitative Baseline v1 (`986.40×` / `0.75×`) and Class H (`3,410 -> 1`, `99.97%`) results. **Addressed**.
- **R2.2 & R2.9 (Contributions):** Added explicit bullet-point contribution list in Section 1. **Addressed**.
- **R2.3 (Recent Literature):** Added 5 verified 2024–2026 references (total 17) with complete metadata. **Addressed**.
- **R2.4 (Limitations):** Added dedicated `Limitations and Threats to Validity` section before Conclusion. **Addressed**.
- **R2.5 (10–12 Page Limit):** Formatted to **12 A4 pages** under `llncs.cls`. **Addressed**.
- **R2.6 (Figures):** Enlarged vector PDF figures to `0.90\linewidth`. **Addressed**.
- **R2.7 (Editable Tables):** All tables are native LaTeX (`booktabs`). **Addressed**.
- **R2.8 (Equations):** All equations use native numbered LaTeX math environments. **Addressed**.
- **R2.10 (Societal Impact):** Added dedicated `Societal Impact and Practical Implications` section. **Addressed**.
