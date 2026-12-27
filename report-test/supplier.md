# Compare supplier reports offline

Give each team the same [brief](packet/README.md), [counts](packet/counts.csv) and [blank reply](packet/reply.csv). The counts cover 36 named integrated care boards. We removed all percentages and subtotals that overlap the four wait bands. The packet is the only folder a supplier needs.

Ask each team to keep the first completed sheet and record any manual review separately. These answers are public. Use this exercise to agree on the rules before trying fresh data. Keep personal information out of all files.

## Score a reply

Use Python 3.10 or later from the report-test directory. Keep report.py and the sibling gp-phone-waits data in place. No packages, model, upload or account are required.

```sh
python3 -B test_supplier.py
python3 -B supplier.py example.csv > example-results.csv
```

The [example reply](example.csv) contains all 36 recorded local model answers in the supplier format. It is an example of a failed run. In QWE the answer is 45.1%. Repeating the calculation on the submitted columns gives 44.8%. The reference is 20.0%. These numbers explain why the checker keeps the reported number, the selected fields and the recalculation separate.

To generate a fresh copy of the three packet files, use `python3 -B supplier.py --prepare new-packet`. Choose a new folder each time. To compare completed sheets, keep the original files and run the following with your own names. Use a new output name to avoid replacing earlier results.

```sh
python3 -B supplier.py first.csv second.csv > comparison.csv
```

The command prints a summary in the terminal and writes 36 rows per supplier to the CSV. Supplier 1 is the first input, supplier 2 the second, and so on. It never runs a formula from an input file. Review any external CSV as plain text before opening it in spreadsheet software.

## Read the verdicts

| Verdict | What it means |
| --- | --- |
| correct | Both column choices and the reported percentage match. |
| wrong_fields | One or both column choices are wrong. The number might also be wrong. |
| wrong_number_only | Both column choices are right but the number is wrong. |
| withheld | The team explicitly withheld the result and left the three answer cells blank. |
| missing | The board was omitted or all four cells after the code were blank. |
| invalid | The status, field names or number do not follow the reply format. |

These six counts add up to 36 per file. The final count of wrong percentages includes mistakes in both wrong_fields and wrong_number_only. It overlaps those verdicts. A range error such as 120 is counted as a wrong number. Plain decimal values up to 32 characters are accepted, with no grouping, extra leading zeros, percent signs or exponents. An exact trailing zero does not affect the score.

A 1 means a match and a 0 means a mismatch. A blank indicates that the check could not run. Recalculation uses the submitted columns, so it can produce an impossible percentage. A corrected calculation cannot erase the original result. A valid-looking number with the wrong fields still fails.

A repeated or unknown board code, wrong header or unexpected column count stops the comparison. Correct the file structure and keep the original answer. The checker cannot establish who generated a reply, whether staff helped or how well a supplier would handle another task.

[Original source, NHS England credit and licence](packet/README.md#source) · [How we tested the local model](README.md)
