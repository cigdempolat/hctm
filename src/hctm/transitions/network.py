"""Adapter for the del Rio-Chanona et al. (2021) occupational mobility network model (J. R. Soc. Interface 18:
20200898). Their code and data are NOT copied into this repository (no licence file in the archive): the owner
downloads `online_repository.zip` from Zenodo record 4453162 into data/raw/manual/; this module extracts it to
data/raw/external/ and imports their `labornet.py` unchanged.

  replicate()     re-runs their numerical automation shock (Frey-Osborne probabilities, 30-year sigmoid, their
                  calibrated parameters) on the occupational mobility network and compares the per-occupation
                  unemployment change with the result file shipped in their archive.
  hctm_shock()    the same model driven by HCTM's v3 2030 task savings (hours share saved per occupation, SOC),
                  mapped to their 464 Census occupations by title similarity (matches below cosine 0.5 dropped;
                  unmapped Census occupations get the employment-weighted mean shock; a Census-SOC crosswalk
                  would replace this), over a 5-year sigmoid; reports
                  occupation unemployment with the mobility network versus a complete network (no network frictions).
Assumptions: their labor_restructure keeps total labor demand constant, so the shock is a reallocation across
occupations (aggregate demand effects are HCTM's SFC model's job); saved hours map one-for-one into lower
occupational demand (X, an upper bound without demand offsets).
"""
from __future__ import annotations

import importlib.util
import sys
import types
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

PARAMS = {"delta_u": 0.016 + 1e-8, "delta_v": 0.012 + 1e-8, "tau": 3, "t_shock": 100, "steps_per_year": 52 / 6.75}


def extract(root: Path) -> Path:
    dst = root / "data" / "raw" / "external" / "delriochanona"
    if not (dst / "online_repository" / "code" / "labornet.py").exists():
        with zipfile.ZipFile(root / "data" / "raw" / "manual" / "online_repository.zip") as z:
            members = [m for m in z.namelist() if "/results/" not in m or m.endswith(".csv") and "perc_change" in m]
            z.extractall(dst, members=members)
    return dst / "online_repository"


def load_labornet(repo: Path):
    if "shapely" not in sys.modules and importlib.util.find_spec("shapely") is None:  # only their calibration helpers use shapely
        shp = types.ModuleType("shapely")
        geom = types.ModuleType("shapely.geometry")
        geom.Polygon = None
        shp.geometry = geom
        sys.modules.setdefault("shapely", shp)
        sys.modules.setdefault("shapely.geometry", geom)
    spec = importlib.util.spec_from_file_location("labornet", repo / "code" / "labornet.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(lbn, A, employment, p, years: float, t_sim: int):
    du, dv, tau, ts = PARAMS["delta_u"], PARAMS["delta_v"], PARAMS["tau"], PARAMS["t_shock"]
    gu = gv = 10 * du
    u0, v0 = du * employment, dv * employment
    D0 = employment + u0
    Df = lbn.labor_restructure(D0, p)
    half, k = lbn.calibrate_sigmoid(years * PARAMS["steps_per_year"])
    U, V, E, U_all, D = lbn.run_numerical_solution(lbn.fire_and_hire_workers, t_sim, du, dv, gu, gv, employment, u0, v0,
                                                    lbn.target_demand_automation, D0, Df, ts, k, half,
                                                    lbn.matching_probability, A, tau)
    ltu = U_all[:, tau:, :].sum(axis=1)
    del U_all
    return U, E, ltu, Df


def _pct_change(lbn, E, U, ltu, a, b, c, d):
    return lbn.percentage_change_u(E, U, a, b, c, d), lbn.percentage_change_ltu(E, U, ltu, a, b, c, d)


def inputs(repo: Path):
    labs = pd.read_csv(repo / "data" / "ipums_variables.csv")
    emp = pd.read_csv(repo / "data" / "ipums_employment_2016.csv")["IPUMS_CPS_av_monthly_employment_whole_period"].to_numpy()
    A = np.genfromtxt(repo / "data" / "occupational_mobility_network.csv", delimiter=",")
    return labs, emp, A


def replicate(root: Path) -> dict:
    repo = extract(root)
    lbn = load_labornet(repo)
    labs, emp, A = inputs(repo)
    years, t_sim = 30, 600
    U, E, ltu, _ = _run(lbn, A, emp, labs["auto_prob_average"].to_numpy(), years, t_sim)
    c0, c1 = PARAMS["t_shock"], int(PARAMS["t_shock"] + years * PARAMS["steps_per_year"])
    u_pc, ltu_pc = _pct_change(lbn, E, U, ltu, 25, 75, c0, c1)
    ref = pd.read_csv(next((repo / "results" / "csv").glob("u_ltu_perc_changeOMNFO_automation*dimfact0.csv")))
    return {"u_pc": u_pc, "ltu_pc": ltu_pc, "ref": ref,
            "max_abs_diff_u": float(np.nanmax(np.abs(u_pc - ref["u_perc_change"].to_numpy()))),
            "max_abs_diff_ltu": float(np.nanmax(np.abs(ltu_pc - ref["ltu_perc_change"].to_numpy()))),
            "corr_u": float(np.corrcoef(u_pc, ref["u_perc_change"])[0, 1])}


def map_soc(labs: pd.DataFrame, occ: pd.DataFrame) -> pd.DataFrame:
    """Assign each SOC occupation to the most similar Census occupation title (word + character n-gram TF-IDF)."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import make_union
    vec = make_union(TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True),
                     TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True))
    a = labs["label"].str.lower().tolist()
    b = occ["occupation"].str.lower().str.replace(r",? ?except.*$", "", regex=True).tolist()
    X = vec.fit_transform(a + b)
    from sklearn.preprocessing import normalize
    X = normalize(X)
    S = (X[len(a):] @ X[:len(a)].T).toarray()
    occ = occ.copy()
    occ["census_id"] = S.argmax(axis=1)
    occ["match_cos"] = S.max(axis=1)
    occ["census_label"] = labs["label"].to_numpy()[occ["census_id"]]
    return occ


def census_soc_map(root: Path, labs: pd.DataFrame) -> pd.DataFrame | None:
    """Their Census (ACS) occupation codes -> SOC 2010 (Census 2010 code list) -> SOC 2018 (BLS crosswalk).
    Census SOC codes with X wildcards or broad-group codes match every SOC 2010 detailed code with that prefix."""
    f = root / "data" / "raw" / "manual" / "2010-occ-codes-with-crosswalk-from-2002-2011.xls"
    cwf = root / "data" / "raw" / "manual" / "soc_2010_to_2018_crosswalk.xlsx"
    if not (f.exists() and cwf.exists()):
        return None
    from hctm.emerging.backtest import load_crosswalk
    x = pd.read_excel(f, sheet_name="2010OccCodeList", header=None, dtype=str).iloc[:, 1:4].dropna()
    x.columns = ["title", "census", "soc"]
    x = x[x["census"].str.strip().str.fullmatch(r"\d{4}")]
    x["census"] = x["census"].str.strip().astype(int)
    x["soc"] = x["soc"].str.strip()
    cw = load_crosswalk(cwf)
    old = set(cw["old_code"])
    rows = []
    for _, r in x.iterrows():
        code = r["soc"]
        if code in old:
            olds = [code]
        else:
            pre = code.rstrip("X")
            pre = pre[:-1] if pre.endswith("0") and len(pre) == 7 else pre
            olds = [o for o in old if o.startswith(pre)]
        for o in olds:
            for n in cw.loc[cw["old_code"] == o, "new_code"].unique():
                rows.append({"census": r["census"], "soc2010": o, "soc2018": n})
    m = pd.DataFrame(rows).drop_duplicates()
    ids = labs[["id", "acs_occ_code"]].rename(columns={"acs_occ_code": "census"})
    return ids.merge(m, on="census", how="left")


def hctm_shock(root: Path, savings: pd.DataFrame, col: str = "ai_saved_v3_pct", years: float = 5.0,
               min_cos: float = 0.5) -> dict:
    repo = extract(root)
    lbn = load_labornet(repo)
    labs, emp, A = inputs(repo)
    sv = savings.dropna(subset=[col, "employment"])
    cmap = census_soc_map(root, labs)
    if cmap is not None:
        # official codes first (Census 2010 list + BLS crosswalk); title matching only for nodes left unmapped
        j = cmap.dropna(subset=["soc2018"]).merge(sv, left_on="soc2018", right_on="soc")
        j = j.drop_duplicates(["id", "soc"])
        m = j.rename(columns={"id": "census_id"})[["census_id", "soc", "occupation", "employment", col]].copy()
        m["match"], m["match_cos"], m["used"] = "crosswalk", 1.0, True
        left = sorted(set(labs["id"]) - set(m["census_id"]))
        if left:
            t = map_soc(labs, sv)
            t = t[t["census_id"].isin(left) & (t["match_cos"] >= min_cos)].assign(match="title", used=True)
            m = pd.concat([m, t[m.columns.intersection(t.columns)]], ignore_index=True)
    else:
        m = map_soc(labs, sv)
        m["match"] = "title"
        m["used"] = m["match_cos"] >= min_cos      # weak title matches are dropped, not forced (X threshold)
    g = m[m["used"]].groupby("census_id").apply(lambda d: np.average(d[col], weights=d["employment"]) / 100, include_groups=False)
    p = np.full(len(labs), np.nan)
    p[g.index.to_numpy()] = g.to_numpy()
    covered = ~np.isnan(p)
    p[~covered] = np.average(p[covered], weights=emp[covered])
    t_sim = int(PARAMS["t_shock"] + years * PARAMS["steps_per_year"]) + 40
    c0, c1 = PARAMS["t_shock"], int(PARAMS["t_shock"] + years * PARAMS["steps_per_year"])
    res = {}
    for name, M in {"network": A, "complete": np.ones_like(A) / A.shape[0]}.items():
        U, E, ltu, Df = _run(lbn, M, emp, p, years, t_sim)
        u_end = U[c1] / (U[c1] + E[c1])
        u_0 = U[50:75].sum(0) / (U[50:75].sum(0) + E[50:75].sum(0))
        res[name] = pd.DataFrame({"u_rate_0": u_0, "u_rate_2030": u_end,
                                  "ltu_share_2030": ltu[c1] / np.maximum(U[c1], 1e-12)})
        res[name + "_agg"] = {"u_0": float(U[50:75].sum() / (U[50:75].sum() + E[50:75].sum())),
                              "u_2030": float(U[c1].sum() / (U[c1].sum() + E[c1].sum()))}
    out = labs[["label", "classification", "median_earnings"]].copy()
    out["hctm_shock"] = p
    out["covered"] = covered
    out["demand_change_pct"] = 100 * (Df / (emp * (1 + PARAMS["delta_u"])) - 1)
    for name in ("network", "complete"):
        out[f"u_2030_{name}"] = res[name]["u_rate_2030"].to_numpy()
        out[f"u_0_{name}"] = res[name]["u_rate_0"].to_numpy()
    return {"occ": out, "agg": {k: v for k, v in res.items() if k.endswith("_agg")}, "mapping": m}
