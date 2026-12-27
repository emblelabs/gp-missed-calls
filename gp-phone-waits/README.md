# How long did unanswered GP calls wait?

England, October 2026 · Emble Labs · [See your area](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-waits) · [Get the counts](waits.csv)

Across England, **593,450 of 3,654,786 missed calls waited more than five minutes**. That is 16.2% of missed calls, across all hours. The two-minute answer figure in many phone reports can’t show what happened to these calls because it only covers calls someone answered.

Look at South East London. Staff picked up 61.8% of answered calls within two minutes, above England’s 59.0%. At the same time, 25.5% of missed calls waited over five minutes, also above the national share.

| All hours | Answered within two minutes / all answered | Missed after five minutes / all missed |
| --- | ---: | ---: |
| England | 10,704,354 / 18,140,267 | 593,450 / 3,654,786 |
| [South East London](https://emblelabs.com/tools/gp-phone-access?area=QKK&utm_source=github&utm_medium=referral#missed-waits) | 296,879 / 480,688 | 18,045 / 70,782 |

Fourteen of 36 integrated care boards had a higher two-minute answer share than England. Nine of those 14 also had a higher share of long waits among missed calls. We used exact counts for the comparisons. Different reporting coverage, phone menus and voicemail can all affect the numbers. This isn’t a ranking of services.

## Which number would you put in a staffing report?

If you want to understand waits **among missed calls**, divide 18,045 by 70,782. If you want the share of **all inbound attempts** recorded as missed after five minutes, divide the same 18,045 by 862,607. That is 2.1% in South East London. Ask whoever builds your reporting workflow to show the labels, the source counts and which hours they included. A plausible percentage can answer a different question.

Check inbound volume in [the area data](https://emblelabs.com/assets/research/gp-phone-access-oct-2026.csv). NHS England warns that adding up call outcomes may produce a different total. A caller can try more than once, and missed calls can include voicemail. You cannot infer the number of people who gave up, the number of unresolved enquiries or the effect of changing staffing from these figures.

In a [separate reporting test](../report-test/README.md), we asked a small local model to choose the fields for this calculation in each of the 36 board areas. It used the right denominator 29 times but never chose the right numerator. The [supplier worksheet](../report-test/supplier.md) lets you check the same thing with your own reporting software.

## Check the calculation

1. Download NHS England’s [October By Durations archive](https://files.digital.nhs.uk/1D/C21395/Cloud%20Based%20Telephony%20By%20Durations%20-%20October%202026.zip) as oct-durations.zip. Use the untouched ZIP.
2. With Python 3.10 or later, run the commands below from this folder. The script checks the source hash and all eight national wait-band counts. No external packages are required.
3. The [separate workbook extract](summary-check.csv) comes from [summary Tables 4a and 5](https://files.digital.nhs.uk/79/F3E7F5/Cloud%20Based%20Telephony%20Publication%20Summary%20October%202026.xlsx). Compare column M, P plus R, and V, grouped by reporting area. These cover the total, the first two minutes and over five minutes. We verified all six counts for each of the 44 named rows. The workbook and ZIP are two files from the same release.

```sh
python3 -B build.py oct-durations.zip > reproduced.csv
diff waits.csv reproduced.csv
python3 -B test_waits.py
```

We group the waits for answered calls (CBT003) and missed calls (CBT004) separately. CBT007 measures call length and stays out. Each row uses one outcome’s own total in its percentage columns. Geographic names in [areas.csv](areas.csv) follow the October reporting geography. Use one level at a time. The England row includes unmapped records. Add the relevant unmapped row when checking England against the seven regions or the 36 boards. Adding regions to boards would count the same calls twice.

[October release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) · [Definitions and quality notes](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) · [Check a callback queue](https://emblelabs.com/custom-ai-solutions?utm_source=github&utm_medium=referral#callback-pilot)

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). NHS England has not endorsed this analysis.
