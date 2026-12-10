"""Identify, verify and standardize manually downloaded files in data/raw/manual/.

Files are identified by CONTENT (zip member names, CSV headers, workbook sheet titles), not by file name,
so renamed downloads are still recognized. `python -m hctm manual` writes:
  data/catalog/manual_sources.yaml      what each file is, SHA-256, years, source page
  data/raw/processed/*.csv              standardized tables used by Phase 3+
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

SOURCES = {
    "oews_national": "https://www.bls.gov/oes/tables.htm",
    "oews_history": "https://www.bls.gov/oes/tables.htm",
    "onet_history": "https://www.onetcenter.org/db_releases.html",
    "soc_crosswalk": "https://www.bls.gov/soc/2018/crosswalks.htm",
    "cex_quintiles": "https://www.bls.gov/cex/",
    "census_occ_codes": "https://www.census.gov/topics/employment/industry-occupation/guidance/code-lists.html",
    "bea_pce_product": "https://apps.bea.gov/iTable/",
    "delriochanona": "https://zenodo.org/record/4453162",
    "esco_classification": "https://esco.ec.europa.eu/en/use-esco/download",
    "esco_onet_crosswalk": "https://esco.ec.europa.eu/en/use-esco/other-crosswalks",
    "dot_titles_1939_1991": "https://doi.org/10.7910/DVN/DQW8IP",
    "new_frontiers_readme": "https://doi.org/10.7910/DVN/7RYD2E",
    "atus_history": "https://www.bls.gov/tus/",
    "oews_industry": "https://www.bls.gov/oes/tables.htm",
    "ep_occupation": "https://www.bls.gov/emp/data/occupational-data.htm",
    "ep_industry": "https://www.bls.gov/emp/data/industry-out-and-emp.htm",
    "bea_total_requirements": "https://www.bea.gov/industry/input-output-accounts-data",
    "onet_task_statements": "https://www.onetcenter.org/database.html",
    "onet_task_ratings": "https://www.onetcenter.org/database.html",
    "onet_db": "https://www.onetcenter.org/database.html",
    "bea_use": "https://www.bea.gov/industry/input-output-accounts-data",
    "bea_make": "https://www.bea.gov/industry/input-output-accounts-data",
    "bls_ai_exposure": "https://www.bls.gov/emp/publications/ai-exposure-categories.htm",
    "bds_sector": "https://www.census.gov/data/datasets/time-series/econ/bds/bds-datasets.html",
    "bfs_county_annual": "https://www.census.gov/econ/bfs/data.html",
}

# O*NET Frequency of Task categories (FT 1-7) -> approximate occurrences per year (assumption, class X)
FT_PER_YEAR = {1: 1, 2: 3, 3: 24, 4: 104, 5: 250, 6: 750, 7: 2000}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def identify(p: Path) -> dict:
    """Return {'kind', 'description', 'years'} or kind='unknown'."""
    nm = p.name.lower()
    if nm.startswith("esco dataset"):
        return {"kind": "esco_classification", "years": [], "description": "ESCO v1.2.1 classification, English CSV (V4 Phase 19)"}
    if nm.startswith("onet_(occupations)"):
        return {"kind": "esco_onet_crosswalk", "years": [], "description": "ESCO-O*NET occupation crosswalk (ESCO Secretariat + US DOL, v1 Sep-2022)"}
    if nm == "dataverse_files.zip":
        return {"kind": "dot_titles_1939_1991", "years": [1939, 1949, 1965, 1977, 1991],
                "description": "Dictionary of Occupational Titles text, editions 1939-1991 (Autor et al. 'Dictionary of Titles', Harvard Dataverse DQW8IP) (V4 Phase 18)"}
    if nm == "new_frontiers_readme.docx":
        return {"kind": "new_frontiers_readme", "years": [], "description": "README of the New Frontiers replication package (DVN/7RYD2E); data not included (>1 TB, hosted elsewhere)"}
    if nm.startswith("atussum"):
        return {"kind": "atus_history", "years": [], "description": "ATUS multi-year Activity Summary file (Phase 9b)"}
    if nm == "online_repository.zip":
        return {"kind": "delriochanona", "years": [], "description": "del Rio-Chanona et al. 2021 archive (Phase 9b)"}
    if nm.startswith("2010-occ-codes"):
        return {"kind": "census_occ_codes", "years": [], "description": "Census 2010 occupation codes with SOC (Phase 9b network map)"}
    if nm.startswith("bea table 2.4.5"):
        return {"kind": "bea_pce_product", "years": [], "description": "BEA Table 2.4.5U PCE by type of product"}
    if nm.startswith("cu-income-quintiles"):
        return {"kind": "cex_quintiles", "years": [], "description": "CEX income-quintile table (Phase 9b)"}
    if zipfile.is_zipfile(p) and p.suffix.lower() != ".xlsx":
        names = zipfile.ZipFile(p).namelist()
        joined = " ".join(names)
        m = re.findall(r"national_M(\d{4})_dl", joined)
        if m and int(m[0]) < 2019 and not any("nat3d" in n for n in names):
            return {"kind": "oews_history", "years": [int(m[0])],
                    "description": f"BLS OEWS national estimates, May {m[0]} (SOC 2010; Phase 9 backtest, not ingested)"}
        if any(re.search(r"db_\d+_\d+_excel/", n) for n in names):
            v = re.findall(r"db_(\d+)_(\d+)_excel", joined)
            return {"kind": "onet_history", "years": [], "version": f"{v[0][0]}.{v[0][1]}",
                    "description": "O*NET release (Excel) for historical backtests (Phase 9, not ingested)"}
        if m and not any("nat3d" in n for n in names):
            return {"kind": "oews_national", "years": [int(m[0])],
                    "description": f"BLS OEWS national cross-industry estimates, May {m[0]}"}
        m = re.findall(r"nat3d_M(\d{4})_dl", joined)
        if m:
            return {"kind": "oews_industry", "years": [int(m[0])],
                    "description": f"BLS OEWS national industry-specific estimates (sector, 3/4/5-6-digit NAICS, ownership), May {m[0]}"}
        if any(n.endswith("job_zones.csv") for n in names) and any(n.endswith("work_context.csv") for n in names):
            v = re.findall(r"db_(\d+)_(\d+)", joined)
            return {"kind": "onet_db", "years": [], "version": f"{v[0][0]}.{v[0][1]}" if v else "",
                    "description": "O*NET database (CSV): job zones, work context, emerging tasks, occupation data"}
        if any(n.startswith("proj20") for n in names) or "SectorPlan" in joined:
            yrs = [int(x) for x in re.findall(r"proj(\d{4})", joined)]
            return {"kind": "ep_industry", "years": yrs,
                    "description": "BLS Employment Projections: industry output and employment, history and projection"}
        return {"kind": "unknown", "years": [], "description": f"zip: {names[:5]}"}
    if re.match(r"soc_\d{4}_", p.name.lower()):
        return {"kind": "soc_crosswalk", "years": [],
                "description": "BLS SOC crosswalk / type-of-change file (Phase 9 backtest, not ingested)"}
    if p.suffix.lower() == ".xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(p, read_only=True)
        titles = wb.sheetnames
        first = [r[0] for r in wb.worksheets[0].iter_rows(max_row=10, values_only=True)]
        if "Table 1.2" in titles and any("Occupational projections" in str(x) for x in first):
            t = [r for r in wb["Table 1.2"].iter_rows(min_row=2, max_row=2, values_only=True)][0]
            yrs = sorted({int(y) for c in t for y in re.findall(r"(20\d\d)", str(c))})
            return {"kind": "ep_occupation", "years": yrs,
                    "description": "BLS Employment Projections: occupational projections and worker characteristics (Tables 1.1-1.12)"}
        if any("SI exposure categories" in str(x) or "AI exposure categories" in str(x) for x in first):
            return {"kind": "bls_ai_exposure", "years": [2025, 2035],
                    "description": "BLS relative AI ('SI') exposure categories with 2025-35 employment projections"}
        if any("County Level Business Applications" in str(x) for x in first):
            return {"kind": "bfs_county_annual", "years": [],
                    "description": "Census Business Formation Statistics: annual business applications by county"}
        if any("The Use of Commodities by Industries" in str(x) for x in first):
            yrs = [int(y) for x in first for y in re.findall(r"(20\d\d)", str(x))]
            return {"kind": "bea_use", "years": yrs[:1],
                    "description": "BEA Use of Commodities by Industries, before redefinitions, producers' prices, summary"}
        return {"kind": "unknown", "years": [], "description": f"workbook sheets {titles[:5]}"}
    if p.suffix.lower() == ".csv":
        with open(p, encoding="utf-8-sig", errors="replace") as f:
            head = "".join(f.readline() for _ in range(3))
        if "The Make of Commodities by Industries" in head:
            yrs = [int(y) for y in re.findall(r"(20\d\d)", head)]
            return {"kind": "bea_make", "years": yrs[:1],
                    "description": "BEA Make of Commodities by Industries, before redefinitions, summary"}
        if "The Use of Commodities by Industries" in head:
            yrs = [int(y) for y in re.findall(r"(20\d\d)", head)]
            return {"kind": "bea_use", "years": yrs[:1],
                    "description": "BEA Use of Commodities by Industries, before redefinitions, producers' prices, summary"}
        if head.startswith("year,sector,firms") and "job_creation_births" in head:
            return {"kind": "bds_sector", "years": [],
                    "description": "Census Business Dynamics Statistics by sector: firms, entry, job creation by births"}
        if "Total Requirements" in head:
            yrs = [int(y) for y in re.findall(r"(20\d\d)", head)]
            return {"kind": "bea_total_requirements", "years": yrs[:1],
                    "description": "BEA Total Requirements (Leontief inverse), industry-by-industry, summary level, producers' prices"}
        if head.startswith("O*NET-SOC Code") and "Scale ID" in head:
            return {"kind": "onet_task_ratings", "years": [],
                    "description": "O*NET Task Ratings: frequency (FT, 7 categories), importance (IM), relevance (RT)"}
        if head.startswith("O*NET-SOC Code") and "Task Type" in head:
            return {"kind": "onet_task_statements", "years": [], "description": "O*NET Task Statements (core/supplemental)"}
    return {"kind": "unknown", "years": [], "description": ""}


def _clean_num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).replace({"*": None, "**": None, "#": None}),
                         errors="coerce")


def oews_national_table(p: Path, year: int, kind: str) -> pd.DataFrame:
    """Detailed occupations, national, all industries and ownerships.
    For industry-specific packages, national totals = private (OWN_CODE 5) + all government (OWN_CODE 123).
    Employment adds exactly; mean wage is employment-weighted; median is approximated by the employment-weighted
    average of the two ownership medians (flagged median_is_approx)."""
    z = zipfile.ZipFile(p)
    if kind == "oews_national":
        name = [n for n in z.namelist() if re.search(r"national_M\d{4}_dl\.xlsx$", n)][0]
        d = pd.read_excel(io.BytesIO(z.read(name)))
        d.columns = [c.upper() for c in d.columns]
        d = d[d["O_GROUP"].astype(str).str.lower().eq("detailed")]
        out = pd.DataFrame({"soc": d["OCC_CODE"], "occupation": d["OCC_TITLE"], "employment": _clean_num(d["TOT_EMP"]),
                            "mean_wage": _clean_num(d["A_MEAN"]), "median_wage": _clean_num(d["A_MEDIAN"])})
        out["median_is_approx"] = False
    else:
        name = [n for n in z.namelist() if re.search(r"national_owner_M\d{4}_dl\.xlsx$", n)][0]
        d = pd.read_excel(io.BytesIO(z.read(name)))
        d.columns = [c.upper() for c in d.columns]
        d = d[d["O_GROUP"].astype(str).str.lower().eq("detailed") & d["OWN_CODE"].astype(str).isin(["5", "123"])].copy()
        for c in ("TOT_EMP", "A_MEAN", "A_MEDIAN"):
            d[c] = _clean_num(d[c])
        g = d.groupby(["OCC_CODE", "OCC_TITLE"])
        emp = g["TOT_EMP"].sum(min_count=1)

        def wavg(col):
            return g.apply(lambda x: np.average(x[col], weights=x["TOT_EMP"]) if x[col].notna().all() and x["TOT_EMP"].sum() > 0
                           else x[col].dropna().iloc[0] if x[col].notna().any() else np.nan, include_groups=False)
        out = pd.DataFrame({"employment": emp, "mean_wage": wavg("A_MEAN"), "median_wage": wavg("A_MEDIAN")}).reset_index()
        out = out.rename(columns={"OCC_CODE": "soc", "OCC_TITLE": "occupation"})
        out["median_is_approx"] = True
    out["year"] = year
    return out.reset_index(drop=True)


def oews_sector_table(p: Path) -> pd.DataFrame:
    """Employment by NAICS sector x detailed occupation. Sectors 61/62 include public schools and hospitals and
    48-49 includes the Postal Service (OEWS designations); sector 99 is the rest of government. Sums to the national total."""
    z = zipfile.ZipFile(p)
    sec = [n for n in z.namelist() if re.search(r"natsector_M\d{4}_dl\.xlsx$", n)][0]
    d = pd.read_excel(io.BytesIO(z.read(sec)))
    d.columns = [c.upper() for c in d.columns]
    d = d[d["O_GROUP"].astype(str).str.lower().eq("detailed")]
    out = pd.DataFrame({"sector": d["NAICS"].astype(str), "sector_title": d["NAICS_TITLE"], "soc": d["OCC_CODE"],
                        "employment": _clean_num(d["TOT_EMP"]), "mean_wage": _clean_num(d["A_MEAN"])})
    return out.reset_index(drop=True)  # natsector already contains government (NAICS 99, OEWS designation)


def onet_task_weights(statements: Path, ratings: Path) -> pd.DataFrame:
    """Per task: expected occurrences per year (from FT category shares), importance (1-5), relevance (%)."""
    st = pd.read_csv(statements)
    r = pd.read_csv(ratings, usecols=["O*NET-SOC Code", "Task ID", "Scale ID", "Category", "Data Value", "Recommend Suppress"])
    ft = r[r["Scale ID"] == "FT"].copy()
    ft["per_year"] = ft["Category"].astype(float).map(lambda c: FT_PER_YEAR.get(int(c), np.nan)) * ft["Data Value"] / 100
    freq = ft.groupby(["O*NET-SOC Code", "Task ID"])["per_year"].sum().rename("freq_per_year")
    im = r[r["Scale ID"] == "IM"].set_index(["O*NET-SOC Code", "Task ID"])["Data Value"].rename("importance")
    rt = r[r["Scale ID"] == "RT"].set_index(["O*NET-SOC Code", "Task ID"])["Data Value"].rename("relevance_pct")
    sup = r[r["Scale ID"] == "IM"].set_index(["O*NET-SOC Code", "Task ID"])["Recommend Suppress"].eq("Y").rename("suppress")
    out = st.rename(columns={"O*NET-SOC Code": "onet_soc", "Task ID": "task_id", "Task Type": "task_type"})
    out = out.merge(pd.concat([freq, im, rt, sup], axis=1).reset_index().rename(
        columns={"O*NET-SOC Code": "onet_soc", "Task ID": "task_id"}), on=["onet_soc", "task_id"], how="left")
    return out[["onet_soc", "Title", "task_id", "Task", "task_type", "freq_per_year", "importance", "relevance_pct", "suppress", "Date"]]


def ep_occupation_table(p: Path) -> pd.DataFrame:
    d = pd.read_excel(p, sheet_name="Table 1.2", header=1)
    d.columns = [str(c).strip() for c in d.columns]
    code = [c for c in d.columns if "code" in c.lower()][0]
    title = d.columns[0]
    typ = [c for c in d.columns if "type" in c.lower()][0]
    emp = [c for c in d.columns if c.lower().startswith("employment, 20")]
    wage = [c for c in d.columns if "median annual wage" in c.lower()][0]
    openings = [c for c in d.columns if "openings" in c.lower()][0]
    edu = [c for c in d.columns if "typical education" in c.lower()]
    out = pd.DataFrame({"soc": d[code], "occupation": d[title].astype(str).str.strip(), "type": d[typ],
                        "emp_base_k": pd.to_numeric(d[emp[0]], errors="coerce"),
                        "emp_proj_k": pd.to_numeric(d[emp[1]], errors="coerce"),
                        "openings_k_per_year": pd.to_numeric(d[openings], errors="coerce"),
                        "median_wage": pd.to_numeric(d[wage], errors="coerce"),
                        "education": d[edu[0]].astype(str).str.strip() if edu else None})
    out["base_year"], out["proj_year"] = [int(re.findall(r"20\d\d", c)[0]) for c in emp[:2]]
    return out


def bea_total_requirements(p: Path) -> pd.DataFrame:
    rows = list(csv.reader(open(p, encoding="utf-8-sig", errors="replace")))
    hdr_i = next(i for i, r in enumerate(rows) if len(r) > 3 and r[1] == "Industries/Industries")
    codes = rows[hdr_i][2:]
    data = [r for r in rows[hdr_i + 2:] if len(r) > 3 and r[0] and r[0] in codes]
    m = pd.DataFrame([[float(x) for x in r[2:2 + len(codes)]] for r in data], index=[r[0] for r in data], columns=codes)
    return m


def _num(x) -> float:
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return 0.0  # BEA "---" / "..." = zero or suppressed


def _bea_grid(p: Path) -> list[list]:
    if p.suffix.lower() == ".xlsx":
        return pd.read_excel(p, header=None, dtype=str).fillna("").values.tolist()
    return list(csv.reader(open(p, encoding="utf-8-sig", errors="replace")))


def bea_use_tables(p: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (industry table: compensation, taxes, gos, value_added, gross_output, intermediate per industry;
    final-use table per commodity: pce, investment, exports, imports, government, total_final, commodity_output).
    Units: millions of dollars."""
    g = _bea_grid(p)
    hi = next(i for i, r in enumerate(g) if len(r) > 3 and str(r[1]).strip() == "Commodities/Industries")
    codes, names = [str(c).strip() for c in g[hi]], [str(c).strip() for c in g[hi + 1]]
    ind_cols = [j for j in range(2, len(codes)) if codes[j] and not codes[j].startswith(("F0", "F1", "T0"))]
    rows = {str(r[0]).strip() or str(r[1]).strip(): r for r in g[hi + 2:] if len(r) > 3}
    ind = pd.DataFrame({"code": [codes[j] for j in ind_cols], "name": [names[j] for j in ind_cols]})
    for key, col in [("V001", "compensation"), ("V002", "taxes"), ("V003", "gos"), ("Total Value Added", "value_added"),
                     ("Total Industry Output", "gross_output"), ("Total Intermediate", "intermediate")]:
        ind[col] = [_num(rows[key][j]) for j in ind_cols]
    col = {names[j] if not codes[j] else codes[j]: j for j in range(2, len(codes))}
    com = [k for k in rows if k in set(codes[j] for j in ind_cols) | {"Used", "Other"}]

    def s(prefixes):
        js = [j for j in range(2, len(codes)) if codes[j].startswith(prefixes)]
        return [sum(_num(rows[c][j]) for j in js) for c in com]
    fin = pd.DataFrame({"code": com, "pce": s(("F010",)), "investment": s(("F02", "F030")), "exports": s(("F040",)),
                        "imports": s(("F050",)), "government": s(("F06", "F07", "F10")),
                        "total_final": [_num(rows[c][col["Total Final Uses (GDP)"]]) for c in com],
                        "commodity_output": [_num(rows[c][col["Total Commodity Output"]]) for c in com]})
    return ind, fin


def bea_make_table(p: Path) -> pd.DataFrame:
    """Industry x commodity make matrix (millions of dollars)."""
    g = _bea_grid(p)
    hi = next(i for i, r in enumerate(g) if len(r) > 3 and str(r[1]).strip() == "Industries/Commodities")
    codes = [str(c).strip() for c in g[hi]]
    js = [j for j in range(2, len(codes)) if codes[j] and codes[j] not in ("T007", "T008")]
    ind_codes = set(codes[j] for j in js)
    data = [r for r in g[hi + 2:] if len(r) > 3 and str(r[0]).strip() in ind_codes]
    return pd.DataFrame([[_num(r[j]) for j in js] for r in data], index=[str(r[0]).strip() for r in data],
                        columns=[codes[j] for j in js])


def onet_db_tables(p: Path) -> dict[str, pd.DataFrame]:
    """Job zones; selected work-context elements (occupation means, CX scale); emerging tasks; occupation data."""
    z = zipfile.ZipFile(p)
    pick = lambda end: next(n for n in z.namelist() if n.endswith(end))  # noqa: E731
    jz = pd.read_csv(z.open(pick("job_zones.csv")))[["O*NET-SOC Code", "Title", "Job Zone"]]
    wc = pd.read_csv(z.open(pick("work_context.csv")))
    keep = {"Consequence of Error": "consequence_of_error", "Freedom to Make Decisions": "freedom_decisions",
            "Impact of Decisions on Co-workers or Company Results": "impact_of_decisions",
            "Importance of Being Exact or Accurate": "exactness", "Physical Proximity": "physical_proximity",
            "Deal With External Customers or the Public in General": "deal_with_public",
            "Face-to-Face Discussions with Individuals and Within Teams": "face_to_face",
            "Spend Time Using Your Hands to Handle, Control, or Feel Objects, Tools, or Controls": "use_hands",
            "Spend Time Walking or Running": "walking", "Outdoors, Exposed to All Weather Conditions": "outdoors",
            "Degree of Automation": "degree_of_automation", "Health and Safety of Other Workers": "safety_of_others"}
    w = wc[(wc["Scale ID"] == "CX") & wc["Element Name"].isin(keep)]
    w = w.pivot_table(index="O*NET-SOC Code", columns="Element Name", values="Data Value").rename(columns=keep).reset_index()
    em = pd.read_csv(z.open(pick("emerging_tasks.csv")))
    od = pd.read_csv(z.open(pick("occupation_data.csv")))
    return {"onet_job_zones": jz, "onet_work_context": w, "onet_emerging_tasks": em, "onet_occupation_data": od}


def bls_ai_exposure_table(p: Path) -> pd.DataFrame:
    x = pd.read_excel(p, sheet_name=0, header=1)
    cat = [c for c in x.columns if "exposure" in str(c).lower()][0]
    out = x.rename(columns={"2025 National Employment Matrix code": "soc", "2025 National Employment Matrix title": "occupation",
                            cat: "bls_ai_exposure"})
    return out[out["soc"].astype(str).str.match(r"^\d\d-\d{4}$")][["soc", "occupation", "bls_ai_exposure"]]


def bfs_national_annual(p: Path) -> pd.DataFrame:
    x = pd.read_excel(p, header=2, dtype=str)
    cols = [c for c in x.columns if str(c).startswith("BA")]
    v = x[cols].apply(lambda s: pd.to_numeric(s.str.replace(",", "", regex=False), errors="coerce"))
    return pd.DataFrame({"year": [int(c[2:]) for c in cols], "business_applications": v.sum().to_numpy(),
                         "counties_reporting": v.notna().sum().to_numpy()})


def process(root: Path) -> dict:
    manual = root / "data" / "raw" / "manual"
    out = root / "data" / "raw" / "processed"
    out.mkdir(parents=True, exist_ok=True)
    reg, found = [], {}
    for p in sorted(manual.iterdir()):
        if p.is_dir() or p.name.startswith("."):
            continue
        info = identify(p)
        info.update({"file": p.name, "sha256": sha256(p), "bytes": p.stat().st_size,
                     "source_page": SOURCES.get(info["kind"])})
        reg.append(info)
        found.setdefault(info["kind"], []).append((p, info))
    written = []
    for kind in ("oews_national", "oews_industry"):
        for p, info in found.get(kind, []):
            y = info["years"][0]
            t = oews_national_table(p, y, kind)
            f = out / f"oews_national_{y}.csv"
            t.to_csv(f, index=False)
            written.append(f.name)
    for p, info in found.get("oews_industry", []):  # occupation x sector staffing (for industry demand, Phase 3)
        y = info["years"][0]
        t = oews_sector_table(p)
        t.to_csv(out / f"oews_sector_{y}.csv", index=False)
        written.append(f"oews_sector_{y}.csv")
    if "onet_task_statements" in found and "onet_task_ratings" in found:
        t = onet_task_weights(found["onet_task_statements"][0][0], found["onet_task_ratings"][0][0])
        t.to_csv(out / "onet_task_weights.csv", index=False)
        written.append("onet_task_weights.csv")
    if "ep_occupation" in found:
        t = ep_occupation_table(found["ep_occupation"][0][0])
        t.to_csv(out / "ep_occupation.csv", index=False)
        written.append("ep_occupation.csv")
    if "bea_total_requirements" in found:
        p, info = found["bea_total_requirements"][0]
        bea_total_requirements(p).to_csv(out / f"bea_total_requirements_{info['years'][0]}.csv")
        written.append(f"bea_total_requirements_{info['years'][0]}.csv")
    if "onet_db" in found:
        for name, t in onet_db_tables(found["onet_db"][0][0]).items():
            t.to_csv(out / f"{name}.csv", index=False)
            written.append(f"{name}.csv")
    if "bls_ai_exposure" in found:
        bls_ai_exposure_table(found["bls_ai_exposure"][0][0]).to_csv(out / "bls_ai_exposure_2025.csv", index=False)
        written.append("bls_ai_exposure_2025.csv")
    if "bds_sector" in found:
        pd.read_csv(found["bds_sector"][0][0]).to_csv(out / "bds_sector.csv", index=False)
        written.append("bds_sector.csv")
    if "bfs_county_annual" in found:
        bfs_national_annual(found["bfs_county_annual"][0][0]).to_csv(out / "bfs_national_annual.csv", index=False)
        written.append("bfs_national_annual.csv")
    if "bea_use" in found:
        p, info = found["bea_use"][0]
        ind, fin = bea_use_tables(p)
        y = info["years"][0]
        ind.to_csv(out / f"bea_use_industry_{y}.csv", index=False)
        fin.to_csv(out / f"bea_use_final_{y}.csv", index=False)
        written += [f"bea_use_industry_{y}.csv", f"bea_use_final_{y}.csv"]
    if "bea_make" in found:
        p, info = found["bea_make"][0]
        bea_make_table(p).to_csv(out / f"bea_make_{info['years'][0]}.csv")
        written.append(f"bea_make_{info['years'][0]}.csv")
    if "ep_industry" in found:
        p = found["ep_industry"][0][0]
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            if n.endswith((".csv", ".xlsx")):
                (out / f"ep_industry_{Path(n).name}").write_bytes(z.read(n))
                written.append(f"ep_industry_{Path(n).name}")
    years = sorted({y for r in reg if r["kind"].startswith("oews") for y in r["years"]})
    gaps = [y for y in range(min(years), max(years) + 1) if y not in years] if years else []
    (root / "data" / "catalog" / "manual_sources.yaml").write_text(yaml.safe_dump(
        {"files": reg, "oews_years": years, "oews_missing_years": gaps,
         "notes": ["OEWS 2021-2025 national totals are rebuilt from the industry packages (private + all government); "
                   "medians for those years are approximations (median_is_approx).",
                   "BEA: Total Requirements, Use and Make tables (summary, before redefinitions) when present."]},
        sort_keys=False, allow_unicode=True), encoding="utf-8")
    return {"registry": reg, "written": written, "oews_missing_years": gaps}
