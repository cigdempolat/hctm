"""Structured evidence extraction interface. LLMs may only be used here, as an optional `extractor` callable that
proposes records; every proposed record must quote a passage that appears verbatim in the source text, must not
contain numbers absent from that passage, and is stored with status 'unvalidated' until a human or a data check
confirms it. No extractor is configured by default - nothing in the pipeline calls an LLM."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Callable


@dataclass
class EvidenceRecord:
    src: str
    dst: str
    relation: str
    quote: str                  # verbatim passage supporting the relation
    source: str                 # citation or URL
    source_date: str
    evidence: str = "peer_reviewed"
    effect: str | None = None   # only if stated in the quote
    validation_status: str = "unvalidated"
    notes: list[str] = field(default_factory=list)


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def check(rec: EvidenceRecord, text: str) -> list[str]:
    """Return a list of problems; empty list = admissible (still unvalidated)."""
    from hctm.kg.schema import EVIDENCE, RELATIONS
    errs = []
    if rec.relation not in RELATIONS:
        errs.append(f"unknown relation {rec.relation}")
    if rec.evidence not in EVIDENCE:
        errs.append(f"unknown evidence class {rec.evidence}")
    if not rec.quote or _norm(rec.quote) not in _norm(text):
        errs.append("quote not found verbatim in source text")
    if not rec.source or not rec.source_date:
        errs.append("missing source or date")
    nums = set(re.findall(r"\d+(?:\.\d+)?", rec.effect or ""))
    if nums - set(re.findall(r"\d+(?:\.\d+)?", rec.quote or "")):
        errs.append("effect contains numbers not in the quote (invented effect size)")
    return errs


def extract(text: str, source: str, source_date: str, extractor: Callable[[str], list[dict]] | None) -> tuple[list[dict], list[dict]]:
    """Run an optional extractor; return (admitted, rejected) records as dicts with their problems."""
    if extractor is None:
        return [], []
    ok, bad = [], []
    for d in extractor(text):
        rec = EvidenceRecord(source=source, source_date=source_date, **{k: v for k, v in d.items() if k not in ("source", "source_date")})
        errs = check(rec, text)
        (bad if errs else ok).append({**asdict(rec), "problems": errs})
    return ok, bad
