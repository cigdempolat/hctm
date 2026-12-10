"""Parse the Dictionary of Occupational Titles transcriptions (Autor et al. 'Dictionary of Titles', Harvard Dataverse
DQW8IP) into one record per entry: edition, title, normalised title, industry designation, code, definition,
cross-reference flag, alternate titles.

Coverage caveat (measured, not assumed): the 1991 transcription contains major groups 6-9 only (machine trades,
benchwork, structural, miscellaneous; ~5,800 of 12,741 entries); 1977->1991 comparisons are restricted to those groups."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import pandas as pd

EDITIONS = (1939, 1949, 1965, 1977, 1991)
CODE_NEW = re.compile(r"^\s*(\d{3})\.?\s?(\d{3})\s?-\s?(\d{3})\s+(.*)$")
CODE_OLD = re.compile(r"^\s*(\d-\d{2}\.\d{3}|\d{3}\.\d{3})\.?\s*$")
GOE = re.compile(r"^\s*GOE\b.*$", re.M)
ROMAN = re.compile(r"\b(I|II|III|IV|V|VI|VII|VIII|IX|X)\b")
GENDER = [(r"\bFOREMAN\b", "SUPERVISOR"), (r"\bFOREWOMAN\b", "SUPERVISOR"), (r"\bSALESMAN\b", "SALES REPRESENTATIVE"),
          (r"\bSALESWOMAN\b", "SALES REPRESENTATIVE"), (r"MAN\b", " WORKER"), (r"WOMAN\b", " WORKER"), (r"\bGIRL\b", "WORKER"),
          (r"\bBOY\b", "WORKER"), (r"\bMAID\b", "WORKER")]


def norm_title(t: str, gender_neutral: bool = False) -> str:
    s = str(t).upper()
    s = re.sub(r"\(.*?\)", " ", s)
    s = s.split(";")[0]
    s = re.sub(r"-\s+", "", s)                    # OCR line-break hyphens: 'AD- DRESSOGRAPH'
    s = re.sub(r"[^A-Z ,\-&]", " ", s)
    s = ROMAN.sub(" ", s)
    if gender_neutral:
        for a, b in GENDER:
            s = re.sub(a, b, s)
    s = s.replace("-", " ")
    parts = [p.strip() for p in s.split(",") if p.strip()]
    if len(parts) == 2:                            # DOT inverted form 'ACCOUNTANT, TAX' -> 'TAX ACCOUNTANT'
        parts = [parts[1], parts[0]]
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def _split_title(line: str) -> tuple[str, str, list[str]]:
    ind = re.findall(r"\(([^)]*)\)", line)
    head = line.split("(")[0]
    alts = []
    if ";" in head:
        bits = head.split(";")
        head, alts = bits[0], [b.strip() for b in bits[1:] if b.strip()]
    tail = line.split(")")[-1] if ")" in line else ""
    tail = re.sub(r"alternate titles?:", "", tail, flags=re.I)
    alts += [a.strip(" .") for a in re.split(r";", tail) if len(a.strip(" .")) > 2]
    return head.strip(" .;"), (ind[0] if ind else ""), alts


def _parse_new(text: str, ed: int) -> list[dict]:
    recs, cur = [], None
    for line in text.splitlines():
        m = CODE_NEW.match(line)
        if m:
            if cur:
                recs.append(cur)
            title, ind, alts = _split_title(m.group(4))
            cur = {"edition": ed, "code": f"{m.group(1)}.{m.group(2)}-{m.group(3)}", "title": title, "industry": ind,
                   "alt_titles": alts, "definition": "", "crossref": False}
        elif cur is not None and line.strip() and not GOE.match(line) and not re.match(r"^\s*\d{3}\s+[A-Z]", line):
            cur["definition"] += " " + line.strip()
    if cur:
        recs.append(cur)
    return recs


def _parse_blocks(text: str, ed: int) -> list[dict]:
    recs = []
    for b in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in b.strip().splitlines() if l.strip()]
        if not lines or not re.match(r"^[\"A-Z0-9][A-Z0-9 ,.'\"&/\-]{2,}", lines[0]):
            continue
        title, ind, alts = _split_title(lines[0])
        if len(re.sub(r"[^A-Z]", "", title)) < 3:
            continue
        rest = lines[1:]
        code = next((CODE_OLD.match(l).group(1) for l in rest if CODE_OLD.match(l)), "")
        body = " ".join(l for l in rest if not CODE_OLD.match(l) and not re.match(r"^\(.*\)\.?$", l))
        cross = bool(re.match(r"^see\b", body.strip(), re.I)) or (not code and len(body) < 40)
        recs.append({"edition": ed, "code": code, "title": title, "industry": ind, "alt_titles": alts,
                     "definition": "" if cross else body, "crossref": cross})
    return recs


def load(zip_path: Path) -> pd.DataFrame:
    z = zipfile.ZipFile(zip_path)
    out = []
    for ed in EDITIONS:
        t = z.read(f"{ed}_Output.txt").decode("latin1")
        out += _parse_new(t, ed) if ed >= 1977 else _parse_blocks(t, ed)
    d = pd.DataFrame(out)
    d["norm"] = d["title"].map(norm_title)
    d["norm_gn"] = d["title"].map(lambda t: norm_title(t, True))
    d["definition"] = d["definition"].str.replace(r"\s+", " ", regex=True).str.strip()
    d["defined"] = ~d["crossref"] & (d["definition"].str.len() >= 40)
    d["major"] = d["code"].str[0].where(d["edition"] >= 1965, "")
    return d
