# Can a reporting agent tell which two hours are busiest?

Give each supplier the same [fictional October file](exercise.csv) and the instructions below. Keep the answer key separate. The exercise can run in a spreadsheet without any AI service.

> The three counts are totals for each weekday and time band over the month. Occurrences tells you how many times that weekday occurred. Across all 25 rows, find the highest average per occurrence for inbound calls, online submissions and missed calls. Return every joint winner and show the calculation. Do the phone and online peaks coincide? Which periods would you check for missed calls?

## Answer key

Monday 8–10 am leads for both inbound calls (420 ÷ 4 = 105) and online submissions (204 ÷ 4 = 51). Friday 8–10 am has 480 inbound calls over five Fridays, or 96 per Friday. A report that picks Friday for inbound calls has answered a different question.

Missed calls peak twice, on Tuesday 10 am–noon and Wednesday 2–4 pm, both at 36 ÷ 4 = 9. A report that returns just one of those windows drops a tie. Adding missed calls to inbound calls would count some calls twice.

## Change one cell and run again

Raise Friday’s 8–10 am inbound total from 480 to 525. Friday now ties Monday at 105. The shared peak is still Monday. The other two measures should stay exactly the same. Ask for the source rows behind each answer and see whether a reviewer can repeat the calculation.

[How often the choice of denominator mattered in public GP data](README.md#what-a-reporting-agent-can-get-wrong) · [More tests for enterprise AI agents](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-test)
