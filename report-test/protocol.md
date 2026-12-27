# Protocol 1 · 27 December 2026

Freeze this plan and the program before the first model call. No pilot or tuning. Use every one of the 36 named integrated care boards in the October NHS England summary rebuilt in gp-phone-waits. Exclude England, the regions and Unmapped. Show one row at a time, in file order, without any percentage fields. Every row receives the same question. No example answers or earlier turns.

For each row request the numerator name, denominator name and percentage in one JSON object. Constrain both names independently to the same ten count fields and the percentage to a JSON number. One attempt per row. No feedback or correction. Keep missing, malformed and incomplete responses in the denominator and record every attempted row. The arms reuse the same reply.

1. Score the model's percentage against the reference to one decimal place. It must equal the rounded value exactly. An equivalent spelling such as a trailing zero is acceptable. Do not round a more precise answer into a match.
2. Calculate the percentage from the selected count fields using decimal arithmetic and half-up rounding to one decimal. Report both the number of matching percentages and the number of exact field pairs. Treat an invalid divisor as unavailable.
3. Accept a calculated percentage only with the intended field pair. Report correct, wrong and withheld separately out of 36.
4. Control. Use the fixed definition without a model. Independently check the formula using integer arithmetic and the sum of all four missed-call bands.

Report the number of arithmetic disagreements when both fields were correct, plus coincidental numeric matches with a wrong pair. Interpret these as observations on one repeated question with different values, not estimates for new questions, users, suppliers or language models.

The requested share is missed calls with a wait strictly above 300 seconds divided by all missed calls. All hours. NHS England measure CBT004. Never divide by answered calls, all inbound calls or known callers. Do not infer the number of people, clinical effects or demand for callbacks.
