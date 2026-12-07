"""Build the DuckDB warehouse from the catalog and raw files.

Tables
------
revolutions            one row per revolution
revolution_technologies one row per (revolution, technology)
stages                 the five transition stages
sources                the data registry, with fetch status
raw_<source_id>        each raw CSV as loaded
observations           long format: source_id, entity, year, variable, value (numeric only)
"""
from __future__ import annotations

import re
from pathlib import Path

import duckdb
import pandas as pd

from hctm.catalog import load_revolutions, load_sources, load_stages
from hctm.config import Paths

ENTITY_COLS = ("Entity", "Country", "entity", "country")
YEAR_COLS = ("Year", "year")


def _safe_name(s: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", s.lower())


def to_long(df: pd.DataFrame, source_id: str) -> pd.DataFrame:
    """Melt an OWID-style wide table to long numeric observations."""
    ent = next((c for c in ENTITY_COLS if c in df.columns), None)
    yr = next((c for c in YEAR_COLS if c in df.columns), None)
    if ent is None or yr is None:
        return pd.DataFrame(columns=["source_id", "entity", "year", "variable", "value"])
    value_cols = [c for c in df.columns if c not in (ent, yr)]
    long = df.melt(id_vars=[ent, yr], value_vars=value_cols, var_name="variable", value_name="value")
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long["year"] = pd.to_numeric(long[yr], errors="coerce")
    long = long.dropna(subset=["value", "year"])
    long = long.rename(columns={ent: "entity"})
    long["year"] = long["year"].astype(int)
    long["source_id"] = source_id
    return long[["source_id", "entity", "year", "variable", "value"]]


def build(paths: Paths, db_file: Path | None = None) -> dict[str, int]:
    db_file = db_file or paths.db_file
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists():
        db_file.unlink()
    con = duckdb.connect(str(db_file))
    counts: dict[str, int] = {}
    try:
        revs = load_revolutions(paths.catalog)
        rev_df = pd.DataFrame([
            {k: r.get(k) for k in ("id", "name", "start", "diffusion_end", "resource_made_abundant",
                                   "labor_type", "data_quality")}
            | {"societal_shifts": "; ".join(r.get("societal_shifts") or [])}
            for r in revs
        ])
        tech_df = pd.DataFrame([{"revolution_id": r["id"], "technology": t} for r in revs for t in r["key_technologies"]])
        stage_df = pd.DataFrame(load_stages(paths.catalog))
        con.register("rev_df", rev_df)
        con.register("tech_df", tech_df)
        con.register("stage_df", stage_df)
        con.execute("CREATE TABLE revolutions AS SELECT * FROM rev_df")
        con.execute("CREATE TABLE revolution_technologies AS SELECT * FROM tech_df")
        con.execute("CREATE TABLE stages AS SELECT * FROM stage_df")

        sources = load_sources(paths.catalog)
        rows, longs = [], []
        for s in sources:
            fmt = s.get("format", "csv")
            f = (paths.root / s["path"]) if s["kind"] == "snapshot" else paths.raw / f"{s['id']}.{fmt}"
            loaded = f.exists() and fmt == "csv"
            n = 0
            if loaded:
                df = pd.read_csv(f)
                n = len(df)
                tname = "raw_" + _safe_name(s["id"])
                con.register("tmp_df", df)
                con.execute(f'CREATE TABLE "{tname}" AS SELECT * FROM tmp_df')
                con.unregister("tmp_df")
                lg = to_long(df, s["id"])
                if len(lg):
                    longs.append(lg)
            rows.append({"id": s["id"], "title": s["title"], "kind": s["kind"], "format": fmt, "present": f.exists(), "dimension": s.get("dimension"),
                         "url": s.get("resolved_url"), "license": s.get("license"), "loaded": loaded, "rows": n})
        src_df = pd.DataFrame(rows)
        con.register("src_df", src_df)
        con.execute("CREATE TABLE sources AS SELECT * FROM src_df")
        obs = pd.concat(longs, ignore_index=True) if longs else to_long(pd.DataFrame(), "none")
        con.register("obs_df", obs)
        con.execute("CREATE TABLE observations AS SELECT * FROM obs_df")

        for t in ("revolutions", "revolution_technologies", "stages", "sources", "observations"):
            counts[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    finally:
        con.close()
    return counts
