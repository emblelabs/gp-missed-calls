# GP missed calls in England, September and October 2026

**How often does an improving area average hide a rise at an individual practice?** In the matched sample, all 36 integrated care board (ICB) areas had lower missed-call rates in October, but 2,018 of 4,992 practices (40.4%) had higher rates. In 315 practices the count fell while the rate rose. This can happen when inbound volume falls faster than missed calls.

**Checking your own practice?** [Download the offline comparison and blank tally (ZIP)](https://raw.githubusercontent.com/emblelabs/gp-missed-calls/main/tally/gp-call-tally.zip). Compare the same shifts across two weeks to see if the missed share rose as volume fell. [How to count calls](tally/README.md).

**Planning shared phone cover?** In 238 of 1,092 primary care networks, the two-hour weekday period with the highest average incoming call count coincided with none of the participating practices’ missed-call peaks. [Find your network by name or code](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#network-peaks) or [check the October calculation](pcn/README.md).

Did staff answer more of the calls that came in? At **776 of the 2,974 practices** where the missed share fell, the answered share fell too. [See what changed in the phone menu](outcomes/README.md) or [check your area in section 7](gp-missed-call-rates.ipynb).

[Cite the dataset](https://doi.org/10.5281/zenodo.25172837) · [Emble Labs study](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-calls-study) · [Kaggle data and code](https://www.kaggle.com/datasets/emblelabs/gp-missed-calls-in-england-sep-to-oct-2026)

**Comparing monthly GP call handling quotes?** At the same 900 billed minutes, a busy second month can reverse which plan costs less. [Check two published UK plans against your monthly totals](phone-queue/monthly/README.md). The example uses fictional minutes, separate from the NHS figures.

**Connecting a phone queue to reception tasks across GP practices?** In a [test with Asterisk queue events and a HAPI FHIR R4 server](reception/README.md), two practices reused one local call ID. The importer received three successful replies but created just two tasks. [Compare the tasks saved for each practice](reception/result.json) or [see the verified public run](https://github.com/emblelabs/gp-missed-calls/actions/runs/52730428100).

**What happens after a callback leads to a referral?** [Check the receiving team's task and booking together](referral-check/README.md). This separate FHIR R4 exercise uses fictional records. A booked appointment and an accepted task can even accompany a request to stop. [See why changing one field stops the handoff while the R4 validator still reports zero errors](referral-check/README.md#would-the-desk-catch-a-request-to-stop).

**Who accepted the appointment?** In both [NHS GP Connect examples](https://orange.testlab.nhs.uk/swagger-v1-appointments.html), the patient and the location are marked as having accepted. [Compare those STU3 examples with the separate R4 handoff](gp-connect/README.md) before taking a referral off the review list.

## Did missed calls fall because the phones were quieter?

Thames Valley recorded 7,094 fewer missed calls in October. A reporting tool might credit most of the fall to lower call volume. Ask it to run the calculation in reverse. The same four counts now put the lower missed-call rate first.

| Start with September, then change | Volume part | Rate part |
|---|---:|---:|
| Call volume first | 3,604 | 3,490 |
| Missed-call rate first | 3,489 | 3,605 |

Changing the volume first values each call at September’s rate. Reversing the order uses October’s rate. **South West London and Thames Valley** were the only two of 36 areas where this switched the larger part. In 29 areas the rate accounted for more either way. In five, volume did. A split like this cannot establish the effect of a new phone system.

[Find your area in the notebook](gp-missed-call-rates.ipynb) · [Download both calculations](volume-and-rate.csv). Section 6 uses unrounded rates. The CSV reports three decimals and includes a separate England row calculated from pooled counts. Run `python3 verify.py` to check this follow-up against the original study.

## Checks for a GP phone report

| Question | What we found |
| --- | --- |
| [Which areas had the biggest Monday morning surge?](monday/README.md) | Of the 30 areas where at least 80% of practices reported, only West Yorkshire made both top fours. Compare [extra calls and percentage change](monday/areas.csv) before asking a reporting agent to rank areas. |
| [Why would two reports differ by 7,333 missed calls?](reconciliation/README.md) | The same area code can occur at two levels. Check the published report against 44 named rows and two geographic totals before accepting a number. |
| [Will a reporting agent stop when a table is missing?](window/README.md) | In six of 36 cases a small model selected weekday figures for a question that included weekends. [Give a supplier the same inputs](window/questions.jsonl) and [check the decisions](window/scores.csv). |
| [Can changing the order of two tables reverse a report?](report-scope/README.md) | For the same 62 practices the missed-call rate fell. A model picked table B twice. In one order that choice would show a rise. Try the [n8n workflow](report-scope/workflow.json) or [test your supplier](report-scope/supplier.md). |
| [Do phone and online requests peak together?](phone-and-online/README.md) | At 2,749 practices they did. At 1,710 of those, missed calls peaked at another time. Try the [blank spreadsheet](phone-and-online/gp-peak-planner.xlsx) or give a reporting agent [a five-minute test](phone-and-online/supplier.md). |
| [Did GP callers reach someone sooner?](menu-time/README.md) | A shorter queue can hide a longer phone menu. Compare the two clocks in a supplier demo and check the October figures for all 36 boards. |
| [How long did missed calls wait?](gp-phone-waits/README.md) | Across England, 593,450 missed calls had waits over five minutes in October. The count includes voicemail and can include repeat attempts. |
| [Which two hours should a practice check?](review-windows/README.md) | Across 4,991 practices, September’s busiest two hours caught October’s missed-call peak more often than starting at 8 am on Monday. With four hours to check, Monday morning did better. |
| [Do the call outcomes add up?](reconcile/README.md) | One area had 56 more outcomes than inbound calls. Two rows were short by 117 while 15 others were over by 173. Give a reporting agent [three batches](reconcile/batches.csv) to see what it flags. |
| [Can an AI agent report the right percentage?](report-test/README.md) | In South West London a small local model reported 45.1%. The source counts give 20.0%. See the two columns it used and [try the same task with a supplier](report-test/supplier.md). |

These follow-up studies by Emble Labs use different samples. Each includes its own method and checks. The DOI above covers the original matched study.

## Does a callback report show who got through?

[Did moving four calls online save reception time?](two-channels/workload.md) In the fictional example the same seven requests took four extra minutes. Change the handling times to see when the answer flips.

[Can your phone and online queues share a job list?](two-channels/README.md) Three calls and six forms represent seven fictional requests. A rule that opens one job per phone number gives the expected seven jobs every time. One request is missing and another is there twice. Try the calls first, then the forms first, and ask the supplier to show which request went missing each time.

[Try the six-call queue simulation](phone-queue/README.md). Even with only 30 minutes of work, two calls can still be open after half an hour. Move the arrivals in the [Python notebook](phone-queue/phone-queue.ipynb) to see which callers are waiting.

[Compare GP call handling quotes](phone-queue/costs.md). An overflow service costs more for the morning but less per completed request in this fictional example. Change the figures to include your team’s time after each call.

Give a supplier three requests, labelled A, B and C. In our [offline phone queue test](callback-demo/README.md), the system calls A twice and B once. Its report can show three requests and three calls while C is still waiting for a first attempt. Ask to see the untouched request and who picks it up next.

### What the English GP figures can tell us

NHS England counts automatic calls from a virtual queue. In both months the national count made was 99.6% of the count requested, rounded to one decimal place. The releases give no way to match an individual request to a call or tell whether the caller answered. A practice could have equal totals for the month and different totals on particular days.

| Period in 2026 | Requested nationally | Made nationally | Matched practices reporting both counts above zero | Of those, equal monthly counts | Of those, a day with unequal positive counts |
| --- | ---: | ---: | ---: | ---: | ---: |
| September | 2,670,810 | 2,661,045 | 4,340 | 3,912 | 6 |
| October | 2,537,289 | 2,527,225 | 4,322 | 3,915 | 4 |

The last column describes a rare reporting pattern. Timing alone could produce a daily difference. We cannot infer why counts differ or attribute missed contacts to any system. The three-request exercise is fictional and separate from the NHS data.

[Check the two national rows](gp-virtual-callbacks.csv) · [Read the NHS definitions](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) · [GP callback worksheet (PDF)](https://emblelabs.com/assets/resources/gp-callback-audit.pdf) · [Plan callback cover](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#callback-cover)

Run `python3 -B callback_counts.py` to reproduce this follow-up from NHS England’s September and October day and time files. The original archived missed-call dataset remains separate. National totals include shared accounts. For the practice comparison we match 4,992 practices by code, care board and region, excluding Unassigned. Sum CBT005 and CBT006 across all time bands and dates, including weekends. Among practices with equal positive monthly totals, compare only dates with both counts positive. Dates missing either measure tell us nothing in this check.

## Should extra phone cover end at 10 am?

Before moving someone off the phones, check the next two hours. Among 4,992 matched GP practices, 2,900 had fewer weekday calls from 10 am to noon than from 8 to 10 am in both months. **869 of those 2,900 (30.0%) missed more calls in the quieter window in both months.** Those 869 practices span all 36 ICB areas. The other 2,031 practices had as many or fewer missed calls after 10 in at least one month.

| Practice counts | Fewer incoming calls after 10 | Of those, more missed calls after 10 |
| --- | ---: | ---: |
| September | 3,237 | 1,344 |
| October | 3,106 | 1,367 |
| Both months, same practices | 2,900 | 869 |

[Find your area in the morning comparison](gp-morning-calls.csv) · [Check the calculation](#reproduce-the-morning-comparison)

For a local check, compare the same half-hour blocks over several Mondays, then repeat for the other weekdays. Separate voicemail and repeat attempts before using the [staffing calculator](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#peak-cover). NHS missed calls include voicemail. Phone systems can count several attempts by one caller. The figures cannot tell us whether anyone changed shifts or how many callers needed help.

### Would last month’s figures tell you where to check first?

If you only checked practices that missed more calls in the quieter window in September, you would have found **869 of the 1,367** with that pattern in October. You would have overlooked **498**. Recheck the quieter part of the morning even if it looked fine last month.

| What happened after 10 am in September? | Practices | Fewer incoming calls and more missed calls after 10 am in October | Share of that September group |
| --- | ---: | ---: | ---: |
| Fewer incoming, more missed | 1,344 | 869 | 64.7% |
| Fewer incoming, same or fewer missed | 1,893 | 358 | 18.9% |
| Same or more incoming | 1,755 | 140 | 8.0% |

The earlier 30.0% figure starts with the 2,900 practices that had quieter late mornings **in both months**. This table starts in September and follows every group into October, including practices where calls picked up. We compared weekday totals within each month. A practice could follow the pattern overall even if some days went the other way.

Could one extra missed call explain the result? We repeated the check requiring at least ten additional missed calls in the quieter window each month. Of the 1,012 practices meeting that definition in September, 648 (64.0%) did so again in October. Ten is a sensitivity check, not a staffing standard.

[Download both comparisons](gp-morning-repeat.csv) · [Reproduce the figures](#reproduce-the-morning-comparison)

## Compare your ICB with the other 35 areas

[View the chart and all 36 areas](gp-missed-call-rates.ipynb) · [Open the notebook in Google Colab](https://colab.research.google.com/github/emblelabs/gp-missed-calls/blob/main/gp-missed-call-rates.ipynb)

The share of inbound calls missed fell by 1.97 percentage points in Birmingham and Solihull and 1.96 points in Somerset. These were the two largest drops in the sample. At practice level the picture differed. The missed-call rate rose at 64 of 138 practices in Birmingham and Solihull (46.4%) and at 15 of 50 in Somerset (30.0%).

Across England, 22 of the 36 areas had rises at two in five or more matched practices. To check your area, find its code in section 5 of the notebook and enter it in section 3. The saved outputs are readable without running the code. The comparison uses only the 44-row aggregate file.

## Quick check

Run `python3 verify.py` with Python 3.9 or later to reconcile the supplied CSV without connecting to the internet. For the original spreadsheets and full rebuild see the steps below.

## Read the figures

Start with the [two-page brief](emble-labs-gp-missed-calls.pdf). The [CSV](gp-missed-calls.csv) reports England, seven NHS regions and 36 ICBs. Select one level at a time. The levels cover the same practices.

* The first three columns give the level, code and area name. ENG identifies the study's combined sample. The other codes come from NHS England.
* Practices are matched by code. The sep and oct columns report inbound and missed calls at all hours. Each rate is 100 times the area's missed calls divided by its inbound calls. Area changes use the unrounded rates. The median practice change gives each practice equal weight. Both changes are in percentage points.
* The rate_up, rate_down and rate_equal columns count practices by direction of change, comparing integer cross-products to avoid rounding. Count_down is the number reporting fewer missed calls. The final two columns count practices whose raw count moved in the opposite direction from their rate.
* Across the matched cohort, September had 3,689,015 missed calls out of 31,505,346 inbound. October had 3,413,759 out of 30,649,135. Dividing after pooling produces 11.71% and 11.14% respectively.

## When fewer missed calls mean a higher missed-call rate

In **476 of 4,992 practices (9.5%)**, the count and rate moved in opposite directions between September and October. At 315 practices, missed calls fell in number but rose as a share of incoming calls. At 161 practices, the count rose and the share fell. All 36 ICB areas included at least one practice in the first group.

To check this with the [aggregate CSV](gp-missed-calls.csv), run the following from the repository folder. The two groups cannot overlap. Summing just the ICB rows avoids counting the same practices again in the England and regional totals.

```python
import csv

with open("gp-missed-calls.csv", encoding="utf-8", newline="") as source:
    areas = [row for row in csv.DictReader(source) if row["level"] == "ICB"]

fewer = [int(row["count_down_rate_up"]) for row in areas]
more = [int(row["count_up_rate_down"]) for row in areas]
total = sum(int(row["practices"]) for row in areas)
print(sum(fewer), sum(more), total)            # 315 161 4992
print(f"{(sum(fewer) + sum(more)) / total:.1%}")  # 9.5%
print(sum(n > 0 for n in fewer), len(areas))  # 36 36
```

**What would this look like on a reception desk?** Try two fictional half-hours in the [missed-call calculator](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#call-window).

| Half-hour | Incoming attempts | Hung up in queue | Rang out | Combined share |
| --- | ---: | ---: | ---: | ---: |
| Before | 40 | 6 | 3 | 9 of 40 (22.5%) |
| After | 32 | 5 | 3 | 8 of 32 (25.0%) |

The second shift had one fewer hang-up. The incoming total fell faster, so the share rose by 2.5 percentage points. This local measure excludes voicemail from the numerator. NHS England includes it in the monthly measure above. For a staffing decision, [check the busiest half-hour](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#peak-cover) using local totals and repeat attempts. The monthly figures alone cannot tell you how many people needed a callback.

## How to reproduce it

Download the four spreadsheets linked in FILES near the start of [reproduce.py](reproduce.py). Use the exact local filenames shown there. The script checks SHA-256 digests and reads the spreadsheets locally. It uses Python 3.13 and openpyxl 3.1.5. Run with assertions enabled.

    python3 -m venv .venv
    .venv/bin/python -m pip install openpyxl==3.1.5
    .venv/bin/python reproduce.py /path/to/downloads --output check.csv
    diff gp-missed-calls.csv check.csv

The participation workbook, Table 1, identifies practices whose data were included and could be attributed to a single practice. The summary workbook, Table 3, supplies the underlying counts. National totals reconcile to Table 1 before exclusions. The script removes unassigned shared accounts and checks practice identifiers against participation. There were 5,001 individually reported practices in September and 5,004 in October. Of these, 4,992 matched in both periods with unchanged ICB and region codes. Output is aggregate only.

## Reproduce the morning comparison

This [Emble Labs follow-up](https://github.com/emblelabs/gp-missed-calls/blob/main/gp-morning-calls.csv) uses NHS England’s *Cloud Based Telephony By Day and Time* files. It is separate from the archived version 1 dataset. [The script](morning_calls.py) checks both ZIPs against pinned SHA-256 hashes and national totals. It matches the practice, ICB and region codes across months, excluding unassigned accounts, and checks the practice count and all-hours call totals against every row of the original CSV.

For each practice and month, sum Monday–Friday inbound calls (CBT001) and missed calls (CBT004) separately for 08:00–09:59 and 10:00–11:59. The `fewer_inbound` columns require positive inbound counts in both windows and a strict drop after 10. The `fewer_inbound_more_missed` columns also require a strict rise in the **number** missed. The `both_` columns count practices meeting the same test in September and October. Each practice counts once per row. Divide the last column by the preceding one for the repeated share. Small groups can vary considerably.

Run with Python 3.9 or later, using only the standard library.

```sh
python3 morning_calls.py             # Check the supplied aggregate table offline
python3 morning_calls.py --download  # Rebuild in memory and compare every row
```

Alternatively save the [September ZIP](https://files.digital.nhs.uk/7E/33E844/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20September%202026.zip) and [October ZIP](https://files.digital.nhs.uk/17/305ED1/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20October%202026.zip) as `september.zip` and `october.zip`. Run `python3 morning_calls.py --directory /path/to/downloads`. Add `--output check.csv` to write a fresh aggregate file instead of comparing it. See the [NHS definitions and reporting limitations](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information).

For the [month-to-month comparison](gp-morning-repeat.csv), run `python3 repeat_mornings.py` to download and verify both source files, or `python3 repeat_mornings.py --directory PATH` with the same two ZIPs. Add `--print-table` to print the rebuilt CSV. The two sets of three rows use different thresholds on the same practices. Do not add them together.

The script matches the practice, ICB and region codes. All matched practices had positive inbound totals for both windows in both months. We count missing missed-call entries as zero. Ten practices lacked that measure in at least one window. Dropping all ten leaves 869 repeats out of 1,343 September cases (64.7%) and the same 498 October cases that September would have missed. See [NHS England’s data quality notes](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) on time buckets, differences between suppliers and why call outcomes may not sum to incoming calls. These exploratory comparisons are separate from the archived version 1 files.

A question for the next [scheduled data release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice) is whether two months tell us more than one. Compare the November recurrence rate in the 869 practices with the pattern in both months against the 498 where we saw it only in October. Report how many from each group remain identifiable, exclude missing practices from the denominator and check how many new cases neither group captures. There are no November results in this table.

## What the figures cannot show

Missed calls include voicemails. Call attempts can repeat. The data cannot identify unique callers, unmet demand, clinical outcomes, or whether a callback was needed. Check a local phone system's definitions before comparing it. The sample excludes practices with shared accounts and others with incomplete participation. Two months cannot isolate the impact of staffing, technology, changing demand or reporting. Differences in individual behaviour and volume weights can coexist with an improvement in every area's aggregate.

## Sources and credit

Contains information from NHS England, licenced under the current version of the Open Government Licence. See [September 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/september-2026), [October 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026), the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) and [NHS England terms](https://digital.nhs.uk/about-nhs-digital/terms-and-conditions). Retain this source credit and licence link. NHS England has not endorsed this analysis. No additional rights in Emble Labs branding are granted here.

Suggested citation — Emble Labs (13 December 2026), GP missed calls in England, September and October 2026, matched practice analysis, version 1. The [related tool](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral) covers the fuller October dataset, including records outside this matched cohort. Its figures answer a different question.
