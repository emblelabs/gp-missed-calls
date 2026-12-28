# When should a GP network review missed calls?

**Check the busiest period for missed calls at each practice before choosing a shared overflow window.** For each network in October 2026, we found the two-hour weekday period with the most incoming calls on average. That period also had the highest average number of missed calls at 1,572 of 4,838 practices (32.5%). In **238 of 1,092** primary care networks (PCNs) in England, it missed every participating practice’s peak.

[Find your PCN by name or code](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#network-peaks) · [Names and board areas](names.csv) · [Download the PCN lookup workbook](https://raw.githubusercontent.com/emblelabs/gp-missed-calls/main/pcn/network-review.xlsx) · [Find a PCN code in the CSV](networks.csv) · [See how the sample changes the answer](checks.csv)

## Try it with Central Liverpool (U35980)

Enter a PCN code in **Lookup cell B5**. The workbook runs offline. Each time marks the start of a two-hour period. The numbers count practices, so a large surgery still counts once.

| Period to review | Practices whose missed calls peaked then |
| --- | ---: |
| Highest average incoming calls across U35980, Monday 8–10 am | 2 of 5 |
| Highest average missed calls across U35980, Monday 10 am–noon | 2 of 5 |
| Either period | 3 of 5 |

One practice tied across both periods. Reviewing the second window adds just one practice. For the other two, ask to see their own busiest periods for missed calls before deciding how to share cover. A mismatch can occur even when most practices receive the most calls at the same time.

For an overflow pilot, ask the supplier to show which practice would receive a call, where it would go if that queue filled and how a callback would be recorded. Compare that routing rule with the local phone logs. [NHS England’s telephone journey guidance](https://www.england.nhs.uk/long-read/how-to-improve-telephone-journeys-in-general-practice/) discusses monitoring peaks in demand.

## What the lookup measures

We used the [October 2026 NHS England telephony release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026). This analysis uses one month and a different sample from our [September to October comparison](../README.md).

* For each practice we compared 25 weekday periods between 8 am and 6 pm. We divided October’s counts by the number of occurrences of each weekday, four for Monday through Wednesday and five for Thursday and Friday.
* We added those averages within each PCN. For each practice we checked whether any of its highest missed-call periods (CBT004) overlapped the network’s highest incoming period (CBT001). Tied peaks count once per practice.
* Of 5,004 identified practices, 25 had a placeholder PCN code, one lacked a positive missed count in these periods and 140 had no other eligible practice to compare with. We report network totals only.

Across all networks, the busiest incoming period matched 3,636 practices’ own incoming peak. The same period matched far fewer missed-call peaks. Using the network’s missed-call peak instead covered 1,908 practices. Checking both covered 2,282. Fifteen networks had a tie for the missed-call peak, so checking both can mean reviewing more than two periods.

**Reporting gaps matter.** Missing rows contribute zero. Requiring both measures in every weekday period at least once left 1,221 matches among 3,724 practices (32.8%). Requiring all 220 daily records left only 112 practices in 51 networks, with 57 matches. That small group may differ from the rest. Missed calls include voicemail and repeat attempts. These counts cannot establish staffing needs, avoidable calls or the effect of a new system.

## Reproduce the comparison

Download the original [By Day and Time ZIP](https://files.digital.nhs.uk/17/305ED1/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20October%202026.zip) as `october.zip`. Run the following commands from this directory with Python 3.10 or later. The script checks the source file’s SHA-256 digest first.

```sh
python3 -B peaks.py october.zip > rebuilt.csv
python3 -B peaks.py october.zip --checks > rebuilt-checks.csv
cmp rebuilt.csv networks.csv
cmp rebuilt-checks.csv checks.csv
python3 -B -m unittest test_peaks
```

To rebuild the workbook, run `python3 -B workbook.py` beside `networks.csv` with XlsxWriter installed. We used version 3.2.9.

## Where do network names come from?

We matched the phone sample by PCN code to the [October 2026 NHS England online consultation archive](https://files.digital.nhs.uk/B5/8B4DCE/Submissions%20via%20OC%20Systems%20By%20Day%20and%20Time%20-%20October%202026.zip) for names and board areas only. The call counts come entirely from the phone data. The areas describe the online file's affiliations. A network may span more than one board.

There were names for 1,091 of 1,092 codes. U49727 is still in the results by code. Two networks are called Grand Union. Check the area and code before selecting one.

To reproduce the lookup from this folder, save the archive as online.zip and run

```sh
python3 -I -B names.py /path/to/online.zip > rebuilt-names.csv
cmp rebuilt-names.csv names.csv
python3 -B -m unittest test_names
```

**Source and credit.** Emble Labs, 28 December 2026. Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Retain this credit and licence link. [Definitions](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) · [NHS England terms](https://digital.nhs.uk/about-nhs-digital/terms-and-conditions). NHS England has not endorsed this analysis.

[Explore the Emble Labs GP phone study](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-calls-study) · [Discuss a call routing pilot](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
