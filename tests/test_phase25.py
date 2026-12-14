from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
need = pytest.mark.skipif(not (ROOT / "reports/phase24/summary.json").exists(), reason="run python -m hctm phase24")
PAGES = ["1 Civilization outlook", "2 Employment transformation", "3 Emerging occupations", "4 Future skills", "5 Emerging industries",
         "6 Business opportunity discovery", "7 Personal career navigator", "8 Life in 2030 and 2035", "9 Scenario comparison", "10 Research evidence and validation"]


def _run(page, horizon=2030, scenario=None):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "observatory_v4.py"), default_timeout=180)
    at.run()
    at.sidebar.radio[0].set_value(page)
    at.sidebar.radio[1].set_value(horizon)
    if scenario:
        at.sidebar.radio[2].set_value(scenario)
    at.run()
    return at


def _text(at):
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [w.value for w in at.warning] + [i.value for i in at.info]
    parts += [e.label for e in at.expander]
    return "\n".join(str(p) for p in parts)


@need
@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("horizon", [2030, 2035])
def test_page_renders(page, horizon):
    at = _run(page, horizon)
    assert not at.exception, at.exception


@need
@pytest.mark.parametrize("page", PAGES)
def test_no_composite_score_as_probability_and_confidence_shown(page):
    from hctm.observatory import v4
    at = _run(page)
    t = _text(at).lower()
    assert not any(b in t for b in v4.BANNED)
    if page != PAGES[-1]:
        assert "confidence and unknowns" in t or "decision summary" in t


@need
@pytest.mark.parametrize("page", PAGES[:6] + PAGES[7:9])
def test_decision_summary_present(page):
    at = _run(page)
    assert any(e.label == "Decision summary" for e in at.expander)
    t = _text(at)
    for head in ("What changed", "Why", "Who is vulnerable", "Feasible actions", "Assumptions that matter"):
        assert head in t


@need
def test_unvalidated_content_is_labelled():
    t = _text(_run(PAGES[2])).lower()
    assert "not forecasts" in t and "unvalidated" in t
    t = _text(_run(PAGES[5])).lower()
    assert "unknown" in t and "not market size" in t or "not a market" in t


@need
def test_career_navigator_example_profiles_and_live_toggle_default_off():
    at = _run(PAGES[6])
    assert not at.exception and len(at.toggle) == 1 and at.toggle[0].value is False
    assert any("Staying" in s.value for s in at.subheader)


def test_decision_panels_trace_to_phase23():
    import json
    from hctm.observatory import v4
    ins = v4.insights(ROOT)
    for k in ("aggregate_employment", "occupations", "emerging_occupations", "skills", "industries", "opportunities", "daily_life", "bottlenecks"):
        assert k in ins and v4.panel(ROOT, k)
    audit = json.loads((ROOT / "reports/phase23/insight_audit.json").read_text())
    assert not json.loads((ROOT / "reports/phase23/summary.json").read_text())["traceability_problems"] and len(audit) > 80
