import os
import pathlib
import shutil
import subprocess
import unicodedata

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
# spell-tools is taken from $SPELL_TOOLS, PATH or the neighbouring checkout
BUILDER = os.environ.get('SPELL_TOOLS') or shutil.which('spell-tools') or shutil.which(
    ROOT.parent / 'spell-tools/spell-tools')
pytestmark = pytest.mark.skipif(not (shutil.which('hunspell') and BUILDER), reason='no hunspell or spell-tools')


@pytest.fixture(scope='module')
def dist(tmp_path_factory):
    out = tmp_path_factory.mktemp('dist')
    for variant in 'default', 'noaccent':
        subprocess.run([BUILDER, 'build', '--config', ROOT / 'dict.toml', '--out', out / variant,
                        '--variant', variant, '--target', 'hunspell'], check=True)
    return {'cu': out / 'default/hunspell/cu', 'cu-noaccent': out / 'noaccent/hunspell/cu-noaccent'}


def misspelled(dist, name, words):
    run = subprocess.run(['hunspell', '-d', dist[name], '-l'], input='\n'.join(words) + '\n', encoding='utf-8',
                         capture_output=True, check=True, env={**os.environ, 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8'})
    return run.stdout.split()


FULL = ['глаго́летсѧ', 'Глаго́летсѧ', 'ᲂу҆́бѡ', 'Оу҆́бѡ', 'гдⷭ҇ь', 'Гдⷭ҇ь', 'ГДⷭ҇Ь', 'мі́ръ', '҂ац҃ѕ', 'з҃і', 'з҃і_й', '҂ац҃ѕ_й', 'в҃_ѧ']
BARE = ['глаголетсѧ', 'разꙋмъ', 'ᲂубѡ', 'Оубѡ', 'ᲂу҆бѡ', 'мїръ', 'міръ', 'бжⷭ҇твеннагѡ']
WRONG = ['глаголжтсѧ', 'разъꙋм', 'з҃і_щ']


def test_full(dist):
    assert misspelled(dist, 'cu', FULL) == []
    assert misspelled(dist, 'cu', [unicodedata.normalize('NFD', w) for w in FULL]) == []
    assert misspelled(dist, 'cu', ['глаголетсѧ', 'разꙋмъ', *WRONG]) == ['глаголетсѧ', 'разꙋмъ', *WRONG]


def test_noaccent(dist):
    assert misspelled(dist, 'cu-noaccent', FULL + BARE) == []
    assert misspelled(dist, 'cu-noaccent', [unicodedata.normalize('NFD', w) for w in FULL + BARE]) == []
    assert misspelled(dist, 'cu-noaccent', WRONG) == WRONG
