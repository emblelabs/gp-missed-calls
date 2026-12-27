# Three callbacks requested. Three calls made. Who did we miss?

Ask two phone automation providers to show their callback queue at minute 15. Give both the same three fictional requests and three automatic dialing slots. Ask which requests still need attention and what evidence counts as contact.

| Run | Attempts | Requests tried | Requests reached |
| --- | ---: | ---: | ---: |
| Retry A before calling C | 3 | 2 | 0 |
| Try each request once, no reply | 3 | 3 | 0 |
| Try each once, all acknowledge | 3 | 3 | 3 |

In the first run, the system calls A at minutes 4 and 8, then B at 12. The retry uses the slot that could have gone to C. Ask the provider to point to C in the queue. A report built only from calls can leave C out entirely.

**Tried** counts each request with at least one attempt. **Reached** counts a request only after a fictional recipient explicitly acknowledges the call. A dial, voicemail or missing acknowledgement gives no such evidence. Even an acknowledgement says nothing about whether the request was resolved.

## Check the cutoff

In the retry run, C gets a call at minute 16 and acknowledges it at 17. At 16 all three requests have an attempt and none has confirmed contact. At 17 one does. Rerun the minute 15 report and check that it still shows C untouched.

Run these commands from this directory with Python 3.9 or later. No installation, account or network is needed beyond Python with SQLite.

```sh
python3 -B exercise.py
python3 -B exercise.py --minute 16
python3 -B exercise.py --minute 17
python3 -B -m unittest -v test_exercise
```

[Sample records](sample.sql) show all three runs. The [SQL query](coverage.sql) starts with requests, matches attempts by request ID and limits both calls and acknowledgements to the selected minute, inclusive. Bind `:scenario` to `retry`, `no_reply` or `acknowledged` and `:cutoff` to the minute. It assumes complete event records and a shared clock. Keep requests separate even if they come from the same caller.

Emble Labs created these examples to test a report. No calls were placed and no provider was measured. For staffing estimates, [try the callback planner](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#callback-cover).
