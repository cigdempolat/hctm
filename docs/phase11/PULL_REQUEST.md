# Phase 11: future skill intelligence

Draft PR into `v2-dev` (builds on `phase10-opportunities`).

## What
- Knowledge graph (CSV node/edge tables): 68 O*NET skills and knowledge areas, 830 occupations, 18,838 tasks,
  8,753 technologies, 20 industries, 1,680 ESCO occupations (Nesta crosswalk, MIT / ESCO CC BY 4.0).
- Skill metrics under HCTM's 2030 scenarios: demand, relative AI effect, robustness across scenarios, AI
  substitution, complementarity, wage premium, transferability, education typically held.
- Historical validation 2015 -> 2025 with O*NET 20.1/25.1/31.0 and OEWS.

## Key results
- Skills gaining weight in remaining human work across all scenarios: therapy/counseling, medicine, biology,
  psychology, education and training, sciences. Losing weight: programming, economics/accounting, administrative,
  sales and marketing, technology design.
- Wage premia are stable (rank 0.96) and high-premium skills gained employment share 2015-25 (0.79).
- Negative: extrapolating 2012-15 skill trends has almost no predictive power; O*NET "hot technology" flags did not
  predict persistence or spread.

## Tests
`python -m pytest -q`: 166 passed. Run: `python -m hctm phase11`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01JwqP647QGpFuBhMm6AANWH
