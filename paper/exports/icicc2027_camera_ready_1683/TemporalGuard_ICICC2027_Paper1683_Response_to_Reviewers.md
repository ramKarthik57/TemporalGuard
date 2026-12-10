# Point-by-Point Response to Reviewers — ICICC 2027 Paper ID 1683

## Reviewer 1
1. **R1.1 (M2 Novelty):** Added Table I (Section 2, Page 3) comparing Kano, Verikube, NPV, Kivi, AllSynth, and TemporalGuard, explicitly distinguishing $M_2$ per-endpoint asynchronous rollout skew from snapshot, controller, and SDN verification. **Status: Addressed**.
2. **R1.2 (Joint ICEP Theoretical Justification):** Retained Theorem 1 (Section 4.1, Page 5) and added Corollary 1 (Section 4.1, Page 6) distinguishing product-domain exactness, sound pruning, abstraction incompleteness over correlated states, finite-state completeness, and `UNKNOWN` on budget exhaustion. **Status: Addressed**.
3. **R1.3 (Class H Benchmark Generation):** Documented Class H as a targeted synthetic precision-challenge suite (20 instances, 3 pods, 3 ops, seed 3027, 1 policy replacement + 2 irrelevant-policy creations, required-connectivity invariant only) in Section 4.3 (Page 7) and Section 6.2 (Page 9). **Status: Addressed**.
4. **R1.4 (Safe-vs-Unsafe Slowdown):** Characterized the 0.75× unsafe-workload slowdown as an algorithmic interpretation supported by early-violation termination under `TG-EXACT` vs. domain-construction overhead in Joint ICEP (Section 6.3, Page 9; Section 8, Page 11). **Status: Addressed (algorithmic interpretation)**.
5. **R1.5 (SOTA Comparisons & Scalability):** Conducted a supplementary scalability sweep ($m \in \{2,3,4,5\}$, Table III, Page 10) showing `TG-EXACT` and `TG-ENV-BASIC` hit the 1,000-state budget on 5/5 instances for $m \ge 3$ while `TG-ENV-JOINT` certifies safety at 1 state (group medians 0.092–0.126 ms, 20/20 validated certificates). External snapshot/eBPF/controller tools address different models and are compared qualitatively in Table I. **Status: Partially addressed (internal sweep complete; external tool execution left as future work)**.
6. **R1.6 (Manuscript Flow & Literature):** Integrated 5 verified 2024–2026 references in Related Work (Section 2, Page 3). **Status: Mostly addressed**.

## Reviewer 2
7. **R2.1 (Abstract):** Strengthened with quantitative Baseline v1 (`986.40×` / `0.75×`) and Class H (`3,410 -> 1`, `99.97%`) results (Page 1). **Status: Addressed**.
8. **R2.2 (Explicit Contributions):** Added explicit bullet-point contribution list in Section 1 (Page 2). **Status: Addressed**.
9. **R2.3 (Recent Literature):** Added 5 verified 2024–2026 references (total 17) in `references.bib` (Pages 11–12). **Status: Addressed**.
10. **R2.4 (Limitations):** Added dedicated `Limitations and Threats to Validity` section (Section 8, Page 11). **Status: Addressed**.
11. **R2.5 (10–12 Page Limit):** Formatted to **12 A4 pages** under `llncs.cls`. **Status: Addressed**.
12. **R2.6 (Figures):** Enlarged vector PDF figures to `0.78\linewidth` (Pages 2, 5, 9). **Status: Addressed**.
13. **R2.7 (Editable Tables):** All tables are native LaTeX (`booktabs`, Pages 3, 8, 10). **Status: Addressed**.
14. **R2.8 (Equations):** All equations use native numbered LaTeX math environments (Pages 3–5). **Status: Addressed**.
15. **R2.9 (Contributions in Introduction):** Contributions are formatted as a bulleted list in Section 1 (Page 2). **Status: Addressed**.
16. **R2.10 (Societal Impact):** Added dedicated `Societal Impact and Practical Implications` section (Section 7, Page 11). **Status: Addressed**.
