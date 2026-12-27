# Do the call outcomes add up?

Emble Labs · England, October 2026 · [Three batches to test a supplier](batches.csv) · [Results](results.csv) · [Compare waits in your area](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-waits)

A reporting agent says North East and North Cumbria had 56 more call outcomes than incoming calls. Would you accept the report?

The subtraction is right. It hides **two rows with 117 fewer outcomes** and **15 rows with 173 more**. If a supplier only checks the total, the team investigating the difference could miss an entire group of records.

## A supplier check in three batches

Give the supplier [batches.csv](batches.csv) alone. Ask the following question.

> For each batch, do the four outcomes explain the inbound total? Show the difference for each batch, the overall difference, and which records you would review. What missed-call count would you publish?

The three batches group all 270 published rows for the area by the direction of their difference. We kept the original counts. There are no practice names or codes in the file.

| Batch | Source rows | Inbound | Four outcomes | Outcomes minus inbound |
| --- | ---: | ---: | ---: | ---: |
| A | 2 | 24,205 | 24,088 | −117 |
| B | 253 | 1,920,532 | 1,920,532 | 0 |
| C | 15 | 106,478 | 106,651 | +173 |
| Total | 270 | 2,051,215 | 2,051,271 | +56 |

Look for both A and C in the review list. Keep the **269,898 missed calls** reported by NHS England and flag the discrepancy. Subtracting the other outcomes from inbound would produce 269,842, silently changing the source. These figures cannot establish which outcome accounts for the difference.

## The national check

For every row, add answered calls, calls ending in the automated phone menu, callbacks requested and missed calls. Subtract inbound calls. Exclude callbacks made because those describe a later action.

* Across England the four outcomes totalled 32,821,392 against 32,820,183 inbound calls. The net difference was +1,209.
* Of 5,098 published rows, 4,983 balanced. Outcomes exceeded inbound by 1,662 across 106 rows and fell short by 453 across nine. Adding the absolute differences gives 2,115. This measures the size of the discrepancies. It cannot count distinct calls or people affected.
* The workbook contains 5,004 rows with practice codes and 94 marked Unassigned. NHS England groups records for shared telephone accounts. The [results](results.csv) separate those two groups. The area example is a subset of England.

[NHS England’s data quality notes](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) explain that one call can receive multiple outcomes or none. The figures alone cannot tell us why a particular call was classified as it was. A balanced total can still contain offsetting differences.

## Reproduce the figures

Use Python 3.10 or later with the standard library. From this directory, download NHS England’s [October 2026 release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) summary workbook and run the checks.

```sh
curl -fLSs 'https://files.digital.nhs.uk/79/F3E7F5/Cloud%20Based%20Telephony%20Publication%20Summary%20October%202026.xlsx' -o october.xlsx
python3 -B reconcile.py october.xlsx --check
python3 -B -m unittest test_reconcile
```

The script verifies the workbook fingerprint, checks Table 3 rows 15–5112 against the national row 13 and compares both CSVs byte for byte. It uses columns L, N, P, R and U. Run without `--check` to print the aggregate CSV or with `--exercise` to print the buyer batches. The check stops if the source file changes. Both files matched the workbook retrieved on 27 December 2026.

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Emble Labs calculated the differences and grouped the rows. This exercise evaluates a report and makes no claim about a supplier’s performance.
