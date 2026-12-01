# Compilation Report — TemporalGuard ICICC 2027 Final 6-Page A4 Revision

- **Toolchain:** WSL2 `pdflatex` (TeX Live 2025/Debian) + `bibtex` (`0.99d`), `pdftoppm`, `pdfinfo`.
- **Build Sequence:** `pdflatex main.tex` -> `bibtex main` -> `pdflatex main.tex` -> `pdflatex main.tex`.
- **Results:**
  - Exit code: `0`
  - Pages: `6`
  - Page size: `595.276 x 841.89 pts (A4)`
  - Overfull `\hbox`: `0`
  - Undefined citations / references: `0`
  - Errors: `0`
- **Visual Verification:** All 6 pages rendered at 120 DPI via `pdftoppm` and inspected via `read_file`; figures, equations, algorithm box, table, and references all render cleanly within margins.
- **Exported Artifacts:**
  - `paper/exports/TemporalGuard_ICICC2027_6Page_Final_Review.pdf` (`558,224` bytes, SHA-256 `b88ba4dcf71f7a6758c90e32689bcc03ad129185277d5e0c7b78eeaba042cd2c`)
  - `paper/exports/TemporalGuard_ICICC2027_LaTeX_Source_Final.zip` (`122,771` bytes, SHA-256 `648fbb60f3ba567a50bb96093792e23c8c81a8735e7e8975112c1184bcbc608c`, includes `main.bbl`)
