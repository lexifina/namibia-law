"""Writes United Nations Security Council resolution 435 (1978), named in Article 146 of the Constitution, into
international/security-council-resolution-435-1978/ as a reference text, and optionally commits it.

    python -X utf8 tools/constitution/unscr435.py --src DIR [--commit]

Source: the United Nations Official Document System, S/RES/435(1978)
(https://documents.un.org/api/symbol/access?s=S/RES/435(1978)&l=en&t=pdf, DIR/sres435.pdf): a page of the
Council's "Resolutions and Decisions" for 1978 with an OCR text layer. `pdftotext` (default mode) gives each
paragraph as one line; the resolution's lines are picked by their opening words (BLOCKS). The OCR errors and print
artefacts of that layer are corrected by the listed replacements (FIXES), each of which must apply exactly once:
"l." for "1.", hyphens lost at line ends, footnote reference numbers (61, 62, 63, 64) and the stray "U" after the vote.
Files: preamble.md (title, date and preambular paragraphs), para-1.md to para-7.md (operative paragraphs) and
adoption.md (the vote), plus README.md.
--commit: one commit, Kind: reference. Author: the Security Council, dated noon UTC on 1978-09-29 (adoption);
committer Lexifina, dated now.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'international' / 'security-council-resolution-435-1978'
URL = 'https://documents.un.org/api/symbol/access?s=S/RES/435(1978)&l=en&t=pdf'
BLOCKS = [
    ('preamble', ['Resolution 435 (1978)', 'of 29 September 1978', 'The Security Council,', 'Recalling its resolutions',
                  'Having considered the report', 'Taking note of the relevant', 'Taking note also of the letter',
                  'Reaffirming the legal responsibility']),
    ('para-1', ['l. Approves']), ('para-2', ['2. Reiterates']), ('para-3', ['3. Decides to establish']),
    ('para-4', ['4. Welcomes']), ('para-5', ['5. Calls upon']), ('para-6', ['6. Declares']),
    ('para-7', ['7. Requests']), ('adoption', ['Adopted at the 2087th']),
]
FIXES = [
    ('l. Approves', '1. Approves'),
    ('Namibian situation64 and', 'Namibian situation and'),
    ('resolution 431 (1978) 61 and', 'resolution 431 (1978) and'),
    ('(S/ 12869),62', '(S/12869),'),
    ('to the SecretaryGeneral,', 'to the Secretary-General,'),
    ('report of the SecretaryGeneral for', 'report of the Secretary-General for'),
    ('Secretary-General,68', 'Secretary-General,'),
    ('(Cz.echoslovakia,', '(Czechoslovakia,'),
    ('Republics).U', 'Republics).'),
]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src', type=Path, required=True)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    pdf = a.src / 'sres435.pdf'
    if not pdf.exists():
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=90) as r:
            pdf.write_bytes(r.read())
    lines = [l.strip() for l in subprocess.run(['pdftotext', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True,
                                               check=True).stdout.decode('utf-8').split('\n') if l.strip()]
    # paragraph 4 runs over a column break: its last words are on the next line
    out = {}
    for name, starts in BLOCKS:
        paras = []
        for s in starts:
            hit = [i for i, l in enumerate(lines) if l.startswith(s)]
            if len(hit) != 1:
                sys.exit(f'{s!r}: found {len(hit)} times')
            text = lines[hit[0]]
            if s == '4. Welcomes':
                text += ' ' + lines[hit[0] + 1]
            paras.append(text)
        out[name] = paras
    joined = '\n'.join('\n'.join(p) for p in out.values())
    for old, new in FIXES:
        if joined.count(old) != 1:
            sys.exit(f'fix {old!r} applies {joined.count(old)} times')
        joined = joined.replace(old, new)
    it = iter(joined.split('\n'))
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, paras in out.items():
        text = [next(it) for _ in paras]
        if name == 'preamble':
            text = ['# ' + text[0], text[1]] + text[2:]
        (FOLDER / f'{name}.md').write_text('\n\n'.join(text) + '\n', encoding='utf-8', newline='\n')
    (FOLDER / 'README.md').write_text(
        '# Security Council resolution 435 (1978)\n\nReference text named by the constitution (Article 146). Adopted by '
        'the United Nations Security Council at its 2087th meeting on 29 September 1978.\n\nText from the United Nations '
        f'Official Document System ({URL}), a page of the Council\'s Resolutions and Decisions for 1978 with an OCR text '
        'layer; the OCR errors and footnote reference numbers listed in tools/constitution/unscr435.py (FIXES) are '
        'corrected. Files: preamble.md, para-1.md to para-7.md, adoption.md.\n', encoding='utf-8', newline='\n')
    print(f'{len(out)} files written; {len(FIXES)}/{len(FIXES)} fixes applied once each')
    if a.commit:
        env = dict(os.environ, GIT_AUTHOR_NAME='United Nations Security Council',
                   GIT_AUTHOR_EMAIL='s-res-435-1978@un.org.invalid', GIT_AUTHOR_DATE='1978-09-29T12:00:00+0000',
                   GIT_COMMITTER_NAME='Lexifina', GIT_COMMITTER_EMAIL='namibia-law@lexifina.com')
        env.pop('GIT_COMMITTER_DATE', None)
        msg = ('Security Council resolution 435 (1978): reference text\n\n'
               'United Nations Security Council resolution 435 (1978) of 29 September 1978, named in Article 146,\n'
               'under international/ as a reference text.\n\n'
               'In-force: 1978-09-29\n'
               'In-force-basis: adopted at the Council\'s 2087th meeting on 29 September 1978\n'
               f'Source: {URL}\n'
               'Kind: reference\n')
        subprocess.run(['git', '-C', str(ROOT), 'add', '--sparse', '--', FOLDER.relative_to(ROOT).as_posix(),
                        'tools/constitution/unscr435.py'], check=True, env=env)
        subprocess.run(['git', '-C', str(ROOT), '-c', 'user.name=Lexifina', '-c', 'user.email=namibia-law@lexifina.com',
                        'commit', '-q', '-F', '-'], input=msg.encode('utf-8'), check=True, env=env)
    return 0


if __name__ == '__main__':
    sys.exit(main())
