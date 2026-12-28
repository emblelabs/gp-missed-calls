# Can you trace a report back to the rows that produced it?

**593,450 or 600,783 missed calls after a wait of over five minutes?** A manager deciding whether to sign off an automated report could see either number from the same two spreadsheets. Before accepting the total, ask to see how many rows the software matched.

Emble Labs checked its own [published GP phone report](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-waits) against three public tables on 28 December 2026. The England figure of **593,450** agreed with both ways of adding up the local counts. We got 600,783 by deliberately leaving one field out of the match. Our published report passed this check.

[Inspect all six results](results.csv) · [Read the offline checker](audit.py) · [Compare reporting workflows with Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#report-scope)

## How one extra row changes the answer

Both the [phone access table](https://emblelabs.com/assets/research/gp-phone-access-oct-2026.csv) and the [wait table](../gp-phone-waits/waits.csv) contain 46 rows for October 2026. Each includes the following two entries for calls that could not be placed at a particular level of geography.

| Level | Code | Inbound | Missed | Missed after over five minutes |
| --- | --- | ---: | ---: | ---: |
| Region | Unmapped | 269,166 | 36,555 | 7,333 |
| Integrated care board (ICB) | Unmapped | 336,169 | 43,471 | 8,635 |

A match on code alone pairs each of these rows twice. Take the ICB side of the access table. Its unmapped row now picks up **both** the 8,635 from its own wait row and the 7,333 from the region row. Inbound calls on that row are counted twice too.

| Match rule, grouped by the access table | ICB pairs | Inbound | Missed after over five minutes |
| --- | ---: | ---: | ---: |
| Code alone | 38 | 33,156,352 | 600,783 |
| Level and code | 37 | 32,820,183 | 593,450 |

The correct join gives 46 pairs across the two files. Check the 36 boards plus their unmapped row against England. Separately check the seven regions plus their unmapped row against England. Adding those two totals together would count calls twice.

## Run the same check

From this folder, save the four public files in a separate directory. These are Emble Labs' published aggregate tables and the HTML returned by the server. Use the original HTML source. A browser's saved page can include changes made after loading.

```sh
mkdir -p inputs
base=https://emblelabs.com
curl -fsS "$base/tools/gp-phone-access" -o inputs/report.html
for file in gp-phone-access-oct-2026.csv gp-call-waits-oct-2026.csv gp-weekday-calls-oct-2026.csv
do
  curl -fsS "$base/assets/research/$file" -o "inputs/$file" || exit 1
done
```

Disconnect if you wish. Python 3.10 or later needs no extra packages. Run the comparison before opening the output. A failure exits with a message.

```sh
python3 -B audit.py inputs > reproduced.csv && diff -u results.csv reproduced.csv
python3 -B test_audit.py inputs -v
```

The checker verifies the three original CSV hashes, matches area keys and reconciles the national totals. It compares the 44 named rows in the HTML with the source counts, wait bands, 25 weekday windows per area and displayed table values. It also checks the two national sentences about missed calls and waiting times. The unmapped rows count towards national totals but have no individual charts. The tests alter local copies in memory to check that duplicate keys, missing periods and changes to published figures are detected.

The HTML returned on 28 December had SHA-256 `4da79eb4d865c709ef460b7ea68957ae2ad1a75f47fc6a14372dd5b4d68343d0`. The checker reads the relevant fields so an unrelated page edit need not invalidate a match. If the source month, layout or figures change, review the differences before accepting the new report.

## What to ask a supplier

Choose one quantity your team signs off. Give the supplier a short export in which the same reference appears under two business units. Ask for the matching fields, unmatched rows, record counts before and after the join, and a total you can trace to a published or approved source. For records spanning months, check the month too. If a match is ambiguous, agree who reviews the exceptions before the report goes out.

This check used public data and deterministic code written with AI assistance. It tests our published figures, without running a model or evaluating a client deployment. It cannot establish how many different callers needed help. Phone systems can count repeat attempts, and missed calls include voicemail. [How the wait table was built](../gp-phone-waits/README.md) · [NHS England's October release](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026)

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). NHS England has not endorsed this analysis.
