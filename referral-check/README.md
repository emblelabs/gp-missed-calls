# Did anyone accept the referral?

The scheduling desk can see a booked appointment. The referral coordinator can see a named team. Is it safe to take the request off the handover list?

Look at [r2 in the source records](../skills/fhir-referral-handoff/references/referrals.json). Appointment a2a is booked. The task points to the intake team, but its status is still **received**. For a practice that requires explicit acceptance, the coordinator has one more check to make. Ask the receiving team for the accepted task ID.

Emble Labs built this local FHIR R4 check for a test environment. It links [ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html), [Task](https://hl7.org/fhir/R4/task.html) and [Appointment](https://hl7.org/fhir/R4/appointment.html). It produces a review list without logging in to a clinic, changing a booking or contacting a patient.

## Try a supplier's sandbox export

Use a copy of this repository. With Node 22.18+ on the 22 line or Node 24.2+ and npm, run these commands from this folder. Installation fetches the pinned Medplum packages. The checker runs offline.

```sh
npm ci --ignore-scripts --no-fund --no-audit
node --test check.test.mjs
node check.mjs
```

Give the supplier the [fictional export contract](../skills/fhir-referral-handoff/references/contract.md). Ask them to export the same test handoffs from a sandbox and confirm the collection is complete. Use synthetic IDs in the example namespace. Never use patient records or real identifiers. To compare the saved outcome, run the following command on a trusted local file.

```sh
node check.mjs ./supplier-test.json > review.json
```

Exit 2 means **inconclusive**. Export the complete test collection again. Exit 0 means the review ran. Look at the issues, not just the exit code. Save the output, supplier test version, export time and test operator together. The report includes the input SHA-256 and a proposed first reviewer. Keep the record private unless cleared for release. No data is transmitted by the checker.

## Read the result

[Saved review](result.json) · [33 input records](../skills/fhir-referral-handoff/references/referrals.json) · [Manual exercise](../skills/fhir-referral-handoff/SKILL.md) · [Rebuild the example](fixture.mjs)

The eight fictional referrals have six booked appointment rows. Two referrals pass all checks. Start with the six exceptions.

| Request | Evidence | Suggested first reviewer |
| --- | --- | --- |
| r2 | t2 records receipt only, even with a2a booked | Referral coordinator |
| r3 | a3a is cancelled, no active booking appears | Receiving desk |
| r5 | Both a5a and a5b show booked | Receiving desk |
| r6 | Neither a task nor an appointment appears | Referral coordinator |
| r7 | a7a is pending | Receiving desk |
| r8 | a8a refers to p1 while the request names p8 | Integration lead |

One test reassigns a duplicate to the referral missing its slot and aligns the participant. The total stays at six booked appointments. Four referrals now pass. A count alone misses that difference.

## Where this check stops

Medplum checks resource structure and evaluates FHIRPath expressions. Emble's matching rules require one accepting team, one booking and the same test patient throughout. They do not validate an entire implementation guide. Some workflows close tasks after scheduling, permit multiple visits or accept a ready task. Agree on those rules before testing. The check cannot verify completeness, patient identity, permissions, live EHR support or clinical outcomes. The examples are separate from the NHS phone statistics in the parent project.

[See a referral handoff](https://emblelabs.com/tools/handoff-audit?utm_source=github&utm_medium=referral#referrals) · [Discuss a scheduling integration with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
