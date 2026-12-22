import pathlib
import re

import pytest

from spell_cu import loosekey, orth

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAGS = {'-', 'abbr', 'num', 'rare', 'titlo', 'unsure', 'var'}
SOURCES = set(re.findall(r'^## `([a-z0-9-]+)`', (ROOT / 'SOURCES.md').read_text(encoding='utf-8'), re.M))


@pytest.mark.parametrize('path', sorted(ROOT.glob('data/*.tsv')), ids=lambda p: p.name)
def test_format(path):
    raw = path.read_bytes()
    assert raw.endswith(b'\n') and b'\r' not in raw
    lines = [line for line in raw.decode('utf-8').splitlines() if not line.startswith('#')]
    assert lines == sorted(set(lines))
    for form, tags, source in loosekey.rows(path):
        assert form == orth.nfc(form) and not re.search(r'[\s0-9]', form)
        assert set(tags.split(',')) <= TAGS
        assert set(source.split(',')) <= SOURCES


def test_forms_are_synodal():
    for form, tags, _ in loosekey.rows(ROOT / 'data/cu.tsv'):
        assert 'abbr' in tags or orth.problems(form) in ([], ['nostress']), form


def test_numerals():
    forms = [form for form, *_ in loosekey.rows(ROOT / 'data/numerals.tsv')]
    assert len([f for f in forms if '_' not in f]) == 9999
    assert {'а҃', 'рк҃є', '҂а҃', '҂ац҃ѕ', 'з҃і_й', 'в҃_ѧ'} <= set(forms)


def test_civic_table():
    table = {form: rest for form, *rest in loosekey.rows(ROOT / 'tables/cu-civic.tsv')}
    assert table['гл҃етсѧ'][:2] == ['глаго́летсѧ', 'глаго́летсѧ'.replace('ѧ', 'я')]
    assert table['бг҃ъ'][:2] == ['бо́гъ', 'бог']
