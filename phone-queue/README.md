# Six calls before 08:30. Why is someone still waiting?

An Emble Labs simulation of GP practice call handling. The six calls are fictional. No patient records or NHS call logs are used.

[Change the arrival times in a notebook](phone-queue.ipynb) · [Compare one and two receptionists](https://emblelabs.com/clinic-phone-agent?utm_source=github&utm_medium=referral#gp-call-handling) · [Inspect the call log](example_calls.csv)

[Compare two supplier quotes with extra reception cover](costs.md) using the six calls that arrive at 08:00. You can open the [Excel workbook](https://raw.githubusercontent.com/emblelabs/gp-missed-calls/main/phone-queue/gp-call-handling-costs.xlsx) offline.

[Compare monthly phone plans](monthly/README.md) with up to 12 billed totals. Moving 150 minutes between months can change the bill by £45 when unused minutes expire.

A receptionist takes six calls, each lasting five minutes. Three people ring at 08:00. The first three conversations end by 08:15, leaving ten minutes free. The next three call at 08:25. At 08:30 one is talking and another is still waiting.

The shift had exactly 30 minutes of work. Ten minutes of it had to happen after 08:30. A second receptionist gets the last caller through at 08:30, but that conversation still runs to 08:35.

| Six calls arrive | Longest wait with one receptionist | Last call ends | Longest wait with two | Last call ends |
| --- | ---: | ---: | ---: | ---: |
| Every five minutes | 0 min | 08:30 | 0 min | 08:30 |
| All at 08:00 | 25 min | 08:30 | 10 min | 08:15 |
| Three at 08:00, three at 08:25 | 10 min | 08:40 | 5 min | 08:35 |
| All at 08:25 | 25 min | 08:55 | 10 min | 08:40 |

## Try this with an answering service or AI receptionist

Give each provider the same six fictional administrative requests and the same start times. Allow the service to pick up straight away. Each request in this test still needs a person for five minutes.

Ask for the time the service answered, when a person started helping, when the request was finished and which requests still had no owner at 08:30. Keep the request ID when the caller switches to a callback. If the system says all six calls were answered, the log should still show which people were waiting.

A virtual queue can save people time on hold. If it preserves each place and connects instantly, it leaves the time to reach a receptionist unchanged. Try a missed callback separately. [Three attempts can still leave a request untouched](../callback-demo/README.md).

## What is in the files?

- [Call log](example_calls.csv) lists the four examples for one and two receptionists. Each row gives arrival, assigned desk, start, finish, minutes waited and status at 08:30. Call numbers restart with each example and desk count.
- [All 924 runs](patterns.csv) cover every way to distribute six arrivals over six five-minute marks, at both staffing levels. The example column is blank outside the four named patterns. Total wait sums the waits of all six callers. Unfinished calls include those still waiting and those in conversation.
- At one desk, 132 of the 462 schedules finish by 08:30. At two desks, 391 do. These are counts of possible patterns. They tell us nothing about how often any pattern occurs at a particular practice.

Everyone waits their turn. A receptionist freed at a given time can immediately take another call. There is no work at opening, no wrapping up between calls and no redialling, prioritisation or abandonment. This is a test of one timing assumption, separate from the NHS monthly data in the parent repository. For real planning, check your own peaks and handling times. [NHS England’s guide to telephone journeys](https://www.england.nhs.uk/long-read/how-to-improve-telephone-journeys-in-general-practice/) explains how to compare call demand with cover.

## Reproduce it in Python 3.10 or later

Run from this folder with the standard library. The last command checks the desk assignments against a separate minute-by-minute simulation.

```sh
python3 -B call_queue.py --desks 2 --pattern 3 0 0 0 0 3 --calls
python3 -B call_queue.py > checked-patterns.csv
python3 -B call_queue.py --calls > checked-calls.csv
python3 -B -m unittest -v test_call_queue
```
