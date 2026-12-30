# Two practices missed a call. Why did only one desk get a task?

A practice manager sees three successful replies from the integration. Reception has just two tasks. Which call went missing?

Our two fictional practices have separate phone systems. Both use the local call ID `demo-001`. When our importer checked that ID alone, the FHIR server found Practice A’s task and reported success for Practice B. **Practice B had nothing in its queue.** The server followed the matching rule we gave it.

[Inspect the saved owners](result.json) · [Read the eleven queue events](examples/queue_log) · [Review public runs](https://github.com/emblelabs/gp-missed-calls/actions/workflows/reception.yml)

## A five-minute test for a phone integration supplier

Give each practice a call with the same local ID. Include another missed call at A, a call that reception answers and a duplicate delivery of the first call’s entry and abandonment at A. Then ask the supplier to open the receiving system and show you these records.

| Telephone record | Check by call ID alone | Check by practice and call ID |
| --- | --- | --- |
| A, call 001 | Created at A | Created at A |
| B, call 001 | Matched A’s task. No task at B | Created at B |
| A, call 003 | Created at A | Created at A |
| A, answered call 002 | Excluded | Excluded |
| Repeated pair for A, call 001 | Ignored by the reader | Ignored by the reader |

Ask the supplier to **accept the task at B, then resend the entire batch**. After a simulated acceptance in the second run, all three tasks kept their original IDs and owners. B’s task stayed accepted at the same version. Both tasks at A remained requested. Acceptance only tells you someone took the work. It does not mean anyone reached the caller.

Finally, give the system two existing tasks that already share the same identifier. In a separate control the server returned HTTP 412. Neither record changed. Ask which staff member would investigate before another attempt.

## What Emble Labs connected

We built a reader for a [narrow set of Asterisk queue events](source.md) and sent review tasks to a real, disposable HAPI FHIR 9.0.0 server. The [importer](replay.py) uses [FHIR R4 conditional create](https://hl7.org/fhir/R4/http.html#ccreate), then searches by identifier and reads the saved [Task](https://hl7.org/fhir/R4/task.html) and its assigned organization. We used different identifier systems to keep the two trials and the ambiguity control separate. Only the values within each trial determine whether the two calls collide.

The log is fictional. We did not run a phone exchange, connect to a practice system or place calls. An abandoned queue event can justify review in this exercise. It cannot establish patient identity or permission to call back. The practice key assumes one phone system per practice and stable IDs across the import period. The fixed labels here have an unambiguous format. A real key needs to preserve source system and call identity without ambiguous separators. A shared switchboard, recycled IDs, transfers or concurrent writes require additional tests. The test measures the import rule. It does not establish a clinical deployment, model performance or NHS integration.

[Compare the next step after a referral](../gp-connect/README.md) · [Discuss a phone-to-task pilot with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral&utm_campaign=clinic_reception)

## Reproduce the comparison

The [workflow](../.github/workflows/reception.yml) checks the saved report against a fresh server in a public GitHub runner. The test needs no API keys. To use a separate public fork, review the code first, enable Actions and choose **Check missed calls against saved HAPI FHIR tasks**. Do not add real phone logs or patient files.

For a local reproduction, use Python 3.11 or later, Java 21 and Docker. The shell below copies the pinned [HAPI JPA starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter/tree/f92bae7270959181d4a9cb04b997a9bf7d7d02fc) from an unstarted Linux image. It does not publish a container port. From the repository root in Bash, run the following in a subshell.

```bash
(
  set -euo pipefail
  cd reception
  python3 -B -m unittest discover -v
  work=$(mktemp -d)
  image=hapiproject/hapi@sha256:08afec00897a5813b165ff2e8b03ca075986493518bd7a279b9f7c0b89de152f
  cid=$(docker create --network none --platform linux/amd64 "$image")
  trap 'docker rm "$cid" >/dev/null' EXIT
  docker cp "$cid:/app/main.war" "$work/main.war"
  python3 -B replay.py "$work/main.war" > "$work/fresh.json"
  diff -u result.json "$work/fresh.json"
  echo "Fresh report and downloaded server file are in $work"
)
```

The script verifies the Java archive and log against fixed checksums. It starts a fresh in-memory R4 server on the loopback interface, compares task identities, owners and acceptance state, then stops it. An empty diff means the result matches the [recorded summary](result.json). Temporary server IDs and timestamps are omitted. To inspect the log and expected results without downloading the server, run just the unit tests.
