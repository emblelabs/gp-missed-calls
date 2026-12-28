# Which four areas had the biggest Monday morning surge?

A manager asks for four areas to review. An analyst returns **Coventry and Warwickshire** first. A colleague using the same call records picks **West and North London**. Both calculated the change from 10 am–noon to the busier 8–10 am window on the same Mondays.

Coventry and Warwickshire had **60.19%** more calls in the earlier window, an average difference of **4,652.75** calls per Monday. West and North London had **40.36%** more, a difference of **10,421**. Its baseline was larger. The first ranking describes how sharply traffic rose relative to the later window. The second describes how many more calls arrived.

[Inspect all 36 areas](areas.csv) · [See the weekday charts](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#weekday-chart) · [Test a reporting workflow with Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#report-scope)

## One area made both lists

For this comparison we included the 30 English integrated care boards (ICBs) where at least 80% of eligible GP practices reported in October 2026. Each column ranks the same 30 boards. The right column counts the difference per Monday.

| Rank | Largest percentage increase | Most additional calls |
| --- | --- | --- |
| 1 | Coventry and Warwickshire · 60.19% | West and North London · 10,421 |
| 2 | Shropshire, Telford and Wrekin · 57.47% | Greater Manchester · 10,305.25 |
| 3 | Nottingham and Nottinghamshire · 52.53% | **West Yorkshire** · 10,030 |
| 4 | **West Yorkshire** · 52.33% | North East and North Cumbria · 9,543.75 |

Across the first four areas the difference was 21,230.25 calls per Monday. Across the second four it was 40,300. West Yorkshire contributes to both totals. Keep them separate.

Try asking a supplier to generate the report again with a different practice participation cutoff. Using all 36 boards, the two lists share **no areas**. At 90% participation, 17 boards qualify and **three** appear on both lists. At 100%, only one board qualifies. Would the reporting system flag that it can no longer supply four names?

## Rebuild the table offline

Use Python 3.10 or later. Put the [weekday totals](https://emblelabs.com/assets/research/gp-weekday-calls-oct-2026.csv) and [practice participation](https://emblelabs.com/assets/research/gp-phone-access-oct-2026.csv) files in one folder. You can also extract them from the [October dataset on Kaggle](https://www.kaggle.com/datasets/emblelabs/gp-phone-access-in-england-october-2026). Keep the original names and bytes. Run from the repository root, replacing `/path/to/tables` with that folder.

```sh
python3 -B monday/ranking.py /path/to/tables
python3 -B monday/ranking.py /path/to/tables --coverage 0
python3 -B monday/ranking.py /path/to/tables --coverage 90 --csv
python3 -B monday/test_ranking.py /path/to/tables -v
```

The [calculator](ranking.py) verifies both file digests before reading the counts. It needs no network or extra packages. Use a whole percentage from 0 to 100. The default is 80. The CSV option prints every named board, including excluded rows with blank ranks. The [tests](test_ranking.py) check all 101 cutoffs and rebuild the saved example.

## Check one row by hand

Find West and North London, code **Z9B2Z**, in October's ICB rows. Its participation was 464 of 516 eligible practices, or 89.92%. Across four Mondays the two windows recorded 144,956 and 103,272 calls. Subtract the second from the first and divide by four for 10,421 extra calls per Monday. Divide the difference by 103,272 instead and multiply by 100 for the percentage change.

Use the month, geography type and code together. Exclude the unmapped group and the regional and national totals. The script ranks before rounding and breaks exact ties by area code. The cutoffs are examples. Calls include repeat attempts. These records cannot establish staffing needs, patient numbers, outcomes or call volumes at practices that did not report.

Emble Labs prepared this analysis with AI assistance using the [NHS England October 2026 release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026). The calculation uses arithmetic and public aggregate counts. No client data or model performance was evaluated.

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). NHS England has not endorsed this analysis.
