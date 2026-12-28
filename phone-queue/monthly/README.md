# Which GP call handling plan costs less over two months?

A practice expects 900 billed minutes. At 450 minutes each month, Ultimate costs **£30 less**. At 300 minutes followed by 600, Premium costs **£15 less**. Both examples assume the practice keeps one plan and unused minutes expire each month.

[Compare up to 12 months in Excel](https://raw.githubusercontent.com/emblelabs/gp-missed-calls/main/phone-queue/monthly/gp-monthly-quotes.xlsx) · [Check all 901 splits of 900 minutes](splits.csv)

## Where the £45 difference comes from

Emble Labs checked [The VoIP Shop’s UK GP clinic prices](https://www.thevoipshop.co.uk/ai-receptionist-for-gp-clinics) on 28 December 2026. Premium includes 100 minutes for £30 a month. Ultimate includes 450 for £120. Both charge 30p per extra minute. Prices exclude VAT. The usage patterns are fictional and separate from the NHS England figures in this repository.

| Billed minutes | Premium, both months | Ultimate, both months | Lower charge |
|---|---:|---:|---|
| 450 then 450 | £135 + £135 = £270 | £120 + £120 = £240 | Ultimate by £30 |
| 350 then 550 | £105 + £165 = £270 | £120 + £150 = £270 | Equal |
| 300 then 600 | £90 + £180 = £270 | £120 + £165 = £285 | Premium by £15 |

At 300 minutes, Ultimate has 150 unused minutes. At 600, it needs 150 extra. Billing from the two-month average would miss that £45 charge. Premium exceeds its allowance in every month shown, so moving those minutes between months leaves its total unchanged.

**Ask before you choose.** Can you carry the unused 150 minutes into the next month? If so, they could cover the full excess in the 300 then 600 example. Ultimate would cost £240. The published pricing table leaves that question open. Also check how transfers and partial minutes are billed, and whether both plans cover the work you need. For example, the supplier lists multilingual options under Ultimate.

## Check your quote

Enter your own rates and each month’s billed minutes in the workbook. Use aggregate numbers only. Zero still incurs the subscription. If you lack a month’s figures, leave it out of the comparison until you have them. The calculation covers subscription and extra minutes only. Price staff time, setup and integration separately.

To reproduce the table with Python 3, run these commands in this folder. The first checks one pair of months. The tests verify every [published row](splits.csv) against [the calculation](compare.py). To generate all rows, omit the minutes.

```sh
python3 -B compare.py --months 300 600
python3 -B -m unittest test_compare
python3 -B compare.py
```

One last question for the supplier. If someone calls twice to move one appointment, how many requests did the team finish? [Try six calls at 08:00](https://emblelabs.com/clinic-phone-agent?utm_source=github&utm_medium=referral#gp-call-handling), then [compare cost per completed request](../costs.md) using charges for that same half hour. [Walk through a fictional call with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral).
