"""Writes the amendment and editorial notes of the Legal Assistance Centre's annotated Namibian Constitution to
constitution/notes.json, adds one line about them to constitution/README.md, and optionally commits.

    python -X utf8 tools/constitution/notes_lac.py --src DIR [--commit]

Source: Legal Assistance Centre, Annotated Statutes, "Namibian Constitution"
(https://www.lac.org.na/laws/annoSTAT/Namibian%20Constitution.pdf, DIR/lac_const.pdf). The annotations are the
bracketed notes ("[Sub-Article (3) is inserted by the Namibian Constitution First Amendment Act 34 of 1998.]") set in the
text; the opening paragraph lists the amending Acts and their commencement. `pdftotext -layout` reads the PDF; the
running page header is dropped; every bracketed note after the table of contents is attached to the Article or
Schedule heading before it; the opening paragraph (up to "TABLE OF CONTENTS") is one note on "Constitution".
Check: the number of bracketed notes found equals the number of "[" in the body, and each note is quoted whole.
These are a publisher's annotations, not official notes; the source is named in every entry.
--commit: one commit, Kind: documentation, author and committer Lexifina, dated now.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://www.lac.org.na/laws/annoSTAT/Namibian%20Constitution.pdf'
SRC = 'Legal Assistance Centre, Annotated Statutes: ' + URL
LINE = ('Notes: notes.json holds the Legal Assistance Centre\'s annotations to the Constitution (amending Acts, their '
        'commencement and editorial remarks), one entry per bracketed note, by Article or Schedule.')


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src', type=Path, required=True)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    pdf = a.src / 'lac_const.pdf'
    if not pdf.exists():
        h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'Accept': 'application/pdf,*/*'}
        with urllib.request.urlopen(urllib.request.Request(URL, headers=h), timeout=120) as r:
            pdf.write_bytes(r.read())
    first = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-l', '1', str(pdf), '-'], capture_output=True,
                           check=True).stdout.decode('utf-8')
    opening = re.sub(r'\s+', ' ', first[:first.index('TABLE OF CONTENTS')]).strip()
    pages = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-layout', str(pdf), '-'], capture_output=True,
                           check=True).stdout.decode('utf-8').split('\f')
    body = '\n'.join(re.sub(r'^\s*Republic of Namibia \d+ Annotated Statutes\s*\n\s*Namibian Constitution\s*\n', '', p)
                     for p in pages)
    start = re.search(r'\n\s*Preamble\s*\n\s*Whereas', body).start()
    body = body[start:]
    notes = [{'provision': 'Constitution', 'note': opening, 'source': SRC}]
    cur = 'Preamble'
    found = 0
    for m in re.finditer(r'(?m)^\s{0,12}(Article \d+[A-Z]?)\b|^\s*(SCHEDULE \d+)\s*$|\[([^\[\]]*)\]', body):
        if m.group(1):
            cur = m.group(1)
        elif m.group(2):
            cur = m.group(2).strip().title()
        else:
            found += 1
            notes.append({'provision': cur, 'note': re.sub(r'\s+', ' ', m.group(3)).strip(), 'source': SRC})
    ok = found == body.count('[') == body.count(']')
    print(f'{found} bracketed notes ([: {body.count("[")}, ]: {body.count("]")}); plus the opening note; ok: {ok}')
    if not ok:
        return 1
    c = ROOT / 'constitution'
    (c / 'notes.json').write_text(json.dumps({'status': [], 'notes': notes}, ensure_ascii=False, indent=2) + '\n',
                                  encoding='utf-8', newline='\n')
    readme = subprocess.run(['git', '-C', str(ROOT), 'show', 'HEAD:constitution/README.md'], capture_output=True,
                            check=True).stdout.decode('utf-8')
    if LINE not in readme:
        readme = readme.rstrip('\n') + '\n\n' + LINE + '\n'
    (c / 'README.md').write_text(readme, encoding='utf-8', newline='\n')
    if a.commit:
        env = dict(os.environ, GIT_AUTHOR_NAME='Lexifina', GIT_AUTHOR_EMAIL='namibia-law@lexifina.com',
                   GIT_COMMITTER_NAME='Lexifina', GIT_COMMITTER_EMAIL='namibia-law@lexifina.com')
        env.pop('GIT_AUTHOR_DATE', None)
        env.pop('GIT_COMMITTER_DATE', None)
        msg = ('constitution/notes.json: annotated-statute notes\n\n'
               'The Legal Assistance Centre\'s annotations to the Namibian Constitution: the amending Acts of 1998,\n'
               '2010 and 2014 with their commencement, and the per-Article amendment and editorial notes.\n\n'
               f'Source: {URL}\n'
               'Kind: documentation\n')
        subprocess.run(['git', '-C', str(ROOT), 'add', '--sparse', '--', 'constitution/notes.json',
                        'constitution/README.md', 'tools/constitution/notes_lac.py'], check=True, env=env)
        subprocess.run(['git', '-C', str(ROOT), '-c', 'user.name=Lexifina', '-c', 'user.email=namibia-law@lexifina.com',
                        'commit', '-q', '-F', '-'], input=msg.encode('utf-8'), check=True, env=env)
    return 0


if __name__ == '__main__':
    sys.exit(main())
