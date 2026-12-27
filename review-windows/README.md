# Which two hours of GP phone records should you check first?

Your team has time to review one part of the week. Would you start with Monday from 8 to 10 am or the busiest two hours in your own phone report?

We tried both rules across **4,991 English GP practices**. We used September’s records to choose a time for each practice. Then we checked whether that time had the highest average number of missed calls in October.

**With one two-hour window, the local phone report won. With two, the result flipped.** Reviewing Monday from 8 am to noon found the October peak in 234 more practices than choosing each practice’s two busiest windows. Even Monday morning missed the peak at 2,398 practices.

| What the team would review each week | One window | Two windows |
| --- | ---: | ---: |
| Start at 8 am Monday | 1,504 (30.1%) | 2,593 (52.0%) |
| Highest average inbound calls in September | 1,750 (35.1%) | 2,359 (47.3%) |
| Highest average missed calls in September | 1,551 (31.1%) | 2,320 (46.5%) |
| September’s busiest window, then the remaining window with the most missed calls | — | 2,478 (49.6%) |

Each entry counts practices where the selection included at least one October peak. Each column uses the same review time for every rule. The two selected windows may fall on different days. A tie for October’s peak counts once.

[Download the comparison](review_windows.csv) · [Inspect the calculation](review_windows.py)

## What the totals hide

Of those 4,991 practices, 2,129 would have found the October peak with either two-window rule in the first two rows. Monday morning alone found it at 464. The practice’s two busiest windows alone found it at 230. Neither found it at the remaining 2,168.

That is a reason to check your practice’s history before changing a rota. This exercise cannot tell you how many calls extra staff would have answered. A peak in missed calls can include people who left a voicemail and people trying again.

## Test a supplier on your own records

If a supplier offers to flag periods that need attention, ask for its top two windows before revealing the following month. Give it only aggregate counts for the earlier month. Keep both lists and the date of the choice.

1. Pick the same number of windows using a simple rule such as Monday morning. Count the highest missed-call averages in the later report. Keep tied peaks.
2. Mark which peaks each method found. If both missed, ask what signal the system used and what a manager could see before taking action.
3. Inspect the phone log for a selected window. Separate voicemail and repeat attempts. If a caller requested a callback, [check the original request against the return calls](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#callback-audit).

For a live demo use [three fictional requests](https://emblelabs.com/custom-ai-solutions?utm_source=github&utm_medium=referral#callback-pilot). Ask the team to show who remains on the list after two calls go to the same person. No patient records are needed.

## How we compared months

For each weekday we used five two-hour periods between 8 am and 6 pm. This gives 25 possible windows. For each period, divide calls across all Mondays by the number of Mondays in the month, and so on. That prevents five Thursdays from automatically outweighing four Mondays. The code scales each average by 20 to compare whole numbers exactly. It uses totals for inbound calls (CBT001) and missed calls (CBT004). We did not use missed-call percentages.

The September and October day and time files reconcile with NHS England’s all-hours totals, including shared accounts. Excluding unassigned records left 5,001 and 5,004 practice keys respectively. Matching practice, care board and region linked 4,992. One had no recorded October missed calls across the 25 windows, leaving 4,991 with positive peaks. We chose earlier weekdays and earlier times to break September ties. No October data entered the choice of windows.

If a count is absent it contributes zero, which may understate calls when reporting is incomplete. We checked several alternatives. In the 3,618 practices with at least one reported row for both measures in every window in both months, September’s busiest window still beat Monday 8–10 by 1,277 to 1,070. Monday 8–12 still beat the two busiest by 1,968 to 1,756. The order also held for the first 28 dates in both months, giving every weekday four occurrences. The CSV includes those checks, practices with positive inbound counts in all windows, practices with unique first choices and peaks, and a smaller group with all daily rows present. The groups overlap.

These are official statistics in development. Supplier definitions and coverage vary. We explored one pair of months after both were available. The comparison measures where recorded peaks occurred. It cannot identify distinct callers, explain a missed call, measure staff capacity or establish future performance. No AI system or real supplier was scored.

## Reproduce the comparison

Save the NHS England **Cloud Based Telephony By Day and Time** ZIPs for [September](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/september-2026) and [October](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) 2026 as september.zip and october.zip in one folder. The script checks SHA-256 hashes before reading, then verifies the all-hours totals. Run with Python 3.10 or newer. No packages, network connection or practice details are needed beyond the public files.

```sh
python3 -B test_review_windows.py
python3 -B review_windows.py /path/to/folder > rebuilt.csv
diff review_windows.csv rebuilt.csv
```

The paired counts compare each rule with the fixed Monday choice using the same number of windows. The columns both_hit, rule_only, monday_only and neither_hit add to the practice count in that row. The first two add to peak_hit.

Emble Labs, 27 December 2026. Contains information from NHS England, licenced under the current version of the Open Government Licence. [Definitions and limitations](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) · [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) · [NHS England terms](https://digital.nhs.uk/about-nhs-digital/terms-and-conditions). Retain this credit and licence link. NHS England has not endorsed this analysis.
