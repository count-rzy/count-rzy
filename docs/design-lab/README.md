# RZY Hybrid — design variation lab

This generator is **deterministic Python**, not a generative AI model.
Five identical runs correctly produce the same bytes. The lab tests layout diversity,
not random outputs or autonomous creative reasoning.

The three concepts show the **same three technologies** and semantic colours:
React (red), Django REST Framework (blue), Google Antigravity (gold).

1. [A — Control panel](./control-panel.svg): stacked status modules and gauges.
2. [B — Conveyor](./conveyor.svg): horizontal assembly stations and a mechanical belt.
3. [C — Blueprint](./blueprint.svg): schematics, a grid and connected nodes.

## Review protocol

Open each SVG on mobile and desktop. Rate **layout originality, hierarchy,
readability, mobile legibility, and RZY identity** from 1–5. Reject any option
whose text is clipped, whose concept only changes colours, or whose actual GitHub
render differs materially. The demo layouts do not replace any production badge.

Commands from repo root:

```sh
python scripts/generate_rzy_readme.py --lab
python scripts/generate_rzy_readme.py --check --lab
python -m unittest discover -s tests -v
```
