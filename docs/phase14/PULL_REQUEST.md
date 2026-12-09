# Phase 14: independent scientific validation

Draft PR into `v2-dev` (builds on `phase13-continuous`).

## What
- Consolidated validation harness (`python -m hctm phase14`) with a scorecard across all components.
- Held-out technology-family calibration; named negative examples; recommendation feasibility against observed
  occupational moves; robustness of rankings and recommendations.
- Prospective registry of five hashed predictions (resolution 2028-2031).
- Model card (`docs/MODEL_CARD.md`), validation report, register of unsuccessful predictions and open problems.

## Key results
- Works: AI capability intervals (85% coverage), adoption intervals on unseen families (82%), industry growth and
  formation ranks (0.50 / 0.67), skill wage premia (0.79), recommendation feasibility (precision@10 0.65 vs 0.33).
- Fails: O*NET-text emergence detection (at chance), skill trend extrapolation (0.08); complex adoption curves
  lose to linear extrapolation on accuracy.
- Unvalidated: the macro model as a forecast (no AI-era outcomes yet).

## Tests
`python -m pytest -q`: 183 passed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01JwqP647QGpFuBhMm6AANWH
