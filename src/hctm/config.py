"""Project paths. Override the root with the HCTM_ROOT environment variable (used in tests)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def catalog(self) -> Path:
        return self.root / "data" / "catalog"

    @property
    def raw(self) -> Path:
        return self.root / "data" / "raw"

    @property
    def warehouse(self) -> Path:
        return self.root / "data" / "warehouse"

    @property
    def db_file(self) -> Path:
        return self.warehouse / "hctm.duckdb"

    @property
    def manifest(self) -> Path:
        return self.raw / "manifest.json"


def get_paths(root: str | Path | None = None) -> Paths:
    if root is None:
        root = os.environ.get("HCTM_ROOT") or Path(__file__).resolve().parents[2]
    return Paths(Path(root))
