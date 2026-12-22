"""Loose lookup: tell an exact word, a spelling variant and an unknown word apart.

A loose key is what stays of a word when stress, breathings, titlos and the choice between letters
of the same sound are ignored. Superscript letters are written in line. An abbreviation is also
looked up without its superscript letters, because old prints leave them out: the pre-Nikonian
бж҃твеннагѡ is Synodal бжⷭ҇твеннагѡ. When that
fails, letters are looked for in the gaps an abbreviation can have: чл҃къ is чл҃вѣ́къ, дн҃ь is де́нь.
"""
import collections
import re

from . import orth

EXACT, ACCENT, VARIANT, UNKNOWN = 'exact', 'accent', 'variant', 'unknown'

_LETTERS = str.maketrans({
    'ѡ': 'о', 'ѻ': 'о', 'ѽ': 'о', 'ꙍ': 'о', 'ꙋ': 'у', 'ᲂ': None, 'ѧ': 'я', 'ꙗ': 'я', 'ѫ': 'у', 'є': 'е', 'ѣ': 'е',
    'ї': 'и', 'і': 'и', 'й': 'и', 'ѝ': 'и', 'ѐ': 'е', 'ѵ': 'и', 'ѷ': 'и', 'ѕ': 'з', 'ѳ': 'ф', 'ѯ': 'кс', 'ѱ': 'пс',
    'ѿ': 'от'})


def key(word, superscripts=True):
    """Loose key of a word; superscripts=False leaves superscript letters out."""
    out = []
    word = orth.nfd(orth.fold(word))
    word = re.sub('(?<=[аеє])([\u0300-\u0311\u0483-\u0487]*)ѵ(?![\u0300-\u0311])', r'\1в', word)  # па́ѵелъ
    for c in word:
        if c in orth.SUPERSCRIPT:
            if superscripts:
                out.append(orth.SUPERSCRIPT[c])
        elif c not in orth.MARKS and c != '-':
            out.append(c)
    k = ''.join(out).translate(_LETTERS)
    k = re.sub('^оу', 'у', k).replace('ъи', 'ы')
    k = re.sub('[ъь]', '', k)
    k = re.sub('(?<=[жчшщ])[юяы]', lambda m: {'ю': 'у', 'я': 'а', 'ы': 'и'}[m[0]], k)  # чю́до, ча́сы
    k = k.replace('ия', 'иа')                                                          # дїѧ́волъ
    return re.sub(r'(.)\1', r'\1', k)                                                   # бж҃е́ственыѧ


Match = collections.namedtuple('Match', 'status words')


class Lexicon:
    """Word forms with frequencies. Suggestions come most frequent first."""

    def __init__(self, forms=()):
        self.forms = {}
        self._accent = collections.defaultdict(set)
        self._keys = collections.defaultdict(set)
        self._short = collections.defaultdict(set)
        self._sacred = collections.defaultdict(dict)    # first letter -> expanded key -> forms
        self._common = None
        for item in forms:
            self.add(*((item,) if isinstance(item, str) else item))

    def add(self, word, count=0, expanded=None):
        word = orth.fold(word)
        self.forms[word] = max(count, self.forms.get(word, 0))
        self._accent[orth.unaccent(word)].add(word)
        self._keys[key(word)].add(word)
        if any(c in orth.SUPERSCRIPT for c in word):
            self._short[key(word, superscripts=False)].add(word)
        if expanded and expanded != word:   # find гл҃етсѧ by глаго́летсѧ
            self._keys[key(expanded)].add(word)
            k = key(expanded)
            self._sacred[k[:1]].setdefault(k, set()).add(word)

    def _sorted(self, words):
        return sorted(words, key=lambda w: (-self.forms[w], w))

    def _expand(self, word):
        """Forms an unknown abbreviation can stand for.

        Any letters may be missing if the dictionary abbreviates the word too; in other words, only
        frequent ones, single vowels may be. After the titlo nothing but single vowels may be missing.
        """
        d = orth.nfd(word)
        head, _, tail = d.rpartition(max((c for c in d if c == orth.TITLO or c in orth.SUPERSCRIPT), key=d.rindex))
        if d[len(head)] in orth.SUPERSCRIPT:
            head += d[len(head)]
        head, tail = key(head), key(tail)
        if len(head) < 2:
            return set()
        vowel = '[аеиоуыюя]?'
        for gap, pool in ((r'\w{0,3}', self._sacred), (vowel, self._frequent())):
            pattern = re.compile(gap.join(head) + (gap + vowel.join(tail) if tail else ''))
            found = [forms for k, forms in pool.get(head[0], {}).items() if pattern.fullmatch(k)]
            if found:
                return set().union(*found)
        return set()

    def _frequent(self, at_least=50):
        if self._common is None:
            self._common = collections.defaultdict(dict)
            for word, count in self.forms.items():
                if count >= at_least:
                    k = key(word)
                    self._common[k[:1]].setdefault(k, set()).add(word)
        return self._common

    def lookup(self, word):
        """Return Match(status, words): exact, accent (only marks differ), variant or unknown."""
        word = orth.fold(word)
        if word in self.forms:
            return Match(EXACT, [word])
        found = self._accent.get(orth.unaccent(word))
        if found:
            return Match(ACCENT, self._sorted(found))
        k = key(word)
        found = set(self._keys.get(k, ()))
        if orth.has_titlo(word):
            found |= self._short.get(key(word, superscripts=False), set())
            found = found or self._expand(word)
        if found:
            return Match(VARIANT, self._sorted(found))
        return Match(UNKNOWN, [])


def load(data, table=None, exclude=()):
    """Lexicon from data/*.tsv files; tables/cu-civic.tsv adds counts and expanded titlos."""
    extra = {}
    if table:
        for form, expanded, _civic, count in rows(table):
            extra[form] = (int(count), expanded)
    lexicon = Lexicon()
    for path in data:
        for form, tags, _source in rows(path):
            if not set(exclude) & set(tags.split(',')):
                lexicon.add(form, *extra.get(form, ()))
    return lexicon


def rows(path):
    with open(path, encoding='utf-8') as f:
        for line in f:
            if not line.startswith('#'):
                yield line.rstrip('\n').split('\t')
