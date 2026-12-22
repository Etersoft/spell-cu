#!/usr/bin/env python3
"""Build data/ and tables/ from clones of the upstream repositories (see SOURCES.md).

usage: import_sources.py DIR    DIR holds hunspell-cu, translator, cu-md-sandbox, cslavonic
"""
import collections
import importlib.util
import itertools
import multiprocessing
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spell_cu import loosekey, orth  # noqa: E402

# Books that must not vouch for a word: OCR output without proofreading, texts of unknown
# origin with the same traces of OCR, and texts typeset in civil letters.
SKIP_BOOKS = {
    'AugmentedPsalter1993': 'OCR, civil letters', 'MineyaDopolnitelnaya2018': 'OCR',
    'MineyaNovember1994': 'OCR', 'MineyaObshchayaNovomuchenikam2012': 'OCR',
    'PecherskayaMineya2007': 'OCR', 'PostnayaTriod1915': 'origin not stated, looks like OCR',
    'StJamesLiturgyBulg1948': 'half-civil orthography'}
RARE = 2          # a form met this many times or fewer is rare
FREQUENT = 20     # a rare form next to such a frequent look-alike is suspicious
CONFUSED = str.maketrans('ѣѕѳѵѷї', 'езфиии')


def corpus_text(path):
    text = path.read_text(encoding='utf-8')
    text = re.sub(r'<<[^>]*>>|\{\{[^}]*\}\}|<[^>]*>', '', text)
    return re.sub(r'[=*~\\]', '', text)


def count(path):
    """(words, words followed by a full stop) of one file."""
    text = corpus_text(path)
    dotted = [w for w in re.findall(rf'({orth.WORD.pattern})\.', text)]
    return collections.Counter(orth.words(text)), collections.Counter(orth.words(' '.join(dotted)))


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def table(path):
    for line in path.read_text(encoding='utf-8').splitlines():
        yield line.split('\t')


def write(path, header, rows):
    path.parent.mkdir(exist_ok=True)
    lines = sorted({'\t'.join(map(str, row)) for row in rows})
    path.write_text(''.join(f'# {h}\n' for h in header) + '\n'.join(lines) + '\n', encoding='utf-8')
    print(f'{path.relative_to(ROOT)}: {len(lines)}')


def numerals(units):
    """1..9999 from the 999 numerals of hunspell-cu, the way its affix rules build them."""
    yield from units
    for thousands in 'авгдєѕзиѳ':
        yield orth.THOUSAND + thousands + orth.TITLO
        for n in units:
            yield orth.THOUSAND + thousands + n


def ordinals(units):
    """з҃і_й: the ending й with every numeral, as in hunspell-cu; the other endings met in the corpus up to 999."""
    yield from (n + '_й' for n in numerals(units))
    yield from (n + '_' + ending for n in units for ending in ('ѧ', 'е', 'ю', 'гѡ', 'мъ'))


def main():
    src = pathlib.Path(sys.argv[1])
    sources = collections.defaultdict(set)
    counts, dots = collections.Counter(), collections.Counter()

    hunspell, units = set(), []
    for line in (src / 'hunspell-cu/cu.dic').read_text(encoding='utf-8').splitlines()[1:]:
        word, _, flags = line.partition('/')
        if flags:
            units.append(orth.fold(word))
        elif word.strip():
            hunspell.add(orth.fold(word.strip().replace('_', '-')))
    units = sorted(set(units))
    for word in hunspell:
        sources[word].add('hunspell-cu')

    books = [d for d in sorted((src / 'cu-md-sandbox').iterdir())
             if (d / 'chapters').is_dir() and d.name not in SKIP_BOOKS]
    files = [f for d in books for f in sorted((d / 'chapters').rglob('*.md'))]
    with multiprocessing.Pool(4) as pool:
        for words, dotted in pool.imap_unordered(count, files, chunksize=8):
            counts += words
            dots += dotted
    for word in counts:
        sources[word].add('cu-md-sandbox')

    elis = collections.Counter(orth.words(corpus_text(src / 'translator/data/elis.txt')))
    for word in elis:
        sources[word].add('elis')
    counts += elis
    given = {}
    for word, *_ in table(src / 'translator/data/cu-words-errata.txt'):
        if orth.fold(word) not in elis:
            sources[orth.fold(word)].add('translator')
    for word, expanded, _ in table(src / 'translator/data/cu-words-untitlo.txt'):
        given[orth.fold(word)] = [orth.fold(expanded), None]
    for word, civic, _ in table(src / 'translator/data/cu-words-civic.txt'):
        given[orth.fold(word)][1] = civic

    # Sort out what is spelled as Synodal orthography allows.
    good, tags, rejected = set(), collections.defaultdict(set), []
    for word in sources:
        found = orth.problems(word)
        n = counts[word]
        if orth.is_numeral(word) and word not in ('сн҃а', 'сн҃ꙋ'):
            continue
        if found and set(found) <= {'ending', 'nostress'} and n > RARE and dots[word] >= 0.8 * n:
            tags[word].add('abbr')
        elif found == ['nostress'] and n >= 5:   # clitics: предо, либо, є҆си
            pass
        elif found:
            rejected.append((word, ','.join(found), n, ','.join(sorted(sources[word]))))
            continue
        good.add(word)
        if orth.has_titlo(word):
            tags[word].add('titlo')

    by_key, by_accent = collections.defaultdict(list), collections.defaultdict(list)
    for word in good:
        by_key[loosekey.key(word)].append(word)
        by_accent[orth.unaccent(word)].append(word)
    for word in good:
        final = re.sub(f'{orth.ACUTE}$', orth.GRAVE, orth.nfd(word))
        if final != orth.nfd(word) and orth.nfc(final) in good:
            tags[word].add('var')               # stress before an enclitic: є҆гда́ же
        if counts[word] > RARE:
            continue
        tags[word].add('rare')
        if counts[word] == 2 or 'var' in tags[word]:
            continue
        plain = orth.unaccent(word)
        twins = [w for w in by_accent[plain] if w != word]
        twins += [w for w in by_key[loosekey.key(word)]
                  if w != word and orth.unaccent(w).translate(CONFUSED) == plain.translate(CONFUSED)]
        if counts[word] == 0 and sources[word] == {'translator'}:
            tags[word].add('unsure')            # corrected in the current text of the corpus
        elif max((counts[w] for w in twins), default=0) >= FREQUENT:
            tags[word].add('unsure')            # differs from a frequent word in one doubtful point

    sys.path.insert(0, str(src / 'cslavonic'))
    from cslavonic.convert import expand_titlo
    tocivic = load_module(src / 'translator/data/tocivic.py').tocivic
    rows, differ = [], 0
    for word in good - {w for w in good if 'abbr' in tags[w]}:
        expanded = expand_titlo(word)
        if re.search(r'\d', expanded):
            expanded = word
        civic = None if orth.has_titlo(expanded) else tocivic(expanded)
        upstream = given.get(word)
        if upstream:
            differ += upstream != [orth.fold(expanded), civic]
            expanded, civic = upstream
        rows.append((word, orth.fold(expanded), civic or '-', counts[word]))
    print('table rows where today\'s converters differ from the published files:', differ)

    columns = 'form <TAB> tags <TAB> source; see SOURCES.md. Written by tools/import_sources.py'
    write(ROOT / 'data/cu.tsv', [columns],
          ((w, ','.join(sorted(tags[w])) or '-', ','.join(sorted(sources[w]))) for w in good))
    write(ROOT / 'data/numerals.tsv', [columns],
          ((n, 'num,titlo' if orth.TITLO in n else 'num', 'hunspell-cu')
           for n in itertools.chain(numerals(units), ordinals(units))))
    write(ROOT / 'tables/cu-civic.tsv',
          ['form <TAB> titlos expanded <TAB> civil script <TAB> count. Written by tools/import_sources.py'], rows)
    write(ROOT / 'tables/rejected.tsv',
          ['form <TAB> problems (spell_cu.orth.problems) <TAB> count <TAB> source'], rejected)
    print('tags', dict(collections.Counter(t for w in good for t in tags[w])),
          'sources', dict(collections.Counter(s for w in good for s in sources[w])))


if __name__ == '__main__':
    main()
