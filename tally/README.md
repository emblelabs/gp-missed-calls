# Did fewer calls mean fewer misses?

[Download the offline comparison and blank tally (ZIP)](https://raw.githubusercontent.com/emblelabs/gp-missed-calls/main/tally/gp-call-tally.zip) · [Get the blank tally CSV](https://emblelabs.com/assets/guides/gp-call-tally.csv)

In the fictional Monday example, calls fell from 40 to 36. Reception answered four fewer prescription status enquiries. Nine calls still rang out or ended in the queue. The share missed went from 22.5% to 25%. Before reducing cover, check which half-hour still needs help.

## Check your shifts

1. Extract the ZIP. Open [gp-call-tally.html](gp-call-tally.html) in a browser with JavaScript enabled. Open gp-call-tally.csv in your spreadsheet app.
2. Use the CSV for one branch. Match the same time window on the same weekday before and after a change. Fill one to five pairs. Keep all ten weekday rows, leaving unused days blank after the day label. Example rows never count.
3. Use times such as `08:30-09:00` and whole counts including zeros. The six outcomes must add up to incoming attempts. The four reasons must add up to answered calls. Only the closing backlog can be unknown on a completed shift. Keep names, notes and phone numbers out.
4. Save as a comma-separated UTF-8 file and select **Open tally CSV**. Processing is local. Links to the guide and booking page require internet access.

## Reading the comparison

For each period, divide total queue hang-ups and ring-outs by total attempts across the paired shifts. A period with no attempts has no rate. Voicemail and agreed callbacks stay in the denominator only. The [NHS England definition](https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/support-information) also counts voicemail among missed calls.

One person may call several times. Work can move to an online form or callback queue. A closing backlog can carry over, so the tool displays the highest count in each period and marks it unknown if any included shift lacks that count. The figures alone cannot establish why demand changed.

[Compare the worked example](https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#reduce-call-volume) · [Discuss a phone workflow with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Reproduce the checks

From this folder, use Node.js 20 or later. No packages are needed.

```sh
node --test test_tally.mjs
```

To compare the original blank CSV with the test fixture as well, run `TALLY_CSV=/path/to/gp-call-tally.csv node --test test_tally.mjs`.
