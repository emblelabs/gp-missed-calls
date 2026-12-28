# Seven jobs in the queue. Which request disappeared?

Give two suppliers the same three phone calls and six online forms. There are seven requests. If the dashboard says seven jobs, ask each supplier to point to the job for each request.

Emble Labs tried this with [nine fictional records](contacts.csv). Request E arrived by phone and form with different contact numbers. Both records for request F used one number. Request G came from that same number.

| When a job opens | Total jobs | What the count hides |
|---|---:|---|
| Once per incoming event | 9 | E and F each have an extra job. |
| Keep the first event per phone number | 7 | E has two jobs. Either F or G has none. |
| Once per verified request reference | 7 | Each of the seven has its own job. |

**Try the calls first.** P1 opens a job for E. P2 opens a job for G. P3 uses the same contact number as P2, so a system that keeps only the first request per number drops F. The matching form W3 also loses out. W6 uses a second number, so E gets an extra job. Both errors disappear in the total.

**Now try the forms first.** F gets the job and G loses it. We checked all 84 ways to interleave the two queues while preserving order within each. Grouping by contact missed F in 34 orders and G in 50. The total looked right in every order. [Results](results.csv)

[Did moving four calls online save reception time?](workload.md) In the fictional example the same seven requests took four extra minutes. Change the handling times to see when the answer flips.

## Try the test with your supplier

Ask the supplier to show one open job per request, with all of that request’s events attached. E should have P1 and W6, F should have P3 and W3, and G should have P2 alone. Also try a missing reference. Ask where staff can review an uncertain match before anything is merged. The replay tests job creation. The export check below tests how the supplier grouped the nine events. Inspect missing references separately.

Run from this directory with Python 3.9 or newer. No installation or network access is required.

```sh
python3 -B replay.py
python3 -B -m unittest -v
```

Each row in [the input](contacts.csv) has an event ID, channel, verified request reference and fictional contact label. The [replay](replay.py) places the three calls in three of nine positions, giving 84 combinations. Each rule keeps the first event for each key. The output lists missing references and extra jobs by reference. A dash indicates none. EF means one extra job for E and one for F.

### Check a supplier’s job list

Ask for a CSV with two columns, `event` and `job`. Use only the nine fictional event IDs in this exercise. Have the supplier replace each job ID with a short label and use the same label wherever that job appears. Keep real data out of the file.

Run `python3 -B check_jobs.py job-export.csv` in this directory. The [example export](job-export.csv) deliberately fails. It has seven jobs, but E is split across two of them and F and G share one. Move W6 to job 1 and P2 to job 7, save the file and run it again. It should pass.

The [checker](check_jobs.py) compares the event groups in the export with the request references in the exercise. It cannot see jobs missing from the export, confirm what staff saw or tell whether anyone got a reply.

This is a deliberately difficult example. The verified reference is supplied, so this tests how a workflow uses that reference. It does not test identity matching, a trained model, live callers or any vendor. The 84 orders are possible arrangements of one set of inputs. They tell us nothing about how often these mistakes occur in practice. Use fictional records only.

[Compare handling costs and waiting time](https://emblelabs.com/clinic-phone-agent?utm_source=github&utm_medium=referral#gp-call-handling) · [Review one phone and form workflow with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
