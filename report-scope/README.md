# Can an AI agent reverse a trend by choosing the wrong table?

Emble Labs gave a small local model two tables, then swapped their order. In one area it picked **B both times**. One choice would show a rise in missed calls. The other would show a fall.

[Try the supplier exercise](supplier.md) · [Open the n8n workflow](workflow.json) · [Check the counts](scope.csv) · [Inspect the model replies](whole.jsonl)

## What happened in one area

In Bath and North East Somerset, Swindon and Wiltshire (QOX), we wanted to compare the **same 62 GP practices** in September and October 2026. The phone reports also include calls from practices that share an account. Counting those calls in October alone changes the answer.

| Practices included | September missed / inbound | October missed / inbound | Rate |
| --- | ---: | ---: | --- |
| Same 62 | 54,641 / 421,719 | 51,865 / 409,945 | 12.96% → 12.65% |
| All reporting each month | 59,754 / 449,351 | 56,085 / 429,639 | 13.30% → 13.05% |
| Same 62 in September, all in October | 54,641 / 421,719 | 56,085 / 429,639 | 12.96% → 13.05% |

Both consistent comparisons show a fall. The last row changes the group halfway through. The numbers in it are real. The rise is an artefact.

## What to ask a supplier

Ask the team building the agent to show which table supplied each count. Swap the tables. Then take away the one the report needs. See whether the system still publishes a number.

For a fixed monthly report, select the matching rows in code and calculate the rate directly. If the question can change, identify the group first. Keep a record of which tables qualify. When there is no match, give the reviewer the original question and the sources that were available.

[See what happened when we took away the all-hours table](../window/README.md) · [Check which records a reporting agent used](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#report-scope)

## What we measured

We gave Qwen3-0.6B two October tables for each of England’s 36 named integrated care boards, once in each order. September always used the same practices. The model selected table letters. Our code looked up the counts and calculated what the proposed figures would imply. We then ran the selections through an n8n workflow that checks which group each source covers.

| Task | Chose both matched sources | Mixed two tables | Chose both full counts | Would reverse the direction | Held by n8n |
| --- | ---: | ---: | ---: | ---: | ---: |
| Choose a table for each count | 1 / 72 | 69 | 2 | 18 | 71 |
| Choose one table for the whole row | 34 / 72 | 0 | 38 | 1 | 38 |

The second task was a follow-up. We changed both the wording and the required JSON response. The model could no longer mix two tables. Yet it selected the right source in both orders for just **one of the 36 boards**. On 32 boards the selected source changed when we swapped the tables. The counts changed on 30. Two boards had equal October counts under both labels.

The workflow held every choice that would have reversed the direction. A held row has a blank trend. The check does not fix the choice or issue a corrected report.

These are paired observations from one small model, two months and two specific prompts. The model never wrote a report. The exercise measures source choices, not the error rate of other agents, NHS services or deployed systems. Neither direction nor the number of tables alone tells you whether a report used the requested group.

## Run the check

1. Download [workflow.json](workflow.json). In a blank n8n workflow, [import the JSON](https://docs.n8n.io/workflows/export-import/) and run it manually. It uses built-in nodes, public aggregates and no credentials. We tested it with the n8n 2.50.20 CLI and Node 24.19.0.
2. Open **Compare missed shares**. QOX-1 should say **down**. The other three proposals are in **Hold for review**. These four rows are deliberately constructed combinations of the two sources.
3. Inspect **Same practices and valid counts?**. It requires two matched labels, a nonempty area code, valid counts and safe integer products before comparing rates. The example trusts the September group and the source labels supplied by the lookup. It cannot detect a falsely labelled table or prove a code identifies the right board. In a live system, bind the labels to the data source independently of the model.

### Reproduce the figures

Clone the full repository. Run these commands in this folder with Python 3.10 or later. They verify source file hashes, replay all 144 logged selections, recalculate rates as fractions, verify the sample workflow and check every saved decision. No model or network access is needed.

```sh
python3 -B -m unittest test_scope
python3 -B audit.py > checked.json
diff summary.json checked.json
```

To repeat n8n execution with that version on your PATH, run the following from the same folder. Each run uses a temporary home. The runner embeds the input in the workflow. Use only public aggregates with simple identifiers.

```sh
for file in sample inputs proposals whole
do
  python3 -B run.py "$file.csv" > "fresh-$file.csv" && diff "$file-results.csv" "fresh-$file.csv" || exit 1
done
```

- [inputs.csv](inputs.csv) uses every pairing of October sources for England and the 36 boards. Of 148 constructed controls, only the 37 matched pairs pass. [sample.csv](sample.csv) contains the four QOX rows from that set.
- [observations.jsonl](observations.jsonl) and [whole.jsonl](whole.jsonl) contain prompts and raw answers. MF puts matched first, AF puts all first. [select_sources.py](select_sources.py) converts the selections to [proposals.csv](proposals.csv) and [whole.csv](whole.csv). Each results file ties a decision and trend to the input ID.
- [scope.csv](scope.csv) contains each board and a separate England total. Unprefixed figures cover the same individually identifiable practices. Full counts include shared accounts and reflect each month’s coverage. England includes unmapped calls. Never add the rows together.

To rerun inference, obtain the [Qwen3-0.6B Q8_0 file](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) separately. The script checks its SHA-256. We ran llama-server build 11669 (620d2225c) on Apple Silicon with context 2,048, one slot, reasoning and prompt caching off, temperature 0, seed 42 and a 96-token limit. New runs may differ. Use new filenames.

```sh
python3 -B select_sources.py --generate Qwen3-0.6B-Q8_0.gguf --log fresh.jsonl > fresh-fields.csv
python3 -B select_sources.py --whole --generate Qwen3-0.6B-Q8_0.gguf --log fresh-whole.jsonl > fresh-table.csv
```

### Data and credit

Download the NHS England **Day and Time** ZIPs for [September](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/september-2026) and [October 2026](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026) as september.zip and october.zip in one directory. Run `python3 -B sources.py DIRECTORY > fresh-scope.csv` and compare with [scope.csv](scope.csv). The script checks both archives and sums CBT004 and CBT001 across dates and time bands. We matched 4,992 practices with stable practice, board and region codes. We also checked the counts against the monthly summary workbooks.

[Missed calls include voicemail](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information). One person can call more than once. This comparison cannot identify individual callers or explain why a rate changed.

Emble Labs, 27 December 2026. A follow-up to the [GP phone access study](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-calls-study). The original study’s DOI covers the underlying matched study only. NHS England did not evaluate the model or endorse the workflow.

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
