# Figure quality audit (previews in figure_previews/page-XX.png, 150 dpi, inspected)

| File | Label | Page | Width | Icons | Arrows routed | Arrow over text | Text overlap | Readable | Palette | Grayscale | Caption states finding | PNG inspected | Compared with ref | Fixes made | Final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fig_overview.tex | fig:overview | 2 | full | fontawesome (check/times) | yes | no (rerouted "reads lambda" above certificate) | no | yes | yes | yes (dotted attack, dashed verify, dash-dot theory) | yes | yes | WARD Fig. 1 two-panel grammar | node-name bug, rerouted arrow, removed label crowding | pass |
| fig_threat_model.tex | fig:threat | 3 | column | none | yes (orthogonal) | no | no (label moved off monitor box) | yes | yes | yes | yes | yes | Patil Fig. 1 | full redesign after first render (crossings) | pass |
| fig_pipeline.tex | fig:pipeline | 4 | column | numbered badges | yes | no | no | yes | yes | yes | yes | yes | Cao Fig. 1 | trust boundary no longer encloses attackers; boxes narrowed for arrow labels | pass |
| pgfplots RQ1 (\figRQone) | fig:rq1 | 8 | full | - | n/a | no | no | yes | yes | markers differ (o, star), solid vs dashed | yes | yes | Illusory Fig. 1 (KL axis) | resized to fit textwidth, axis labels of heatmap corrected | pass |
| pgfplots RQ2 a/b | fig:rq2 | 8 | full (two panels) | - | n/a | no | legend over some points in (a) (no data hidden) | yes | yes | distinct markers | yes | yes | Cao Table/Fig. style | legend moved in (b) | pass |
| fig_theory_dependencies.tex | fig:deps | 12 | column | - | orthogonal; one line crossing (no text) | no | no | yes | four node styles | yes | yes | yes | - | redesigned layout | pass |
| fig_experimental_setup.tex | fig:setup | 15 | full | - | yes | no | no | yes | yes | yes | yes | yes | - | floats to last page (acceptable, appendix) | pass |

Placeholder plots: none. The only placeholder is Table 6 (planned runs), labelled with the required red text.
