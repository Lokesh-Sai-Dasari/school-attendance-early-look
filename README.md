# school-attendance-early-look

Washington, DC publishes how many students at each school are chronically absent, meaning they missed at least 10% of school days. The numbers come out several times a year in separate Excel files. This project joins the files school by school, checks them against each other, and asks a practical question: **if a school looks at its November number, how much does that say about where the year will end?**

Built with AI pair-programming (Claude Code); I reviewed and ran it.

## What it found (2024-25, 229 schools)

| Guess for the year-end figure | Average miss | Worst fifth of schools found |
|---|---|---|
| Fall figure as published | 12.2 points | 78% |
| Fall figure, adjusted with a line learned on 2023-24 | 7.0 points | 78% |
| Last year's final figure | 5.0 points | 78% |
| Winter figure as published (to end of February) | 3.8 points | 85% |
| Winter figure, adjusted | 3.5 points | 85% |

- **The fall figure looks far better than the year turns out.** The average school showed 28% in the fall and 40% at the end, and 213 of 229 schools rose.
- **Last year's final figure beats the fall figure**, even after the fall figure is adjusted. The adjustment still came out about 4 points too low, because absence grew more in 2024-25 than in the year it was learned from.
- **The two official year-end files agree.** 224 of 229 schools match exactly and the largest gap is 0.3 points.

## What it makes

`out/attendance.xlsx`, an Excel workbook for someone who does not code: every school with its figures, a sheet where the estimate can be changed by editing two yellow cells, the comparison above, and a list of every data problem. Changes and estimates are live formulas.

Values the city hides to protect small groups (`n<10`, `>=90%`) are left blank and listed. They are never replaced with a guess. One file lists schools by name with no code, so names are matched to official codes, and a name that fits no school, or more than one, is reported instead of forced.

## Run it

```
pip install -r requirements.txt
python -m pytest -q
python run.py          # downloads four small files, writes out/attendance.xlsx and out/metrics.json
python run.py --smoke  # only loads and checks the files
```

## Limits

There are only two years of data, so the adjustment is learned on one year and tested on one year. These are school averages and say nothing about any single student.

Data: DC Office of the State Superintendent of Education, [attendance reports](https://osse.dc.gov/node/1783131).
