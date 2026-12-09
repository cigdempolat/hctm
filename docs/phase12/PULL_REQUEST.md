# Phase 12: personalized recommendation engine

Draft PR into `v2-dev` (builds on `phase11-skills`).

## What
- Profiles for employees, students, entrepreneurs, education institutions and policymakers (no identifiers stored).
- Nesta's combined occupation similarity on O*NET 31.0 with viable / desirable / safe rules, validated against
  the del Rio-Chanona observed-mobility network (now mapped with the official Census code list).
- Multi-objective Pareto front (2030 demand under HCTM scenarios, wage ratio, fit, skill gap, education gap) and
  four labelled pathways; skill gaps, 90-day and one-year plans, transferable strengths, business opportunities
  (Phase 10), risk explanations.
- CLI: `python -m hctm recommend --occupation <SOC>`.
- Also: OECD AI exposure paper method verified in the literature review; network map uses Census crosswalk.

## Key results
- Similarity predicts observed job switches (AUC 0.63 vs 0.53 for baselines); equal Nesta weights beat any single part.
- 52 of 187 high-AI-exposure occupations (13.9M workers) have at most two safe and desirable transitions;
  customer service representatives (2.6M) and secretaries (1.7M) have none.

## Tests
`python -m pytest -q`: 172 passed. Run: `python -m hctm phase12`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01JwqP647QGpFuBhMm6AANWH
