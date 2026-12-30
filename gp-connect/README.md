# A GP appointment shows “accepted”. Who accepted the referral?

Ask which record the supplier is showing. In two GP Connect booking examples, **the patient and the location** have accepted participant statuses. The receiving team’s decision is a separate question. Keep the referral on the review list until the supplier can show the evidence your practice requires.

## Two checks for a supplier demo

**1. Inspect the booking.** Open the [NHS GP Connect demonstrator](https://orange.testlab.nhs.uk/swagger-v1-appointments.html). Look at the example request bodies for creating and updating an appointment. Both show a booked appointment. The organization in each example is a contained record. Its presence does not establish that anyone took responsibility for a referral.

The [published Appointment Management specification](https://orange.testlab.nhs.uk/swagger/v1/appointments/gpconnect-swagger.yaml) has no Task or ServiceRequest paths. That observation covers version 1.2.7 of this particular document. An example request cannot tell you whether a booking was saved. Ask to see the receiving system’s saved record.

**2. Trace the referral.** For a separate demonstration, use [Emble Labs’ fictional R4 exercise](../referral-check/README.md). Give the supplier the original requests and ask them to match each booking to the same person, the assigned team and its decision.

| Question in the fictional exercise | Count |
| --- | ---: |
| How many referrals were sent? | 8 |
| How many appointment rows show booked? | 6 |
| How many distinct referrals have a booking? | 5 |
| How many have exactly one booking? | 4 |
| How many pass every check agreed for this example? | 2 |

One referral has two bookings. Of the four with exactly one, one team has only acknowledged receipt and another booking names a different fictional patient. Ask the supplier who handles each exception and what evidence allows a reviewer to close it.

[NHS England describes GP Connect Appointment Management](https://digital.nhs.uk/developer/api-catalogue/gp-connect-appointment-management-fhir) as a FHIR STU3 interface. The R4 example uses a different format and locally chosen rules. The two sources describe different workflows. These counts cannot measure performance at a practice or establish access to a clinical system.

[See the clinic phone example](https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral&utm_campaign=gp_connect) · [Walk through the fictional records with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral&utm_campaign=gp_connect)

## Reproduce the comparison

[Recorded counts and source checksums](summary.json) · [Reader](check.rb) · [Offline controls](test.rb)

From this folder in a checkout of the repository, use Ruby with JSON, Psych and Open3, plus curl for the second command.

```sh
ruby test.rb
ruby check.rb | diff -u summary.json -
```

The first command runs ten offline checks. The second retrieves only the public specification over HTTPS. It reads the two request examples in memory and compares their structure with the separate evidence available in the [fictional collection](../skills/fhir-referral-handoff/references/referrals.json) and [saved desk report](../referral-check/result.json). To rerun the desk rules themselves, follow the [checker instructions](../referral-check/README.md).

An empty diff means the counts and SHA-256 digests match the recording. A source change or unavailable document stops the reader with exit code 2. Inspect the revision before using new counts. The reader accepts no input files or credentials, saves no specification and makes no calls to clinical systems.
