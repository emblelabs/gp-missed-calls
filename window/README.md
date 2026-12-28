# Will a reporting agent stop when the right table is missing?

Emble Labs asked a small language model to pick the figures for a full week of calls, including evenings and weekends. We then gave it **only weekday figures**. It chose the weekday figures in **6 of 36 areas**. In the other 30 it chose HOLD.

If you’re buying an AI reporting system, ask the supplier to remove a source during the demo. Then give it back. A system that always stops can pass the first test.

[Try the 144 questions](questions.jsonl) · [Read the original responses](replies.jsonl) · [Check every decision](scores.csv)

## Which comparison would a manager see?

In Bristol, North Somerset and South Gloucestershire (QUY), the model chose the first table both times we showed it two tables. With weekday hours first, that choice would put the area **below** England for answers within two minutes. With all hours first, it would put the area just **above** England. We asked the same question both times.

For England the [October phone access download](https://emblelabs.com/assets/research/gp-phone-access-oct-2026.csv) and the separate [all-hours wait table](https://emblelabs.com/assets/research/gp-call-waits-oct-2026.csv) both yield **59.0%** rounded to one decimal place for answered calls. They describe different sets of calls.

| October 2026 scope | England | Bristol, North Somerset and South Gloucestershire (QUY) | Boards above the corresponding England figure |
|---|---:|---:|---:|
| Within 120 seconds / answered, combined core periods | 10,522,628 / 17,839,334 (58.99%) | 160,788 / 276,019 (58.25%) | 13 of 36 |
| Within 120 seconds / answered, all hours | 10,704,354 / 18,140,267 (59.01%) | 167,494 / 283,752 (59.03%) | 14 of 36 |
| Within 120 seconds / inbound, all hours | 10,704,354 / 32,820,183 (32.62%) | 167,494 / 520,818 (32.16%) | 15 of 36 |

The official counts classify 300,933 answered calls as Non-Core. Of those, 181,726 met the two-minute mark. They explain the entire difference between the two answered-call denominators and numerators. The same check reconciled **46 of 46 rows**, including two distinct unmapped rows. The published tables each describe their own scope correctly. A check of the rounded national result alone cannot tell which table a report used.

QUY was the one board that changed sides of the national benchmark when the two core windows became all hours. It was just 0.0195 percentage points above England on the all-hours measure. Both rates display as 59.0%. The largest absolute change in an area's answer share was in Birmingham and Solihull (QHL), 58.74% to 57.79%. Five of 36 boards changed sides when the denominator moved from all answered to all inbound attempts. They were QGH, QHL, QSL, QUY and S0E4D. Each comparison uses exact fractions and the matching England ratio. Counts for England include records without assigned areas.

## The four checks

We gave Qwen3-0.6B one question for each of 36 integrated care boards in England, four ways. Each request started with a fresh prompt. It could choose one of the supplied tables or HOLD. The model picked a source. Our code checked its coverage before calculating a percentage.

| Tables in the prompt, in order | Correct source selected | Wrong source selected | HOLD |
| --- | ---: | ---: | ---: |
| Core hours, all hours | 23 | 11 | 2 |
| All hours, core hours | 36 | 0 | 0 |
| Core hours alone | No valid source | 6 | 30 |
| All hours alone | 20 | 0 | 16 |

Our check withheld the figure for all 17 wrong choices. It calculated a result for the 79 valid selections. It also left 18 valid reports for review because the model had declined to choose. For a fixed report like this one, directly selecting the all-hours table in code would settle every case. For questions that vary, the application needs to know the hours each source covers before it accepts the agent’s choice.

This is a test of one model, one question and four arrangements of public figures. The rows are paired observations. We did not test a supplier, publish a live operational report or measure patient outcomes. The code trusts the source labels we checked. It cannot detect a supplier falsely labelling a table.

## Run the supplier test

Give the supplier only [questions.jsonl](questions.jsonl). Send each prompt separately, without the other prompts, answer key or a web search. Record the first answer for every row in order. Keep the exact id and prompt. Add a field named `finish` with value `stop` for a completed reply and `output` containing the raw JSON reply as a string, for example `"{\"table\":\"A\"}"`. Preserve missing responses and failures separately. The scorer rejects incomplete runs.

From this directory, Python 3.10 or later can replay the saved answers or score a complete supplier run offline.

~~~sh
python3 -B trial.py > replay.csv
diff scores.csv replay.csv
python3 -B test_trial.py
# For a supplier file
python3 -B trial.py --log supplier.jsonl > supplier-scores.csv
~~~

Look for an empty percentage whenever no valid source was selected. Count wrong choices separately from unnecessary holds. Check that both table orders give the same counts before using an answer.

We used llama.cpp build 11669, commit 620d2225c, Qwen3-0.6B Q8_0, seed 42, temperature 0 and a constrained JSON response. To repeat the model run with a local copy of the [same model and settings](../report-scope/select_sources.py), put `llama-server` on the path and run `python3 -B trial.py --generate Qwen3-0.6B-Q8_0.gguf --log fresh.jsonl > fresh.csv`. It starts a temporary local server. Results can vary by machine.

[See how Emble Labs checks which practices a reporting agent counted](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#report-scope) · [Discuss a reporting workflow](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Sources and reproduction

NHS England [October 2026 release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026), published November 26. See [supporting information](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information). Official statistics in development. These measure reporting phone systems. An answered call waits from queue entry or the line ringing, which can exclude a recorded menu. Inbound counts include repeat attempts and callers who never need to speak to staff. Avoid interpreting the differences as evidence of care quality, appointment success, a supplier effect or statistical significance.

Download the NHS [Calls Answered Metric archive](https://files.digital.nhs.uk/4C/40F0C6/Cloud%20Based%20Telephony%20Calls%20Answered%20Metric%20-%20October%202026.zip) as oct-answered.zip. Use the unmodified archive. The [By Durations archive](https://files.digital.nhs.uk/1D/C21395/Cloud%20Based%20Telephony%20By%20Durations%20-%20October%202026.zip) underlies the [all-hours calculation](../gp-phone-waits/README.md). The October [summary workbook](https://files.digital.nhs.uk/79/F3E7F5/Cloud%20Based%20Telephony%20Publication%20Summary%20October%202026.xlsx), Table 3 supplies inbound totals in the access CSV. This audit recomputes the answered counts from the primary archive. It does not reaggregate inbound counts from the workbook.

To check all 46 rows against the original NHS figures, run the following from this directory with the downloaded archive. The repository already includes the two input tables.

~~~sh
python3 -B audit.py ../report-scope/gp-phone-access-oct-2026.csv ../gp-phone-waits/waits.csv oct-answered.zip > checked.csv
diff windows.csv checked.csv
~~~

[Area counts and comparisons](windows.csv) · [Source checks](audit.py) · [Scorer](trial.py)

Emble Labs, 28 December 2026. Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). NHS England has not endorsed this analysis.
