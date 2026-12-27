"""Write the Excel workbook. Changes and flags are live formulas, so a reader can click a cell and see where it comes from."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEAD, FILL = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F")


def sheet(wb, title, header, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(header)
    for r in rows:
        ws.append([None if isinstance(v, float) and pd.isna(v) else v for v in r])
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
        c = ws.cell(1, i)
        c.font, c.fill, c.alignment = HEAD, FILL, Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def build(path, directory, matches, long, lines, scores, checks):
    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    slope, intercept = lines["fall"]
    for line in ["School attendance: what fall tells you about the whole year",
                 "Source: four public files from DC's Office of the State Superintendent of Education. 'Chronically absent' = missed 10% or more of school days.",
                 "Schools: every school with its fall, winter and year-end figure. Change columns are formulas.",
                 "Estimate from fall: change the yellow cells on that sheet to try a different rule.",
                 "Checks: where the public files disagree or a school could not be matched. Values the city hides for small groups stay blank here."]:
        ws.append([line])
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 130
    names = directory.set_index("School Code")
    a, b = (long[long["Year"] == y].pivot(index="School Code", columns="Source", values="Rate") for y in ("2023-24", "2024-25"))
    codes = sorted(set(a.index) | set(b.index), key=lambda c: names.loc[c, "School Name"])
    g = lambda d, c, k: float(d.loc[c, k]) if c in d.index and pd.notna(d.loc[c, k]) else None
    rows = [[names.loc[c, "School Name"], c, names.loc[c, "LEA Name"], g(a, c, "year_end"), g(b, c, "fall"), g(b, c, "winter"), g(b, c, "year_end"),
             f'=IF(OR(E{i}="",G{i}=""),"",ROUND(G{i}-E{i},1))', f'=IF(OR(D{i}="",G{i}=""),"",ROUND(G{i}-D{i},1))'] for i, c in enumerate(codes, 2)]
    s = sheet(wb, "Schools", ["School", "Code", "Operator", "Year end 2023-24 %", "Fall 2024 %", "Winter 2025 %", "Year end 2024-25 %",
                              "Fall to year end (points)", "Change from last year (points)"], rows, [52, 8, 38, 12, 12, 12, 12, 14, 14])
    s.conditional_formatting.add(f"I2:I{len(rows)+1}", CellIsRule(operator="greaterThanOrEqual", formula=["10"], fill=PatternFill("solid", bgColor="F8CBAD")))
    e = sheet(wb, "Estimate from fall", ["School", "Fall 2024 %", "Estimated year end %", "Actual year end %", "Miss (points)"],
              [[f"=Schools!A{i}", f'=IF(Schools!E{i}="","",Schools!E{i})', f'=IF(B{i}="","",ROUND(MIN(100,$H$2*B{i}+$H$3),1))',
                f'=IF(Schools!G{i}="","",Schools!G{i})', f'=IF(OR(C{i}="",D{i}=""),"",ROUND(C{i}-D{i},1))'] for i in range(2, len(rows) + 2)], [52, 12, 14, 14, 12])
    e.column_dimensions["G"].width = 30
    for r, (k, v) in enumerate([("Multiply fall by", round(slope, 3)), ("then add", round(intercept, 2))], 2):
        e.cell(r, 7, k)
        e.cell(r, 8, v).fill = PatternFill("solid", fgColor="FFF2CC")
    e["G4"] = "Average miss (points)"
    e["H4"] = f'=ROUND((SUMIF(E2:E{len(rows)+1},">0")-SUMIF(E2:E{len(rows)+1},"<0"))/COUNT(E2:E{len(rows)+1}),1)'
    ch = ScatterChart()
    ch.title, ch.style, ch.height, ch.width = "Fall figure against year end, 2024-25", 13, 11, 18
    ch.x_axis.title, ch.y_axis.title, ch.legend = "Fall %", "Year end %", None
    ch.x_axis.delete = ch.y_axis.delete = False
    n = len(rows) + 1
    se = Series(Reference(e, min_col=4, min_row=2, max_row=n), Reference(e, min_col=2, min_row=2, max_row=n))
    se.marker.symbol, se.graphicalProperties.line.noFill = "circle", True
    ch.series.append(se)
    e.add_chart(ch, "G7")
    nice = {"last_year": "Last year's final figure", "fall_raw": "Fall figure as is", "fall_line": "Fall figure, adjusted",
            "winter_raw": "Winter figure as is", "winter_line": "Winter figure, adjusted"}
    sheet(wb, "How good is each guess", ["Guess for year end", "Average miss (points)", "Usually too high or low (points)", "Share within 5 points", "Share of the worst fifth found"],
          [[nice[k], round(v["mean_error_points"], 1), round(v["bias_points"], 1), round(v["within_5_points"], 3), round(v["top_fifth_found"], 3)] for k, v in scores.items()], [30, 16, 20, 16, 18])
    sheet(wb, "Checks", ["Check", "School", "Detail"], checks, [34, 56, 90])
    wb.save(path)
