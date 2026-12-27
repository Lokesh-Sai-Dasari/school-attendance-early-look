"""python run.py  -> out/attendance.xlsx and out/metrics.json   (--smoke stops after the checks)"""
import argparse
import json
import os

import attendance as at
import workbook

ap = argparse.ArgumentParser()
ap.add_argument("--smoke", action="store_true")
a = ap.parse_args()
os.makedirs("out", exist_ok=True)
directory, matches, long = at.load(at.download())
names = directory.set_index("School Code")["School Name"]
b = at.wide(long, "2024-25")
gap = (b["year_end"] - b["report_card"]).dropna()
checks = [["Name has no match in the coded files", r.School, "This file lists schools by name only, so its figures are left out of the comparison"] for r in matches[matches.Match == "no match"].itertuples()]
checks += [["Name spelled differently", r.School, f"Matched to '{names[r._2]}' (code {r._2})"] for r in matches[matches.Match == "cleaned spelling"].itertuples()]
checks += [["Two year-end files disagree by 2+ points", names[c], f"{b.loc[c,'year_end']}% in the truancy file, {b.loc[c,'report_card']}% in the report card"] for c in gap[gap.abs() >= 2].abs().sort_values(ascending=False).index]
hidden = long[long.Status == "hidden for privacy"]
checks += [["Value hidden for privacy", names[r._0], f"{r.Year}, {r.Source.replace('_', ' ')}: left blank"] for r in hidden.itertuples(index=False)]
res = {"schools": int(long["School Code"].nunique()), "values": len(long), "status": long.Status.value_counts().to_dict(),
       "name_matches": matches.Match.value_counts().to_dict(),
       "year_end_files": {"compared": len(gap), "same": int((gap.abs() < .05).sum()), "2_points_or_more": int((gap.abs() >= 2).sum()), "largest": float(gap.abs().max())}}
if not a.smoke:
    lines, p, scores = at.predict_year_end(long)
    rise = b.dropna(subset=["fall", "year_end"])
    res.update(lines=lines, schools_scored=len(p), scores=scores, fall_mean=float(rise.fall.mean()), year_end_mean=float(rise.year_end.mean()),
               schools_that_rose=int((rise.year_end > rise.fall).sum()), schools_with_both=len(rise))
    workbook.build("out/attendance.xlsx", directory, matches, long, lines, scores, checks)
json.dump(res, open("out/metrics.json", "w"), indent=1)
print(json.dumps(res, indent=1))
