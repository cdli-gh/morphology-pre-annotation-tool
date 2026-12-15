import io
import json
import os

import pytest

from cdli_mpa_tool import annotate
from cdli_mpa_tool.annotate import CONLLAnnotator

HEADER = "# ID\tFORM\tSEGM\tXPOSTAG\tHEAD\tDEPREL\tMISC\n"
COMMENT = "# automated_annotation: POS; NE; lemmata; morph\n"

ANNOTATED = "#new_text=P000001\n" + HEADER + "o.1.1\tlugal\tlugal[king]\tN\n"
PLAIN = "#new_text=P000002\n" + HEADER + "o.1.1\tlugal\no.1.2\te2\n"
PLAIN_ANNOTATED = "#new_text=P000002\n" + COMMENT + HEADER + "o.1.1\tlugal\tlugal[king]\tN\no.1.2\te2\n"


@pytest.fixture
def dictionary_folder(tmp_path, monkeypatch):
    """Keep the annotation dictionary out of the user's home folder."""
    folder = tmp_path / 'dictionary'
    monkeypatch.setattr(annotate, 'FOLDER', str(folder))
    monkeypatch.setattr(annotate, 'JSON_PATH', str(folder / annotate.DICT_JSON))
    return folder


def test_annotate_string_returns_the_output_file(dictionary_folder):
    CONLLAnnotator().annotate_string(ANNOTATED)

    assert CONLLAnnotator().annotate_string(PLAIN) == PLAIN_ANNOTATED


def test_annotate_stream_reads_any_iterable_of_lines(dictionary_folder):
    CONLLAnnotator().annotate_stream(io.StringIO(ANNOTATED))

    assert CONLLAnnotator().annotate_stream(io.StringIO(PLAIN)) == PLAIN_ANNOTATED


def test_annotate_string_stores_what_it_learns(dictionary_folder):
    CONLLAnnotator().annotate_string(ANNOTATED)

    with open(os.path.join(str(dictionary_folder), annotate.DICT_JSON), encoding='utf-8') as f:
        assert json.load(f) == {'lugal': [{'annotation': ['lugal[king]', 'N'], 'count': 1}]}


def test_annotate_string_writes_no_output_file(dictionary_folder, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    CONLLAnnotator().annotate_string(PLAIN)

    assert sorted(os.listdir(str(tmp_path))) == ['dictionary']


def test_process_writes_the_same_output(dictionary_folder, tmp_path):
    """The file mode used by the CLI builds its output the same way."""
    CONLLAnnotator().annotate_string(ANNOTATED)
    infile = tmp_path / 'P000002.conll'
    infile.write_text(PLAIN, encoding='utf-8')

    CONLLAnnotator(str(infile)).process()

    assert (tmp_path / 'output' / 'P000002.conll').read_text(encoding='utf-8') == PLAIN_ANNOTATED
    assert CONLLAnnotator().annotate_string(PLAIN) == PLAIN_ANNOTATED
