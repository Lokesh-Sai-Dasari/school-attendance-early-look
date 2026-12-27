# Results

Command: `python run.py`, 27 December 2026, Windows 11 laptop, Python 3.12. Runs in a few seconds. 11 tests pass.

- 243 schools, 1,641 values: 1,611 reported, 16 hidden for privacy, 14 missing.
- Name matching: 241 of 242 names matched exactly, 1 had no match.
- Two year-end files: 229 schools compared, 224 identical, largest gap 0.3 points.
- Average fall figure 28.4%, average year-end figure 40.3%; 213 of 229 schools rose.
- Lines learned on 2023-24: year end = 1.115 x fall + 4.45; year end = 1.023 x winter + 2.86.

| Guess | Mean absolute error | Bias | Within 5 points | Worst fifth found |
|---|---|---|---|---|
| Last year | 5.04 | -0.03 | 60.7% | 78.3% |
| Fall as is | 12.23 | -11.88 | 24.0% | 78.3% |
| Fall adjusted | 6.98 | -4.16 | 40.2% | 78.3% |
| Winter as is | 3.81 | -2.40 | 68.6% | 84.8% |
| Winter adjusted | 3.49 | +1.33 | 75.1% | 84.8% |

The workbook was opened and recalculated in Excel with no error cells. Its average miss for the adjusted fall figure shows 6.9 rather than 7.0 because the sheet caps estimates at 100% and rounds each one.
