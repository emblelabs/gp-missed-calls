# GP missed calls in England, September and October 2026

**How often does an improving area average hide a rise at an individual practice?** In the matched sample, all 36 integrated care board (ICB) areas had lower missed-call rates in October, but 2,018 of 4,992 practices (40.4%) had higher rates. In 315 practices the count fell while the rate rose. This can happen when inbound volume falls faster than missed calls.

[Cite the dataset](https://doi.org/10.5281/zenodo.25172837) · [Emble Labs study](https://emblelabs.com/tools/gp-phone-access#missed-calls-study) · [Kaggle data and code](https://www.kaggle.com/datasets/emblelabs/gp-missed-calls-in-england-sep-to-oct-2026)

## Quick check

Run `python3 verify.py` with Python 3.9 or later to reconcile the supplied CSV without connecting to the internet. For the original spreadsheets and full rebuild see the steps below.

## Read the figures

Start with the [two-page brief](emble-labs-gp-missed-calls.pdf). The [CSV](gp-missed-calls.csv) reports England, seven NHS regions and 36 ICBs. Select one level at a time. The levels cover the same practices.

* The first three columns give the level, code and area name. ENG identifies the study's combined sample. The other codes come from NHS England.
* Practices are matched by code. The sep and oct columns report inbound and missed calls at all hours. Each rate is 100 times the area's missed calls divided by its inbound calls. Area changes use the unrounded rates. The median practice change gives each practice equal weight. Both changes are in percentage points.
* The rate_up, rate_down and rate_equal columns count practices by direction of change, comparing integer cross-products to avoid rounding. Count_down is the number reporting fewer missed calls. The final two columns count practices whose raw count moved in the opposite direction from their rate.
* Across the matched cohort, September had 3,689,015 missed calls out of 31,505,346 inbound. October had 3,413,759 out of 30,649,135. Dividing after pooling produces 11.71% and 11.14% respectively.

## How to reproduce it

Download the four spreadsheets linked in FILES near the start of [reproduce.py](reproduce.py). Use the exact local filenames shown there. The script checks SHA-256 digests and reads the spreadsheets locally. It uses Python 3.13 and openpyxl 3.1.5. Run with assertions enabled.

    python3 -m venv .venv
    .venv/bin/python -m pip install openpyxl==3.1.5
    .venv/bin/python reproduce.py /path/to/downloads --output check.csv
    diff gp-missed-calls.csv check.csv

The participation workbook, Table 1, identifies practices whose data were included and could be attributed to a single practice. The summary workbook, Table 3, supplies the underlying counts. National totals reconcile to Table 1 before exclusions. The script removes unassigned shared accounts and checks practice identifiers against participation. There were 5,001 individually reported practices in September and 5,004 in October. Of these, 4,992 matched in both periods with unchanged ICB and region codes. Output is aggregate only.

## What the figures cannot show

Missed calls include voicemails. Call attempts can repeat. The data cannot identify unique callers, unmet demand, clinical outcomes, or whether a callback was needed. Check a local phone system's definitions before comparing it. The sample excludes practices with shared accounts and others with incomplete participation. Two months cannot isolate the impact of staffing, technology, changing demand or reporting. Differences in individual behaviour and volume weights can coexist with an improvement in every area's aggregate.

## Sources and credit

Contains information from NHS England, licenced under the current version of the Open Government Licence. See [September 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/september-2026), [October 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026), the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) and [NHS England terms](https://digital.nhs.uk/about-nhs-digital/terms-and-conditions). Retain this source credit and licence link. NHS England has not endorsed this analysis. No additional rights in Emble Labs branding are granted here.

Suggested citation — Emble Labs (13 December 2026), GP missed calls in England, September and October 2026, matched practice analysis, version 1. The [related tool](https://emblelabs.com/tools/gp-phone-access) covers the fuller October dataset, including records outside this matched cohort. Its figures answer a different question.
