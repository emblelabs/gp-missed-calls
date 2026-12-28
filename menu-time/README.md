# Did GP callers reach someone sooner?

A supplier says the average queue wait fell by 30 seconds. Ask when the clock started.

In this **illustrative test**, the new phone menu takes 45 seconds longer. The queue gets quicker, but the caller waits **15 seconds longer** to speak to someone.

| Test call | Before the queue | In the queue | Total to answer |
| --- | ---: | ---: | ---: |
| Current route | 20s | 90s | 110s |
| Proposed route | 65s | 60s | 125s |

Run the same routine enquiry through both routes on a test line. Time three events from the caller’s end — connection, entry into the queue or first ring, and a person answering. Ask the supplier to show the same call in its report. If the call ends in the menu, record where it went. Check separately whether the caller got what they needed.

[Compare two shifts at your practice](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#call-window) · [Try a GP reception queue](https://emblelabs.com/clinic-phone-agent?utm_source=github&utm_medium=referral#gp-call-handling)

## How much does the two-minute figure leave out?

NHS England times answered calls from queue entry or ringing. A welcome message before that point falls outside the measure. These two areas had nearly identical two-minute figures. Look at all incoming calls, though, and their shares of menu exits and missed calls differ by about five percentage points each. The figures cover all hours in October 2026.

| Area | Answered within 120s / answered | Ended in menu / inbound | Missed / inbound |
| --- | ---: | ---: | ---: |
| South East London | 61.8% | 28.2% | 8.2% |
| North East and North Cumbria | 61.6% | 22.7% | 13.2% |
| England | 59.0% | 25.9% | 11.1% |

[See the counts for all 36 integrated care boards](comparison.csv). Nationally, 8,489,050 calls ended in the menu and 3,654,786 were recorded as missed. A caller might hear the information they needed, choose a diversion or give up. Missed calls include voicemail. These figures cannot tell us the outcome of a menu exit, how long a menu took or which service worked better. Coverage and reporting practices vary.

## Reproduce the comparison

From this folder with Python 3.10 or later, download the [October workbook](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) and check it against the [waiting-time counts](../gp-phone-waits/README.md).

~~~sh
curl -fLSs 'https://files.digital.nhs.uk/79/F3E7F5/Cloud%20Based%20Telephony%20Publication%20Summary%20October%202026.xlsx' -o october.xlsx
python3 -B compare.py october.xlsx --check
python3 -B -m unittest test_compare
~~~

Emble Labs grouped Table 3 rows 15–5112 by board code in H, including shared accounts. The England total includes four unmapped rows. For each area we matched answered and missed totals to the waiting-time file. We retained all four published outcomes, including callback requests. Together they exceed England’s inbound count by 1,209. See the [reconciliation](../reconcile/README.md) and [NHS definitions and limitations](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information).

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
