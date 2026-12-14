from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import extras as X
from . import recs as RC
from . import registry as RG

OUT = "reports/phase24"


def run(paths, n_origins: int = 80, n_boot: int = 2000) -> dict:
    root = Path(paths.root); o = root / OUT; o.mkdir(parents=True, exist_ok=True)
    reg = RG.entries(root); reg.to_csv(o / "model_registry.csv", index=False)
    ident = RG.identities(root); ident.to_csv(o / "identities.csv", index=False)
    cal = RG.calibration(root); cal.to_csv(o / "calibration.csv", index=False)
    X.structural(root).to_csv(o / "structural_uncertainty.csv", index=False)
    fl = X.failures(root); fl.to_csv(o / "failures_preserved.csv", index=False)
    pro = X.register(root); pro.to_csv(o / "prospective_status.csv", index=False)
    from hctm.careers_v2 import run as RN
    ctx, *_ = RN.build_context(paths)
    origins = RC.sample_origins(ctx, n_origins)
    d, res, stable = RC.evaluate(ctx, origins, n_boot)
    d.to_csv(o / "recommendation_policies.csv", index=False); res.to_csv(o / "recommendation_eval.csv", index=False); stable.to_csv(o / "recommendation_stability.csv", index=False)
    elig = reg.groupby("component").agg(n_tests=("model", "size"), n_beat_baseline=("outperforms", "sum"), production_models=("model", lambda s: ", ".join(sorted(set(s[reg.loc[s.index, "outperforms"]]))))).reset_index()
    elig.to_csv(o / "component_eligibility.csv", index=False)
    summ = {"n_tests": len(reg), "n_production": int(reg.outperforms.sum()), "n_experimental": int((~reg.outperforms).sum()), "n_worse": int(reg.worse.sum()),
            "identities_passed": bool(ident.passed.all()), "n_failures_preserved": len(fl), "prospective_entries": len(pro), "prospective_intact": bool(pro.intact.all()),
            "n_origins": int(d.origin.nunique()), "recommendation_outcomes": "modelled scenario outcomes, not observed outcomes after a move"}
    (o / "summary.json").write_text(json.dumps(summ, indent=1))
    from .report import write
    write(root, summ, reg, ident, cal, res, stable, elig, fl, pro)
    return summ
