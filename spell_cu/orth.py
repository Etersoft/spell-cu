"""Orthography of Church Slavonic word forms: normalisation, folding, sanity checks.

Every function takes and returns NFC. The dictionary keeps words in lower case, with the digraph
"uk" spelled U+1C82 U+0443 (ᲂу), as recommended by Unicode Technical Note 41.
"""
import re
import unicodedata as U

ACUTE, GRAVE, KAMORA = '\u0301', '\u0300', '\u0311'
PSILI, DASIA = '\u0486', '\u0485'
TITLO, POKRYTIE, THOUSAND = '\u0483', '\u0487', '\u0482'
YEROK = '\u033e'
STRESS = {ACUTE, GRAVE, KAMORA}
BREATHING = {PSILI, DASIA}

LETTERS = set('абвгдеєжзѕиіїйклмноѻпрстуꙋфхѡѿѽꙍцчшщъыьѣюѧѫꙗѯѱѳѵᲂ')
VOWELS = set('аеєиіоѻуꙋѡѽꙍыѣюѧѫꙗѵ')
SUPERSCRIPT = {chr(0x2de0 + i): c for i, c in enumerate('бвгджзклмнопрстхцчшщѳ')}
SUPERSCRIPT |= {'\u2df5': 'ст', '\u2df6': 'а', '\u2df7': 'е', '\u2df9': 'у', '\u2dfa': 'ѣ', '\u2dfb': 'ю',
                '\u2dfd': 'ѧ', '\u2dfe': 'ѫ', '\ua674': 'є', '\ua675': 'и', '\ua676': 'ї', '\ua677': 'у',
                '\ua678': 'ъ', '\ua679': 'ы', '\ua67a': 'ь', '\ua67b': 'ѡ'}
MARKS = STRESS | BREATHING | {TITLO, POKRYTIE, YEROK, '\u0308', '\u0306', '\u030f'} | set(SUPERSCRIPT)

# Everything a word can be made of, in any case and either normal form.
WORD = re.compile('[\u0400-\u0482\u0483-\u0487\u048a-\u052f\u1c80-\u1c88\u2de0-\u2dff\ua640-\ua66f'
                  '\ua674-\ua67d\ua67f-\ua69f\u0300\u0301\u0306\u0308\u030f\u0311\u033e]+')

# Other encodings of the same thing.
_SAME = str.maketrans({'\ua67d': YEROK, 'ѹ': 'ᲂу', '\ua67f': YEROK, 'ᲀ': 'в', 'ᲁ': 'д', 'ᲃ': 'с', 'ᲄ': 'т',
                       'ᲅ': 'т', 'ᲆ': 'ъ', 'ᲇ': 'ѣ', 'ᲈ': 'ꙋ'})


def nfc(word):
    return U.normalize('NFC', word)


def nfd(word):
    return U.normalize('NFD', word)


def fold(word):
    """Dictionary spelling of a word met in text: lower case, NFC, one encoding of uk."""
    word = nfc(word).lower().translate(_SAME)
    word = re.sub('ᲂ(?!у)', 'о', word)  # the narrow o of old prints
    return nfc(re.sub('(^|(?<=-))оу', 'ᲂу', word))


def _strip(word, marks):
    # An i loses its dots under a stress or a breathing; give them back when the mark goes.
    gone = ''.join(marks)
    word = re.sub(f'і[{gone}]+(?![\u0300-\u036f\u0483-\u0487\u2de0-\u2dff])', 'і\u0308', nfd(word))
    return nfc(''.join(c for c in word if c not in marks))


def unstress(word):
    """Drop stress marks, keep breathings: ᲂу҆чи́тель -> ᲂу҆читель."""
    return _strip(word, STRESS)


def unaccent(word):
    """Drop stress marks and breathings: ᲂу҆чи́тель -> ᲂучитель. Titlos and superscripts stay."""
    return _strip(word, STRESS | BREATHING)


def words(text):
    """Folded words of a running text. A numeral keeps no ending: з҃і_й gives з҃і."""
    text = re.sub('(?<=[\u0483\u0400-\u052f])_[^\\W_]*[\u0300-\u036f\u0483-\u0487]*', '', text)
    return [fold(w) for w in WORD.findall(text) if any(c.isalpha() for c in w)]


def has_titlo(word):
    return any(c == TITLO or c in SUPERSCRIPT for c in word)


_DIGITS = 'авгдєѕзиѳіклмнѯоѻпчцрстуꙋфхѱѿѡ'
_NUMERAL = re.compile(f'^{THOUSAND}*(?:[{_DIGITS}]{THOUSAND}?)*[{_DIGITS}]{TITLO}[{_DIGITS}]?$')
_ONES, _TENS, _HUNDREDS = 'авгдєѕзиѳ', 'іклмнѯоѻпч', 'рстуꙋфхѱѿѡц'


def is_numeral(word):
    """Shape check only: сн҃а is both 251 and "of the Son"."""
    if not _NUMERAL.match(word):
        return False
    digits = re.sub(f'{THOUSAND}+[{_ONES}]', '', word).replace(TITLO, '')
    return bool(re.fullmatch(f'[{_HUNDREDS}]?(?:[{_TENS}]?[{_ONES}]?|[{_ONES}]і)', digits))


def problems(word):
    """Violations of Synodal spelling in a dictionary form, as a list of short names.

    An empty list does not prove that the word is right; it only says that the marks and letters
    stand where the orthography allows them.
    """
    found = []
    d = nfd(word)
    if set(word) - LETTERS - MARKS - set('ѐѝѷ-') or not any(c in LETTERS for c in d):
        return ['chars']
    if d[0] in MARKS or re.search('[\u0300\u0301\u0311]{2}|\u0486{2}', d):
        return ['chars']
    if re.fullmatch(f'[{THOUSAND}{_DIGITS}]+{TITLO}і\u0308', d):
        found.append('numeral')  # д҃ї for д҃і
    for part in filter(None, d.split('-')):
        stresses = [m for m in part if m in STRESS]
        vowels = len(re.findall('(?:ᲂу|[' + ''.join(VOWELS) + '])(?!\u0306)', part))
        titlo = has_titlo(part)
        if len(stresses) > 1:
            found.append('stresses')
        if not stresses and vowels > 1 and not titlo:
            found.append('nostress')
        # Without a mark above it, the i has its two dots; only numerals go without.
        if re.search('і(?![\u0300-\u036f\u0483-\u0487\u2de0-\u2dff])', part) and not is_numeral(word):
            found.append('dots')
        # Grave stands on a final vowel, or on the initial one in pronouns: и҆̀хъ, ꙗ҆̀же.
        if GRAVE in part and not re.search(f'{GRAVE}$|^(?:ᲂу|.)\u0308?{PSILI}{GRAVE}', part):
            found.append('grave')
        if part[0] in VOWELS - {'ѽ'} and not re.match('(?:ᲂу|.)\u0308?[\u0486\u0485]', part):
            found.append('nobreathing')
        # Inside a word a breathing is met only on the wide o of a compound: пра́ѻ҆тцєвъ.
        if re.search('[^ѻ][\u0486\u0485]', re.sub('^(?:ᲂу|.)\u0308?[\u0486\u0485]', '', part)):
            found.append('breathing')
        if re.search('(?<!ᲂ)у', part) or re.search('ᲂ(?!у)', part):
            found.append('uk')
        if part[0] in 'оеї' or re.match('і(?!\u0308?\u0486)', part):
            found.append('initial')
        if re.search('[ъь].*[ъь]$', part) and re.search('[ъь]{2}', part):
            found.append('yer')
        # A word ends in a vowel, a yer or a yerok; a bare consonant is civil type or an abbreviation.
        letters = [c for c in part if c in LETTERS or c == YEROK or c in SUPERSCRIPT]
        if letters[-1] in LETTERS - VOWELS - set('ъьѿ'):
            found.append('ending')
        if len(part) == 1 and part not in 'ѿѽ':
            found.append('letter')
    return sorted(set(found))
