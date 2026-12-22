import pathlib

import pytest

from spell_cu import loosekey

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope='module')
def cu():
    return loosekey.load([ROOT / 'data/cu.tsv'], ROOT / 'tables/cu-civic.tsv', exclude=['unsure'])


def test_small_lexicon():
    lex = loosekey.Lexicon([('ра́зꙋмъ', 5), ('бжⷭ҇твеннагѡ', 3)])
    assert lex.lookup('Ра́зꙋмъ') == ('exact', ['ра́зꙋмъ'])
    assert lex.lookup('разꙋмъ') == ('accent', ['ра́зꙋмъ'])
    assert lex.lookup('разумъ') == ('variant', ['ра́зꙋмъ'])
    assert lex.lookup('бж҃твеннагѡ') == ('variant', ['бжⷭ҇твеннагѡ'])
    assert lex.lookup('рѡза') == ('unknown', [])


def test_most_frequent_first():
    lex = loosekey.Lexicon([('рабѡ́въ', 1), ('рабо́въ', 9)])
    assert lex.lookup('рабоⷡ').words == ['рабо́въ', 'рабѡ́въ']


@pytest.mark.parametrize('word, status, first', [
    ('глаго́летсѧ', 'exact', 'глаго́летсѧ'),
    ('глаголетсѧ', 'accent', 'глаго́летсѧ'),
    ('бж҃твеннагѡ', 'variant', 'бжⷭ҇твеннагѡ'),
    ('є҆диноⷨ', 'variant', 'є҆ди́номъ'),
    ('чл҃къ', 'variant', 'чл҃вѣ́къ'),
    ('дн҃ь', 'variant', 'де́нь'),
    ('чюдеса̀', 'variant', 'чꙋдеса̀'),
    ('па́велъ', 'variant', 'па́ѵелъ'),
    ('прⷪ҇ркъ', 'variant', 'прⷪ҇ро́къ'),
])
def test_real_dictionary(cu, word, status, first):
    match = cu.lookup(word)
    assert (match.status, match.words[0]) == (status, first)


@pytest.mark.parametrize('word', ['абракадабра', 'глаго́лжтсѧ', 'бжгвеннагѡ', 'щ҃ф'])
def test_garbage_is_unknown(cu, word):
    assert cu.lookup(word).status == 'unknown'
