# Did the caller leave the queue or reach a receptionist?

[Eleven fictional rows](examples/queue_log) describe four calls at two practices. One call reached a receptionist. Three ended while waiting. Replaying the first pair of records does not create a fourth review candidate.

The two practices have **separate phone systems**. Each practice can use the same local identifier, so `practice-a / demo-001` and `practice-b / demo-001` are different calls. A system that deduplicates on the call ID alone would lose one. This example does not describe a shared switchboard, a transfer between sites or a single patient moving through two queues.

## Check the input

Run the following from the repository’s `reception` directory with Python 3.9 or newer. Only the standard library and the fictional example are needed.

```sh
python3 -B -m unittest test_queue_events.py
python3 -B -c "from pathlib import Path; from queue_events import audit; print(audit(Path('examples/queue_log').read_text().splitlines()))"
```

The [reader](queue_events.py) takes a complete batch before making a decision. It checks the practice and synthetic channel ID together, collapses exact redeliveries within that batch and keeps the order of the first appearance. It returns only these candidates.

| Practice | Call |
| --- | --- |
| practice-a | demo-001 |
| practice-b | demo-001 |
| practice-a | demo-003 |

An abandonment says nothing about consent to a callback, who called, urgency, later contact or whether several calls came from the same person. A staff member must review each case. No call, message, booking or task is created by this reader. The output contains no contact details.

## How this matches Asterisk

The [Asterisk queue log reference](https://docs.asterisk.org/Operation/Logging/Queue-Logs/) describes the event fields. The source links below pin Asterisk 22.6.0, the version reviewed for this exercise.

* The [file writer](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/main/logger.c#L1030-L1032) emits the time, channel identifier, queue, member and event before its parameters. Our invented labels replace channel IDs.
* [ENTERQUEUE](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/apps/app_queue.c#L8928-L8937) can include a URL, caller number and optional caller name. Those fields must be empty here. The original position is required.
* We accept the [ordinary ABANDON record](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/apps/app_queue.c#L9105-L9111) only after one entry. The position at entry must agree. The [hangup just before connection](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/apps/app_queue.c#L7450-L7455) can instead name a member. We hold that case for review.
* The answered control has a [connection](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/apps/app_queue.c#L7591-L7593) and [normal completion](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/apps/app_queue.c#L6896-L6900). A [queue timeout](https://github.com/asterisk/asterisk/blob/5828a4195b7f97811669a849cd1265f95ce442ae/apps/app_queue.c#L9057-L9062) can increment Asterisk’s abandonment statistics. The reader holds timeouts separately because a timeout alone does not tell us the caller hung up.

## Limits of the exercise

Use only the invented records. Never load real phone logs. This parser accepts two literal queues, call IDs in the form `demo-NNN`, ten-digit Unix seconds and the fictional desk and bridge IDs in the example. Times must agree exactly, including elapsed wait, and a caller’s position must not worsen. These are deliberately strict test conventions. Real logs may have different timestamp precision, ordering, queue behavior and configuration.

A transfer, timeout, unsupported event, contradictory ending, missing event or extra caller field holds the affected key for review. A malformed row without a trusted key, a non-text row or a line longer than 256 characters rejects the entire batch. The tests check that failures reveal no supplied private value. This exercise cannot detect a completely absent call, ensure a file is complete or prevent repeat imports across separate batches. It does not connect to a PBX or demonstrate a live integration.
