# Do GP calls and online requests peak at the same time?

At 2,749 of the 4,907 English GP practices we could compare, inbound calls and online submissions shared a busiest two-hour window. **At 1,710 of those 2,749 practices (62.2%), missed calls peaked elsewhere.** A practice manager checking only the busiest time for incoming work could easily miss the point in the week when most calls go unanswered.

[Download the blank Excel planner](https://github.com/emblelabs/gp-missed-calls/raw/refs/heads/main/phone-and-online/gp-peak-planner.xlsx) · [Compare 36 areas](areas.csv) · [Test a reporting agent](supplier.md)

## Which two hours would you check?

Monday from 8 to 10 am was a shared peak for inbound calls and online forms at 2,695 practices. At 1,019 of them it was also a peak for missed calls. Use the [25 time bands](slots.csv) to check the difference between the three columns.

For your own practice, take the same weeks for all three measures. In the blue cells, enter the average **count** per occurrence of each time band, including known zeros. Leave unknowns blank. The planner waits for all 25 rows and keeps ties. Review the call log for the missed-call peak alongside the shared peak. If the logs show a queue, [compare it with callback cover](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#call-window). Keep patient details out of the workbook.

### Could a common weekly pattern explain the overlap?

We swapped each practice’s online records for those of every other practice in its integrated care board (ICB), one at a time. We averaged each practice’s matches, then gave every practice equal weight. This produced a **58.3%** match rate, compared with **56.0%** using the practice’s own records. Two services can share Monday peaks even when the records come from different practices. We cannot tell whether anyone switched channels, contacted both or would have benefited from a change in staffing.

## What a reporting agent can get wrong

October 2026 had four Mondays and five Fridays. A month of Friday calls gets an extra day to build up. When we used monthly totals for each time band instead of dividing by the number of occurrences, **429 practices changed classification**.

| Do inbound and online peaks coincide? | Yes by monthly totals | No by monthly totals |
| --- | ---: | ---: |
| Yes by weekday averages | 2,340 | 409 |
| No by weekday averages | 20 | 2,138 |

Even when all six peak calculations had a single winner, the answer changed for 337 of 4,022 practices. Give a supplier [a small fictional file](exercise.csv) and use the [two-run answer key](supplier.md) to see how a reporting workflow handles both unequal weekdays and tied peaks.

## What we compared

Emble Labs matched NHS England’s October 2026 day and time files by practice, ICB and region code. Of 5,004 named phone records and 5,964 online practice records, 4,909 matched. Two lacked a positive peak in at least one series. This leaves 4,907 practices across 36 ICBs. Shared phone accounts marked Unassigned are excluded. The sample differs from the [September–October comparison](../README.md).

* Use inbound calls (CBT001), missed calls (CBT004, including voicemail) and all online submissions (TOTAL). Calls can include repeat attempts. Missed calls are part of incoming demand. The records cannot identify unique people, appointments or the reason for a missed call.
* Sum each measure in two-hour bands from 8 am to 6 pm, Monday to Friday. Combine the two hourly online bands in each phone interval. Divide each total by the number of that weekday in October (4, 4, 4, 5, 5). Compare exact values before rounding. A missing source cell adds zero to the sum, which can understate activity where reporting is incomplete.
* Keep every time tied for the highest positive average. A practice counts once for a shared peak if both sets contain the same weekday and band. For all three, one band must occur in all three sets. At 1,039 practices all three shared a peak. The remaining 1,710 with a phone and online match had no three-way overlap.
* Coverage varies by supplier and data may be revised. NHS England reports an ongoing supplier issue and partial October data for GP Triage, OneAdvanced, Silicon Practice and Smart General Practice. Excluding all practices listing any of these four leaves 1,532 of 2,455 shared peaks without a matching missed-call peak. Restricting the original sample to online activity in these hours on all 22 weekdays gives 1,488 of 2,337. Neither check establishes complete coverage.

## Files and reproduction

[areas.csv](areas.csv) counts practices for each pair, all three, Monday 8–10 am and shared phone/online peaks with missed calls elsewhere. The first row combines all areas. The last column sums each practice’s match probability under the swap exercise. Divide by the practice count for a rate. [slots.csv](slots.csv) counts every peak, so ties can contribute to several rows. [sensitivity.csv](sensitivity.csv) repeats the counts under three separate restrictions. [methods.csv](methods.csv) contains the cross-tabulation above and counts of practices whose two methods have no common peak for each individual measure.

Download NHS England’s [phone ZIP](https://files.digital.nhs.uk/17/305ED1/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20October%202026.zip) and [online ZIP](https://files.digital.nhs.uk/B5/8B4DCE/Submissions%20via%20OC%20Systems%20By%20Day%20and%20Time%20-%20October%202026.zip) as `raw/october.zip` and `raw/online.zip`. From this directory in a full checkout, use Python 3.10 or later. The calculation checks both archive hashes, reads the adjacent phone importer and area lookup, and writes only aggregates to a new directory.

```sh
python3 -B overlap.py raw reproduced
for file in areas.csv slots.csv sensitivity.csv methods.csv; do cmp "$file" "reproduced/$file" || exit 1; done
python3 -B -m unittest test_overlap.py
```

The blank planner uses ISFORMULA and requires a compatible spreadsheet. We tested it in LibreOffice. The optional [build script](build_planner.py) needs the [Emble Labs wordmark](https://emblelabs.com/assets/emblelabs-breaker.svg), XlsxWriter and rsvg-convert. The [workbook checks](check_planner.py) use openpyxl, pypdf and LibreOffice.

[October phone release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) · [Online release](https://digital.nhs.uk/data-and-information/publications/statistical/submissions-via-online-consultation-systems-in-general-practice/october-2026) · [Online coverage](https://digital.nhs.uk/data-and-information/publications/statistical/submissions-via-online-consultation-systems-in-general-practice/submissions-via-online-consultation-systems-in-general-practice-supporting-information)

Contains information from NHS England, licenced under the current version of the Open Government Licence. [OGL v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Analysis and fictional exercise by Emble Labs. No NHS England endorsement is implied.
