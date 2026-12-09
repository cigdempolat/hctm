"""Forecast vintages: immutable snapshots of HCTM's outputs with the fingerprints of every input, parameter file
and the code commit that produced them. A vintage directory is never overwritten."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from hctm.continuous import schedule as SCH

VDIR = Path("forecasts") / "vintages"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fingerprints(root: Path) -> dict:
    cat = root / "data" / "catalog"
    params = {}
    for p in sorted(cat.rglob("*")):
        if p.is_file() and p.suffix in (".yaml", ".csv", ".gz") and "manual_sources" not in p.name:
            params[str(p.relative_to(cat))] = _sha(p)[:16]
    reg = root / "docs" / "parameter_registry.csv"
    if reg.exists():
        params["parameter_registry.csv"] = _sha(reg)[:16]
    inputs = {}
    for s in SCH.load(root)["sources"]:
        when, sha = SCH.last_update(root, s)
        inputs[s["id"]] = (sha or "")[:16]
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ""
    return {"inputs": inputs, "params": params, "code_commit": commit}


def create(root: Path, label: str, reports_root: Path | None = None, outputs: list[str] | None = None,
           note: str = "", when: str | None = None, override: dict | None = None) -> Path:
    """override: manifest fields to replace (used only for retroactive vintages, which say so in 'retroactive')."""
    rr = reports_root or root / "reports"
    outputs = outputs or SCH.load(root)["forecast_outputs"]
    when = when or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    d = root / VDIR / f"{when}_{label}"
    if d.exists():
        raise FileExistsError(f"vintage {d.name} exists; vintages are never overwritten")
    d.mkdir(parents=True)
    files = {}
    for rel in outputs:
        src = rr / rel
        if src.exists():
            dst = d / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            files[rel] = _sha(dst)[:16]
    man = {"label": label, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "date": when,
           "note": note, "outputs": files, **fingerprints(root), **(override or {})}
    (d / "manifest.json").write_text(json.dumps(man, indent=1))
    SCH.log_event(root, {"type": "vintage", "source": d.name, "n_outputs": len(files)})
    return d


def list_vintages(root: Path) -> list[Path]:
    v = root / VDIR
    return sorted([p for p in v.iterdir() if (p / "manifest.json").exists()]) if v.exists() else []
