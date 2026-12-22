#!/usr/bin/env python3
"""Build Hunspell dictionaries and word lists from dict.toml. A stopgap until spell-tools is used.

usage: build_hunspell.py [OUTDIR]    default: dist
"""
import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spell_cu import loosekey, orth  # noqa: E402

COMPOSED = 'йѝѐїѷЙЍЀЇѶ'


def select(files, exclude):
    for path in files:
        for form, tags, _source in loosekey.rows(path):
            if not set(exclude) & set(tags.split(',')):
                yield form


def transform(forms, names):
    if 'strip-accents' not in names:
        return set(forms)
    marks = orth.STRESS | orth.BREATHING
    out = set()
    for form in forms:
        out.add(orth.unaccent(form))
        out.add(orth.nfc(''.join(c for c in orth.nfd(form) if c not in marks)))
    return out


def capitals(forms):
    """Hunspell does not know that the capital of ᲂ is О, so words in ᲂу need a second entry."""
    return {'О' + w[1:] for w in forms if w.startswith('ᲂ')}


def main():
    config = tomllib.loads((ROOT / 'dict.toml').read_text(encoding='utf-8'))
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'dist')
    out.mkdir(parents=True, exist_ok=True)
    files = [p for pattern in config['input']['files'] for p in sorted(ROOT.glob(pattern))]
    base = (ROOT / config['hunspell']['aff']).read_text(encoding='utf-8')
    for variant in config['variant']:
        name = config['dictionary']['id'] + ('' if variant['id'] == 'default' else '-' + variant['id'])
        bare = 'strip-accents' in variant.get('transform', [])
        forms = transform(select(files, variant.get('exclude', [])), variant.get('transform', []))
        ignore = '\ua67e\ua67c' + (''.join(sorted(orth.STRESS | orth.BREATHING)) if bare else '')
        iconv = [(orth.nfd(c), c) for c in COMPOSED if not (bare and orth.unstress(c) != c)]
        if bare:    # precomposed letters with a grave hide it from IGNORE
            iconv += [(c, orth.unstress(c)) for c in COMPOSED if orth.unstress(c) != c]
        aff = (f'SET UTF-8\nIGNORE {ignore}\nICONV {len(iconv)}\n'
               + ''.join(f'ICONV {a} {b}\n' for a, b in iconv) + base)
        if bare:    # breathings are optional here, so there is nothing to replace
            aff = re.sub('REP 3\n(REP .*\n){3}', 'REP 1\nREP ^оу ᲂу\n', aff)
        (out / f'{name}.aff').write_text(aff, encoding='utf-8')
        entries = sorted(forms | capitals(forms))
        (out / f'{name}.dic').write_text(f'{len(entries)}\n' + '\n'.join(entries) + '\n', encoding='utf-8')
        (out / f'{name}.txt').write_text('\n'.join(sorted(forms)) + '\n', encoding='utf-8')
        print(f'{name}: {len(forms)} forms')


if __name__ == '__main__':
    main()
