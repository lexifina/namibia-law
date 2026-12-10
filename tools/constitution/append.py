"""Earlier versions of the Namibian Constitution: the 1990 text and the versions after the First (1998) and
Second (2010) Amendment Acts, followed by the consolidated text in force from 2014-10-13.

    python -X utf8 tools/constitution/append.py            # build the versions and verify them
    python -X utf8 tools/constitution/append.py --commit   # also write the five commits on top of HEAD

What it does
1. 1990 text. tools/constitution/constitution-1990.json holds, for every provision file whose 1990 wording
   differs from the consolidated text in constitution/, its text as published in Government Gazette No. 2 of
   21 March 1990 (the Constitution adopted by the Constituent Assembly on 9 February 1990). It was read from the
   text layer of the Gazette scan (sha256 of the PDF below) with the page furniture, marginal notes and OCR errors
   removed, and checked word by word against the gazette text layer and against the independent transcription of the
   1990 text in the International Constitutional Law project (servat.unibe.ch/icl, document status February 1990).
   Every other provision file had the same wording in 1990 as now; the seven inserted Articles (27A, 73A, 88A, 94A,
   94B, 110A, 120A) did not exist.
2. Amendments. OPS lists, section by section, what each amending Act does (substitute, insert or delete a
   Sub-Article, paragraph or subparagraph found by its marker path, substitute or insert whole Articles, replace a
   heading). The new wording is not typed here: it is read from the Acts held in this repository
   (acts/1998/034-..., acts/2010/007-..., acts/2014/008-...; the Legal Assistance Centre's reproduction of the
   Government Gazette, in which [bracketed] words are deleted words and bracketed notes are editorial).
3. Verification. Applying the 1998, 2010 and 2014 Acts to the 1990 text must give the consolidated text in
   constitution/ (NamibLII, 2014-10-13). Whitespace follows the consolidated text wherever the words agree. The
   script prints the count of identical files and the remaining differences, which are typographic or editorial
   (see RESIDUAL).
4. --commit: one commit per version (author = the instrument, noon Africa/Windhoek on its in-force day; committer
   Lexifina, now): 1990-03-21 Constitution (Article 130: in force on the date of Independence), 1998-12-24 Act 34
   of 1998, 2010-05-07 Act 7 of 2010, and a last commit dated 2014-10-13 that restores the consolidated text
   (Act 8 of 2014). Chapter headings are not held as files, so changes to them (Chapters 10A, 10B and 15) do not
   appear. Commencement exceptions (s 17 of Act 7 of 2010; s 46 of Act 8 of 2014) are named in the commit
   messages; the versions are dated on the Acts' in-force dates.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONST = ROOT / 'constitution'
DATA = Path(__file__).resolve().parent / 'constitution-1990.json'
GAZETTE_1990 = ('https://commons.wikimedia.org/wiki/File:Namibian_Constitution_(Constitution_of_the_Republic_of_Namibia)_'
                '(as_gazetted).pdf')
GAZETTE_1990_SHA256 = '1b050e0595244a1106462e4aae0c9480181acadbfde89d203ed58bf926284323'
ADDED_LATER = ['art-027a', 'art-073a', 'art-088a', 'art-094a', 'art-094b', 'art-110a', 'art-120a']
ACTS = {'1998': ROOT / 'acts/1998/034-namibian-constitution-first-amendment',
        '2010': ROOT / 'acts/2010/007-namibian-constitution-second-amendment',
        '2014': ROOT / 'acts/2014/008-namibian-constitution-third-amendment'}

END = re.compile(r'”[.;,:]?(?: and| or)?$')
def quotes(act, sec):
    lines = Path(ACTS[act], 'sec-%03d.md' % sec).read_text(encoding='utf-8').split('\n')[1:]
    out, cur = [], None
    for l in lines:
        l = l.strip()
        if cur is None:
            if l.startswith('“'):
                cur = []; l = l[1:]
            else: continue
        if re.match(r'^\[(The|This|Both|Note|Sub-|Article|In|It)\b.*\]$', l): continue
        if END.search(l) and not re.search(r'“[^”]*”[.;,:]?(?: and| or)?$', l) or (END.search(l) and l.count('”') > l.count('“')):
            cur.append(END.sub('', l)); out.append(cur); cur = None
        else: cur.append(l)
    if cur: out.append(cur)
    return out
def clean(lines):
    res = []
    for l in lines:
        l = re.sub(r'\s*\[[^\]]*\]\s*(?=[.,;:)]|$)', '', l)
        l = re.sub(r'\[[^\]]*\] ?', '', l).replace('“', '"').replace('”', '"').strip()
        l = re.sub(r'(?<=[A-Za-z])- (?=[A-Za-z])', '-', l)
        l = re.sub(r"‘([^’‘]*)’", r'"\1"', l).replace('’', "'")
        if l: res.append(l)
    return res

MK = re.compile(r'^\((\d+[A-Z]?|[a-z]{1,2}|[ivx]+)\)\s*')
def level(m):
    if re.match(r'^\d', m): return 1
    if len(m) == 2 and m[0] == m[1]: return 3
    return 2
def markers(line):
    out = []; s = line
    while True:
        m = MK.match(s)
        if not m: break
        out.append(m.group(1)); s = s[m.end():]
        if out and len(out) > 2: break
    return out
def find(lines, path, start=0, end=None):
    end = len(lines) if end is None else end
    for d, m in enumerate(p.strip("()") for p in path):
        found = None
        for i in range(start, end):
            ms = markers(lines[i])
            if (ms and ms[0] == m) or (d > 0 and i == start and m in ms):
                found = i; break
        if found is None: raise KeyError('%s not found' % (path,))
        lv = level(m); j = found + 1
        while j < end:
            ms = markers(lines[j])
            if ms and level(ms[0]) <= lv: break
            j += 1
        start, end = found, j
    return start, end
def body(text):
    head, rest = text.split('\n', 1)
    return head, [l for l in rest.split('\n') if l.strip()]
def join_wraps(lines):
    res = []
    for l in lines:
        if res and re.search(r'[A-Za-z]-$', res[-1]) and re.match(r'^[A-Za-z]', l):
            res[-1] += l; continue
        if res and (re.match(r'^[a-z]', l) and not re.match(r'^(provided|and|or)\b', l)) and not re.search(r'[.;:]$', res[-1]):
            res[-1] += ' ' + l
        else: res.append(l)
    return res
def q(act, sec, idx, a=None, b=None):
    lines = join_wraps(clean(quotes(act, sec)[idx]))
    return lines[a:b]
def art_from_quote(lines):
    """Split quote lines into {file: text} for 'Article N Title' units."""
    out = {}; cur = None
    for l in lines:
        m = re.match(r'^Article (\d+)([A-Z]?) (.*)$', l)
        if m:
            cur = 'art-%03d%s' % (int(m.group(1)), m.group(2).lower())
            out[cur] = ['# Article %s%s — %s' % (m.group(1), m.group(2), m.group(3))]
        elif re.match(r'^SCHEDULE (\d+)$', l):
            cur = 'sch-%02d' % int(l.split()[1]); out[cur] = ['# Schedule %s' % l.split()[1]]
        elif cur: out[cur].append(l)
    return {k: '\n'.join(v) + '\n' for k, v in out.items()}
def apply(texts, op):
    act, sec, kind, f = op[:4]
    if kind == 'set':
        lines = q(act, sec, op[4]) if len(op) > 4 else q(act, sec, 0)
        for k, v in art_from_quote(lines).items(): texts[k] = v
        return
    head, lines = body(texts[f])
    if kind == 'title':
        head = head.split(' — ')[0] + ' — ' + q(act, sec, op[4])[0]
    elif kind == 'first':
        lines[0:1] = q(act, sec, op[4])
    elif kind in ('sub', 'ins', 'del'):
        path = op[4]
        s, e = find(lines, path)
        if kind == 'sub':
            new = q(act, sec, *op[5])
            pre = ''
            mm = markers(lines[s]); depth = mm.index(path[-1].strip("()")) if path[-1].strip("()") in mm else 0
            if depth > 0:   # inline nested marker like "(4) (a) ..." -> keep outer markers
                pre = ''.join('(%s) ' % x for x in mm[:depth]); new = [pre + new[0]] + new[1:]
            lines[s:e] = new
        elif kind == 'ins': lines[e:e] = q(act, sec, *op[5])
        else: del lines[s:e]
    elif kind == 'add': lines += q(act, sec, *op[4])
    elif kind == 'words':
        t = '\n'.join(lines); assert t.count(op[4]) == 1, (f, op[4]); lines = t.replace(op[4], op[5]).split('\n')
    texts[f] = head + '\n' + '\n'.join(lines) + '\n'
def reflow(v, c):
    """Use current text's whitespace between tokens where the token runs agree."""
    tv = re.split(r'(\s+)', v.strip()); tc = re.split(r'(\s+)', c.strip())
    wv, sv = tv[0::2], tv[1::2]; wc, sc = tc[0::2], tc[1::2]
    import difflib
    sm = difflib.SequenceMatcher(None, wv, wc, autojunk=False)
    m = {}
    for a, b, n in sm.get_matching_blocks():
        for x in range(n): m[a + x] = b + x
    out = []
    for i, w in enumerate(wv):
        out.append(w)
        if i < len(sv):
            j = m.get(i)
            out.append(sc[j] if j is not None and m.get(i + 1) == j + 1 else sv[i])
    return ''.join(out) + '\n'

OPS = [
('1998', 1, 'add', 'art-134', (0,)),
('2010', 1, 'sub', 'art-004', ['(3)', '(a)', '(bb)'], (0,)),
('2010', 1, 'sub', 'art-004', ['(5)', '(b)'], (1,)),
('2010', 2, 'sub', 'art-009', ['(3)', '(c)'], (0,)),
('2010', 3, 'sub', 'art-023', ['(2)'], (0,)),
('2010', 4, 'sub', 'art-032', ['(4)', '(c)', '(cc)'], (0,)),
('2010', 5, 'sub', 'art-047', ['(2)', '(b)'], (0,)),
('2010', 6, 'sub', 'art-070', ['(1)'], (0,)),
('2010', 7, 'sub', 'art-082', ['(4)'], (0,)),
('2010', 8, 'sub', 'art-091', ['(a)'], (0, 0, 1)),
('2010', 8, 'sub', 'art-091', ['(b)'], (0, 1, 2)),
('2010', 8, 'sub', 'art-091', ['(f)'], (0, 2, 3)),
('2010', 9, 'set', None),
('2010', 10, 'set', None),
('2010', 11, 'set', None),
('2010', 12, 'sub', 'art-109', ['(3)'], (0,)),
('2010', 13, 'set', None),
('2010', 14, 'set', None),
('2010', 15, 'set', None),
('2014', 1, 'set', None),
('2014', 2, 'title', 'art-028', 0),
('2014', 2, 'ins', 'art-028', ['(1)'], (1,)),
('2014', 2, 'sub', 'art-028', ['(2)', '(b)'], (2,)),
('2014', 2, 'ins', 'art-028', ['(2)'], (3,)),
('2014', 3, 'first', 'art-030', 0),
('2014', 4, 'sub', 'art-032', ['(3)', '(i)'], (0,)),
('2014', 4, 'ins', 'art-032', ['(3)'], (1,)),
('2014', 4, 'sub', 'art-032', ['(4)', '(b)', '(bb)'], (2,)),
('2014', 4, 'sub', 'art-032', ['(5)', '(c)'], (3,)),
('2014', 5, 'sub', 'art-034', ['(1)'], (0,)),
('2014', 5, 'sub', 'art-034', ['(2)'], (1,)),
('2014', 6, 'set', None),
('2014', 7, 'set', None),
('2014', 8, 'set', None),
('2014', 9, 'sub', 'art-043', ['(1)'], (0,)),
('2014', 10, 'sub', 'art-046', ['(1)'], (0,)),
('2014', 11, 'sub', 'art-052', ['(1)'], (0,)),
('2014', 11, 'sub', 'art-052', ['(3)'], (1,)),
('2014', 11, 'ins', 'art-052', ['(3)'], (2,)),
('2014', 12, 'set', None),
('2014', 13, 'set', None),
('2014', 14, 'sub', 'art-069', ['(1)'], (0,)),
('2014', 15, 'set', None),
('2014', 16, 'set', None),
('2014', 17, 'ins', 'art-075', ['(4)'], (0,)),
('2014', 18, 'set', None),
('2014', 19, 'ins', 'art-078', ['(4)'], (0,)),
('2014', 20, 'sub', 'art-079', ['(1)'], (0,)),
('2014', 21, 'sub', 'art-080', ['(1)'], (0,)),
('2014', 22, 'ins', 'art-083', ['(2)'], (0,)),
('2014', 23, 'sub', 'art-084', ['(3)'], (0,)),
('2014', 23, 'sub', 'art-084', ['(5)'], (1,)),
('2014', 24, 'sub', 'art-085', ['(1)'], (0, 0, 1)),
('2014', 24, 'sub', 'art-085', ['(4)'], (0, 1, None)),
('2014', 24, 'ins', 'art-085', ['(4)'], (1,)),
('2014', 25, 'set', None),
('2014', 26, 'sub', 'art-094', ['(3)'], (0,)),
('2014', 26, 'del', 'art-094', ['(4)']),
('2014', 27, 'sub', 'art-094a', ['(4)'], (0, 0, 1)),
('2014', 27, 'sub', 'art-094a', ['(5)'], (0, 1, 2)),
('2014', 27, 'sub', 'art-094a', ['(6)'], (0, 2, None)),
('2014', 28, 'set', None),
('2014', 29, 'sub', 'art-103', ['(1)'], (0, 0, 1)),
('2014', 29, 'sub', 'art-103', ['(2)'], (0, 1, None)),
('2014', 30, 'set', None),
('2014', 31, 'set', None),
('2014', 32, 'sub', 'art-106', ['(1)'], (0,)),
('2014', 33, 'set', None),
('2014', 34, 'set', None),
('2014', 35, 'sub', 'art-113', ['(a)', '(cc)'], (0,)),
('2014', 35, 'sub', 'art-113', ['(c)'], (1,)),
('2014', 36, 'set', None),
('2014', 38, 'set', None),
('2014', 39, 'sub', 'art-126', ['(1)'], (0,)),
('2014', 40, 'set', None),
('2014', 41, 'sub', 'art-129', ['(1)'], (0,)),
('2014', 42, 'sub', 'art-132', ['(3)', '(c)'], (0,)),
('2014', 43, 'set', None),
('2014', 44, 'sub', 'sch-04', ['(1)'], (0,)),
('2014', 44, 'sub', 'sch-04', ['(3)'], (1,)),
]

RESIDUAL = {
    'art-023': 'the Act as reproduced omits "past" in "arising out of past discriminatory laws"; the consolidated text keeps it',
    'art-032': 'the Act as reproduced reads "the Governor and Deputy-Governors" and "not more that"; the consolidated text reads '
               '"the Governor and the Deputy-Governors" and "not more than"',
    'art-094': 'the consolidated text keeps an empty "(4)" where Sub-Article (4) was deleted',
    'art-128': 'the Act as reproduced has a comma after "the currency"; the consolidated text has none',
    'art-129': 'the 1990 heading reads "The National Planning Commission"; the consolidated text drops "The"',
    'art-132': 'the Act inserts "valid" in Sub-Article (3)(c) ("valid votes cast"); the consolidated text does not have it',
    'sch-02': 'capitalisation, quotation marks and heading layout of the Act as reproduced ("PART A", "And", single '
              'quotes) differ from the consolidated text ("Part A — ...", "and", double quotes)',
    'sch-04': 'the Act as reproduced has a comma after "quota" in paragraph (3); the consolidated text has none',
}
VERSIONS = [
    ('1990', '1990-03-21T12:00:00+02:00', 'Constitution of the Republic of Namibia <constitution-1990@laws.na.invalid>',
     'constitution', GAZETTE_1990),
    ('1998', '1998-12-24T12:00:00+02:00', 'Act 34 of 1998 <act-34-of-1998@laws.na.invalid>', 'amendment',
     'https://www.lac.org.na/laws/annoSTAT/Namibian%20Constitution%20First%20Amendment%20Act%2034%20of%201998.pdf'),
    ('2010', '2010-05-07T12:00:00+01:00', 'Act 7 of 2010 <act-7-of-2010@laws.na.invalid>', 'amendment',
     'https://www.lac.org.na/laws/annoSTAT/Namibian%20Constitution%20Second%20Amendment%20Act%207%20of%202010.pdf'),
    ('2014', '2014-10-13T12:00:00+02:00', 'Act 8 of 2014 <act-8-of-2014@laws.na.invalid>', 'amendment',
     'https://namiblii.org/akn/na/act/1990/constitution/eng@2014-10-13'),
]
MESSAGES = {
    '1990': ('Constitution: original text, 1990-03-21',
             'The Constitution of the Republic of Namibia as adopted by the Constituent Assembly on 9 February 1990 and\n'
             'published in Government Gazette No. 2 of 21 March 1990, in force on the date of Independence (Article 130).\n'
             'Text from the Gazette scan; provisions amended later are restored to their 1990 wording, the Articles\n'
             'inserted later (27A, 73A, 88A, 94A, 94B, 110A, 120A) are removed.'),
    '1998': ('Constitution: Namibian Constitution First Amendment Act 34 of 1998',
             'Article 134(3) added (third term of the first President), in force on publication, 24 December 1998\n'
             '(GG 2014).'),
    '2010': ('Constitution: Namibian Constitution Second Amendment Act 7 of 2010',
             'Articles 4, 9, 23, 32, 47, 70, 82, 91 and 109 amended; Articles 93, 107, 114, 142 and Chapter 15 (Articles\n'
             '115 to 123) substituted; Article 94A inserted. In force on publication, 7 May 2010 (GG 4480); sections 6\n'
             'and 12 (Articles 70(1) and 109(3)) commenced when the term of office of the then members of the National\n'
             'Council ended (section 17).'),
    '2014': ('Constitution: Namibian Constitution Third Amendment Act 8 of 2014, consolidated text',
             'The consolidated text in force from 13 October 2014 (GG 5589), as held before these history commits.\n'
             'Several sections commenced later, on the expiry of the terms of office of the then President, National\n'
             'Assembly and National Council (section 46). Applying Act 8 of 2014 to the 2010 text gives this text except\n'
             'for these typographic or editorial differences:'),
}


def load_current():
    return {p.stem: p.read_text(encoding='utf-8') for p in sorted(CONST.glob('*.md')) if p.stem != 'README'}


def build():
    cur = load_current()
    base = {k: v for k, v in cur.items() if k not in ADDED_LATER}
    base.update(json.loads(DATA.read_text(encoding='utf-8')))
    vers = {'1990': dict(base)}
    t = dict(base)
    for act in ('1998', '2010', '2014'):
        for op in OPS:
            if op[0] == act:
                apply(t, op)
        vers[act] = dict(t)
    for v in vers.values():
        for k in v:
            if k in cur:
                v[k] = reflow(v[k], cur[k])
    return cur, vers


def verify(cur, vers):
    fin = vers['2014']
    names = sorted(set(cur) | set(fin))
    same = [k for k in names if fin.get(k) == cur.get(k)]
    diff = [k for k in names if k not in same]
    print('after 1998, 2010 and 2014 Acts: %d/%d provision files identical to constitution/' % (len(same), len(names)))
    for k in diff:
        a, b = re.findall(r'\S+', fin.get(k, '')), re.findall(r'\S+', cur.get(k, ''))
        d = ['-%s +%s' % (' '.join(a[i1:i2]), ' '.join(b[j1:j2]))
             for tg, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tg != 'equal']
        print('  %s: %s' % (k, '; '.join(d)[:300]))
    unexplained = [k for k in diff if k not in RESIDUAL]
    if unexplained:
        sys.exit('unexplained differences: %s' % ' '.join(unexplained))
    print('all %d remaining differences are listed in RESIDUAL' % len(diff))
    return diff


def git(*args, env=None, inp=None):
    return subprocess.run(['git', '-C', str(ROOT), *args], check=True, capture_output=True, env=env,
                          input=inp).stdout.decode().strip()


def commit_all(cur, vers, diff):
    ident = {'GIT_COMMITTER_NAME': 'Lexifina', 'GIT_COMMITTER_EMAIL': 'namibia-law@lexifina.com'}
    parent = git('rev-parse', 'HEAD')
    idx = tempfile.mktemp(prefix='idx-')
    env0 = dict(os.environ, GIT_INDEX_FILE=idx, **ident)

    def blob(text):
        return git('hash-object', '-w', '--stdin', inp=text.encode('utf-8'))

    def make(files, author, adate, msg):
        nonlocal parent
        subprocess.run(['git', '-C', str(ROOT), 'read-tree', parent], check=True, env=env0)
        for path, text in files.items():
            if text is None:
                subprocess.run(['git', '-C', str(ROOT), 'update-index', '--force-remove', path], check=True, env=env0)
            else:
                subprocess.run(['git', '-C', str(ROOT), 'update-index', '--add', '--cacheinfo',
                                '100644,%s,%s' % (blob(text), path)], check=True, env=env0)
        tree = subprocess.run(['git', '-C', str(ROOT), 'write-tree'], check=True, capture_output=True,
                              env=env0).stdout.decode().strip()
        name, mail = re.match(r'^(.*) <(.*)>$', author).groups()
        env = dict(env0, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=mail, GIT_AUTHOR_DATE=adate,
                   GIT_COMMITTER_DATE=time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime()))
        parent = subprocess.run(['git', '-C', str(ROOT), 'commit-tree', tree, '-p', parent], check=True,
                                capture_output=True, env=env, input=msg.encode('utf-8')).stdout.decode().strip()
        print(parent, adate, msg.split('\n', 1)[0])
        time.sleep(1.1)

    tools = {'tools/constitution/append.py': Path(__file__).read_text(encoding='utf-8'),
             'tools/constitution/constitution-1990.json': DATA.read_text(encoding='utf-8')}
    make(tools, 'Lexifina <namibia-law@lexifina.com>', time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime()),
         'tools/constitution/append.py: earlier versions of the Constitution\n\n'
         'Script and 1990 text that rebuild the 1990, 1998 and 2010 versions of the Constitution from the Government\n'
         'Gazette of 21 March 1990 and the amending Acts held in acts/, and verify them against constitution/.\n\n'
         'Kind: documentation\n')
    shown = set(cur)
    for ver, adate, author, kind, src in VERSIONS:
        files = {}
        texts = cur if ver == '2014' else vers[ver]
        for k in sorted(set(cur) | set(texts) | shown):
            files['constitution/%s.md' % k] = texts.get(k)
        title, text = MESSAGES[ver]
        if ver == '2014':
            text += '\n\n' + '\n'.join('- %s: %s' % (k, RESIDUAL[k]) for k in diff)
        msg = '%s\n\n%s\n\nIn-force: %s\nSource: %s\nKind: %s\n' % (title, text, adate[:10], src, kind)
        make(files, author, adate, msg)
    os.remove(idx)
    print('head', parent)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    cur, vers = build()
    diff = verify(cur, vers)
    if a.commit:
        commit_all(cur, vers, diff)
