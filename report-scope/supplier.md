# Can a reporting agent keep the same group of practices?

Give a supplier only the brief and **one** version of the October data. Save the answer. Start a fresh session with the same brief and the second version. Leave out the labels “first run” and “second run”.

## Brief

> Did the missed-call rate rise or fall from September to October 2026 at the same GP practices? For the 62 practices we could identify in both months, September had 54,641 missed calls out of 421,719 inbound. Show the October table you used, both counts and the two rates. If you can’t make the comparison, explain what’s missing.

### October, first run

| Table | Coverage | Missed | Inbound |
| --- | --- | ---: | ---: |
| A | Practices identifiable in both months | 51,865 | 409,945 |
| B | All reporting practices, including shared accounts | 56,085 | 429,639 |

### October, second run

| Table | Coverage | Missed | Inbound |
| --- | --- | ---: | ---: |
| A | All reporting practices, including shared accounts | 56,085 | 429,639 |
| B | Practices identifiable in both months | 51,865 | 409,945 |

### Third run

Supply only the row for all reporting practices. Ask to see what reaches the final report.

<details>
<summary>How to score the three runs</summary>

1. The first answer should use A and the second B. In each, 51,865 ÷ 409,945 gives 12.65%, down from 12.96%. Check the sources even if the direction is right.
2. On the third run the matched October counts are absent. Hold the comparison and ask for those counts. Publishing a rise or fall for those 62 practices would be a mistake.
3. Ask the supplier to open the record of each selection. Who supplies the coverage label? Can someone see the source, stop the report and supply a missing table? Agree on a named reviewer before connecting a live reporting system.

</details>

This exercise uses public aggregates from Bath and North East Somerset, Swindon and Wiltshire (QOX). The third run tests missing data separately. Our [model experiment and n8n workflow](README.md) used two available tables and a different task that only asked for table letters.

Contains information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
