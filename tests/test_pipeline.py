import duckdb
import pandas as pd

from hctm.catalog import load_sources
from hctm.ingest.fetch import fetch_all, load_manifest
from hctm.warehouse import build, to_long


def test_fetch_downloads_and_caches(project):
    sources = load_sources(project.catalog)
    first = {r["id"]: r["status"] for r in fetch_all(sources, project)}
    assert first == {"gdp_test": "downloaded", "manual_test": "manual_missing"}
    second = {r["id"]: r["status"] for r in fetch_all(sources, project)}
    assert second["gdp_test"] == "cached"
    m = load_manifest(project)
    assert len(m["gdp_test"]["sha256"]) == 64


def test_to_long_drops_blanks():
    df = pd.DataFrame({"Entity": ["A", "A"], "Year": [1900, 1950], "x": [1.0, None]})
    long = to_long(df, "s")
    assert len(long) == 1 and long.iloc[0]["year"] == 1900


def test_build_creates_tables(project):
    fetch_all(load_sources(project.catalog), project)
    counts = build(project)
    assert counts["revolutions"] == 11
    assert counts["observations"] == 7  # 8 cells minus one blank
    con = duckdb.connect(str(project.db_file), read_only=True)
    loaded = dict(con.execute("SELECT id, loaded FROM sources").fetchall())
    assert loaded == {"gdp_test": True, "manual_test": False}
    us = con.execute("SELECT value FROM observations WHERE entity='United States' AND year=1950 "
                     "AND variable='GDP per capita'").fetchone()[0]
    assert us == 15000
    con.close()
