"""Source schedule, last-update tracking, due/overdue status and upstream checks. Pins are never moved
automatically: an upstream change is reported so a human can review and update the pin (reproducibility)."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

LOG = Path("data") / "vintages" / "ingest_log.jsonl"


def load(root: Path) -> dict:
    return yaml.safe_load(open(root / "data" / "catalog" / "update_schedule.yaml"))


def log_event(root: Path, event: dict) -> None:
    p = root / LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    event = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    with open(p, "a") as f:
        f.write(json.dumps(event, default=str) + "\n")


def read_log(root: Path) -> pd.DataFrame:
    p = root / LOG
    if not p.exists():
        return pd.DataFrame(columns=["at", "type", "source"])
    return pd.read_json(p, lines=True)


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def last_update(root: Path, s: dict) -> tuple[str | None, str | None]:
    """(date of the file HCTM holds, sha256) - from the manifest (remote), manual_sources (manual) or file mtime."""
    raw = root / "data" / "raw"
    if s["access"] in ("github", "url"):
        m = json.loads((raw / "manifest.json").read_text()) if (raw / "manifest.json").exists() else {}
        e = m.get(s["id"], {})
        return e.get("fetched_at"), e.get("sha256")
    if s["access"] == "snapshot":
        p = root / s["path"]
        return (datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(timespec="seconds"), _sha(p)) if p.exists() else (None, None)
    ms = yaml.safe_load(open(root / "data" / "catalog" / "manual_sources.yaml"))
    entries = ms if isinstance(ms, list) else ms.get("files", ms.get("sources", []))
    hits = [e for e in entries if isinstance(e, dict) and e.get("kind") == s.get("kind")]
    if not hits:
        return None, None
    files = [raw / "manual" / h["file"] for h in hits if (raw / "manual" / h["file"]).exists()]
    if not files:
        return None, hits[-1].get("sha256")
    newest = max(files, key=lambda p: p.stat().st_mtime)
    return datetime.fromtimestamp(newest.stat().st_mtime, timezone.utc).isoformat(timespec="seconds"), \
        next((h["sha256"] for h in hits if h["file"] == newest.name), None)


def status(root: Path, today: datetime | None = None) -> pd.DataFrame:
    today = today or datetime.now(timezone.utc)
    rows = []
    for s in load(root)["sources"]:
        when, sha = last_update(root, s)
        age = (today - datetime.fromisoformat(when)).days if when else None
        f = s.get("frequency_days")
        st = ("static" if s["access"] == "static" else "missing" if when is None
              else "overdue" if f and age > 1.5 * f else "due" if f and age > f else "current")
        rows.append({"source": s["id"], "domain": s["domain"], "access": s["access"], "held_since": when,
                     "age_days": age, "frequency_days": f, "status": st, "sha256": (sha or "")[:12],
                     "where": s.get("source_page") or s.get("url") or s.get("repo")})
    return pd.DataFrame(rows)


def upstream(root: Path, timeout: int = 30) -> pd.DataFrame:
    """For github sources: latest upstream commit vs the pinned commit; failures are recorded, not raised."""
    rows = []
    for s in load(root)["sources"]:
        if s["access"] != "github":
            continue
        try:
            out = subprocess.run(["git", "ls-remote", f"https://github.com/{s['repo']}.git", "HEAD"], capture_output=True,
                                 text=True, timeout=timeout, check=True).stdout.split()
            head = out[0] if out else None
            changed = head is not None and not head.startswith(str(s["pinned"]))
            r = {"source": s["id"], "repo": s["repo"], "pinned": s["pinned"], "upstream_head": (head or "")[:12],
                 "upstream_moved": changed, "error": None}
        except Exception as e:  # network or auth failure: keep the pinned version, report the failure
            r = {"source": s["id"], "repo": s["repo"], "pinned": s["pinned"], "upstream_head": None,
                 "upstream_moved": None, "error": f"{type(e).__name__}: {e}"[:200]}
        log_event(root, {"type": "upstream_check", **r})
        rows.append(r)
    return pd.DataFrame(rows)
