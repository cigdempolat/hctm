"""Load and validate the revolutions catalog and the data source registry."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote

import yaml

REQUIRED_REVOLUTION_FIELDS = {
    "id", "name", "start", "resource_made_abundant", "labor_type", "key_technologies", "data_quality",
}
LABOR_TYPES = {"physical", "cognitive", "both"}
DATA_QUALITY = {"qualitative", "sparse", "moderate", "good", "emerging"}
SOURCE_KINDS = {"url", "manual", "snapshot"}
FORMATS = {"csv", "tsv", "jsonl", "yaml"}


class CatalogError(ValueError):
    """Raised when a catalog file is invalid."""


def _load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise CatalogError(f"{path} must contain a mapping")
    return data


def load_revolutions(catalog_dir: Path) -> list[dict[str, Any]]:
    data = _load_yaml(catalog_dir / "revolutions.yaml")
    revs = data.get("revolutions") or []
    validate_revolutions(revs)
    return revs


def load_stages(catalog_dir: Path) -> list[dict[str, Any]]:
    return _load_yaml(catalog_dir / "revolutions.yaml").get("stages") or []


def validate_revolutions(revs: list[dict[str, Any]]) -> None:
    if not revs:
        raise CatalogError("no revolutions defined")
    seen: set[str] = set()
    for r in revs:
        missing = REQUIRED_REVOLUTION_FIELDS - r.keys()
        if missing:
            raise CatalogError(f"revolution {r.get('id')!r} missing fields: {sorted(missing)}")
        if r["id"] in seen:
            raise CatalogError(f"duplicate revolution id {r['id']!r}")
        seen.add(r["id"])
        if r["labor_type"] not in LABOR_TYPES:
            raise CatalogError(f"{r['id']}: labor_type must be one of {sorted(LABOR_TYPES)}")
        if r["data_quality"] not in DATA_QUALITY:
            raise CatalogError(f"{r['id']}: data_quality must be one of {sorted(DATA_QUALITY)}")
        end = r.get("diffusion_end")
        if end is not None and end <= r["start"]:
            raise CatalogError(f"{r['id']}: diffusion_end must be after start")
        if not isinstance(r["key_technologies"], list) or not r["key_technologies"]:
            raise CatalogError(f"{r['id']}: key_technologies must be a non-empty list")


def load_sources(catalog_dir: Path) -> list[dict[str, Any]]:
    data = _load_yaml(catalog_dir / "sources.yaml")
    sources = data.get("sources") or []
    validate_sources(sources)
    for s in sources:
        s["resolved_url"] = resolve_url(s)
    return sources


def validate_sources(sources: list[dict[str, Any]]) -> None:
    seen: set[str] = set()
    for s in sources:
        sid = s.get("id")
        if not sid or not str(sid).replace("_", "").isalnum():
            raise CatalogError(f"bad source id {sid!r}")
        if sid in seen:
            raise CatalogError(f"duplicate source id {sid!r}")
        seen.add(sid)
        if s.get("kind") not in SOURCE_KINDS:
            raise CatalogError(f"{sid}: kind must be one of {sorted(SOURCE_KINDS)}")
        if s["kind"] == "url" and not (s.get("url") or (s.get("base") and s.get("path"))):
            raise CatalogError(f"{sid}: url sources need 'url' or 'base' + 'path'")
        if s.get("format", "csv") not in FORMATS:
            raise CatalogError(f"{sid}: format must be one of {sorted(FORMATS)}")
        if s["kind"] == "snapshot" and not s.get("path"):
            raise CatalogError(f"{sid}: snapshot sources need 'path'")
        if not s.get("title"):
            raise CatalogError(f"{sid}: missing title")


def resolve_url(source: dict[str, Any]) -> str | None:
    if source.get("kind") == "snapshot":
        return source.get("url")
    if source.get("url"):
        return source["url"]
    if source.get("base") and source.get("path"):
        return source["base"].rstrip("/") + "/" + quote(source["path"])
    return None
