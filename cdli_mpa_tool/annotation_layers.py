# coding=utf-8
"""Rules of CDLI-CoNLL v2 for the columns HEAD, DEPREL and MISC."""
import re
from collections import namedtuple

EMPTY_COLUMN = '_'
ROOT_OF_THE_TREE = '0'
SEPARATOR_OF_THE_MISC_ITEMS = '|'
SEPARATOR_OF_THE_WORD_IDS_OF_SUMS = ','
SENTENCE_START = 'SentB=Y'
PLACE_OF_THE_LINE_NUMBER = '{where}'

WordOfTheTree = namedtuple('WordOfTheTree', 'line_number word_id head deprel misc')

NAMES_OF_THE_ROLES_TRIED_FROM_27_NOVEMBER_2026 = (
    'giver', 'receiver', 'conveyor', 'sealer', 'overseer', 'authoriser',
    'witness', 'on_behalf_of',
    'theme', 'price', 'purpose', 'material', 'product', 'means',
    'none',
)

PATTERN_AND_DESCRIPTION_OF_THE_VALUE_OF_EACH_MISC_KEY = {
    'SentB': (re.compile(r'^Y$'), 'Y'),
    'Lang': (re.compile(r'^[a-z]+(-[a-z0-9]+)*$'),
             'an ATF language code such as sux or akk-x-oldbab'),
    'Person': (re.compile(r'^[A-Z][0-9]+$'),
               'a registry number: one capital letter and digits, such as R57'),
    'Role': (re.compile(r'^[a-z]+(_[a-z]+)*$'),
             'a role name in small letters with _ for spaces, such as on_behalf_of'),
    'Frame': (re.compile(r'^([A-Z]+(_[A-Z]+)*|none)$'),
              'a frame name in capitals with _ for spaces, such as RECEIVE, or none'),
    'Sums': (re.compile(r'^[^,\s|]+(,[^,\s|]+)*$'),
             'word ids joined by commas, such as o.1.1,o.2.1'),
}


def items_of_the_misc_column(misc):
    if misc in (EMPTY_COLUMN, ''):
        return []
    return misc.split(SEPARATOR_OF_THE_MISC_ITEMS)


def value_of_a_misc_key(misc, key):
    for item in items_of_the_misc_column(misc):
        key_of_the_item, separator, value = item.partition('=')
        if separator and key_of_the_item == key:
            return value
    return None


def faults_of_the_misc_column(misc):
    """(level, message) for each item of one MISC cell that breaks the rules."""
    faults = []
    keys_already_in_the_cell = set()
    for item in items_of_the_misc_column(misc):
        key, separator, value = item.partition('=')
        if not separator or not key or not value:
            faults.append(('Error', 'The MISC item "{0}" {{where}} is not written Key=Value'.format(item)))
            continue
        if key in keys_already_in_the_cell:
            faults.append(('Error', 'The MISC key {0} {{where}} is written twice'.format(key)))
            continue
        keys_already_in_the_cell.add(key)
        if key not in PATTERN_AND_DESCRIPTION_OF_THE_VALUE_OF_EACH_MISC_KEY:
            faults.append(('Error', 'The MISC key {0} {{where}} is not a key of CDLI-CoNLL; the keys are {1}'.format(
                key, ', '.join(sorted(PATTERN_AND_DESCRIPTION_OF_THE_VALUE_OF_EACH_MISC_KEY)))))
            continue
        pattern, description = PATTERN_AND_DESCRIPTION_OF_THE_VALUE_OF_EACH_MISC_KEY[key]
        if not pattern.match(value):
            faults.append(('Error', 'The value "{0}" of the MISC key {1} {{where}} is not {2}'.format(
                value, key, description)))
        elif key == 'Role' and value not in NAMES_OF_THE_ROLES_TRIED_FROM_27_NOVEMBER_2026:
            faults.append(('Warning', 'The role "{0}" {{where}} is not in the list of roles: {1}'.format(
                value, ', '.join(NAMES_OF_THE_ROLES_TRIED_FROM_27_NOVEMBER_2026))))
    return faults


def starts_a_sentence(word):
    return SENTENCE_START in items_of_the_misc_column(word.misc)


def sentence_number_of_each_word(words):
    sentence_number_of_the_word = {}
    sentence_number = 0
    for position, word in enumerate(words):
        if position > 0 and starts_a_sentence(word):
            sentence_number += 1
        sentence_number_of_the_word.setdefault(word.word_id, sentence_number)
    return sentence_number_of_the_word


def faults_of_the_tree(words):
    """(level, line number, message) for heads, relations, sentences and Sums of a whole text."""
    faults = []
    head_of_the_word = {}
    for word in words:
        head_of_the_word.setdefault(word.word_id, word.head)

    for word in words:
        if word.head == EMPTY_COLUMN:
            if word.deprel != EMPTY_COLUMN:
                faults.append(('Error', word.line_number,
                               'The relation {0} of the word {1} {{where}} has no head'.format(
                                   word.deprel, word.word_id)))
            continue
        if word.head != ROOT_OF_THE_TREE and word.head not in head_of_the_word:
            faults.append(('Error', word.line_number,
                           'The head {0} of the word {1} {{where}} is no word of the text'.format(
                               word.head, word.word_id)))
        elif word.deprel == EMPTY_COLUMN:
            faults.append(('Warning', word.line_number,
                           'The word {0} {{where}} has a head and no relation'.format(word.word_id)))

    words_in_a_cycle_already_reported = set()
    line_number_of_the_word = {word.word_id: word.line_number for word in reversed(words)}
    for word in words:
        words_on_the_way = []
        current_word = word.word_id
        while current_word not in (EMPTY_COLUMN, ROOT_OF_THE_TREE) \
                and current_word in head_of_the_word and current_word not in words_on_the_way:
            words_on_the_way.append(current_word)
            current_word = head_of_the_word[current_word]
        if current_word not in words_on_the_way:
            continue
        cycle = words_on_the_way[words_on_the_way.index(current_word):]
        if not words_in_a_cycle_already_reported.intersection(cycle):
            faults.append(('Error', line_number_of_the_word[cycle[0]],
                           'The heads {{where}} form a cycle: {0}'.format(' -> '.join(cycle + [current_word]))))
        words_in_a_cycle_already_reported.update(cycle)

    sentence_number_of_the_word = sentence_number_of_each_word(words)
    if len(set(sentence_number_of_the_word.values())) > 1:
        for word in words:
            if word.head in (EMPTY_COLUMN, ROOT_OF_THE_TREE) or word.head not in sentence_number_of_the_word:
                continue
            if sentence_number_of_the_word[word.head] != sentence_number_of_the_word[word.word_id]:
                faults.append(('Error', word.line_number,
                               'The head {0} of the word {1} {{where}} lies in another sentence; '
                               'either the head or a {2} mark is wrong'.format(
                                   word.head, word.word_id, SENTENCE_START)))

    for word in words:
        sums = value_of_a_misc_key(word.misc, 'Sums')
        if sums is None:
            continue
        for word_id_in_the_sum in sums.split(SEPARATOR_OF_THE_WORD_IDS_OF_SUMS):
            if word_id_in_the_sum and word_id_in_the_sum not in head_of_the_word:
                faults.append(('Error', word.line_number,
                               'Sums of the word {0} {{where}} names {1}, which is no word of the text'.format(
                                   word.word_id, word_id_in_the_sum)))
    return faults
