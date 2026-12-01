# ICICC 2027 Conference Requirements Verification

- **Conference**: 10th International Conference on Innovative Computing and Communication (ICICC 2027), February 5–6, 2027.
- **Organizer**: Shaheed Sukhdev College of Business Studies, University of Delhi (with NIT Patna & University of Valladolid).
- **Track**: Innovative Communication Networks and Security.
- **Publisher / Series**: Springer *Lecture Notes in Networks and Systems* (LNNS).
- **Working Deadline**: December 5, 2026 (subject to active CMT portal verification).
- **Formatting**: Official Springer proceedings LaTeX (`llncs.cls` v2.25, `splncs04.bst`, A4 page size). No IEEE two-column formatting; no margin/font manipulation.
- **Target Page Length (Author Override)**: **Exactly 6 pages** (including references, figures, and tables). Note: ICICC's general LNNS page guidance lists 10–12 pages for standard full papers; our 6-page target requires concise, high-density presentation and author confirmation if a short-paper / 6-page track limit applies.
- **Similarity Limit**: Strictly `< 15%` via licensed plagiarism checker (Turnitin / iThenticate).
- **Double-Blind Anonymization**: Anonymized review configuration (omit author names, affiliations, emails, and self-identifying repository URLs in review PDF).
- **LaTeX Toolchain**: Verified working via WSL2 Ubuntu `pdflatex` (TeX Live 2025/Debian, `pdfTeX 3.141592653-2.6-1.40.28`) + `bibtex`, compiling `llncs.cls` cleanly without `newtxtext`/`newtxmath`.
