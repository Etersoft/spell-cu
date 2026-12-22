#!/usr/bin/env python3
"""Convert HIP texts of orthlib to plain Unicode with Lingua::CU::Scripts::HIP.

usage: hip2txt.py PERL-LINGUA-CU/lib OUTDIR NAME=FILE-OR-DIR...

Every NAME gives OUTDIR/NAME.txt. Only the Church Slavonic parts are kept: civil-type parts,
margin notes and the marks of the original line breaks are dropped.
"""
import pathlib
import re
import subprocess
import sys

PERL = r'''
use strict; use warnings; use utf8; use Lingua::CU::Scripts::HIP;
local $/; binmode STDIN, ':encoding(UTF-8)'; binmode STDOUT, ':encoding(UTF-8)';
print Lingua::CU::Scripts::HIP::convert(<STDIN>);
'''


def slavonic(text):
    text = text.replace('\r', '').lstrip('\ufeff')
    for _ in range(3):  # notes may be nested
        text = re.sub(r'%?\{[^{}]*\}', '', text)
    parts = re.split(r'<::([^>]*)>', text)
    # parts: text before the first switch, then script name and text in turn
    text = '\n'.join(body for name, body in zip(parts[1::2], parts[2::2]) if name.startswith('слав'))
    text = re.sub(r'%[<>()\[\]]|\[\?\]', '', text)
    text = re.sub(r'\s*\n\s*', '\n', text)
    return re.sub(r'(?<=\S)//(?=\S)', '', text).replace('//', ' ')


def main():
    lib, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for arg in sys.argv[3:]:
        name, path = arg.split('=', 1)
        path = pathlib.Path(path)
        files = sorted(path.rglob('*.hip')) if path.is_dir() else [path]
        text = '\n'.join(slavonic(f.read_text(encoding='utf-8', errors='replace')) for f in files)
        done = subprocess.run(['perl', '-I', lib, '-e', PERL], input=text, encoding='utf-8',
                              capture_output=True, check=True)
        (out / f'{name}.txt').write_text(done.stdout, encoding='utf-8')
        print(name, len(files), 'files', len(done.stdout.split()), 'words')


if __name__ == '__main__':
    main()
