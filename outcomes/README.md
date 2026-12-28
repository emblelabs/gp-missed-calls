# The GP missed-call rate fell. Did staff answer a larger share of calls?

**At 776 of 2,974 practices with a lower missed-call rate, the share answered also fell.** That’s 26.1%. At the other 2,198 practices the share answered rose.

Emble Labs compared September and October 2026 for 4,992 GP practices in England. We counted each practice once. Both percentages use all inbound call attempts as the denominator.

[Download the figures for England, seven regions and 36 integrated care boards](areas.csv) · [Check the calculation](build.py)

## What changed in Cheshire and Merseyside?

The 226 matched practices recorded 8,268 fewer missed calls in October. They also recorded 8,294 fewer answered calls. The share of calls ending in the phone menu rose.

| Outcome | September, 1,302,905 inbound | October, 1,298,290 inbound |
| --- | ---: | ---: |
| Missed, including voicemail | 135,599 (10.41%) | 127,331 (9.81%) |
| Answered | 743,342 (57.05%) | 735,048 (56.62%) |
| Ended in the phone menu (IVR) | 316,824 (24.32%) | 330,330 (25.44%) |
| Virtual callback requested | 107,256 (8.23%) | 105,698 (8.14%) |

These are pooled call counts for the area. Looking at each practice separately, 133 of the 226 had a lower missed-call rate. Of those 133, **58** also had a lower answered share.

A caller who hangs up after hearing opening hours and someone who gives up during the menu can land in the same row. The published counts cannot tell us which happened. Some systems record more or fewer outcomes than inbound calls, so the percentages can sum to more or less than 100%.

## What to ask a phone supplier

If a supplier shows you fewer missed calls, ask for all four rows for the same hours, before and after the change. Did more calls reach staff? What happened in the menu? Take a callback request and check whether someone actually reached the caller.

The [Care Quality Commission’s report on Rosewood Medical Centre](https://www.cqc.org.uk/location/1-547942558/reports/AP20544/overall/responsive) describes how a practice reviewed demand, abandoned calls, queue times and callbacks together. Its local measures have their own definitions.

[Try the phone coverage example](https://emblelabs.com/clinic-phone-agent?utm_source=github&utm_medium=referral#gp-call-handling) · [Review your phone report with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## How robust is the comparison?

* **Where did the shares rise?** Of the 776 practices where both shares fell, 730 had a larger share ending in the menu and 401 had a larger share requesting a callback. These groups overlap at 355 practices. The records do not follow individual callers between months.
* **What if we exclude reports that do not add up?** At 4,871 practices the four outcomes added up to inbound calls in both months. Among the 2,906 with a lower missed share, 759 (26.1%) also had a lower answered share. Matching totals cannot rule out offsetting errors.
* **What if we ignore small changes?** Of 1,672 practices where the missed share fell at least one percentage point, 169 (10.1%) also saw the answered share fall by at least one point. This separate check uses the full matched sample. One point is a sensitivity check, not a service standard.

These figures describe two months of call attempts. Callers can ring repeatedly. The figures cannot establish patient access, savings, or the effect of a staffing or phone system change.

## Reproduce the numbers

Use the four public spreadsheets linked in [the original source list](../reproduce.py) with the same filenames and [Python environment](../README.md#how-to-reproduce-it). From the repository root run:

```sh
python3 -B outcomes/build.py /path/to/downloads --check
python3 -B -m unittest discover -s outcomes -p 'test_outcomes.py'
```

The first command checks file versions, reads the spreadsheets locally and compares every byte with [areas.csv](areas.csv). Omit `--check` to regenerate the CSV. The second command tests the calculation without the workbooks. Neither uses the network.

We check the five totals in each month’s summary Table 3 against Table 1 before dropping unassigned rows. We check the individually attributed practices against participation Table 1 and match by practice, board and region code. We compare the resulting area counts, inbound calls, missed calls and practices with a lower missed rate against the [original matched study](../gp-missed-calls.csv). Each geographic level describes the same calls. Read one level at a time.

The `sep_` and `oct_` columns give attempts. The other numeric columns count practices. We compare exact shares before rounding. `answered_up`, `answered_equal` and `both_down` split the `missed_down` group. `ivr_up`, `requested_up` and their intersection `both_up` describe the `both_down` group. The `reconciled_` and `_1pp` columns implement the two additional checks above.

## Sources

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [September 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/september-2026) · [October 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) · [Definitions and quality notes](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information). NHS England has not endorsed this analysis.
