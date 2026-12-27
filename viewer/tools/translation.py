"""The story's translations: files to translate, checks, and the viewer's copy (viewer/src/lang.js reads it).

  analysis/translations/<language>/names.json        speaker label -> name ("" = not translated yet), by how often they speak
  analysis/translations/<language>/chNNN_sN.json     one section, a text per line of the file: the Japanese and its translation
  analysis/translations/<language>/movies.json       the anime clips' subtitles (optional; see movies())
  analysis/translations/<language>/ui.json           the interface: {Japanese: translation} (optional; {0} stands for any text)
  analysis/translations/<language>/titles.json       the same for titles, synopses and lock conditions
  analysis/translations/<language>/home.json         the same for what the home screen's character says
  analysis/translations/<language>/avoid.json        words `check` reports: the start of a word, in lower case (optional)
  viewer/public/data/<language>/                     what `build` publishes for the viewer; images/ in it is made by
                                                     translate_images.py, `build` only lists it

The Japanese texts come from viewer/public/data/scenario, so the ids are the viewer's (event sections merged). Each entry
keeps the Japanese it translates: after a rebuild a text is found again by it, also when the line ids moved, and a
translation whose Japanese changed is reported and left out instead of being shown on the wrong line.

An entry: {"id": 31, "who": "...", "ja": "...", "tr": ""}. A choice's texts are entries of the same id with "option" (0, 1:
the branch) and "part": "label" (msg_quote_subject, the short text on the button) or "reply" (msg_quote). An empty
translation shows the Japanese. "\\n" breaks a line by hand; otherwise the viewer wraps at spaces. What the review adds
(review.py): "ok": true (a person approved it: `fill` leaves it alone), "ai" (the first translation, when a person changed
it), "note" (theirs), "ask" (the translator's question to them).

usage (.venv/Scripts/python.exe -I -X utf8 viewer/tools/translation.py):
  export [what] [--lang tr]     make or update the files to translate (no <what>: the names only); what is there is kept
  check  [what] [--lang tr]     missing, outdated, Japanese left in, words to avoid, letters the fonts lack, too long
  fill   <section> <file>       write translations into it: a JSON of "<id>" or "<id>.<option>.<part>" to text
  build  [--lang tr]            publish everything translated so far (build_scenarios.py runs it too)
<what>: sections and chapters, e.g. 1002, ch001_s1002, ch1, ch910, or all
"""
import argparse, collections, glob, json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DATA = os.path.join(ROOT, 'viewer', 'public', 'data')
SOURCES = os.path.join(ROOT, 'analysis', 'translations')
SECTION = re.compile(r'ch(\d+)_s(\d+)\.json$')
JAPANESE = re.compile(r'[\u3040-\u30fa\u30fd-\u30ff\u3400-\u9fff]')      # without ・ and ー, which a name may keep
KEPT = ('ok', 'ai', 'note', 'ask')   # an entry's fields that go with its translation
PARTS = {'label': 'msg_quote_subject', 'reply': 'msg_quote'}
ADDED = 'ğĞıİşŞ'                    # viewer/src/glyphs.js
# letters that fit at 24 px, the size a bubble shrinks to; the button of a choice holds one short line
TOO_LONG = {None: 170, 'reply': 170, 'label': 28}


def read(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def write(path, text):
    """Only when the content changes; True when it did."""
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return True


def dump(value):
    return json.dumps(value, ensure_ascii=False)


def sections():
    """The section files the story menu plays, in index order."""
    return [s['file'] for ch in read(os.path.join(DATA, 'index.json')) for s in ch['sections']
            if SECTION.match(s['file']) and s.get('playable', s.get('rebuilt'))]


def pick(what):
    names = sections()
    if 'all' in what:
        return names
    out = []
    for w in what:
        m = re.fullmatch(r'ch(\d+)', w)
        hit = [n for n in names if (int(SECTION.match(n)[1]) == int(m[1]) if m
                                    else w in (SECTION.match(n)[2], n, n[:-5]))]
        if not hit:
            sys.exit(f'no such section or chapter: {w}')
        out += [n for n in hit if n not in out]
    return out


def entries(name, lang):
    """A section's texts in Japanese, in script order, each with an empty translation."""
    out = []
    for x in read(os.path.join(DATA, 'scenario', name)):
        if x.get('msg_text'):
            out.append({'id': x['scenario_id'], 'who': x.get('msg_character') or '', 'ja': x['msg_text'], lang: ''})
        if len(x.get('branch_list') or []) > 1:
            for i, b in enumerate(x['branch_list']):
                out += [{'id': x['scenario_id'], 'option': i, 'part': part, 'ja': b[field], lang: ''}
                        for part, field in PARTS.items() if b.get(field)]
    return out


def place(e):
    return e['id'], e.get('option'), e.get('part')


def carry(old, new, lang):
    new[lang] = old[lang]
    new.update({k: old[k] for k in KEPT if k in old})


def merge(name, lang):
    """The section's texts with the translations of its file: (entries, translations whose Japanese is gone)."""
    now = entries(name, lang)
    path = os.path.join(SOURCES, lang, name)
    old = [e for e in read(path) if e.get(lang) or e.get('ask')] if os.path.exists(path) else []
    at = {place(e): e for e in now}
    moved = []
    for o in old:
        e = at.get(place(o))
        if e and e['ja'] == o['ja']:
            carry(o, e, lang)
        else:
            moved.append(o)
    # moved lines: the same Japanese in the same role, taken in script order
    free = collections.defaultdict(list)
    for e in now:
        if not e[lang]:
            free[e['ja'], e.get('part')].append(e)
    lost = []
    for o in moved:
        same = free[o['ja'], o.get('part')]
        if same:
            carry(o, same.pop(0), lang)
        else:
            lost.append(o)
    return now, lost


def names_of(lang):
    path = os.path.join(SOURCES, lang, 'names.json')
    return read(path) if os.path.exists(path) else {}


def movies(lang):
    """The clips' subtitles: [{"clip", "at", "to", "who", "ja", "tr", "unsure"}], times in ms of the clip. A list of its own
    and not entries of the sections: the Japanese ones (.videos.json) were read off the recordings, some only in part or
    just the speaker's name, and the opening clip's are missing there. An empty translation shows nothing; "unsure" says
    what was not legible."""
    path = os.path.join(SOURCES, lang, 'movies.json')
    return read(path) if os.path.exists(path) else []


def ui(lang):
    """The interface's texts: ui.json, and titles.json (chapter, section and scene titles, synopses, lock conditions; without
    the [♪] marks and the synopses' line breaks, which the viewer takes out), home.json (home_voices.json's transcripts)."""
    out = {}
    for name in ('ui.json', 'titles.json', 'home.json'):
        path = os.path.join(SOURCES, lang, name)
        if os.path.exists(path):
            out.update({ja: text for ja, text in read(path).items() if text})
    return out


def images(lang):
    """The pictures with a translated copy (translate_images.py makes them), by their path in viewer/public."""
    at = os.path.join(DATA, lang, 'images')
    return sorted(os.path.relpath(p, at).replace(os.sep, '/') for p in glob.glob(os.path.join(at, '**', '*.*'), recursive=True))


def translated(lang):
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(SOURCES, lang, 'ch*_s*.json')))


def save(name, lang, rows):
    return write(os.path.join(SOURCES, lang, name), '[\n' + ',\n'.join(map(dump, rows)) + '\n]\n')


def fill(name, lang, texts):
    """Translations into a section's file. An approved text is never replaced."""
    now, lost = merge(name, lang)
    at = {'.'.join(str(v) for v in place(e) if v is not None): e for e in now}
    unknown = [k for k in texts if k not in at]
    if unknown:
        sys.exit(f'{name} has no {", ".join(unknown[:10])}; nothing written')
    kept = [k for k, text in texts.items() if at[k].get('ok') and at[k][lang] != text]
    for k, text in texts.items():
        if k not in kept:
            if at[k][lang] != text:
                at[k].pop('ai', None)             # it replaces a person's text: not theirs any more
            at[k][lang] = text
    save(name, lang, now + [dict(o, lost=True) for o in lost])
    print(f'{name}: {len(texts) - len(kept)} written' + (f', {len(kept)} approved ones left as they are: {", ".join(kept[:10])}' if kept else ''))


def export(what, lang):
    count = collections.Counter()
    for name in sections():
        for x in read(os.path.join(DATA, 'scenario', name)):
            if x.get('msg_character') and x['msg_character'] != '???':
                count[x['msg_character']] += 1
    known = names_of(lang)
    names = {n: known.get(n, '') for n, _ in count.most_common()}
    names.update({n: v for n, v in known.items() if n not in names})
    write(os.path.join(SOURCES, lang, 'names.json'), json.dumps(names, ensure_ascii=False, indent=1) + '\n')
    for name in what:
        now, lost = merge(name, lang)
        # a translation without its line stays at the end of the file, marked, until someone moves or deletes it
        rows = now + [dict(o, lost=True) for o in lost]
        save(name, lang, rows)
        print(f'{name}: {len(now)} texts, {sum(bool(e[lang]) for e in now)} translated' + (f', {len(lost)} lost their line' if lost else ''))


def check(what, lang):
    """Prints what is wrong; False when something is."""
    fnt = os.path.join(ROOT, 'viewer', 'public', 'fonts', 'FOT-NewRodinProN-DB.fnt')
    with open(fnt, encoding='utf-8') as f:
        letters = {chr(int(i)) for i in re.findall(r'<char [^>]*?id="(\d+)"', f.read())} | set(ADDED) | {'\n'}
    path = os.path.join(SOURCES, lang, 'avoid.json')
    avoid = re.compile(r'\b(?:' + '|'.join(map(re.escape, read(path))) + ')') if os.path.exists(path) else None
    names, total, found = names_of(lang), collections.Counter(), collections.Counter()
    used = collections.Counter()

    def report(kind, where, text):
        found[kind] += 1
        if found[kind] <= 10:
            print(f'{kind}: {where}: {text[:100]!r}')

    def text_ok(where, text, limit=None):
        if JAPANESE.search(text):
            report('Japanese left in', where, text)
        if avoid and avoid.search(text.replace('I', 'ı').replace('İ', 'i').lower()):
            report('a word to avoid', where, text)
        lacking = set(text) - letters
        if lacking:
            report(f"not in the fonts: {' '.join(sorted(lacking))}", where, text)
        if limit and len(text) > limit:
            report(f'longer than the {limit} letters that fit', f'{where} ({len(text)})', text)

    for name in what:
        now, lost = merge(name, lang)
        for o in lost:
            report('its Japanese is gone', f"{name} {o['id']}", o[lang])
        for e in now:
            total['texts'] += 1
            if e.get('who'):
                used[e['who']] += 1
            if not e[lang]:
                total['missing'] += 1
                continue
            text_ok(f"{name} {e['id']}" + (f" option {e['option']} {e['part']}" if 'part' in e else ''), e[lang], TOO_LONG[e.get('part')])
    for who, text in names.items():
        if text:
            text_ok(f'names.json {who}', text)
    for ja, text in ui(lang).items():
        text_ok(f'ui.json {ja}', text)
        if set(re.findall(r'\{\d\}', ja)) != set(re.findall(r'\{\d\}', text)):
            report('other {} than its Japanese', f'ui.json {ja}', text)
    last = {}
    for m in movies(lang):
        where = f"movies.json {m['clip']} {m['at']}"
        text_ok(where, m[lang], TOO_LONG[None])
        if not os.path.exists(os.path.join(ROOT, 'viewer', 'public', 'movie', m['clip'] + '.webm')):
            report('no such clip', where, m['clip'])
        if m['at'] < last.get(m['clip'], 0) or m.get('to', m['at'] + 1) <= m['at']:
            report('its time overlaps or runs backwards', where, m[lang])
        last[m['clip']] = m.get('to', m['at'])
    unnamed = [w for w in used if w != '???' and not names.get(w)]
    print(f"{len(what)} sections: {total['texts'] - total['missing']} of {total['texts']} texts translated; "
          f'speakers without a name: {len(unnamed)}' + (f" ({', '.join(unnamed[:8])}{' ...' if len(unnamed) > 8 else ''})" if unnamed else ''))
    for kind, n in found.items():
        print(f'  {n} x {kind}')
    return not found


def build(lang):
    """viewer/public/data/<lang> from every translated text; sections without one are left out and stay Japanese."""
    out, done, lost_all = os.path.join(DATA, lang), {}, 0
    for name in translated(lang):
        if not os.path.exists(os.path.join(DATA, 'scenario', name)):
            print(f'{name}: no such section in the viewer, skipped')
            continue
        now, lost = merge(name, lang)
        lost_all += len(lost)
        lines, choices = {}, {}
        for e in now:
            if not e[lang]:
                continue
            if 'part' not in e:
                lines[e['id']] = e[lang]
                continue
            options = choices.setdefault(e['id'], [])
            while len(options) <= e['option']:
                options.append(['', ''])
            options[e['option']][list(PARTS).index(e['part'])] = e[lang]
        if lines or choices:
            write(os.path.join(out, name), dump({'lines': lines, 'choices': choices}))
            done[name] = len(lines)
    names = {n: v for n, v in names_of(lang).items() if v}
    clips = {}
    for m in movies(lang):
        cues = clips.setdefault(m['clip'], [])          # a clip with nothing legible: listed, and shows nothing
        if m[lang]:
            cues += [{'timeline_ms': m['at'], 'text': m[lang]}] + ([{'timeline_ms': m['to'], 'text': ''}] if 'to' in m else [])
    write(os.path.join(out, 'common.json'), dump({'names': names, 'sections': done, 'movies': clips,
                                               'ui': ui(lang), 'images': images(lang)}))
    for p in glob.glob(os.path.join(out, 'ch*_s*.json')):           # published before, nothing translated now
        if os.path.basename(p) not in done:
            os.remove(p)
    print(f'{lang}: {sum(done.values())} lines in {len(done)} sections, {len(names)} names'
          + (f'; {lost_all} translations lost their line (translation.py check)' if lost_all else ''))


def build_all():
    for lang in sorted(os.path.basename(p) for p in glob.glob(os.path.join(SOURCES, '*')) if os.path.isdir(p)):
        build(lang)


def main():
    ap = argparse.ArgumentParser(usage=__doc__[__doc__.index('usage'):])
    ap.add_argument('command', choices=['export', 'check', 'fill', 'build'])
    ap.add_argument('what', nargs='*')
    ap.add_argument('--lang', default='tr')
    a = ap.parse_args()
    if not os.path.exists(os.path.join(DATA, 'index.json')):
        sys.exit('missing viewer/public/data: put viewer/public of the release in place first')
    if a.command == 'build':
        return build(a.lang)
    if a.command == 'fill':
        if len(a.what) != 2:
            sys.exit('fill <section> <file>')
        return fill(pick(a.what[:1])[0], a.lang, read(a.what[1]))
    if a.command == 'export':
        return export(pick(a.what), a.lang)
    sys.exit(0 if check(pick(a.what) if a.what else translated(a.lang), a.lang) else 1)


if __name__ == '__main__':
    main()
