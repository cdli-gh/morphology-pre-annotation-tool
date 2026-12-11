import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from cdli_mpa_tool.annotation_layers import (
    WordOfTheTree, faults_of_the_misc_column, faults_of_the_tree)


def levels_of(faults):
    return [fault[0] for fault in faults]


def word(word_id, head='_', deprel='_', misc='_', line_number=0):
    return WordOfTheTree(line_number, word_id, head, deprel, misc)


class MiscColumn(unittest.TestCase):
    def test_an_empty_cell_has_no_fault(self):
        self.assertEqual(faults_of_the_misc_column('_'), [])
        self.assertEqual(faults_of_the_misc_column(''), [])

    def test_the_keys_of_cdli_conll_with_good_values_have_no_fault(self):
        for misc in ('SentB=Y', 'Lang=akk', 'Lang=akk-x-oldbab', 'Person=R57', 'Role=receiver',
                     'Role=on_behalf_of', 'Role=none', 'Frame=RECEIVE', 'Frame=ALLOCATE_RATION',
                     'Frame=none', 'Sums=o.1.1,o.2.1', 'SentB=Y|Lang=sux-x-emesal|Role=giver'):
            self.assertEqual(faults_of_the_misc_column(misc), [], misc)

    def test_an_item_without_a_value_is_an_error(self):
        for misc in ('SentB', 'SentB=', '=Y', 'SentB=Y|'):
            self.assertIn('Error', levels_of(faults_of_the_misc_column(misc)), misc)

    def test_an_unknown_key_is_an_error_that_names_the_keys(self):
        faults = faults_of_the_misc_column('Qty=1')
        self.assertEqual(levels_of(faults), ['Error'])
        self.assertIn('Qty', faults[0][1])
        self.assertIn('SentB', faults[0][1])

    def test_a_key_written_twice_is_an_error(self):
        self.assertEqual(levels_of(faults_of_the_misc_column('Role=giver|Role=receiver')), ['Error'])

    def test_malformed_values_are_errors(self):
        for misc in ('SentB=N', 'Lang=Akkadian', 'Person=57', 'Person=R', 'Role=on behalf of',
                     'Role=Receiver', 'Frame=receive', 'Sums=o.1.1,,o.2.1', 'Sums=o.1.1 o.2.1'):
            self.assertEqual(levels_of(faults_of_the_misc_column(misc)), ['Error'], misc)

    def test_a_role_outside_the_list_is_a_warning(self):
        self.assertEqual(levels_of(faults_of_the_misc_column('Role=shepherd')), ['Warning'])


class Tree(unittest.TestCase):
    def test_a_partial_tree_of_numerals_has_no_fault(self):
        words = [
            word('o.1.1', 'o.1.4', 'nummod'),
            word('o.1.2', 'o.1.1', 'acl'),
            word('o.1.3', 'o.1.2', 'nummod'),
            word('o.1.4'),
            word('o.2.1', 'o.2.2', 'nummod'),
            word('o.2.2'),
            word('r.2.1', '0', 'root'),
            word('l.1.1', 'r.2.1', 'total'),
            word('l.1.2', 'l.1.1', 'nummod'),
        ]
        self.assertEqual(faults_of_the_tree(words), [])

    def test_a_head_that_is_no_word_of_the_text_is_an_error(self):
        faults = faults_of_the_tree([word('o.1.1', 'o.9.9', 'nummod', line_number=3), word('o.1.2')])
        self.assertEqual([(fault[0], fault[1]) for fault in faults], [('Error', 3)])

    def test_a_relation_without_a_head_is_an_error(self):
        self.assertEqual(levels_of(faults_of_the_tree([word('o.1.1', '_', 'nummod')])), ['Error'])

    def test_a_head_without_a_relation_is_a_warning(self):
        self.assertEqual(levels_of(faults_of_the_tree([word('o.1.1', 'o.1.2'), word('o.1.2')])), ['Warning'])

    def test_a_cycle_is_reported_once(self):
        words = [word('o.1.1', 'o.1.2', 'dep'), word('o.1.2', 'o.1.3', 'dep'), word('o.1.3', 'o.1.1', 'dep')]
        faults = faults_of_the_tree(words)
        self.assertEqual(levels_of(faults), ['Error'])
        self.assertIn('cycle', faults[0][2])

    def test_a_word_that_is_its_own_head_is_a_cycle(self):
        self.assertEqual(levels_of(faults_of_the_tree([word('o.1.1', 'o.1.1', 'dep')])), ['Error'])

    def test_an_empty_word_id_makes_no_cycle(self):
        self.assertEqual(faults_of_the_tree([word('_'), word('o.1.1')]), [])

    def test_a_head_in_another_marked_sentence_is_an_error(self):
        words = [word('o.1.1', 'o.2.1', 'nsubj'), word('o.2.1', '0', 'root', misc='SentB=Y')]
        faults = faults_of_the_tree(words)
        self.assertEqual(levels_of(faults), ['Error'])
        self.assertIn('SentB=Y', faults[0][2])

    def test_a_mark_on_the_first_word_opens_no_second_sentence(self):
        words = [word('o.1.1', 'o.2.1', 'nsubj', misc='SentB=Y'), word('o.2.1', '0', 'root')]
        self.assertEqual(faults_of_the_tree(words), [])

    def test_sums_that_names_a_word_outside_the_text_is_an_error(self):
        words = [word('o.1.1'), word('l.1.1', misc='Sums=o.1.1,o.7.1', line_number=12)]
        faults = faults_of_the_tree(words)
        self.assertEqual([(fault[0], fault[1]) for fault in faults], [('Error', 12)])
        self.assertIn('o.7.1', faults[0][2])


if __name__ == '__main__':
    unittest.main()
