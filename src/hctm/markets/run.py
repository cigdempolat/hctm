"""Phase 20 runner: opportunity records + BDS growth-layer backtest + completeness audit."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from hctm.kg import store
from hctm.markets import backtest as BT
from hctm.markets import records as R

FORBIDDEN_NUMERIC = ("market_size", "revenue", "profitability", "customer_acquisition_cost")


def audit(recs: list[dict]) -> dict:
    bad_unknown = [r["id"] for r in recs for k in FORBIDDEN_NUMERIC if r[k]["value"] != "unknown"]
    unsourced = [(r["id"], k) for r in recs for k, v in r.items() if isinstance(v, dict) and "status" in v and not v["source"] and v["status"] != "unknown" and k != "bottlenecks"]
    kinds = pd.Series([r["kind"] for r in recs]).value_counts().to_dict()
    unk = pd.Series([v["status"] for r in recs for v in r.values() if isinstance(v, dict) and "status" in v]).value_counts().to_dict()
    return {"records": len(recs), "by_kind": kinds, "field_status_counts": unk, "numeric_market_fields_not_unknown": bad_unknown,
            "fields_without_source": unsourced, "passed": not bad_unknown and not unsourced}


def run(root: Path, kg_version: str | None = None) -> dict:
    nd, ed = store.load(root, kg_version)
    ver = kg_version or sorted(p.name for p in (root / store.KG).iterdir() if p.is_dir())[-1]
    s16 = json.loads((root / "reports/phase16/summary.json").read_text())
    vint = s16.get("vintage", "2026-12-10_v4_phase16")
    bds = pd.read_csv(root / "data/raw/manual/bds2023_sec.csv")
    recs = R.build(nd, ed, pd.read_csv(root / "reports/phase16/occupation_outlook.csv"), bds,
                   pd.read_csv(root / "reports/phase10/opportunity_explorer.csv"), pd.read_csv(root / "reports/phase18/emerging_hosts_2026.csv"), None, ver, vint)
    out = root / "reports/phase20"
    out.mkdir(parents=True, exist_ok=True)
    flat = R.flatten(recs)
    flat.to_csv(out / "opportunity_records.csv", index=False)
    (out / "opportunity_records.json").write_text(json.dumps(recs, indent=1, default=str), encoding="utf-8")
    s, r, meta = BT.run(bds)
    s.to_csv(out / "bds_growth_backtest.csv", index=False)
    r.to_csv(out / "bds_growth_backtest_by_origin.csv", index=False)
    a = audit(recs)
    summ = {"audit": a, "backtest": meta, "kg_version": ver}
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=float), encoding="utf-8")
    return {"records": recs, "flat": flat, "backtest": s, "meta": meta, "audit": a}
