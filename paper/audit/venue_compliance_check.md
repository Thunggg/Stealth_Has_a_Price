# Venue compliance check (ACM CCS 2027, defaults from the most recent known kit; confirm against the CCS 2027 call)

| Rule | Status | Note |
| --- | --- | --- |
| acmart sigconf, `\documentclass[sigconf,anonymous,review]{acmart}` | pass | acmart v2.03 (2024/02/04) from TeX Live; CCS 2027 may require a newer kit (TODO) |
| `\settopmatter{printacmref=false}`, empty copyright footnote, `\pagestyle{plain}` | pass | |
| US letter, two columns, template margins/fonts untouched | pass | 612x792 pt; no spacing/font hacks |
| Body <= 12 pages excl. references and appendices | pass | body = pp. 1-11 (Conclusion ends p. 10, Ethics/Open Science on p. 11 before references); ~10.6 pages |
| Security definition and main theorems in body | pass | Sec. 4 (game), Sec. 6 (theorems) |
| Abstract, CCS concepts, keywords | pass | CCS concept ids should be regenerated at dl.acm.org/ccs (TODO) |
| Ethics considerations / Open science sections | pass (draft) | confirm required format and placement in the CCS 2027 call |
| Anonymous: no names, affiliations, acknowledgements, grants, identifying links | pass | author block "Anonymous Author(s)"; PDF metadata has no author; artifact URL placeholder in red |
| Own prior work in third person | n/a | |
| Numeric citations, ACM-Reference-Format | pass | |
| Section order (Intro, Background, Threat model, Definitions, Construction, Analysis, Implementation, Evaluation, Related, Discussion, Conclusion) | pass | |
| Figures: \columnwidth / figure* \textwidth, no \resizebox | pass | |
| No conflicting package reloads; no amssymb after acmart | pass | packages: mathtools, bm, multirow, algorithm, algpseudocode, tikz, pgfplots, pgfplotstable, fontawesome5, cleveref |
| Compile with latexmk -pdf, no errors, no undefined refs/cites | pass | one overfull hbox of 1.06 pt (< 2 pt) |
| Total length | 15 pages | references p. 11-12, appendices p. 12-15 |

Section start pages: Introduction 1; Background 2; System and Threat Model 3; Security Definitions 3; Construction 3; Security Analysis 4; Implementation 6; Evaluation 6; Related Work 8; Discussion and Limitations 10; Conclusion 10; Ethics/Open Science 11; References 11; Appendix A (Proofs) 12.
Target cycle: CCS 2027 cycle 2 (29 Apr 2027) per the prompt; verify dates in the official call.
