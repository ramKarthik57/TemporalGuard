# TemporalGuard — Compilation & Visual Inspection Report

- **Compiler:** `pdfTeX 3.141592653-2.6-1.40.28` (TeX Live 2025/Debian via WSL2) + `bibtex`
- **Class & Style:** `llncs.cls` (v2.25) + `splncs04.bst` (official Springer proceedings template)
- **Compilation Sequence:** `pdflatex` -> `bibtex` -> `pdflatex` -> `pdflatex` (exit code 0)
- **Page Count (`pdfinfo`):** **6 pages exact** (`551,732` bytes)
- **Diagnostics:** Zero undefined citations, zero undefined references, zero `Overfull \hbox` warnings.
- **Visual Inspection:** All 6 pages rendered at 120 DPI (`pdftoppm`) and inspected:
  - Page 1: Title, anonymized author block, abstract (~181 words), keywords, Section 1.
  - Page 2: End of Section 1, Fig. 1 (vector), Section 2, Section 3.
  - Page 3: Section 4.1, Eqs. (1)–(2), Theorems 1–2 with proofs, Section 4.2.
  - Page 4: Fig. 2 (vector), Table 1, Algorithm 1 box, Section 5, start of Section 6.
  - Page 5: Fig. 3 (vector, clean margins above `1422.1 ms` label), Section 6 results & threats to validity, Table 2.
  - Page 6: Section 7 (Conclusion + AI-Use Disclosure), References 1–11 (cleanly bounded on Page 6).
