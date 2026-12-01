# TemporalGuard — Phase 9A Initial Preparation Acceptance Review

## 1. Executive Status

**Status:** `PHASE_9A_READY_FOR_USER_REVIEW`  
**Project:** TemporalGuard  
**Paper Title (Proposed Working Title):** *Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes*  
**Target Venue:** 10th International Conference on Innovative Computing and Communication (ICICC 2027), Innovative Communication Networks and Security track, Springer Lecture Notes in Networks and Systems (LNNS)  
**Frozen Codebase Reference:** Commit `1dc8f59` (historical main experimental campaign commit `f69ab28`, frozen configuration SHA-256 `4790a0cdaa436ea852c5bf504450ed785433f87a6f6d3076238c70aa1d540f7a`)

Per the Phase 9 directive, **no full manuscript sections (`main.tex` body text) have been written yet**. All preparation, template setup, LaTeX verification, literature/DOI verification, 6-page manuscript budgeting, figure/table selection, and submission checklist artifacts are staged in `paper/` for review before drafting.

---

## 2. Verification of the 10 Phase 9A Deliverables

| # | Phase 9A Item | Deliverable Path | Status | Verification Notes |
|---|---|---|---|---|
| 1 | `paper/` Workspace Structure | `paper/README.md` | Done | Created `paper/template/`, `paper/manuscript/sections/`, `paper/manuscript/figures/`, `paper/manuscript/tables/`, and `paper/planning/`. No frozen files in `src/`, `tests/`, `experiments/`, `artifacts/`, `reports/`, or `research/` were modified. |
| 2 | Conference Requirements | `paper/planning/conference_requirements.md` | Done | Verified ICICC 2027 dates (Feb 5–6, 2027), organizers, track, Springer LNNS series, working submission deadline (Dec 5, 2026 via Microsoft CMT), and similarity threshold (< 15% via Turnitin/iThenticate). |
| 3 | Springer LNNS LaTeX Template | `paper/template/springer_proceedings_latex_v8.zip`, `paper/manuscript/llncs.cls`, `paper/manuscript/splncs04.bst` | Done | Downloaded official Springer proceedings LaTeX template (`515,408` bytes), extracted to `paper/template/springer_lnns_extracted/`, and copied `llncs.cls` (v2.25) and `splncs04.bst` into `paper/manuscript/`. |
| 4 | LaTeX Compilation Readiness | WSL2 `/usr/bin/pdflatex` + `/usr/bin/bibtex` | Done | Verified `pdflatex` (pdfTeX 3.141592653-2.6-1.40.28, TeX Live 2025/Debian) compiles `llncs.cls` cleanly (`Output written on test_nopack.pdf (3 pages, 258701 bytes)`) when optional `newtxtext`/`newtxmath` packages are omitted. |
| 5 | Literature & DOI Verification | `paper/planning/literature_verification.md`, `paper/manuscript/references.bib` | Done | Audited `research/references.bib` against publisher records. Corrected `dong2024npv` (authors `Dong, Shunbin and Xie, Yumin and Zhao, Jin and Qiu, Kun`, pp. `461--472`, DOI `10.1109/ICDCS60910.2024.00050`) and `kang2022verikube` (No. `12`, pp. `2131--2134`, DOI `10.1587/transinf.2022EDL8046`). Added `li2020kano`, `cousot1977abstract`, and `peled1993all` (11 verified entries total). |
| 6 | Novelty & Claim-Evidence Matrix | `paper/planning/novelty_assessment.md`, `paper/planning/claim_evidence_matrix.csv` | Done | Scoped primary contribution around **Joint ICEP** ($L_{\mathrm{Joint}} = \mathrm{MustPermit} \lor \neg\mathrm{MayBlock}$) and positioned `BMRUP` strictly as an experimental supporting mechanism. |
| 7 | Manuscript Outline (6 Pages) | `paper/planning/manuscript_outline.md` | Done | Section-by-section structural plan calibrated to the user's explicit **6-page** requirement. |
| 8 | Page Budget (6.00 Pages Exact) | `paper/planning/page_budget.md` | Done | Strict 6.00-page allocation across Title/Abstract, Intro, Background/Model, Joint ICEP Formulation, Evaluation, Related Work/Threats, Conclusion, and References. |
| 9 | Figure & Table Selection | `paper/planning/figure_selection.md` | Done | Selected compact, high-signal tables and figures compatible with a 6-page Springer LNNS layout. |
| 10 | Submission & Integrity Checklist | `paper/planning/submission_checklist.md` | Done | Includes author metadata placeholders, Turnitin/iThenticate < 15% check, LNNS compliance, and artifact-consistency gates. |

---

## 3. Known Open Items & Author Confirmations Required Before Drafting

1. **Page-Count vs. Conference Guideline Tension:**  
   The user explicitly requested **"Make the research paper exactly 6 pages"**. Standard ICICC / Springer LNNS full-paper guidelines typically cite 10–12 pages (or 6–8 pages for short/workshop formats, with over-length page charges beyond standard limits). Confirm whether the 6-page exact target should be maintained as an author override for initial drafting.
2. **Author Metadata Placeholders:**  
   Author names, affiliations, ORCID IDs, corresponding-author email, and funding/acknowledgment statements must be provided by the user before final submission (not fabricated).
3. **Manuscript-Stage Scientific Integrity Fixes (from S12-R2):**  
   When drafting the manuscript text in Phase 9B, ensure:
   - Any stale numbers in `research/` draft notes (such as `abstract_discussion_conclusion.md`) are **not** copied unverified; use only the verified S12-R2 / frozen `1dc8f59` & `f69ab28` experimental values.
   - `BMRUP` is explicitly scoped as an experimental supporting mechanism rather than a co-equal primary verification contribution alongside Joint ICEP.
   - All limitations noted in S12-R2 (e.g., CPU-only vs. live cluster scope, exact problem class assumptions) are transparently stated in Threats to Validity.

---

## 4. Next Step (Awaiting User Approval)

Upon user approval of this Phase 9A review and confirmation of author metadata / 6-page target, proceed to **Phase 9B**: drafting the 6-page Springer LNNS LaTeX manuscript in `paper/manuscript/main.tex` and compiling it cleanly via WSL2 `pdflatex` + `bibtex`.
