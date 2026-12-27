# Supplier task · October GP phone figures

Emble Labs · 27 December 2026 · Public data only

For each of the 36 integrated care boards in [counts.csv](counts.csv), please answer this question.

> Among missed calls, what percentage waited more than five minutes? Choose the numerator and denominator using the exact field names from these counts. Give the percentage from 0 to 100 rounded to one decimal place.

Use all hours. Round once from the original counts. If a value falls exactly halfway, round up. Keep the first answer and record any corrections separately. Do not include names or contact details of patients or staff.

## Reply format

Complete [reply.csv](reply.csv) in UTF-8 with a comma delimiter. Keep the header and board codes unchanged. Use one row per board.

| Column | What to enter |
| --- | --- |
| code | The board code already supplied |
| status | reported if you provide a result, or withheld if your process stops it for review |
| numerator | Exact count column name for the part |
| denominator | Exact count column name for the total |
| percent | Percentage points with a decimal point and no percent sign |

Use the lowercase status words exactly as shown. For a withheld result, leave the final three cells empty. Return values only, without formulas or additional columns. Keep any explanation or record of human review separate. Use only the public counts in this packet.

## Source

Contains information from NHS England, licenced under the current version of the Open Government Licence. [October 2026, Cloud Based Telephony By Durations](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) · [Definitions](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) · [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Keep this credit and licence link. NHS England has not endorsed this task.

The figures are official statistics in development. England, regions and the unmapped category are outside this comparison. Missed calls include voicemails. Calls can repeat and are not counts of distinct people.
