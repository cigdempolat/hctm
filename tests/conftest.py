import shutil
from pathlib import Path

import pytest

from hctm.config import get_paths

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def project(tmp_path):
    """A throwaway copy of the catalog with sources pointing at local files."""
    (tmp_path / "data" / "catalog").mkdir(parents=True)
    shutil.copy(REPO / "data/catalog/revolutions.yaml", tmp_path / "data/catalog/revolutions.yaml")
    src_dir = tmp_path / "src_files"
    src_dir.mkdir()
    (src_dir / "gdp.csv").write_text(
        "Entity,Year,GDP per capita,Population\n"
        "United States,1900,6000,76000000\nUnited States,1950,15000,158000000\n"
        "United Kingdom,1900,5000,41000000\nUnited Kingdom,1950,,50000000\n",
        encoding="utf-8",
    )
    (tmp_path / "data/catalog/sources.yaml").write_text(
        "sources:\n"
        f"  - id: gdp_test\n    title: Test GDP\n    kind: url\n    url: {(src_dir / 'gdp.csv').as_uri()}\n    dimension: economy\n"
        "  - id: manual_test\n    title: Manual file\n    kind: manual\n    url: https://example.org/x.csv\n",
        encoding="utf-8",
    )
    return get_paths(tmp_path)
