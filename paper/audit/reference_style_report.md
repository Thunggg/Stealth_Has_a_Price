# Reference style report (topic R11)

Figure pages rendered at 110 dpi into `reference_figures/` (27 PNGs). Pages were found by searching each PDF page for a caption line starting with "Figure N" or "Fig. N". Every statement below describes structure only; no text, figure or number is copied into the manuscript.

## 1. Per-paper observations

| Paper | Title pattern | Abstract (sentences, function) | Intro opening | Contributions | Section order | Threat model / setup wording | RQs | Main table | Limitations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Giacobbe et al., arXiv:2610.19701 | Descriptive noun phrase | 7 sentences: setting, gap (sim-to-real), problem, method (betting), strategy (spatial regularity), guarantee, evaluation; no numbers | General motivation of certificates, then the deployment-mismatch question | "Threefold" paragraph with forward references to sections | Intro, problem (Markov process, certificate, monitor, problem statement), betting monitor, experiments, related work, conclusion | Formal: monitor tuple, false-alarm requirement P(exists n: V_n=1) <= delta | RQ1-RQ2, each answered in a bold-led paragraph that opens with the finding | Counts with median delay in parentheses; NR marker | Short; future work in conclusion |
| Cao et al., arXiv:2610.27726 (ACM format) | Descriptive | ~10 sentences: setting, gap, method (e-process + DAB), guarantee, boundary shaping, evaluation, VLA number (0.43 ms) | Concrete example (drone in changing warehouse) in first paragraph | 3 numbered, bold-led items | Intro, related work, preliminaries, method, experiments, conclusion | Problem of interest paragraph; null hypothesis H0 displayed | RQ1-RQ4 listed, subsection per RQ | booktabs, grouped rows (valid/invalid), two monitors side by side | Remark 5 states what the monitor does not detect |
| Illusory attacks, arXiv:2207.10170 | "Name: claim" | 7 sentences; no numbers | Rising sophistication of CPS attacks | 4 bullets | Intro, related work, background, method, experiments | Hypothesis-testing framing, binary relative entropy bound | Implicit | Bar charts | Appendix |
| Bai et al., arXiv:1704.00748 | "Topic: X and Y tradeoffs" | 4 sentences | Data-injection examples with citations | Paragraph | Intro, setup, stealthiness, performance, examples | Definition of eps-stealthy via KL | none | none | none |
| Russo and Proutiere, arXiv:2109.07171 | Descriptive | 7 sentences | MDP successes, then attack surface | Paragraph | Intro, related, model, detectability, optimal attacks, numerics | Information-rate stealth (Definition 2), QCD framing | none | Plots | Conclusion |
| Patil et al., arXiv:2504.17118 | Descriptive | 7 sentences | CPS security incidents | 3 numbered contributions with theorem pointers | Intro, problem, KL formulation, path integral, minimax, simulations | Attacker vs detector block diagram (Fig. 1) | none | Trajectory panels (a)-(d) with P^crash in subcaptions | Conclusion |
| Doob's Lagrangian, arXiv:2410.07974 | "Name: A ... Approach to ..." | 8 sentences | Conditioning a process on a rare event | 3 bold-led numbered features | Intro, background, method, related, experiments | Background derivation | none | Tables with best bold | Limitations paragraph |
| WARD, ICLR27 #1464 | "NAME: Expansion of acronym" | 9 sentences ending with numbers (81.8-94.0 pp) | Concrete failing example (backdoored VLA drops a fragile object) | 3 numbered items | Intro, related work, problem, method, experiments, conclusion | Trusted interfaces stated explicitly | RQ-style subsections | booktabs, best bold, proposed last row | Dedicated limitations paragraph |

## 2. Figure observations

| Figure | Panels | Reading direction | Boxes | Failure/success colouring | Icons | Arrows | Font vs body | Width | Caption first sentence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WARD Fig. 1 (p2) | 2: "No Defense" vs "WARD" | left to right | Large rounded frames with dashed borders (red vs green); badge label top-right | Red dashed frame + warning triangle for failure; green dashed frame + shield for success | Yes (warning, shield, robot) | Dashed curved trajectory arrows | ~70% of body | full width | States what the method checks and decides |
| Cao Fig. 1 (p4) | 4 pastel regions (green, blue, yellow, pink) | loop, top-left to bottom | Rounded rectangles, thin dark borders, pastel fills | Red ALARM button vs green Continue | Small bell / check icons | Solid arrows, labelled; feedback loop arrows in green | ~60% of body | single column (dense) | "Overview of the proposed framework" (bold, not a finding) |
| Illusory Fig. 1 (p2) | 1 plot + 2 example insets | left to right | Light gray rounded background panels | Purple shaded detection region; blue for illusory, black for classic | none | Thin connectors to insets | ~65% | full width | States what is plotted against what |
| Doob's Lagrangian Fig. 1 (p2) | 3 (landscape, equations, method box) | left to right | Orange rounded box for the method | Blue = reference paths, orange = conditioned paths | none | Single connector line | ~70% | full width | States the problem being solved |
| Patil Fig. 4 (p10) | 4 subfigures (a)-(d) | grid | Plot frames | Blue = safe paths, red = crashed paths, hatched unsafe region | Hazard sign | none | subcaptions with P^crash | full width | States the problem and what is shown |

## 3. House style derived (implemented in `figures/tikz_styles.tex`)

- Palette (pastel fill, darker border of the same hue): blue `honest` (normal system, nominal law P), red/orange `attack` (adversary, Q, failure path), green `defense` (proposed e-monitor, safe path), purple `theory` (guarantees, theorems), gray `infra` (environment, buffers). One accent per figure.
- Boxes: rounded rectangles, corner radius 2pt, line width 0.6pt, minimum height 6mm, `\footnotesize` text. Group regions: very light fill, dashed border, label at top-left (Cao Fig. 1 style).
- Two-panel overview: identical entity positions in (a) and (b); (a) framed in red dashed with a failure badge, (b) framed in green dashed with a success badge (WARD Fig. 1 grammar).
- Arrows: solid `-Stealth` for data flow, dashed for verification/alarm, dotted red for adversarial flow; `shorten >=2pt, shorten <=2pt`; labels on white background, `\scriptsize`.
- Grayscale: each colour paired with a line style (attack dotted, defense double/solid thick, theory dash-dot) and a symbol.
- Captions: first sentence bold and states the finding (the 236-paper pattern; Cao uses a bold title instead, we follow the finding pattern).

## 4. Writing patterns adopted

- Abstract ~200 words, ~9 sentences: setting, gap (with Cao Remark 5 failure), insight (stealth has a price), method (three steps), guarantees (T1-T5 in one sentence each where possible), numbers from the exact grid experiments, release.
- Concrete failing example within the first 15 lines of the introduction (an attacker that steers a certified system into U while the Direct and DAB monitors stay silent).
- Exactly 3 contribution bullets, each with a guarantee or number.
- Evaluation by RQ, bold one-line answer after each; booktabs tables with arrows in headers, best in bold, proposed method last row, mean ± std over seeds.
- Limitations in a dedicated section (Discussion and Limitations), as CCS expects.
