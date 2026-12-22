#!/usr/bin/env python3
"""Coverage of plain Unicode texts by hunspell-cu and by this dictionary.

usage: coverage.py [--unknown N] CU.DIC TEXT...

Numerals are left out of the count. Columns: exact form; + forms that differ only in stress or
breathing; + spelling variants by the loose key; unknown. "false" is the share of misspelled words
that are not reported as unknown: every tenth word type gets one wrong letter.
"""
import argparse
import collections
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spell_cu import loosekey, orth  # noqa: E402


def misspell(word, rng):
    places = [i for i, c in enumerate(word) if c in orth.LETTERS - set('ъьᲂ')]
    i = rng.choice(places)
    return word[:i] + rng.choice([c for c in 'абвгдежзиклмнопрстхцчшщ' if c != word[i]]) + word[i + 1:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--unknown', type=int, default=0, help='print N most frequent unknown words')
    ap.add_argument('dic')
    ap.add_argument('texts', nargs='+')
    args = ap.parse_args()

    dic = pathlib.Path(args.dic).read_text(encoding='utf-8').splitlines()[1:]
    data = [ROOT / 'data/cu.tsv']
    table = ROOT / 'tables/cu-civic.tsv'
    lexicons = {
        'hunspell-cu': loosekey.Lexicon(w.partition('/')[0].strip() for w in dic),
        'strict': loosekey.load(data, table, exclude=['unsure', 'rare']),
        'default': loosekey.load(data, table, exclude=['unsure']),
    }
    print(f'{"text":14}{"dictionary":13}{"tokens":>8}{"types":>8} {"exact":>8}{"+accent":>8}{"+variant":>9}'
          f'{"unknown":>8} {"types:exact":>12}{"+variant":>9} {"false":>7}')
    for path in map(pathlib.Path, args.texts):
        words = collections.Counter(w for w in orth.words(path.read_text(encoding='utf-8'))
                                    if not orth.is_numeral(w) and len(w) > 1)
        total = words.total()
        rng = random.Random(1)
        wrong = [misspell(w, rng) for w in sorted(words)[::10] if len(orth.unaccent(w)) > 3
                 and any(c in orth.LETTERS - set('ъьᲂ') for c in w)]
        for name, lexicon in lexicons.items():
            tokens, types, unknown = collections.Counter(), collections.Counter(), []
            for word, n in words.most_common():
                status = lexicon.lookup(word).status
                tokens[status] += n
                types[status] += 1
                if status == loosekey.UNKNOWN:
                    unknown.append(word)
            exact = tokens['exact'] / total
            accent = exact + tokens['accent'] / total
            false = sum(lexicon.lookup(w).status != loosekey.UNKNOWN for w in wrong) / len(wrong)
            print(f'{path.stem:14}{name:13}{total:8}{len(words):8} {exact:8.2%}{accent:8.2%}'
                  f'{accent + tokens["variant"] / total:9.2%}{tokens["unknown"] / total:8.2%} '
                  f'{types["exact"] / len(words):12.2%}{1 - types["unknown"] / len(words):9.2%} {false:7.2%}')
        if args.unknown:
            print('  ', ' '.join(unknown[:args.unknown]))


if __name__ == '__main__':
    main()
