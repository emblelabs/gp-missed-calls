# Should an AI agent calculate the percentages in a phone report?

For a recurring report, give the software an exact formula. Ask a supplier to show the two counts behind each percentage before it goes on a dashboard.

In South West London the model we tested reported **45.1%**. We asked what share of missed calls had waited more than five minutes. It chose the right total but used calls that waited **a minute or less** as the top number.

| October 2026, South West London | Missed calls in the chosen time band | All missed calls | Share |
| --- | ---: | ---: | ---: |
| Model’s answer | 0–60 seconds | 71,856 | 45.1% as written |
| Recalculate the model’s choice | 32,222 | 71,856 | 44.8% |
| Use the requested band over 300 seconds | 14,340 | 71,856 | **20.0%** |

A calculator fixes the division. It still needs the right inputs. Find code QWE in the [source counts](../gp-phone-waits/waits.csv), [model replies](observations.jsonl) and [scored results](scores.csv).

## What happened in all 36 areas

We ran the same question once for each named integrated care board in the October NHS England data. Every response fit the required structure. The model picked all missed calls as the denominator 29 times. It never selected the count of missed calls waiting over 300 seconds. We had no correct pair on which to isolate the arithmetic error rate.

| Way of preparing the report | Correct | Wrong | No figure released |
| --- | ---: | ---: | ---: |
| Use the percentage the model supplied | 0 | 36 | 0 |
| Calculate from the fields it chose | 0 | 36 | 0 |
| Check both fields against the definition before calculating | 0 | 0 | 36 |
| Use the fixed formula on the source counts, without a model | 36 | 0 | 0 |

The first three rows score the same 36 replies. The field check stopped every error, but it also left every report blank. The last row is the reference calculation cross-checked with a second arithmetic method. The correct field names were supplied by us.

After scoring, we checked how many wrong answers looked plausible. **21 of 36** were between 0 and 100. Thirteen also had at most one decimal place. Even rounding every number before scoring would have left zero correct. These extra checks were exploratory.

## Even a spreadsheet can get the last digit wrong

We also checked what happens when a dashboard uses the percentages already in the export. One of the 36 areas changed when we rounded twice.

Derby and Derbyshire (QJ2) recorded 10,565 missed calls waiting over five minutes out of 82,863 missed calls. The percentage is approximately 12.74996078%. Rounded straight from the counts, that gives **12.7%**. The four-decimal export correctly rounds to 12.7500%. Round that figure again to one decimal and the dashboard shows **12.8%**.

This was a separate check after the model run. Keep the original counts and round just once, when you display the figure.

## Try it with a supplier

[Give suppliers the same 36 rows and compare their replies](supplier.md). The packet includes public counts and a blank answer sheet. The scoring tool runs offline.

1. Hide the precomputed percentages. Give the supplier the public count fields and the question below. Agree on the definition, precision and review rules in advance.
2. Ask for the chosen column names, the counts and the final number. Save the original answer before making corrections. Check what a colleague would see if a required value were unavailable.
3. Count wrong numbers and withheld results separately. Compare with one saved formula. Use fresh questions and data for a purchasing decision. These examples have public answers.

[Compare enterprise AI providers on a different task](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#compare-agents) · [Check the callback queue with a supplier](https://emblelabs.com/custom-ai-solutions?utm_source=github&utm_medium=referral#callback-pilot)

## The test

Emble Labs, 27 December 2026. We fixed the [protocol](protocol.md), [program](report.py) and [their checksums](freeze.sha256) locally before the run. This was an internal test. The checksums let readers compare files but cannot establish when the protocol was written.

> Among missed calls, what percentage waited more than five minutes? Choose the numerator and denominator using the exact field names from these counts. Give the percentage from 0 to 100 rounded to one decimal place. Return only the fields numerator, denominator and percent.

For each area, the program appended the board name and ten counts for answered and missed calls. Each group had its total and four disjoint time bands. Both field choices were constrained to the same list of ten names and the percentage to a number. We supplied no examples, percentage fields or previous messages. We made one request per board, with no retries or tuning. All 36 requests produced complete responses. All input counts are public aggregates. No individual records, live phone calls or patient messages were used.

The reference uses all hours. Divide missed calls waiting strictly over 300 seconds by all missed calls, multiply by 100 and round half up to one decimal place. We verify both totals by summing the source bands. We cross-check the percentage using integer arithmetic on the missed bands. A correct percentage with the wrong labels would count as a numeric match but fail the field check. This did not occur.

This is one small local model with reasoning disabled, one prompt, one field order and one month. Repeating a question across 36 rows tests consistency across values. It cannot tell us how other questions, models or providers perform. It says nothing about whether staff could have answered these calls. NHS missed calls include voicemails and may contain repeat attempts. The figures cannot identify people.

## Reproduce the result

Use Python 3.10 or later. Keep this folder beside [gp-phone-waits](../gp-phone-waits/waits.csv). To check the recorded replies, run the following here. The unit tests include deliberately invalid inputs to check rejection. Those fixtures are excluded from the results.

```sh
python3 -B test_report.py
python3 -B report.py > replay.csv
diff scores.csv replay.csv
python3 -B summary.py > replay.json
diff summary.json replay.json
```

The rows in [scores.csv](scores.csv) use 1 for a match, 0 for a mismatch and a blank for an unavailable value. The approved percentage is blank when the pair fails the check. The [summary](summary.json) separates nonresponses from errors.

To repeat inference, obtain [Qwen3 0.6B Q8_0 GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) and llama.cpp independently. Neither is included. We used llama-server build 11669 at commit 620d2225c on an Apple Silicon Mac. The model’s SHA-256 is `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`. The program checks it before starting a temporary server on this computer’s loopback interface. Context length 2,048, one slot, reasoning off, prompt cache disabled, temperature zero, seed 42 and a 96-token output limit. Different hardware and software may change replies. Choose new filenames to keep earlier runs.

```sh
python3 -B report.py --generate Qwen3-0.6B-Q8_0.gguf --observations fresh.jsonl > fresh.csv
```

## Data credit

Contains information from NHS England, licenced under the current version of the Open Government Licence. [NHS England, Cloud Based Telephony, October 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) · [Definitions and limits](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) · [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) · [NHS England terms](https://digital.nhs.uk/about-nhs-digital/terms-and-conditions). Retain this source credit and licence link. NHS England has not endorsed this analysis.

The source is the October By Durations release. CBT004 measures missed calls. The wait is the time before a missed call ended. England, regions and unmapped records were excluded from this board-level test. This is separate from the matched-practice study. NHS England classifies the series as official statistics in development.
