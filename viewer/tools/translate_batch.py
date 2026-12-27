"""Translating sections in bulk: a section as one compact text to work from, and its translation taken back in one step.
Several people or agents can run it at the same time, each on their own sections: it only writes the named section's file.

usage (.venv/Scripts/python.exe -I -X utf8 viewer/tools/translate_batch.py):
  dump <section> [from to]      the section's texts in script order, <key>|<speaker>|<Japanese>
                                  key       12, or 12.0l / 12.0r: the label / the reply of a choice's option 0
                                  >[4, 9]   where the story goes on when that is not the next line
                                  ⇒         already translated (here or the same text elsewhere): nothing to do
                                  ≈         a similar text elsewhere and its translation: keep the wording alike
                                then the glossary terms that occur
  take <section> <file>         <file> has a line <key>|<translation> per text (the last one of a key counts; # comments).
                                Texts translated elsewhere are filled in by themselves. Then lists what is missing or odd.
"""
import collections, difflib, os, re, sys, unicodedata
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translation as T

LANG = 'tr'
PART = {'l': 'label', 'r': 'reply'}
LONG = {'label': 17, 'reply': 125, 'narration': 105, None: 125}     # what the boxes hold at about full size
one = lambda s: s.replace('\n', '')
bare = lambda s: re.sub(r'[\W_ー]+', '', unicodedata.normalize('NFKC', s))
key = lambda e: str(e['id']) + (f".{e['option']}{e['part'][0]}" if 'part' in e else '')
low = lambda s: s.replace('I', 'ı').replace('İ', 'i').lower()


def elsewhere(name):
    """(Japanese, part) -> Turkish of every other section; exact texts, and texts that differ in punctuation only."""
    same, near = {}, {}
    for other in T.translated(LANG):
        if other != name:
            for e in T.read(os.path.join(T.SOURCES, LANG, other)):
                if e[LANG] and not e.get('lost'):
                    if len(bare(e['ja'])) > 3 or not bare(e['ja']):
                        same.setdefault((one(e['ja']), e.get('part')), e[LANG])
                    same.setdefault((one(e['ja']), e.get('part'), e.get('who')), e[LANG])   # "Ha!" and the like: the same speaker's
                    if len(bare(e['ja'])) > 9:      # in a short one the punctuation is the meaning (Felt? Felt!)
                        near.setdefault((bare(e['ja']), e.get('part')), e[LANG])
    return same, near


def known(e, same, near):
    k = e.get('part')
    return e[LANG] or same.get((one(e['ja']), k, e.get('who'))) or same.get((one(e['ja']), k)) or near.get((bare(e['ja']), k)) or ''


def dump(name, a=0, b=10 ** 9):
    rows, _ = T.merge(name, LANG)
    same, near = elsewhere(name)
    lines = {x['scenario_id']: x for x in T.read(os.path.join(T.DATA, 'scenario', name))}
    pool = [(k[0], k[1], tr) for k, tr in same.items() if len(k) == 2 and len(k[0]) > 9]
    shown, scene = [], None
    for e in rows:
        if not a <= e['id'] <= b:
            continue
        x = lines[e['id']]
        s = (x.get('_src') or {}).get('scene')
        if s != scene:
            scene = s
            print(f'## {s}')
        ja, tr = one(e['ja']), known(e, same, near)
        shown.append(ja)
        out = f"{key(e)}|{e.get('who', '')}|{ja}"
        if 'part' not in e:
            to = [t['transition_list'][0]['next_scenario_id'] for t in x['branch_list'] if t.get('transition_list')]
            out += '' if to in ([e['id'] + 1], [e['id']], []) else f'>{to}'
        if tr:
            out += f' ⇒ {tr}'
        elif len(ja) > 9:
            m = difflib.SequenceMatcher(None, '', ja, autojunk=False)
            best = (0.72, None)
            for other, part, text in pool:
                if part == e.get('part') and abs(len(other) - len(ja)) < 0.4 * len(ja):
                    m.set_seq1(other)
                    if m.real_quick_ratio() > best[0] and m.quick_ratio() > best[0] and m.ratio() > best[0]:
                        best = (m.ratio(), (other, text))
            if best[1]:
                out += f'\n     ≈ {best[1][0]} => {best[1][1]}'
        print(out)
    all_ = '\n'.join(shown)
    print('## terimler\n' + '\n'.join(f"{g['ja']} = {g['tr']}" + (f"  ({g['not']})" if g['not'] else '')
                                      for g in T.read(os.path.join(T.SOURCES, LANG, 'glossary.json')) if g['ja'] in all_))


def take(name, path):
    given = {}
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            if line.strip() and not line.startswith('#'):
                k, _, text = line.rstrip('\r\n').partition('|')
                given[k.strip()] = text.strip()
    rows, _ = T.merge(name, LANG)
    at = {key(e): e for e in rows}
    unknown = [k for k in given if k not in at]
    if unknown:
        sys.exit(f"{name} has no {', '.join(unknown[:20])}; nothing written")
    same, near = elsewhere(name)
    mine = {(one(e['ja']), e.get('part')): given[k] for k, e in at.items() if given.get(k)}
    texts = {}
    for k, e in at.items():
        text = given.get(k) or e[LANG] or mine.get((one(e['ja']), e.get('part'))) or known(e, same, near)
        if text:
            texts['.'.join(str(v) for v in T.place(e) if v is not None)] = text
            e[LANG] = text
    T.fill(name, LANG, texts)
    missing = [f"{k}|{one(e['ja'])}" for k, e in at.items() if not e[LANG]]
    print(f'eksik: {len(missing)}', *missing, sep='\n  ')
    T.check([name], LANG)
    lint(rows, same)


def lint(rows, same):
    found = collections.defaultdict(list)
    terms = T.read(os.path.join(T.SOURCES, LANG, 'glossary.json'))
    for e in rows:
        ja, tr, k = one(e['ja']), e[LANG], key(e)
        if not tr:
            continue
        kind = e.get('part') or ('narration' if e.get('who') == '' else None)
        if len(tr) > LONG[kind]:
            found['uzun, kısalt'].append(f'{k} ({len(tr)}>{LONG[kind]})')
        if re.search(r"’|‘|\"|\.\.\.(?! )|[!?]{3,}|  | [,.!?]|――[,.]|\bhala\b|dahil\b|rüzgar|imkan|herhalde|birşey|herşey|hikaye|dükkan\b|malikane", tr):
            found['biçim'].append(f'{k} {tr[:60]}')
        if ('（' in ja) != tr.startswith('(') and 'part' not in e:
            found['iç ses ayracı'].append(k)
        if same.get((ja, e.get('part')), tr) != tr:
            found['başka parçada farklı çevrilmiş'].append(f"{k} burada {tr[:50]!r}, orada {same[ja, e.get('part')][:50]!r}")
        for g in terms:
            if g['ja'] in ja and len(g['ja']) > 1 and not (g['ja'] == '盗品蔵' and 'depo' in low(tr)) and not all(low(w)[:max(3, len(w) - 2)] in low(tr) for w in g['tr'].split(' ')[:2]):
                found['terim yok (bilerekse sorun değil)'].append(f"{k} {g['ja']}={g['tr']}")
    for what, where in found.items():
        print(f'— {what}: {len(where)}', *where[:40], sep='\n    ')


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('dump', 'take'):
        sys.exit(__doc__)
    section = T.pick([sys.argv[2]])[0]
    dump(section, *map(int, sys.argv[3:5])) if sys.argv[1] == 'dump' else take(section, sys.argv[3])
