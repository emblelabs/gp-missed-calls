"""Compare two fixed monthly GP phone plans. No rollover or plan changes.

Source checked 28 December 2026, prices before VAT
https://www.thevoipshop.co.uk/ai-receptionist-for-gp-clinics
"""
import argparse
import csv
import sys

# Monthly charge in pence, included billed minutes, extra pence per minute.
PREMIUM = (3000, 100, 30)
ULTIMATE = (12000, 450, 30)
COLUMNS = (
    "month_1_minutes", "month_2_minutes", "premium_gbp",
    "ultimate_gbp", "lower_charge", "difference_gbp",
)


def charge(minutes, plan):
    """Return the monthly subscription plus additional usage in pence."""
    if type(minutes) is not int or minutes < 0:
        raise ValueError("Expected a non-negative whole number of billed minutes")
    fee, allowance, extra = plan
    return fee + extra * max(0, minutes - allowance)


def pounds(pence):
    return f"{pence // 100}.{pence % 100:02d}"


def compare(first, second):
    premium, ultimate = (
        charge(first, plan) + charge(second, plan) for plan in (PREMIUM, ULTIMATE)
    )
    if premium == ultimate:
        lower = "Equal"
    else:
        lower = "Premium" if premium < ultimate else "Ultimate"
    return first, second, pounds(premium), pounds(ultimate), lower, pounds(abs(premium - ultimate))


def write_table(output, months=None):
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(COLUMNS)
    if months is not None:
        writer.writerow(compare(*months))
    else:
        for first in range(901):
            writer.writerow(compare(first, 900 - first))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", nargs=2, type=int, metavar=("FIRST", "SECOND"),
                        help="Compare two months of billed minutes instead of all 901 splits")
    args = parser.parse_args()
    if args.months and min(args.months) < 0:
        parser.error("Billed minutes cannot be negative")
    write_table(sys.stdout, args.months)
