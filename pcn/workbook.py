"""Generate network-review.xlsx offline with Python 3.10+ and XlsxWriter.

Place this script beside networks.csv and run python3 workbook.py.
Contains information from NHS England, licenced under the current version
of the Open Government Licence.
https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
"""
import csv
from datetime import datetime
from pathlib import Path
import re

import xlsxwriter

ROOT = Path(__file__).resolve().parent
METHOD = 'https://github.com/emblelabs/gp-missed-calls/blob/main/pcn/README.md'
STUDY = 'https://emblelabs.com/tools/gp-phone-access?utm_source=github&utm_medium=referral#missed-calls-study'
OGL = 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/'
RELEASE = ('https://digital.nhs.uk/data-and-information/publications/statistical/'
           'cloud-based-telephony-data-in-general-practice/october-2026')
CREDIT = ('Contains information from NHS England, licenced under the current version of '
          'the Open Government Licence.')
FIELDS = ('pcn_code practices network_inbound_peak network_missed_peak local_missed_ties '
          'local_inbound_match covered not_covered covered_by_missed covered_by_either').split()
EXAMPLE = 'U35980'


def data():
    records = {}
    window = re.compile(r'(Mon|Tue|Wed|Thu|Fri) (08|10|12|14|16):00')
    with (ROOT / 'networks.csv').open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != FIELDS:
            raise ValueError('Unexpected columns in networks.csv')
        for row in reader:
            code, n, incoming, missed, ties, same, a, outside, b, either = [
                row[k] if i in (0, 2, 3) else int(row[k]) for i, k in enumerate(FIELDS)]
            starts = [v.split('|') for v in (incoming, missed)]
            if (code in records or not re.fullmatch(r'U[0-9]{5}', code)
                    or not all(window.fullmatch(s) for times in starts for s in times)
                    or n < 2 or not all(0 <= v <= n for v in (ties, same, a, outside, b, either))
                    or outside + a != n or not max(a, b) <= either <= a + b):
                raise ValueError(f'Invalid network record for {code}')
            # Both counts practices in the intersection, even if their own peaks tie.
            records[code] = [code, n, incoming.replace('|', ' / '), missed.replace('|', ' / '),
                             ties, same, a, outside, b, either, a + b - either, n - either]
    if len(records) != 1092 or sum(r[1] for r in records.values()) != 4838:
        raise ValueError('Expected the October 2026 study sample')
    return records


def build():
    rows = data()
    sample = rows[EXAMPLE]
    last = len(rows) + 5
    book = xlsxwriter.Workbook(ROOT / 'network-review.xlsx')
    book.set_properties({'title': 'GP missed calls by primary care network, October 2026',
                         'author': 'Emble Labs', 'created': datetime(2026, 12, 28)})
    navy, teal, ivory, sky, white = '#20374C', '#0B617D', '#F8F6EF', '#E4F1F6', '#FFFFFF'

    def fmt(bg=white, fg=navy, size=11, bold=False, align='left', **kw):
        return book.add_format(dict(bg_color=bg, font_color=fg, font_name='Calibri',
                                    font_size=size, bold=bold, text_wrap=True, align=align,
                                    indent=int(align == 'left'), valign='vcenter', **kw))

    strip = fmt(navy, white, 10, True)
    title = fmt(ivory, navy, 23, True)
    intro = fmt(ivory, navy, 12)
    label = fmt(white, navy, 11, True)
    body = fmt()
    hint = fmt(sky)
    small = fmt(ivory, navy, 10)
    link = fmt(ivory, teal, 10, True, underline=1)
    field = fmt('#C3E8F9', navy, 16, True, 'center', locked=False, bottom=2, bottom_color=teal)
    status = fmt(white, teal, 11, True)
    column = fmt(sky, navy, 10, True, 'center')
    value = fmt(white, teal, 17, True, 'center')
    peak = fmt(white, navy, 11, True, 'center')
    main_value = fmt(teal, white, 17, True, 'center')
    lookup = book.add_worksheet('Lookup')
    table = book.add_worksheet('Networks')
    for sheet in (lookup, table):
        sheet.hide_gridlines(2)
        sheet.center_horizontally()
        sheet.set_margins(.32, .32, .32, .49)
        sheet.set_paper(9)
        sheet.set_footer('&LEmble Labs   /   England, October 2026&R&P')
        sheet.set_zoom(90)
        sheet.set_tab_color(teal if sheet == lookup else navy)
    lookup.set_column('A:D', 23)
    lookup.set_column('F:F', 12, None, {'hidden': True})
    lookup.fit_to_pages(1, 1)
    lookup.print_area('A1:D29')
    lookup.protect()
    lookup.set_selection('B5')

    def line(n, text, style=body, height=30):
        lookup.set_row(n - 1, height)
        lookup.merge_range(f'A{n}:D{n}', text, style)

    line(1, 'EMBLE LABS     /     GENERAL PRACTICE                                        ENGLAND    •    OCTOBER 2026', strip, 23)
    line(2, 'When do missed calls peak?', title, 42)
    line(3, 'If you check only the busiest two hours for your primary care network (PCN), how many practices miss the most calls in that same window?', intro, 40)
    line(4, 'Replace the example in blue with a PCN code. Find all eligible codes on the Networks sheet.', body, 26)
    lookup.set_row(4, 34)
    lookup.write('A5', 'PCN code', label)
    lookup.write('B5', EXAMPLE, field)
    book.define_name('Codes', f'=Networks!$A$6:$A${last}')
    lookup.data_validation('B5', {'validate': 'list', 'source': '=Codes', 'show_error': False})
    # Validate before matching. Spreadsheet lookup functions interpret * and ? as wildcards.
    lookup.write_formula('F4', '=IFERROR(UPPER(TRIM(B5)),"?")', None, EXAMPLE)
    lookup.write_formula('F5', '=IFERROR(IF(AND(LEN(F4)=6,F4="U"&TEXT(VALUE(RIGHT(F4,5)),"00000")),'
                         'MATCH(F4,Codes,0),0),0)', None, list(rows).index(EXAMPLE) + 1)
    lookup.merge_range('C5:D5', '', status)
    lookup.write_formula('C5', '=IF(F4="","Enter a PCN code",IF(F5=0,"No match in the October sample",'
                         'IF(F4="' + EXAMPLE + '","Example network",F4&"   /   October 2026")))', status,
                         'Example network')
    lookup.conditional_format('C5:D5', {'type': 'formula', 'criteria': '=$F$5=0',
                              'format': book.add_format({'font_color': '#83331C', 'bg_color': '#FCEFE7'})})

    def result(cell, index, style=value):
        col = chr(65 + index)
        lookup.write_formula(cell, f'=IF($F$5=0,"",INDEX(Networks!${col}$6:${col}${last},$F$5))',
                             style, sample[index])

    line(6, '01     How many practices have their own missed-call peak at these times?', strip, 25)
    lookup.merge_range('A7:B7', 'Network peak by call count', column)
    lookup.write('C7', 'Window starts', column)
    lookup.write('D7', 'Practices matching', column)
    lookup.set_row(6, 22)
    for n, text, start, matched in [(8, 'Most incoming calls', 2, 6), (9, 'Most missed calls', 3, 8)]:
        lookup.set_row(n - 1, 39)
        lookup.merge_range(f'A{n}:B{n}', text, label)
        result(f'C{n}', start, peak)
        result(f'D{n}', matched)
    line(10, 'A match means the same weekday and two-hour window. Mon 08:00 means Mondays from 08:00 to 09:59. A slash separates tied peaks. Any tied time can match. Each practice counts once per row.', hint, 36)
    line(11, '02     How many distinct practices do those two checks capture?', strip, 25)
    lookup.set_row(11, 24)
    lookup.write_row('A12', ['Both checks', 'Either or both', 'Neither', 'Eligible practices'], column)
    lookup.set_row(12, 34)
    for col, idx in zip('ABCD', (10, 9, 11, 1)):
        result(col+'13', idx, main_value if col == 'B' else value)
    line(14, '', body, 36)
    rule = 'Count practices that match both checks only once.'
    lookup.write_formula(
        'A14', '=IF($F$5=0,"","' + rule + '  "&D8&" at the incoming peak + "&D9&'
        '" at the missed peak − "&A13&" counted twice = "&B13&" out of "&D13&" eligible practices.")',
        body, f'{rule}  {sample[6]} at the incoming peak + {sample[8]} at the missed peak − '
        f'{sample[10]} counted twice = {sample[9]} out of {sample[1]} eligible practices.')
    line(15, '03     What else should you check before reviewing overflow calls?', strip, 25)
    for n, text, idx in [(16, 'Practices whose missed calls peak outside the busiest incoming window', 7),
                         (17, 'Extra practices found by also checking the network missed-call peak', None),
                         (18, 'Practices with two or more tied local missed-call peaks', 4),
                         (19, 'Practices whose incoming peak matches the network incoming peak', 5)]:
        lookup.set_row(n - 1, 27)
        lookup.merge_range(f'A{n}:C{n}', text, body)
        if idx is None:
            lookup.write_formula('D17', '=IF($F$5=0,"",B13-D8)', value, sample[9]-sample[6])
        else:
            result('D'+str(n), idx)
    line(20, 'Check local counts of answered calls, voicemail and repeat attempts for each window. Test the handover with a fictional call before changing overflow routes. These figures cannot tell you how many staff you need or predict what rerouting will achieve.', hint, 44)
    line(21, 'Scope and sources', strip, 23)
    line(22, 'For each of 25 weekday windows from 08:00 to 18:00, we averaged counts over all occurrences of that weekday in October. We summed those averages across eligible practices to find each network peak. Missing records contribute zero.', body, 46)
    line(23, 'The sample covers 4,838 practices in 1,092 PCNs with at least two eligible practices. Each had a positive incoming count and a positive missed count during the hours studied. Some members may be absent. Missed calls include voicemail. Attempts can repeat.', body, 47)
    for n, text, url in [(24, 'Read the method and check the network figures on GitHub', METHOD),
                         (25, 'Explore the wider GP phone access study at Emble Labs', STUDY),
                         (27, 'NHS England   /   Cloud Based Telephony in General Practice, October 2026', RELEASE),
                         (28, 'Open Government Licence v3.0', OGL)]:
        line(n, '', link, 21)
        lookup.write_url(f'A{n}', url, link, text)
    line(26, CREDIT, small, 28)
    line(29, 'NHS England has not endorsed this analysis. No additional rights in Emble Labs branding are granted here.', small, 25)
    table.set_landscape()
    table.fit_to_pages(1, 0)
    table.set_footer('&LEmble Labs   /   October 2026&C&8' + CREDIT +
                     '\n' + OGL + '&R&P')
    table.repeat_rows(0, 4)
    table.freeze_panes(5, 1)
    table.protect('', {'autofilter': True})
    for i, width in enumerate([14, 13, 18, 18, 13, 14, 15, 14, 15, 13, 13, 13]):
        table.set_column(i, i, width)
    for n, text, style, h in [
            (1, 'EMBLE LABS     /     PRIMARY CARE NETWORKS     /     ENGLAND     /     OCTOBER 2026', strip, 22),
            (2, 'Local missed-call peaks by network', title, 34),
            (3, 'Filter below, then enter a code on Lookup. All counts refer to eligible practices. A slash separates tied two-hour starts. Each practice counts once per measure.', body, 24),
            (4, 'The last six columns compare each practice’s missed-call peak with the network starts in C and D. The same practice can match both. See Lookup for sources and limits.', hint, 24)]:
        table.set_row(n-1, h)
        table.merge_range(f'A{n}:L{n}', text, style)
    table.set_row(4, 52)
    table.write_row('A5', ['PCN code', 'Eligible', 'Incoming peak', 'Missed peak', 'Local missed ties',
                           'Incoming peaks match', 'Matches incoming', 'Outside incoming',
                           'Matches missed', 'Either or both', 'Both', 'Neither'],
                    fmt(navy, white, 10, True, 'center'))
    table.autofilter(f'A5:L{last}')
    formats = [[fmt(bg, navy, 11, i in (0, 9), 'center') for i in range(12)] for bg in (white, ivory)]
    for n, record in enumerate(rows.values(), 6):
        table.set_row(n-1, 32 if '/' in record[3] or '/' in record[2] else 20)
        for i, item in enumerate(record):
            table.write(n-1, i, item, formats[n % 2][i])
    book.close()


if __name__ == '__main__':
    build()
