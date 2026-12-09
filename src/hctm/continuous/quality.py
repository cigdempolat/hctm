"""Data quality monitoring for processed tables. The first run records a baseline (schema, row count, missing
share) in data/vintages/quality_baseline.json; later runs compare against it.
Checks: required columns present (fail), row count change > 20% (warn) or > 50% (fail), missing share up by > 5
points (warn), negative values in employment/wage/output-like columns (fail), duplicate keys (warn)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

NONNEG = ("employment", "emp", "wage", "output", "jobs", "estabs", "firms", "business_applications")


def profile(df: pd.DataFrame) -> dict:
    return {"columns": list(map(str, df.columns)), "rows": int(len(df)), "missing_share": float(df.isna().mean().mean())}


def check_table(name: str, df: pd.DataFrame, base: dict | None) -> list[dict]:
    out = []
    add = lambda level, msg: out.append({"table": name, "level": level, "check": msg})
    if base:
        miss = sorted(set(base["columns"]) - set(map(str, df.columns)))
        if miss:
            add("fail", f"missing columns: {miss[:5]}")
        if base["rows"]:
            ch = len(df) / base["rows"] - 1
            if abs(ch) > 0.5:
                add("fail", f"row count changed {100*ch:+.0f}%")
            elif abs(ch) > 0.2:
                add("warn", f"row count changed {100*ch:+.0f}%")
        dm = df.isna().mean().mean() - base["missing_share"]
        if dm > 0.05:
            add("warn", f"missing share up {100*dm:.1f} points")
    for c in df.columns:
        if any(k in str(c).lower() for k in NONNEG) and pd.api.types.is_numeric_dtype(df[c]) and (df[c] < 0).any():
            add("fail", f"negative values in {c}")
    cols = [c for c in ("soc", "sector", "year", "SERIESNUMBER", "SECTORNUMBER", "code") if c in df.columns]
    if cols:
        k = df.dropna(subset=cols)
        if k.duplicated(cols).any():
            add("warn", f"duplicate keys on {cols}")
    if not out:
        add("pass", "all checks passed")
    return out


def run(root: Path, update_baseline: bool = False) -> pd.DataFrame:
    proc = root / "data" / "raw" / "processed"
    bp = root / "data" / "vintages" / "quality_baseline.json"
    base = json.loads(bp.read_text()) if bp.exists() else {}
    rows, new = [], {}
    for f in sorted(proc.glob("*.csv")):
        try:
            df = pd.read_csv(f, low_memory=False)
        except Exception as e:  # unreadable file is a failure, the pipeline keeps the previous vintage
            rows.append({"table": f.name, "level": "fail", "check": f"unreadable: {type(e).__name__}"})
            continue
        rows += check_table(f.name, df, base.get(f.name))
        new[f.name] = profile(df)
    if update_baseline or not base:
        bp.parent.mkdir(parents=True, exist_ok=True)
        bp.write_text(json.dumps({**base, **new}, indent=1))
    return pd.DataFrame(rows)
