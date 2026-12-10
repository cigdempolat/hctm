"""Entity resolution: one id per real-world entity across O*NET, SOC, OEWS, ESCO, BEA and catalog names.

occupations  occ:<SOC 2018 6-digit>  (O*NET-SOC 8-digit codes collapse to SOC; ESCO occupations keep esco:<uuid> and
             link to SOC through the official ESCO-O*NET crosswalk, never by guessing)
industries   ind:<NAICS sector code>
technology   tech:<normalised name>  (case, punctuation, trademark signs and edition words removed)
skills       skill:onet:<element id> | esco:<uuid>"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

MATCH = {"exactMatch": 1.0, "closeMatch": 0.75, "broadMatch": 0.5, "narrowMatch": 0.5}


def occ_id(soc) -> pd.Series:
    return "occ:" + pd.Series(list(soc)).astype(str).str[:7]


def esco_id(uri) -> pd.Series:
    return "esco:" + pd.Series(list(uri)).astype(str).str.rsplit("/", n=1).str[-1]


def ind_id(code) -> pd.Series:
    return "ind:" + pd.Series(list(code)).astype(str)


_TM = re.compile(r"[®™©]")
_ED = re.compile(r"\b(software|suite|edition|enterprise|professional|online|cloud|platform)\b")


def norm_tech(name: str) -> str:
    s = _TM.sub("", str(name)).lower()
    s = re.sub(r"[^a-z0-9+#. ]+", " ", s)
    s = _ED.sub(" ", s)
    return re.sub(r"\s+", "_", s.strip()).strip("_.")


def tech_id(names) -> pd.Series:
    return "tech:" + pd.Series(list(names)).map(norm_tech)


def crosswalk(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, header=None, dtype=str, encoding="utf-8-sig")
    hdr = raw.index[raw[0].astype(str).str.strip() == "O*NET Id"][0]
    d = pd.read_csv(path, skiprows=hdr, dtype=str, encoding="utf-8-sig")
    d = d.rename(columns={"O*NET Id": "onet_soc", "ESCO or ISCO URI": "esco_uri"})
    d["soc"] = d["onet_soc"].str[:7]
    d = d[d["esco_uri"].str.contains("/occupation/", na=False)]          # ISCO-group fallbacks are not occupations
    d["match_value"] = d["Type of Match"].map(MATCH)
    return d.dropna(subset=["match_value"])


def token_jaccard(a: str, b: str) -> float:
    ta = set(re.findall(r"[a-z]{3,}", str(a).lower()))
    tb = set(re.findall(r"[a-z]{3,}", str(b).lower()))
    return len(ta & tb) / max(len(ta | tb), 1)
