import numpy as np
import pandas as pd
import pytest

import attendance as at


@pytest.mark.parametrize("text,rate,status", [("43.5%", 43.5, "reported"), (".6", .6, "reported"), ("0%", 0, "reported"),
                                              ("n<10", None, "hidden for privacy"), (">=90%", None, "hidden for privacy"), ("<1%", None, "hidden for privacy"),
                                              ("DS", None, "hidden for privacy"), ("N/A", None, "missing"), (None, None, "missing")])
def test_rates(text, rate, status):
    v, s = at.parse_rate(text)
    assert s == status and (np.isnan(v) if rate is None else v == rate)


def test_names_match_only_when_one_school_fits():
    d = pd.DataFrame({"School Name": ["Stevens Early Learning Center", "Ames School @ Oak", "Lee PCS - East", "Lee PCS - West"], "School Code": ["001", "002", "003", "004"]})
    m = at.match_names(["Stevens Early Learning Center", "Ames School at Oak", "Lee PCS"], d).set_index("School")
    assert m.loc["Stevens Early Learning Center", "Match"] == "exact"
    assert m.loc["Ames School at Oak", "School Code"] == "002"
    assert m.loc["Lee PCS", "Match"] == "no match"


def test_prediction_is_learned_on_the_earlier_year_only():
    rows = []
    for i in range(30):
        for y, k in (("2023-24", 1.2), ("2024-25", 1.5)):
            rows += [(str(i), y, "fall", 10. + i, "reported"), (str(i), y, "winter", 11. + i, "reported"), (str(i), y, "year_end", k * (10. + i), "reported")]
    lines, p, scores = at.predict_year_end(pd.DataFrame(rows, columns=["School Code", "Year", "Source", "Rate", "Status"]))
    assert lines["fall"][0] == pytest.approx(1.2)
    assert p["fall_line"].iloc[0] == pytest.approx(1.2 * p["fall_raw"].iloc[0])
    assert scores["fall_line"]["bias_points"] < 0
