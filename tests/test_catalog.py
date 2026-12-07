import pytest

from hctm.catalog import CatalogError, load_revolutions, load_sources, load_stages, validate_revolutions, validate_sources
from hctm.config import get_paths

REAL = get_paths()


def test_real_catalog_is_valid():
    revs = load_revolutions(REAL.catalog)
    ids = [r["id"] for r in revs]
    assert "ai" in ids and "internet" in ids and "industrial_1" in ids
    assert len(load_stages(REAL.catalog)) == 5


def test_revolutions_are_chronological():
    starts = [r["start"] for r in load_revolutions(REAL.catalog)]
    assert starts == sorted(starts)


def test_real_sources_resolve_to_urls():
    for s in load_sources(REAL.catalog):
        if s["kind"] == "url":
            assert s["resolved_url"].startswith("https://")
            assert " " not in s["resolved_url"]


def test_duplicate_revolution_rejected():
    r = {"id": "x", "name": "X", "start": 1900, "resource_made_abundant": "a", "labor_type": "physical",
         "key_technologies": ["t"], "data_quality": "good"}
    with pytest.raises(CatalogError):
        validate_revolutions([r, dict(r)])


def test_end_before_start_rejected():
    r = {"id": "x", "name": "X", "start": 1900, "diffusion_end": 1800, "resource_made_abundant": "a",
         "labor_type": "physical", "key_technologies": ["t"], "data_quality": "good"}
    with pytest.raises(CatalogError):
        validate_revolutions([r])


def test_bad_source_kind_rejected():
    with pytest.raises(CatalogError):
        validate_sources([{"id": "a", "title": "A", "kind": "ftp"}])
