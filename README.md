# Batch, Cached, and Priority Pricing as Peak-Load Pricing

Working paper from [Token Economics](https://github.com/Token-Economics).

**Paper:** [peak-load-pricing.pdf](peak-load-pricing.pdf) · [arxiv.zip](arxiv.zip) · ACM `sigconf` `nonacm` · December 2026

```bash
make paper   # PDF (also runs the illustrative calibration)
make arxiv   # arxiv.zip (also rebuilds the PDF)
```

**Authors:** Parag Paul (RigAi / Token Economics), Saurabh Sarkar (Chicory AI / Token Economics)

Companion papers: [Tokens as a Utility](https://osf.io/preprints/socarxiv/6jnq2_v1) · [The Language Tax](https://github.com/Token-Economics/language-tax)

## Claim in one line

LLM API batch, flex, priority, and prompt-cache menus are the inference-market analogue of classical peak-load and priority-service pricing. A 50% batch discount is efficient only if the off-peak shadow price of capacity equals half the standard price minus operating cost — which turns on the opportunity cost of off-peak compute, largely the lab's own training load.

## What the paper does

1. Maps batch / flex / priority / cache tiers into a Boiteux–Steiner model with a Chao–Wilson priority extension and Gravelle-style storage for the KV cache.
2. Derives testable efficiency conditions: one sufficient statistic for non-cache tiers, a batch test for posted discounts, and storage prices implied by cache write premiums.
3. Assembles a dated cross-provider multiplier table (`data/pricing_data.csv`, accessed 6 December 2026).
4. Runs an **illustrative** calibration (`code/calibration.py`; assumed parameters, not estimates) and compares the shape of OpenAI's delay menu and DeepSeek's 2:1 time-of-day tariff to the model.
5. Lays out an empirical agenda (cost shares, load curves, realized delay, tier elasticities).

## Repo layout

| Path | Role |
| --- | --- |
| [`paper.tex`](paper.tex) | ACM working-paper source |
| [`peak-load-pricing.pdf`](peak-load-pricing.pdf) | Compiled PDF (after `make paper`) |
| [`references.bib`](references.bib) | Bibliography |
| [`code/calibration.py`](code/calibration.py) | Illustrative dispatch / figures |
| [`data/pricing_data.csv`](data/pricing_data.csv) | Cross-provider tier multipliers |
| [`figures/`](figures/) | Figures 1–5 |
| [`generated/calibration_macros.tex`](generated/calibration_macros.tex) | Numbers inserted into the paper |

## Reproduce

```bash
python code/calibration.py   # figures + generated macros (assumed parameters)
make paper                   # latexmk or pdflatex + bibtex
make arxiv                   # flat zip for arXiv
```

Requires Python 3 with `numpy` and `matplotlib`, plus a LaTeX install (`latexmk` or `pdflatex`).

## Related

- Follow-on item 5 in the [Tokens as a Utility](https://github.com/Token-Economics/tokens-as-utility) research agenda.
- [Bergemann, Bonatti, Smolin (EC 2025)](https://arxiv.org/abs/2502.07736): token pricing theory.
- [Demirer, Fradkin, Tadelis, Peng](https://www.nber.org/papers/w34608): LLM market empirics.

Questions: [parag@rigai.co](mailto:parag@rigai.co), [sarkar@chicory.ai](mailto:sarkar@chicory.ai)
