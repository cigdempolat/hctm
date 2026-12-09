"""Forecast revision reports: compare two vintages metric by metric, decide whether each change is meaningful
(beyond the forecast's own uncertainty), and attribute it to changed inputs, parameters or code."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


def _load(vdir: Path, spec: dict) -> tuple[dict | None, str]:
    for s in [spec] + spec.get("alt", []):
        f = vdir / s["file"]
        if not f.exists():
            continue
        df = pd.read_csv(f)
        if s.get("select"):
            df = df.query(s["select"])
        if df.empty:
            continue
        kind = spec.get("kind", "number")
        col = s.get("value", spec.get("value"))
        if kind == "topk":
            return {"value": list(df[col].astype(str).head(spec.get("k", 10)))}, s["file"]
        if kind == "label":
            return {"value": str(df[col].iloc[0])}, s["file"]
        sc = s.get("scale", 1.0)
        out = {"value": float(df[col].iloc[0]) * sc}
        nz = s.get("noise", spec.get("noise"))
        if nz:
            out["lo"], out["hi"] = float(df[nz[0]].iloc[0]) * sc, float(df[nz[1]].iloc[0]) * sc
        return out, s["file"]
    return None, ""


def compare(va: Path, vb: Path, specs: list[dict]) -> pd.DataFrame:
    rows = []
    for sp in specs:
        a, fa = _load(va, sp)
        b, fb = _load(vb, sp)
        r = {"metric": sp["id"], "source_old": fa, "source_new": fb}
        if a is None or b is None:
            rows.append({**r, "status": "not comparable (missing in one vintage)"})
            continue
        kind = sp.get("kind", "number")
        if kind == "topk":
            o, n = a["value"], b["value"]
            overlap = len(set(o) & set(n)) / max(len(o), 1)
            rows.append({**r, "old": "; ".join(o[:3]) + " ...", "new": "; ".join(n[:3]) + " ...", "delta": f"overlap {overlap:.0%}",
                         "meaningful": overlap < 0.7, "reason": f"top-{len(o)} overlap {overlap:.0%} (threshold 70%)",
                         "entered": "; ".join(sorted(set(n) - set(o))), "left": "; ".join(sorted(set(o) - set(n)))})
            continue
        if kind == "label":
            rows.append({**r, "old": a["value"], "new": b["value"], "delta": "", "meaningful": a["value"] != b["value"],
                         "reason": "label changed" if a["value"] != b["value"] else "same"})
            continue
        d = b["value"] - a["value"]
        widths = [x["hi"] - x["lo"] for x in (a, b) if "lo" in x]
        thr = max(sp.get("abs_tol", 0.0), 0.5 * max(widths) if widths else 0.0)
        flip = np.sign(a["value"]) != np.sign(b["value"]) and abs(d) > sp.get("abs_tol", 0.0)
        mean = abs(d) > thr or flip
        reason = ("sign flipped" if flip else f"|change| {abs(d):.3g} {'>' if abs(d) > thr else '<='} threshold {thr:.3g}"
                  + (" (half the 80% interval)" if widths and thr > sp.get('abs_tol', 0) else " (absolute tolerance)"))
        rows.append({**r, "old": round(a["value"], 4), "new": round(b["value"], 4), "delta": round(d, 4), "meaningful": bool(mean),
                     "reason": reason})
    return pd.DataFrame(rows)


def attribution(ma: dict, mb: dict, specs: list[dict]) -> pd.DataFrame:
    rows = []
    known = ma.get("inputs") is not None and mb.get("inputs") is not None
    ia, ib = ma.get("inputs") or {}, mb.get("inputs") or {}
    pa, pb = ma.get("params") or {}, mb.get("params") or {}
    ch_in = sorted(k for k in set(ia) | set(ib) if ia.get(k) != ib.get(k)) if known else []
    ch_par = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k)) if known else []
    code = ma.get("code_commit") != mb.get("code_commit")
    for sp in specs:
        dep = set(sp.get("depends_on", []))
        par = sp.get("params", [])
        rows.append({"metric": sp["id"],
                     "changed_inputs": ("; ".join(k for k in ch_in if k in dep) or "-") if known else "unknown (retroactive vintage)",
                     "changed_parameters": ("; ".join(k for k in ch_par if any(k.startswith(p) or p in k for p in par)) or "-") if known else "unknown",
                     "code_changed": code})
    return pd.DataFrame(rows)


def report(va: Path, vb: Path, specs: list[dict]) -> tuple[str, pd.DataFrame, pd.DataFrame]:
    ma = json.loads((va / "manifest.json").read_text())
    mb = json.loads((vb / "manifest.json").read_text())
    cmp_ = compare(va, vb, specs)
    att = attribution(ma, mb, specs)
    m = cmp_.merge(att, on="metric", how="left")
    lines = [f"# Forecast revision report: {va.name} -> {vb.name}", "",
             f"Old vintage: {ma.get('date')} ({ma.get('label')}; code {str(ma.get('code_commit'))[:10]}; {ma.get('note', '')})",
             f"New vintage: {mb.get('date')} ({mb.get('label')}; code {str(mb.get('code_commit'))[:10]}; {mb.get('note', '')})", "",
             "A change is meaningful when it exceeds half of the forecast's 80% interval (or the metric's absolute tolerance), "
             "flips sign, or replaces more than 30% of a top-10 list. Attribution lists the inputs, parameter files and code "
             "that changed between vintages and that the metric depends on; it narrows causes, it does not prove them.", "",
             "## What changed", ""]
    for _, r in m.iterrows():
        if str(r.get("status", "")).startswith("not comparable"):
            lines.append(f"- **{r['metric']}**: not comparable (missing in one vintage).")
            continue
        flag = "MEANINGFUL" if r["meaningful"] else "routine"
        if not r["meaningful"] and str(r["old"]) == str(r["new"]):
            lines.append(f"- **{r['metric']}** [unchanged]: {r['old']}.")
            continue
        why = []
        if r["changed_inputs"] not in ("-", "unknown (retroactive vintage)"):
            why.append(f"inputs changed: {r['changed_inputs']}")
        if r["changed_parameters"] not in ("-", "unknown"):
            why.append(f"parameters changed: {r['changed_parameters']}")
        if r["code_changed"]:
            why.append("model code changed")
        lines.append(f"- **{r['metric']}** [{flag}]: {r['old']} -> {r['new']} ({r['reason']}). "
                     + ("Attributed to: " + "; ".join(why) + "." if why else "No input, parameter or code change recorded: Monte Carlo noise."))
        if isinstance(r.get("entered"), str) and r.get("entered"):
            lines.append(f"  - entered: {r['entered']}; left: {r['left']}")
    if ma.get("retroactive"):
        lines += ["", f"Note: the old vintage was reconstructed after the fact ({ma.get('retroactive')}); its input fingerprints "
                  "were not recorded at the time, so input attribution is limited to code and method changes."]
    n = int(m["meaningful"].fillna(False).sum())
    lines += ["", f"## Conclusions", "", f"{n} of {len(m)} headline metrics changed meaningfully."]
    return "\n".join(lines), cmp_, att
