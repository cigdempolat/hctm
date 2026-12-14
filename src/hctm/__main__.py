"""Command line: python -m hctm {fetch,build,summary}"""
from __future__ import annotations

import argparse

import pandas as pd
import sys

import duckdb

from hctm.catalog import load_sources
from hctm.config import get_paths
from hctm.ingest.fetch import fetch_all
from hctm.warehouse import build


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="hctm")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="download registered data sources")
    f.add_argument("--force", action="store_true")
    sub.add_parser("build", help="build the DuckDB warehouse")
    sub.add_parser("summary", help="print what is in the warehouse")
    sub.add_parser("backtest", help="historical backtests")
    sub.add_parser("manual", help="identify and standardize files in data/raw/manual/")
    p3 = sub.add_parser("phase3", help="v2 labor market model (needs `hctm manual` and `hctm phase2` first)")
    p3.add_argument("--quick", action="store_true")
    p4 = sub.add_parser("phase4", help="v2 stock-flow consistent economy (needs phase3 inputs)")
    p4.add_argument("--quick", action="store_true")
    p8 = sub.add_parser("phase8", help="Phase 8 scientific corrections")
    p8.add_argument("--part", default="all")
    p8.add_argument("--quick", action="store_true")
    p9 = sub.add_parser("phase9", help="emerging occupation engine")
    p9.add_argument("--quick", action="store_true")
    p14 = sub.add_parser("phase14", help="independent scientific validation, prospective registry, model card")
    p14.add_argument("--draws", type=int, default=20)
    p15 = sub.add_parser("phase15", help="Future Observatory outlooks (today, 2030, 2035) for app/observatory.py")
    p15.add_argument("--draws", type=int, default=200)
    sub.add_parser("phase22", help="V4 scenario-conditioned life simulation")
    sub.add_parser("phase23", help="V4 insight engine")
    sub.add_parser("phase24", help="V4 independent validation")
    sub.add_parser("phase21", help="V4 career recommendation V2")
    sub.add_parser("phase20", help="V4 business opportunity records")
    p19 = sub.add_parser("phase19", help="V4 dynamic skill intelligence V2")
    p19.add_argument("--boot", type=int, default=1000)
    p18 = sub.add_parser("phase18", help="V4 emerging occupation discovery V2 (DOT 1939-1991, O*NET titles)")
    p18.add_argument("--embedder", default="auto", choices=["auto", "sbert", "lsa"])
    p18.add_argument("--boot", type=int, default=1000)
    p17 = sub.add_parser("phase17", help="V4 evidence and opportunity knowledge graph")
    p17.add_argument("--version", default=None)
    p16 = sub.add_parser("phase16", help="V4 unified occupational demand model")
    p16.add_argument("--draws", type=int, default=200)
    p16.add_argument("--vintage", action="store_true", help="save a forecast vintage after the run")
    up = sub.add_parser("update", help="continuous intelligence: status, quality, changes, drift, vintages, revisions")
    up.add_argument("--vintage", help="freeze current outputs as a new forecast vintage with this label")
    up.add_argument("--compare", nargs=2, metavar=("OLD", "NEW"), help="revision report between two vintage names")
    p12 = sub.add_parser("phase12", help="personalized recommendation engine (examples + validation)")
    p12.add_argument("--draws", type=int, default=20)
    rc = sub.add_parser("recommend", help="career recommendations for one occupation (no data stored)")
    rc.add_argument("--occupation", required=False)
    rc.add_argument("--kind", default="employee")
    rc.add_argument("--interests")
    rc.add_argument("--education-years", type=float)
    rc.add_argument("--max-education-gap", type=float)
    p11 = sub.add_parser("phase11", help="future skill intelligence")
    p11.add_argument("--draws", type=int, default=20)
    p10 = sub.add_parser("phase10", help="industry and business opportunity engine")
    p10.add_argument("--draws", type=int, default=20)
    p9b = sub.add_parser("phase9b", help="historical emergence backtest and Future Human Needs engine")
    p9b.add_argument("--draws", type=int, default=500)
    sub.add_parser("provenance", help="regenerate docs/DATA_PROVENANCE.md and docs/ASSUMPTION_REGISTRY.md")
    p7 = sub.add_parser("phase7", help="historical validation, invariants, promotion decisions")
    p7.add_argument("--quick", action="store_true")
    p6 = sub.add_parser("phase6", help="civilization modules and a simulated day in 2030")
    p6.add_argument("--quick", action="store_true")
    p5 = sub.add_parser("phase5", help="event study, Sobol sensitivity, posterior predictive checks")
    p5.add_argument("--part", choices=["all", "did", "sobol", "ppc", "report"], default="all")
    p5.add_argument("--quick", action="store_true")
    p2 = sub.add_parser("phase2", help="v2 forecasting corrections: growth ensemble, hierarchical adoption, validation")
    p2.add_argument("--quick", action="store_true", help="fewer samples and origins (for testing)")
    sub.add_parser("run-all", help="fetch, build and run every step and the backtests")
    a = sub.add_parser("analyze", help="run an analysis step")
    a.add_argument("step", choices=["adoption", "clocks", "jobs", "society"],
                   help="adoption = Step 2; clocks = Step 3; jobs = Step 4; society = Step 5 (households x policies)")
    a.add_argument("--runs", type=int, default=30, help="Monte Carlo runs (society)")
    args = p.parse_args(argv)
    paths = get_paths()

    if args.cmd == "phase3":
        from hctm.labor_v2.phase3 import run as run3
        res = run3(paths, quick=args.quick)
        for s, d in res["aggregate"].items():
            a = d[2030]
            print(f"{s:5} 2030: displaced {a['displaced'] / 1e6:4.1f}M  new work {a['new_work'] / 1e6:4.1f}M  "
                  f"net {a['net'] / 1e6:+5.1f}M (80% {a['net_p10'] / 1e6:+.1f} to {a['net_p90'] / 1e6:+.1f})")
        e = res["early_evidence"]
        print(f"early evidence slope {e['slope'] * 100:+.1f} (95% CI {e['slope_ci95'][0] * 100:+.1f} to {e['slope_ci95'][1] * 100:+.1f})")
        print("report: reports/phase3/report.md")
        return 0

    if args.cmd == "phase8":
        from hctm.phase8 import run as run8
        res = run8(paths, part=args.part, quick=args.quick)
        for k, v in res.items():
            print(k, {a: b for a, b in v.items() if not hasattr(b, "to_string")})
        return 0

    if args.cmd == "phase14":
        from hctm.scival.run import run as run14, write_report as write14
        write14(paths, run14(paths, n_draws=args.draws))
        print("report: reports/phase14/VALIDATION_REPORT.md")
        return 0

    if args.cmd == "phase24":
        import json as _j2
        from hctm.final_validation.run import run as _r24
        print(_j2.dumps(_r24(paths), indent=1, default=str))
        return 0
    if args.cmd == "phase23":
        import json as _j
        from hctm.insights.run import run as _r
        print(_j.dumps(_r(paths.root), indent=1, default=str))
        return 0
    if args.cmd == "phase22":
        from hctm.life import run as R22
        r = R22.run(paths.root)
        import json
        print(json.dumps(r["summ"], indent=1, default=float)[:3500])
        return 0

    if args.cmd == "phase21":
        from hctm.careers_v2 import run as R21
        r = R21.run(paths)
        print(r["res"].round(3).T.to_string())
        print(r["summ"])
        return 0

    if args.cmd == "phase20":
        from hctm.markets import report as RP20
        from hctm.markets import run as R20
        r = R20.run(paths.root)
        RP20.write(paths.root, r)
        print(r["backtest"].round(3).to_string())
        print(r["audit"])
        return 0

    if args.cmd == "phase19":
        from hctm.skills_v2 import report as RP19
        from hctm.skills_v2 import run as R19
        r = R19.run(paths.root, n_boot=args.boot)
        RP19.write(paths.root)
        print(r["el"]["table"].round(4).to_string())
        return 0

    if args.cmd == "phase18":
        from hctm.emerging_v2 import report as RP18
        from hctm.emerging_v2 import run as R18
        r = R18.run(paths.root, args.embedder, n_boot=args.boot)
        RP18.write(paths.root)
        print(r["mean"].round(3).to_string())
        return 0

    if args.cmd == "phase17":
        from hctm.kg import run as KR
        r = KR.run(paths.root, args.version)
        print("graph version", r["version"], "structural passed", r["structural"]["passed"], "related AUC", round(r["related_vs_random"]["auc"], 3))
        return 0

    if args.cmd == "phase16":
        from hctm.unified import downstream as DS16
        from hctm.unified import report as RP16
        from hctm.unified import run as R16
        b = R16.build(paths, n=args.draws)
        print(R16.compare(paths.root).round(2).to_string())
        R16.constrained(paths, n=args.draws)
        R16.mobility(paths)
        DS16.build(paths)
        RP16.write(paths.root)
        print("max reconciliation error", b["summary"]["max_reconciliation_error"])
        if args.vintage:
            from hctm.continuous import vintages as VV
            files = [f"phase16/{f}" for f in ("occupation_outlook.csv", "decomposition_aggregate.csv", "sector_jobs.csv", "summary.json",
                                              "unified_draws.npz", "skills_2030.csv", "skills_2035.csv")]
            print("vintage", VV.create(paths.root, "v4_phase16", outputs=files, note="V4 Phase 16 unified occupational model"))
        return 0

    if args.cmd == "phase15":
        from hctm.observatory.outlook import build as build15
        b = build15(paths, n=args.draws)
        from hctm.observatory.report import write as write15
        write15(paths.root, args.draws)
        print(b["occ"].groupby(["horizon", "mechanism", "category"]).size())
        print("outputs: reports/phase15/  app: streamlit run app/observatory.py")
        return 0

    if args.cmd == "update":
        from hctm.continuous import revision as RV, schedule as SCH, vintages as VG
        from hctm.continuous.run import run as run13, write_report as write13
        if args.vintage:
            print("created", VG.create(paths.root, args.vintage).name)
            return 0
        if args.compare:
            vd = paths.root / VG.VDIR
            txt, _, _ = RV.report(vd / args.compare[0], vd / args.compare[1], SCH.load(paths.root)["metrics"])
            out = paths.root / "reports" / "phase13" / f"revision_{args.compare[0]}_to_{args.compare[1]}.md"
            out.write_text(txt)
            print(txt)
            return 0
        write13(paths, run13(paths))
        print("report: reports/phase13/report.md")
        return 0

    if args.cmd == "phase12":
        from hctm.recommend.run import run as run12, write_report as write12
        write12(paths, run12(paths, n=args.draws))
        print("report: reports/phase12/report.md; examples: reports/phase12/examples/")
        return 0

    if args.cmd == "recommend":
        from hctm.recommend import engine as EN
        from hctm.recommend.run import build_world, report_employee, report_student
        w = build_world(paths)
        p = EN.Profile(kind=args.kind, occupation=args.occupation, interests=args.interests,
                       education_years=args.education_years, max_education_gap_years=args.max_education_gap)
        print(report_student(w, p) if p.kind == "student" else report_employee(w, "cli", p))
        return 0

    if args.cmd == "phase11":
        from hctm.skills.run import run as run11, write_report as write11
        write11(paths, run11(paths, n=args.draws))
        print("report: reports/phase11/report.md")
        return 0

    if args.cmd == "phase10":
        from hctm.opportunities.run import run as run10, write_report as write10
        write10(paths, run10(paths, n=args.draws))
        print("report: reports/phase10/report.md")
        return 0

    if args.cmd == "phase9b":
        from hctm.needs.run import run as run9b, write_report as write9b
        r = run9b(paths, n=args.draws)
        write9b(paths, r)
        print("report: reports/phase9b/report.md; backtest outputs: reports/phase9/backtest/")
        return 0

    if args.cmd == "phase9":
        from hctm.emerging.phase9 import run as run9, sensitivity, write_report
        res = run9(paths, quick=args.quick)
        sens = sensitivity(paths) if not args.quick else pd.DataFrame()
        write_report(paths, res, sens)
        print(res["candidates"][res["candidates"]["part_of"] == ""][["rank", "label", "index", "n_evidence"]].head(10).to_string(index=False))
        print("report: reports/phase9/report.md")
        return 0

    if args.cmd == "provenance":
        from hctm.provenance import write as write_prov
        for f in write_prov(paths.root):
            print(f"wrote {f.relative_to(paths.root)}")
        return 0

    if args.cmd == "phase7":
        from hctm.validation.phase7 import run as run7
        res = run7(paths, quick=args.quick)
        print(res["overall"].round(3).to_string(index=False))
        print(res["invariants"][["invariant", "max_error", "pass"]].to_string(index=False))
        print(f"leakage violations: {res['leakage_violations']}")
        print("report: reports/phase7/report.md")
        return 0

    if args.cmd == "phase6":
        from hctm.civilization.phase6 import run as run6
        res = run6(paths, quick=args.quick)
        for p in res["profiles"]:
            pr = p["profile"]
            extra = f"  still in job {p['same_job']:.0%}, unemployed {p['unemployed']:.0%}" if pr["soc"] else ""
            print(f"{pr['name']:7} {pr['role'][:28]:28} AI use {p['ai_use_prob']:.0%}{extra}")
        print("report: reports/phase6/report.md")
        return 0

    if args.cmd == "phase5":
        from hctm.phase5 import run as run5
        from hctm.phase5 import write_report
        if args.part == "report":
            write_report(paths)
        else:
            res = run5(paths, part=args.part, quick=args.quick)
            if "did" in res:
                print(res["did"]["table"][["outcome", "exposure", "spec", "b2025_pct", "ci_low", "ci_high", "pretrend_p"]]
                      .round(3).to_string(index=False))
            if "sobol" in res:
                print({k: round(v["mean"], 2) for k, v in res["sobol"].items() if isinstance(v, dict)})
            if "ppc" in res:
                print(f"PPC coverage of 80% band: {res['ppc']['coverage_80']:.0%}")
        print("report: reports/phase5/report.md")
        return 0

    if args.cmd == "phase4":
        from hctm.economy.phase4 import run as run4
        df = run4(paths, quick=args.quick)["results"]
        d = df[(df["year"] == 2030) & (df["policy"] == "status_quo")]
        for _, r in d.iterrows():
            print(f"{r.scenario:5} 2030: real GDP {r.real_gdp_pct:+.1f}%  jobs {r.employment_pct:+.1f}%  "
                  f"unemployment {r.unemployment_rate:.1f}%  labor share {r.labor_share:.1f}%")
        print(f"max accounting identity error: {df['max_identity_error'].max():.1e} of GDP")
        print("report: reports/phase4/report.md")
        return 0

    if args.cmd == "manual":
        from hctm.ingest.manual import process
        res = process(paths.root)
        for r in res["registry"]:
            print(f"{r['file']:24} -> {r['kind']:24} {r['description']}")
        print("written:", ", ".join(res["written"]))
        if res["oews_missing_years"]:
            print("OEWS years missing:", res["oews_missing_years"])
        return 0

    if args.cmd == "phase2":
        from hctm.phase2 import run as runp2
        res = runp2(paths, quick=args.quick)
        pr = res["adoption_prior"]
        print(f"new-technology diffusion prior: {pr['D_median']:.1f} yrs (90% {pr['D_pi90'][0]:.1f}-{pr['D_pi90'][1]:.1f})")
        for s in res["capability_scores"]:
            print(f"capability {s['model']:12} CRPS {s['CRPS_doublings']:.2f}  80% coverage {s['coverage_80']:.0%}")
        print("report: reports/phase2/report.md")
        return 0

    if args.cmd == "backtest":
        from hctm.backtest import run as runb
        res = runb(paths)
        p = res["partial_curve"]
        print(f"adoption timing: {p['median_abs_error_years']:.1f} yrs median error, 80% range hit {p['coverage_80']:.0%} "
              f"(naive line {p['naive_median_abs_error_years']:.1f} yrs)")
        s = res["speed_trend"]
        print(f"speed trend out of sample: {s['median_abs_pct_error']:.0f}% error, 90% range hit {s['coverage_90']:.0%}")
        if "metr" in res:
            print(f"AI trend: later models within 1 doubling {res['metr']['within_1_doubling']:.0%}")
        print("report: reports/backtest/report.md")
        return 0

    if args.cmd == "run-all":
        steps = [["fetch"], ["build"], ["analyze", "adoption"], ["phase2"], ["analyze", "clocks"], ["analyze", "jobs"],
                 ["analyze", "society"], ["backtest"]]
        if (paths.raw / "manual").exists():
            steps.insert(1, ["manual"])
            steps += [["phase3"], ["phase4"], ["phase5"], ["phase6"], ["phase7"]]
        for s in steps:
            print(f"\n=== hctm {' '.join(s)} ===")
            rc = main(s)
            if rc not in (0, None) and s != ["fetch"]:
                return rc
        print("\nDone. Dashboard: streamlit run app/streamlit_app.py")
        return 0

    if args.cmd == "analyze" and args.step == "society":
        from hctm.society.step5 import run as run5
        res = run5(paths, runs=args.runs)
        b = res["status_quo_base_2030"]
        print(f"base scenario, status quo, 2030: lowest 20% {b['q1_median_change'] * 100:+.1f}%, "
              f"top 20% {b['q5_median_change'] * 100:+.1f}%, AI-unemployed {b['unemployment_rate'] * 100:.1f}%")
        print("report: reports/step5/report.md")
        return 0

    if args.cmd == "analyze" and args.step == "jobs":
        from hctm.labor.step4 import run as run4
        res = run4(paths)
        print(f"{res['occupations']} occupations, {res['employment_covered_m']:.0f}M workers; "
              f"{res['employment_weighted_exposed_share']:.0%} of tasks exposed (employment-weighted)")
        for s, v in res["aggregate_2030"].items():
            print(f"{s:5} hours saved {v['saving_2030'] * 100:5.1f}%  displaced {v['displaced_2030'] / 1e6:5.1f}M  "
                  f"new work {v['new_work_2030'] / 1e6:4.1f}M  net {v['net_2030'] / 1e6:+5.1f}M "
                  f"(80% {v['net_2030_p10'] / 1e6:+.1f} to {v['net_2030_p90'] / 1e6:+.1f})")
        print("report: reports/step4/report.md")
        return 0

    if args.cmd == "analyze" and args.step == "clocks":
        from hctm.forecast.step3 import run as run3
        res = run3(paths)
        t = res["metr_trend_since_2024"]
        print(f"AI task horizon doubles every {t['doubling_months']:.1f} months "
              f"(90% CI {t['doubling_months_ci90'][0]:.1f}-{t['doubling_months_ci90'][1]:.1f})")
        for k, v in res["dec2030"].items():
            if isinstance(v, dict):
                for sc, probs in v.items():
                    print(f"{k} [{sc}]", {a: f"{b:.0%}" for a, b in probs.items()})
                continue
            print(f"{k:35} p10 {v[0]:>12,.1f}  median {v[1]:>12,.1f}  p90 {v[2]:>12,.1f}")
        g = res["clock_gap_years_p10_p50_p90_among_reached"]
        print(f"start level Dec 2026: {res['start_level_hours_dec2026']:.0f} h; societal 25% milestone unreached by 2035 in "
              f"{res['share_paths_societal_milestone_not_reached_by_2035']:.0%} of paths; gap where reached {g[1]:.1f} yrs")
        print("report: reports/step3/report.md")
        return 0

    if args.cmd == "analyze":
        from hctm.analysis.step2 import run
        res = run(paths)
        t = res["speed_trend"]
        print(f"technologies {res['n_technologies']}, fitted {res['n_fitted']}, reliable {res['n_reliable']}")
        print(f"diffusion time change per decade: {t['pct_change_per_decade']:+.1f}% "
              f"(90% CI {t['pct_change_per_decade_ci90'][0]:+.1f}% to {t['pct_change_per_decade_ci90'][1]:+.1f}%)")
        print(f"projected 10->90% diffusion for takeoff {int(t['predict_t10'])}: "
              f"{t['predicted_diffusion_years']:.1f} yrs (90% range {t['predicted_diffusion_years_pi90'][0]:.1f}-"
              f"{t['predicted_diffusion_years_pi90'][1]:.1f})")
        print("GPT 50% years:", {k: round(v) for k, v in res["gpt_50pct_years"].items()})
        print("report: reports/step2/report.md")
        return 0

    if args.cmd == "fetch":
        results = fetch_all(load_sources(paths.catalog), paths, force=args.force)
        for r in results:
            extra = r.get("error") or r.get("note") or ""
            print(f"{r['status']:15} {r['id']:30} {extra}")
        return 1 if any(r["status"] in ("error", "checksum_mismatch") for r in results) else 0

    if args.cmd == "build":
        for table, n in build(paths).items():
            print(f"{table:25} {n:>10,}")
        return 0

    if args.cmd == "summary":
        con = duckdb.connect(str(paths.db_file), read_only=True)
        print(con.execute("SELECT id, start, diffusion_end, resource_made_abundant FROM revolutions ORDER BY start").df().to_string(index=False))
        print()
        print(con.execute("""
            SELECT source_id, COUNT(DISTINCT entity) entities, MIN(year) first_year, MAX(year) last_year,
                   COUNT(DISTINCT variable) variables, COUNT(*) observations
            FROM observations GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
        con.close()
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
