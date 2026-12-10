# Pricing data

`pricing_data.csv` records public LLM API tier multipliers relative to each seller's standard rate for the same model, as posted on 6 December 2026 (Pacific time).

- Multipliers are unitless ratios to the standard interactive price.
- Sources are the public pricing pages listed in `source_url`.
- Prices change frequently; Gemini 3.8 Flash prices were scheduled to double on 1 January 2027 per Google's pricing page on the access date.
- This file is observational list-price data, not estimates of cost or markups.

Regenerate Figure 4 and Table 2 style summaries from this file; the illustrative calibration in `code/calibration.py` uses assumed parameters only.
