# Phase 14 implementation plan: independent scientific validation

| Brief item | Implementation | Status |
|---|---|---|
| Backtests: occupational emergence, industry formation, skill demand, technology adoption | `scival/emergence`, `scival/industry`, Phase 11 skill backtests, `scival/adoption` + Phase 2/7/8 outputs | done |
| Only information available at each origin | as-of signals (2015 O*NET/OEWS/EP/BDS); conformal calibration uses outcomes resolved before the origin | done |
| Simple baselines | linear, last value, no-change, mean, same-group, wage proximity | done |
| Held-out technology families | leave-one-family-out conformal coverage and MAE by family | done |
| Negative examples | named false positives and misses (emergence, industries) | done |
| Prospective validation | `forecasts/prospective_registry.yaml`: 5 hashed predictions, resolution 2028-2031, never rewritten | done |
| Accuracy, calibration, precision/recall, lead time, recommendation feasibility, robustness | `reports/phase14/VALIDATION_REPORT.md` scorecard | done |
| Unsuccessful predictions and open limitations | `docs/validation/UNSUCCESSFUL_AND_OPEN.md` | done |
| Model card and validation report | `docs/MODEL_CARD.md`, `reports/phase14/VALIDATION_REPORT.md` | done |

Command: `python -m hctm phase14`.
