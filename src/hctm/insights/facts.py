"""A Fact points at one cell of a saved output (file, row filters, column). Its value is read from the file when the insight is built and
re-read by `verify`; templates may not contain digits other than the years 2025/2030/2035, so no number can be typed in by hand."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

YEARS = {str(y) for y in range(1900, 2041)}   # calendar years are labels, not results


@lru_cache(maxsize=None)
def _read(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def clear_cache() -> None:
    _read.cache_clear()


@dataclass
class Fact:
    file: str
    col: str
    where: dict = field(default_factory=dict)
    fmt: str = "{}"

    def resolve(self, root: Path):
        d = _read(str(root / self.file))
        m = pd.Series(True, index=d.index)
        for k, v in self.where.items():
            m &= np.isclose(d[k], v) if isinstance(v, float) else (d[k] == v)
        r = d[m]
        if len(r) != 1:
            raise ValueError(f"{self.file} {self.where}: {len(r)} rows")
        return r[self.col].iloc[0]

    def value(self, root: Path):
        v = self.resolve(root)
        return v.item() if hasattr(v, "item") else v

    def display(self, root: Path) -> str:
        return self.fmt.format(self.value(root))


@dataclass
class Statement:
    template: str
    facts: dict
    tag: str = "model"          # data | model | assumption

    def check_template(self):
        stripped = re.sub(r"\{[a-z0-9_]+(?::[^}]*)?\}", "", self.template)
        bad = [n for n in re.findall(r"\d+(?:\.\d+)?", stripped) if n not in YEARS]
        if bad:
            raise ValueError(f"typed numbers in template: {bad}: {self.template}")

    def render(self, root: Path) -> str:
        self.check_template()
        return self.template.format(**{k: f.display(root) for k, f in self.facts.items()})

    def audit(self, root: Path) -> dict:
        return {"tag": self.tag, "template": self.template, "text": self.render(root),
                "facts": {k: {"file": f.file, "col": f.col, "where": f.where, "value": _jsonable(f.value(root))} for k, f in self.facts.items()}}


def _jsonable(v):
    return v if isinstance(v, (str, int, float, bool)) or v is None else str(v)


def verify(audits: list[dict], root: Path) -> list[str]:
    """Re-read every fact from disk and compare with the stored value; returns problems."""
    clear_cache()
    bad = []
    for a in audits:
        for k, f in a["facts"].items():
            now = Fact(f["file"], f["col"], f["where"]).value(root)
            v = f["value"]
            ok = (abs(float(now) - float(v)) < 1e-9) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(now) == str(v)
            if not ok:
                bad.append(f"{f['file']}:{k}: stored {v!r} != file {now!r}")
    return bad
