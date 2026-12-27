"""Join DC's four public attendance files by school, check them against each other, and test how well fall attendance predicts year end."""
import os
import re

import numpy as np
import pandas as pd
import requests

BASE = "https://osse.dc.gov/sites/default/files/dc/sites/osse/page_content/attachments/"
FILES = {
    "fall": "Attendance%20Data%20Public%20Reporting%20March%202025.xlsx",      # July to late November
    "winter": "Attendance%20Data%20Public%20Reporting%20April%202025%20v1.xlsx",  # July to end of February
    "year_end": "2024-25%20Truancy%20Data.xlsx",                                # whole year, names only, no codes
    "report_card": "2024-25%20Chronic%20Absenteeism%20Metric%20Scores.xlsx",    # whole year, with codes
}
YEARS = ("2023-24", "2024-25")


def download(folder="data"):
    os.makedirs(folder, exist_ok=True)
    out = {}
    for key, name in FILES.items():
        out[key] = os.path.join(folder, key + ".xlsx")
        if not os.path.exists(out[key]):
            r = requests.get(BASE + name, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
            r.raise_for_status()
            open(out[key], "wb").write(r.content)
    return out


def parse_rate(text):
    """'43.5%' -> (43.5, 'reported'). Hidden values ('n<10', '>=90%', '<1%', 'DS') stay hidden: no number is made up for them."""
    t = "" if text is None else str(text).strip()
    m = re.fullmatch(r"(\d*\.?\d+)\s*%?", t)
    if m:
        return float(m.group(1)), "reported"
    if t in ("", "N/A", "nan", "None"):
        return np.nan, "missing"
    return np.nan, "hidden for privacy"


def clean_name(name):
    n = re.sub(r"\(.*?\)", " ", name.lower().replace("&", " and ").replace("@", " at "))
    n = re.sub(r"\b(pcs|public charter school|school|campus)\b", " ", n)
    return re.sub(r"[^a-z0-9]+", " ", n).strip()


def match_names(names, directory):
    """Give each school name its official code: exact spelling first, then a cleaned-up spelling, only if it points to one school."""
    exact = dict(zip(directory["School Name"], directory["School Code"]))
    loose = {}
    for n, c in zip(directory["School Name"], directory["School Code"]):
        loose.setdefault(clean_name(n), set()).add(c)
    rows = []
    for n in names:
        hit = loose.get(clean_name(n), set())
        if n in exact:
            rows.append((n, exact[n], "exact"))
        elif len(hit) == 1:
            rows.append((n, next(iter(hit)), "cleaned spelling"))
        else:
            rows.append((n, None, "no match"))
    return pd.DataFrame(rows, columns=["School", "School Code", "Match"])


def read(path, sheet):
    return pd.read_excel(path, sheet_name=sheet, dtype=str, keep_default_na=False)


def load(paths):
    fall, winter = read(paths["fall"], "School"), read(paths["winter"], "School")
    end, card = read(paths["year_end"], "School"), read(paths["report_card"], "School Overall Scores")
    cols = ["School Code", "School Name", "LEA Name"]
    directory = pd.concat([d[cols] for d in (winter, fall, card)]).drop_duplicates("School Code")
    aliases = pd.concat([d[cols] for d in (winter, fall, card)]).drop_duplicates(["School Code", "School Name"])
    matches = match_names(end["School"], aliases)
    end = end.merge(matches, on="School")
    long = []
    absent = "% Chronically Absent (K-12)"
    for label, d in (("fall", fall), ("winter", winter)):
        for _, r in d.iterrows():
            long.append((r["School Code"], r["School Year"], label, *parse_rate(r[absent])))
    for y in YEARS:
        for _, r in end.dropna(subset=["School Code"]).iterrows():
            long.append((r["School Code"], y, "year_end", *parse_rate(r[f"% Chronically Absent, {y} (K-12)"])))
    c = card[(card["Student Group"] == "All Report Card Students") & (card["Metric"] == "Chronic Absenteeism")]
    for _, r in c.iterrows():
        long.append((r["School Code"], "2024-25", "report_card", *parse_rate(r["Metric Score"])))
    long = pd.DataFrame(long, columns=["School Code", "Year", "Source", "Rate", "Status"])
    return directory, matches, long


def wide(long, year):
    return long[long["Year"] == year].pivot(index="School Code", columns="Source", values="Rate")


def fit_line(x, y):
    ok = ~(np.isnan(x) | np.isnan(y))
    slope, intercept = np.polyfit(x[ok], y[ok], 1)
    return float(slope), float(intercept)


def predict_year_end(long):
    """Learn 'early figure -> year end' on 2023-24, then predict 2024-25, a year the lines never saw."""
    a, b = wide(long, "2023-24"), wide(long, "2024-25")
    b = b.join(a["year_end"].rename("last_year"))
    lines = {k: fit_line(a[k].to_numpy(), a["year_end"].to_numpy()) for k in ("fall", "winter")}
    p = pd.DataFrame({"actual": b["year_end"], "last_year": b["last_year"], "fall_raw": b["fall"], "winter_raw": b["winter"]})
    for k, (m, c) in lines.items():
        p[k + "_line"] = m * b[k] + c
    p = p.dropna()
    scores = {}
    for k in [c for c in p.columns if c != "actual"]:
        e = p[k] - p["actual"]
        top = max(1, round(len(p) * .2))
        want = set(p["actual"].nlargest(top).index)
        scores[k] = {"mean_error_points": float(e.abs().mean()), "bias_points": float(e.mean()),
                     "within_5_points": float((e.abs() <= 5).mean()), "top_fifth_found": len(want & set(p[k].nlargest(top).index)) / top}
    return lines, p, scores
