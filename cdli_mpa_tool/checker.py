# coding=utf-8
import codecs
import click
import collections
import re

from cdli_mpa_tool.morph_dict import *
from cdli_mpa_tool.annotation_layers import (
    PLACE_OF_THE_LINE_NUMBER, WordOfTheTree, faults_of_the_misc_column, faults_of_the_tree)

VERB_STEM_AND_NON_FINITE_SUFFIX = ["RDP", "PF", "PL", "ABS", "PT", "F"]


def counts_of_the_slots(segm, xpostag):
    """(dashes of SEGM, dots of XPOSTAG), the two counts the slot check compares.
    NF has no segment of its own. The shared cases are in tests/data/segm_cases.tsv."""
    segm_without_guide_word = re.sub(r"(?<=[A-Za-z0-9_)'])\[(?!-)[^\]]*\]", "[]", segm)
    return segm_without_guide_word.count('-'), len([tag for tag in xpostag.split('.') if tag != 'NF']) - 1


class CONLChecker:
    def __init__(self, pathname, verbose):
        self.inputFileName = pathname
        self.verbose = verbose
        self.iscorrect = True
        self.__reset__()

    def __reset__(self):
        self.surfaceMode = ''
        self.inEnvelope = ''
        self.column = ''
        self.IDlist = []
        self.wordsOfTheTree = []
        self.messages = []

    def report(self, level, message, line_number=None):
        click.echo('\n{0}: {1}'.format(level, message))
        self.messages.append((level, line_number, message))

    def __check_the_columns_of_the_annotation_layers(self, columns, line_number):
        if len(columns) > 7:
            extra_columns_are_empty = all(column in ('_', '') for column in columns[7:])
            self.report('Warning' if extra_columns_are_empty else 'Error',
                        'The line number {0} in file {1} has {2} columns; CDLI-CoNLL has 7: '
                        'ID FORM SEGM XPOSTAG HEAD DEPREL MISC.'.format(line_number, self.inputFileName, len(columns)),
                        line_number)
            self.iscorrect = False
            if not extra_columns_are_empty:
                return
            columns = columns[:7]
        if len(columns) < 7:
            self.report('Warning', 'The line number {0} in file {1} has {2} columns; CDLI-CoNLL has 7: '
                        'ID FORM SEGM XPOSTAG HEAD DEPREL MISC.'.format(line_number, self.inputFileName, len(columns)),
                        line_number)
            self.iscorrect = False
            return
        word_id, form, segm, xpostag, head, deprel, misc = columns
        self.wordsOfTheTree.append(WordOfTheTree(line_number, word_id, head, deprel, misc))
        for level, message in faults_of_the_misc_column(misc):
            self.report(level, self.__message_with_its_place(message, line_number), line_number)
            self.iscorrect = False

    def __check_the_tree_of_the_whole_text(self):
        for level, line_number, message in faults_of_the_tree(self.wordsOfTheTree):
            self.report(level, self.__message_with_its_place(message, line_number), line_number)
            self.iscorrect = False

    def __message_with_its_place(self, message, line_number):
        place = 'in line number {0} in file {1}'.format(line_number, self.inputFileName)
        return message.replace(PLACE_OF_THE_LINE_NUMBER, place, 1) + '.'

    def check(self):
        if self.verbose:
            self.report('Info', 'Checking file {0}.'.format(self.inputFileName))
        with codecs.open(self.inputFileName, 'r', 'utf-8') as openedFile:
            total_lines = 0
            for (i, line) in enumerate(openedFile):
                self.__parse(i+1, line.strip())
                total_lines += 1
            if total_lines < 2:
                self.report('Error', 'The first 2 lines of the file {0} are not present.'.format(
                        self.inputFileName))
                self.iscorrect = False
            if len(self.IDlist) != len(set(self.IDlist)):
                self.report('Error', 'File {0} : IDs generated are not unique'.format(
                        self.inputFileName))
                duplicates = [item for item, count in
                              collections.Counter(self.IDlist).items() if
                              count > 1]
                click.echo('\n Duplicate IDs : {0}.'.format(duplicates))
                self.messages.append(('Error', None, 'Duplicate IDs : {0}.'.format(duplicates)))
                self.iscorrect = False
            self.__check_the_tree_of_the_whole_text()
            if self.iscorrect:
                self.report('Info', 'The file {0} has correct format.'.format(
                    self.inputFileName))

    def __check_segm_xpostag(self, segm, xpostag, linenumber):
        if xpostag == '_' and segm in ('_', '_[_]'):
            return
        count_dash, count_dot = counts_of_the_slots(segm, xpostag)
        if count_dot != count_dash:
            self.report('Warning', 'The xpostag dot count {0} in line number {1} in file {2} does not match '
                                   'with segm dash count {3}.'
                    .format(count_dot, linenumber, self.inputFileName, count_dash))
            self.iscorrect = False
        xpostag_pattern = r"^(([A-Z0-9]+)(\-([A-Z0-9]+))*)(\.([A-Z0-9]+)(\-([A-Z0-9]+))*)+|[A-Z]+$"
        # check xpostag
        if not re.compile(xpostag_pattern).match(xpostag):
            self.report('Error', 'The xpostag {0} in line number {1} in file {2} does not follow the format "{3}".'
                    .format(xpostag, linenumber, self.inputFileName,
                            xpostag_pattern))
            self.iscorrect = False
        xpostag_splitted = xpostag.split(".")
        xpostag_part_len = len(xpostag_splitted)
        postag_pos = -1
        for i in range(xpostag_part_len):
            if xpostag_splitted[i] in ALL_POSTAGS:
                postag_pos = i
                break
        if postag_pos == -1:
            self.report('Error', 'The xpostag {0} in line number {1} in file {2} does not have a base postag '
                                 'out of "{3}".'
                    .format(xpostag, linenumber, self.inputFileName,
                            ALL_POSTAGS))
            self.iscorrect = False
        elif postag_pos != 0 and (
                xpostag_splitted[postag_pos] not in SPECIAL_POSTAGS):
            self.report('Error', 'The xpostag {0} in line number {1} in file {2} has a prefix but {3} is not a '
                                 'verb postag.'
                    .format(xpostag, linenumber, self.inputFileName,
                            xpostag_splitted[postag_pos]))
            self.iscorrect = False
        else:
            isVerb = False
            if xpostag_splitted[postag_pos] in SPECIAL_POSTAGS:
                isVerb = True
            prefix_list = xpostag_splitted[:postag_pos]
            suffix_list = xpostag_splitted[(postag_pos + 1):]
            if isVerb:
                verb_prefix_in_the_chain = re.compile(
                    r"^([123]-(SG|PL)(-(H|NH))?(-(A|P|S|L3|OB))?|DAT|COM|ABL|TERM|L1|L2|L3)$")
                takes_nominal_suffixes = 'NF' in prefix_list or 'SUB' in suffix_list
                for p in prefix_list:
                    if p not in VERB_PREFIX and not verb_prefix_in_the_chain.match(p):
                        self.report('Error', u'The xpostag {0} in line number {1} in file {2} has a prefix {3} '
                                             u'not in verb postag prefix list {4}.'
                                .format(xpostag, linenumber,
                                        self.inputFileName, p,
                                        VERB_PREFIX))
                        self.iscorrect = False
                for s in suffix_list:
                    if s in VERB_STEM_AND_NON_FINITE_SUFFIX:
                        continue
                    if takes_nominal_suffixes and s in NOUN_MORPHS:
                        continue
                    if s not in VERB_SUFFIX:
                        self.report('Error', u'The xpostag {0} in line number {1} in file {2} has a suffix {3} '
                                             u'not in verb postag suffix list {4}.'
                                .format(xpostag, linenumber,
                                        self.inputFileName, s,
                                        VERB_SUFFIX))
                        self.iscorrect = False
            else:
                for s in suffix_list:
                    if s not in NOUN_MORPHS:
                        self.report('Error', u'The xpostag {0} in line number {1} in file {2} has a suffix {3} '
                                             u'not in noun postag suffix list {4}.'
                                .format(xpostag, linenumber,
                                        self.inputFileName, s,
                                        NOUN_MORPHS))
                        self.iscorrect = False
        # check segm
        segm_pattern = r"^(([a-z0-9]+)((\-[a-z0-9]+)|(\[\-[a-z0-9]+\]))*\-)?[A-Za-z0-9_\(\)\@\/']+\[(~*[a-z0-9_\-]*|[A-Z][0-9]+)(\/\/[a-z0-9_\-]+)?\]((\-'*[a-z0-9]+)|(\[\-'*[a-z0-9]+\])|(\[\-ø\]))*$"
        if segm.count('[') != segm.count(']'):
            self.report('Error', u'The segm {0} in line number {1} in file {2} has {3} opening and {4} closing '
                                 u'square brackets.'
                    .format(segm, linenumber, self.inputFileName, segm.count('['), segm.count(']')))
            self.iscorrect = False
        elif not re.compile(segm_pattern).match(segm):
            self.report('Error', u'The segm {0} in line number {1} in file {2} does not follow the format "{3}".'
                    .format(segm, linenumber, self.inputFileName,
                            segm_pattern))
            self.iscorrect = False

    def check_line(self, linenumber, line):
        if len(line) == 0:
            self.report('Warning', u"Empty line in file {0} linenumber {1}."
                        .format(self.inputFileName, linenumber), linenumber)
            self.iscorrect = False
        else:
            line_splitted = line.split('\t')
            if len(line_splitted) < 4:
                self.report('Error', u"No field should be empty in file {0} linenumber {1} (An underscore "
                                     u"should be added in fields where we can't add something)."
                            .format(self.inputFileName, linenumber), linenumber)
                self.iscorrect = False
            else:
                segm = line_splitted[2]
                xpostag = line_splitted[3]
                self.__check_segm_xpostag(segm, xpostag, linenumber)
                self.__check_the_columns_of_the_annotation_layers(line_splitted, linenumber)
            if len(line_splitted) > 0:
                id_form = line_splitted[0]
                id_pattern = r"^e?(o|r|t|b|l|ri|(s?[a-z]?[0-9]?))\.((col|b)[0-9]'?\.)?[0-9]+'?\.[0-9]+$"
                if not re.compile(id_pattern).match(id_form):
                    self.report('Error', u'The id {0} in line number {1} in file {2} does not follow the Conll '
                                         u'format "{3}".'
                            .format(id_form, linenumber, self.inputFileName,
                                    id_pattern))
                    self.iscorrect = False
                self.IDlist.append(id_form)

    def __parse(self, linenumber, line):
        p_pattern = r"^#new_text=[a-zA-Z0-9]+\s*$"
        heading_pattern = r"#\s+ID\s+FORM\s+SEGM\s+XPOSTAG\s+HEAD\s+DEPREL\s+MISC\s*"
        automated_annotation_comment_pattern = r"^# automated annotation:.*$"
    
        if linenumber == 1 and not re.compile(p_pattern).match(line):
            self.report('Error', 'The line number {0} in file {1} does not follow the Conll format "{2}".'
                    .format(linenumber, self.inputFileName, p_pattern))
            self.iscorrect = False
        elif linenumber >= 2:
            # Check for automated annotation comment or heading pattern on or after line 2
            if line.startswith('#') and not re.compile(heading_pattern).match(line):
                pass
            elif re.compile(heading_pattern).match(line) and len(self.IDlist) == 0:
                # It's the heading line and no IDs have been processed yet, indicating the header is in the correct position
                pass
            else:
                # Process actual data lines or raise errors for incorrectly formatted lines
                self.check_line(linenumber, line)
