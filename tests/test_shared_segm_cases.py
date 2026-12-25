import csv
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from cdli_mpa_tool.checker import counts_of_the_slots

SHARED_SEGM_CASES = os.path.join(os.path.dirname(__file__), 'data', 'segm_cases.tsv')


class SharedSegmCasesTests(unittest.TestCase):
    def test_the_slot_check_agrees_with_each_case(self):
        with open(SHARED_SEGM_CASES, encoding='utf-8', newline='') as cases:
            for case in csv.DictReader(cases, delimiter='\t'):
                with self.subTest(segm=case['segm'], xpostag=case['xpostag']):
                    dashes, dots = counts_of_the_slots(case['segm'], case['xpostag'])
                    self.assertEqual(dashes == dots, case['slots_agree'] == 'yes')


if __name__ == '__main__':
    unittest.main()
