"""Run python3 -B -m unittest test_names from pcn/. No download needed."""
import csv
from pathlib import Path
import unittest

import names


class NetworkLabels(unittest.TestCase):
    def test_published_table(self):
        path = Path(__file__).with_name('names.csv')
        data = names.verified(path, 'db120f91b8a722f1e26fdc737cf8618ee8210a49eb35d20493a122b26bdd5217')
        header, *rows = csv.reader(data.decode('utf-8').splitlines())
        self.assertEqual(tuple(header), names.FIELDS)
        self.assertEqual(len(rows), 1092)
        self.assertEqual([k for k, _, _ in rows], names.codes())
        self.assertEqual([row for row in rows if not all(row)], [['U49727', '', '']])
        lookup = {key: (name, board) for key, name, board in rows}
        self.assertEqual(lookup['U00000'][0], 'WEST NORWICH PCN')
        self.assertEqual(lookup['U35980'][0], 'CENTRAL LIVERPOOL PCN')
        self.assertEqual([k for k, n, _ in rows if n == 'GRAND UNION PCN'], ['U09187', 'U41025'])
        self.assertNotEqual(lookup['U09187'][1], lookup['U41025'][1])
        self.assertEqual([k for k, _, b in rows if ' | ' in b], ['U41591'])

    def test_exact_codes_and_sorted_distinct_boards(self):
        source = [('U12345', 'East', b) for b in ['Z', 'A', 'Z']]
        source.append(('U', 'East', 'X'))
        self.assertEqual(names.join(['U12340', 'U12345'], source),
                         [('U12340', '', ''), ('U12345', 'East', 'A | Z')])

    def test_conflict_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            names.join(['U12345'], [('U12345', n, 'North') for n in ('One', 'Two')])

    def test_rejects_unsafe_or_missing_fields(self):
        for bad in ('', ' ', '=A1', '+1', '-1', '@A1', ' | ', 'x|y', 'x\ny', '\t=1'):
            for label in [('U12345', bad, 'North'), ('U12345', 'East', bad)]:
                with self.subTest(label=label), self.assertRaisesRegex(ValueError, 'Invalid'):
                    names.join(['U12345'], [label])

    def test_wrong_archive_fails_before_parsing(self):
        with self.assertRaisesRegex(ValueError, 'Expected the October 2026 source'):
            list(names.labels(names.NETWORKS))


if __name__ == '__main__':
    unittest.main()
