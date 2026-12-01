# TemporalGuard — Final Claim-Evidence Audit

Every quantitative and theoretical claim in `paper/manuscript/main.tex` (6-page ICICC 2027 review draft) is mapped below to its authoritative source:

| Claim in Manuscript | Value / Statement | Authoritative Source | Status |
|---|---|---|---|
| Primary contribution | Joint ICEP ($\mathrm{Block}_k$, $\mathrm{JointLower}$) | `reports/final/research_factsheet.md`, `paper_support/theory/theorems_and_proofs.md` | Verified |
| Historical campaign runs | 9,390 CPU runs (`f69ab28`, SHA-256 `4790a0cd...`) | `experiments/processed/main/final_statistics.json` | Verified |
| Semantic oracle ($E_0$) | 1,000/1,000 (+30 edge) | `reports/final/research_factsheet.md` | Verified |
| Domain containment | 28,224/28,224 checks (196 states) | `reports/final/research_factsheet.md` | Verified |
| Boolean domain checks | 2,801/2,801 (26 strict Joint gains) | `reports/final/research_factsheet.md` | Verified |
| Differential verification ($E_8$) | 6,000/6,000 (0 discrepancies, 3,204 replays) | `experiments/processed/main/final_statistics.json` | Verified |
| Detection ($E_1$, S01--S70) | $M_0$=23, $M_1$=34, $M_2$=59 (36 $M_0$-safe/$M_2$-unsafe; 25 $M_1$-safe/$M_2$-unsafe) | `experiments/processed/main/final_statistics.json` | Verified |
| Automated test suite (`1dc8f59`) | 89/89 passing (83/83 independent) | `reports/final/research_factsheet.md` | Verified |
| SAFE\_120 speedup (`f69ab28`) | 729->1 state (99.86%), 878.29->6.24 KiB (`tracemalloc`), 986.40x (95% CI `[945.04x, 1016.64x]`) | `experiments/processed/main/final_statistics.json` | Verified |
| UNSAFE\_80 negative result (`f69ab28`) | 17 states, 0.75x speedup (7.88 vs 6.39 ms) | `experiments/processed/main/final_statistics.json` | Verified |
| Scalability ($E_7$) | `TG-EXACT` 9/10 `UNKNOWN` | `experiments/processed/main/final_statistics.json` | Verified |
| Class H 3-op (`1dc8f59` local) | Basic: 3,410 st., 1,610 certs, 1,422.120 ms; Joint: 1 st., 1 cert, 0.457 ms + 0.201 ms check (20/20 valid) | `reports/final/cert_validated_e11_benchmark.json` | Verified |
| Class H 3-op (independent) | Basic: 3,410 st., 308.292 ms; Joint: 1 st., 0.332 ms + 0.061 ms check = 0.392 ms (99.9707% red., 20/20) | S12-R2 independent verification | Verified |
| Lab pilot ($E_5$) | Kind v0.27.0 / K8s v1.32.2 / Cilium v1.17.0; 24/24 static; 10 natural trials: 3,379 forb. (0 leaks), 5,668 req. (all ok) at 28.1 Hz | `experiments/processed/main/final_statistics.json` | Verified |
| Experimental `BMRUP` ($E_4$) | 109/109 fixed-order $M_4$ plans (83 feasible, 26 infeasible) | `experiments/processed/main/final_statistics.json` | Verified |
