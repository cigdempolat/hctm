"""Phase 15: Observatory outputs, provenance cards, tagged narratives and the app."""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
P15 = ROOT / "reports" / "phase15"
need = pytest.mark.skipif(not (P15 / "occupation_outlook.csv").exists(), reason="run python -m hctm phase15")


@need
def test_occupation_categories_follow_rule():
    o = pd.read_csv(P15 / "occupation_outlook.csv")
    less, more = o[o.category == "significantly less"], o[o.category == "significantly more"]
    assert (less.change_median_pct <= -10).all() and (less.change_p90_pct < 0).all()
    assert (more.change_median_pct >= 5).all() and (more.change_p10_pct > 0).all()
    assert (o.change_p10_pct <= o.change_median_pct + 1e-9).all() and (o.change_median_pct <= o.change_p90_pct + 1e-9).all()
    assert set(o.horizon) == {2030, 2035} and set(o.mechanism) == {"demand_only", "with_new_tasks"}


@need
def test_new_tasks_mechanism_never_worse_than_demand_only():
    o = pd.read_csv(P15 / "occupation_outlook.csv").pivot_table(index=["horizon", "soc"], columns="mechanism", values="change_median_pct")
    assert (o["with_new_tasks"] >= o["demand_only"] - 1e-9).all()


@need
def test_macro_intervals_and_horizons():
    m = pd.read_csv(P15 / "macro_outlook.csv")
    assert ((m.p10 <= m["median"] + 1e-9) & (m["median"] <= m.p90 + 1e-9)).all()
    assert len(m.groupby(["horizon", "scenario", "mechanism"])) == 12


@need
def test_resources_have_source_and_status():
    r = pd.read_csv(P15 / "resources.csv")
    assert r.source.notna().all() and set(r.status) <= {"abundant", "adequate", "watch", "constrained", "unmeasured"}
    assert (r[r.status == "unmeasured"].evidence == "none").all()


@need
def test_narrative_is_tagged_and_numbers_come_from_outputs():
    from hctm.observatory import narrative as NV
    for h in (2030, 2035):
        lines = NV.day(ROOT, "maya", h)
        assert all(t in {"data", "model", "assumption", "illustrative"} for t, _ in lines)
        v4 = ROOT / "reports" / "phase16" / "occupation_outlook.csv"
        o = pd.read_csv(v4 if v4.exists() else P15 / "occupation_outlook.csv", dtype={"soc": str})
        r = o[(o.soc == "43-4051") & (o.horizon == h) & (o.mechanism == "with_new_tasks")].iloc[0]
        assert any(f"{r['change_median_pct']:+.0f}%" in s for t, s in lines if t == "model")


def test_every_family_has_validation_status():
    from hctm.observatory import provenance as PV
    for k in PV.FAMILY:
        c = PV.card(k, ROOT, "base", "with_new_tasks")
        assert c["data_cutoff"] and c["validation_status"] in {"validated", "partial", "unvalidated", "failed", "illustrative"}
    assert PV.card("emergence", ROOT)["validation_status"] in ("failed", "partial", "unvalidated")  # V4 Phase 18 status
    assert PV.card("macro", ROOT)["type"].startswith("conditional simulation")


@need
@pytest.mark.parametrize("page", ["Today", "Outlook 2030-2035", "Future of work", "Emerging industries", "Skills",
                                  "Resources: abundance vs limits", "A day in 2030 / 2035", "Evidence & methodology",
                                  "Forecast revisions", "Scenario simulator"])
@pytest.mark.parametrize("horizon", [2030, 2035])
def test_observatory_pages_render(page, horizon):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "observatory.py"), default_timeout=120)
    at.run()
    at.sidebar.radio[0].set_value(page)
    at.sidebar.radio[1].set_value(horizon)
    at.run()
    assert not at.exception, at.exception
    assert any("Provenance" in e.label for e in at.expander) or page in ("Scenario simulator", "Evidence & methodology")
