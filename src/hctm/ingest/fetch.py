"""Download registered sources into data/raw and record a manifest (url, size, sha256, time)."""
from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hctm.config import Paths

USER_AGENT = "hctm-research/0.1 (+https://github.com)"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(paths: Paths) -> dict[str, Any]:
    if paths.manifest.exists():
        return json.loads(paths.manifest.read_text(encoding="utf-8"))
    return {}


def save_manifest(paths: Paths, manifest: dict[str, Any]) -> None:
    paths.raw.mkdir(parents=True, exist_ok=True)
    paths.manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


def fetch_one(source: dict[str, Any], paths: Paths, force: bool = False, timeout: int = 60) -> dict[str, Any]:
    """Fetch a single source. Returns a status record."""
    target = paths.raw / f"{source['id']}.{source.get('format', 'csv')}"
    if source["kind"] == "snapshot":
        snap = paths.root / source["path"]
        return {"id": source["id"], "status": "present" if snap.exists() else "error", "path": str(snap),
                "error": None if snap.exists() else f"missing snapshot {source['path']}"}
    if source["kind"] == "manual":
        status = "present" if target.exists() else "manual_missing"
        return {"id": source["id"], "status": status, "path": str(target), "note": source.get("note")}
    if target.exists() and not force:
        return {"id": source["id"], "status": "cached", "path": str(target)}

    paths.raw.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".part")
    req = urllib.request.Request(source["resolved_url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as out:
        out.write(resp.read())
    tmp.replace(target)
    return {"id": source["id"], "status": "downloaded", "path": str(target)}


def fetch_all(sources: list[dict[str, Any]], paths: Paths, force: bool = False) -> list[dict[str, Any]]:
    manifest = load_manifest(paths)
    results = []
    for s in sources:
        try:
            r = fetch_one(s, paths, force=force)
        except Exception as e:  # keep going; report at the end
            r = {"id": s["id"], "status": "error", "error": f"{type(e).__name__}: {e}"}
        if r["status"] in {"downloaded", "cached", "present"}:
            p = Path(r["path"])
            entry = manifest.get(s["id"], {})
            if r["status"] == "cached" and "sha256" in entry and entry["sha256"] != _sha256(p):
                r["status"] = "checksum_mismatch"  # local file changed since it was recorded (audit L1)
                results.append(r)
                continue
            if r["status"] == "downloaded" or "sha256" not in entry:
                entry = {
                    "url": s.get("resolved_url"),
                    "bytes": p.stat().st_size,
                    "sha256": _sha256(p),
                    "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }
            manifest[s["id"]] = entry
        results.append(r)
    save_manifest(paths, manifest)
    return results
