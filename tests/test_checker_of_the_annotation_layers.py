import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from cdli_mpa_tool.checker import CONLChecker

HEADER = '#new_text=P102313\n# ID\tFORM\tSEGM\tXPOSTAG\tHEAD\tDEPREL\tMISC\n'


def messages_of(rows):
    with tempfile.NamedTemporaryFile('w', suffix='.conll', delete=False, encoding='utf-8') as annotation:
        annotation.write(HEADER + ''.join('\t'.join(row) + '\n' for row in rows))
    printed = io.StringIO()
    try:
        checker = CONLChecker(annotation.name, False)
        with redirect_stdout(printed):
            checker.check()
    finally:
        os.unlink(annotation.name)
    return checker.messages, printed.getvalue()


class CheckerOfTheAnnotationLayers(unittest.TestCase):
    def test_a_text_with_a_partial_tree_and_good_keys_is_correct(self):
        messages, printed = messages_of([
            ('o.1.1', '1(gesz2)', '1(gesz)[sixty]', 'NU', 'o.1.4', 'nummod', '_'),
            ('o.1.4', 'udu', 'udu[sheep]', 'N', '_', '_', '_'),
            ('r.1.1', 'be-li2-a-zu', 'Beliazu[1]', 'PN', '_', '_', 'SentB=Y|Role=receiver'),
        ])
        self.assertEqual([message for message in messages if message[0] != 'Info'], [])
        self.assertIn('has correct format', printed)

    def test_a_misc_fault_is_printed_as_an_error_with_its_line(self):
        messages, printed = messages_of([
            ('o.1.1', 'udu', 'udu[sheep]', 'N', '_', '_', 'Qty=1'),
        ])
        self.assertEqual([(message[0], message[1]) for message in messages], [('Error', 3)])
        self.assertIn('\nError: The MISC key Qty in line number 3 in file', printed)
        self.assertIn('in line number 3 in file', printed)
        self.assertNotIn('has correct format', printed)

    def test_a_head_outside_the_text_is_printed_as_an_error(self):
        messages, printed = messages_of([
            ('o.1.1', '1(disz)', '1(disz)[one]', 'NU', 'o.5.1', 'nummod', '_'),
        ])
        self.assertEqual([message[0] for message in messages], ['Error'])
        self.assertIn('The head o.5.1 of the word o.1.1 in line number 3 in file', printed)

    def test_empty_extra_columns_are_a_warning_and_the_row_is_still_read(self):
        messages, printed = messages_of([
            ('o.1.1', 'udu', 'udu[sheep]', 'N', '_', '_', 'Qty=1', '_', '_'),
        ])
        self.assertEqual(sorted(message[0] for message in messages), ['Error', 'Warning'])

    def test_extra_columns_with_values_are_an_error(self):
        messages, printed = messages_of([
            ('o.1.1', 'udu', 'udu[sheep]', 'N', '_', '_', '_', 'x'),
        ])
        self.assertEqual([message[0] for message in messages], ['Error'])
        self.assertIn('has 8 columns', printed)

    def test_the_messages_of_the_segm_check_keep_their_wording(self):
        messages, printed = messages_of([
            ('o.1.1', 'udu', 'udu sheep', 'N', '_', '_', '_'),
        ])
        self.assertIn('The segm udu sheep in line number 3 in file', printed)
        self.assertIn('does not follow the format', printed)


    def test_the_golden_example_of_cdli_conll_v2_has_no_message(self):
        example = os.path.join(os.path.dirname(__file__), 'data', 'cdli_conll_v2.conll')
        checker = CONLChecker(example, False)
        with redirect_stdout(io.StringIO()):
            checker.check()
        self.assertEqual([message for message in checker.messages if message[0] != 'Info'], [])


if __name__ == '__main__':
    unittest.main()
