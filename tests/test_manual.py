import csv
import zipfile

from hctm.ingest.manual import FT_PER_YEAR, bea_total_requirements, identify


def test_identify_by_content(tmp_path):
    z = tmp_path / "renamed.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("oesm24nat/national_M2024_dl.xlsx", b"x")
    assert identify(z)["kind"] == "oews_national" and identify(z)["years"] == [2024]
    z2 = tmp_path / "other.zip"
    with zipfile.ZipFile(z2, "w") as f:
        f.writestr("oesm25in4/nat3d_M2025_dl.xlsx", b"x")
    assert identify(z2)["kind"] == "oews_industry"
    c = tmp_path / "t.csv"
    c.write_text("O*NET-SOC Code,Title,Task ID,Task,Scale ID\n", encoding="utf-8")
    assert identify(c)["kind"] == "onet_task_ratings"


def test_bea_parser(tmp_path):
    p = tmp_path / "Table.csv"
    rows = [['"Total Requirements, Industry-by-Industry - Summary"'], ["2025"], [],
            ["", "Industries/Industries", "A", "B"], ["", "Industry Description", "a", "b"],
            ["A", "a", "1.2", "0.1"], ["B", "b", "0.3", "1.1"]]
    with open(p, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    m = bea_total_requirements(p)
    assert m.loc["A", "A"] == 1.2 and m.shape == (2, 2)


def test_frequency_scale_is_monotone():
    v = [FT_PER_YEAR[k] for k in sorted(FT_PER_YEAR)]
    assert v == sorted(v)
