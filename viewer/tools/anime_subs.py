"""The anime clips' subtitles as .srt files, and back into the game.

A folder (anime-sahneleri/konusmali) holds each clip that has speech with <clip>.ja.srt (Japanese) and <clip>.tr.srt (the
translation). Edit the .tr.srt files in any subtitle editor; times may change, cues may be added or taken out.

usage (.venv/Scripts/python.exe -I -X utf8 viewer/tools/anime_subs.py):
  check  [folder]     what does not fit: broken files, overlapping times, cues past the clip's end, texts still missing
  import [folder]     the .tr.srt files into analysis/translations/<language>/movies.json, then translation.py build.
                      Clips without a .tr.srt in the folder stay as they are.  [--lang tr]
The game shows no speaker's name: a first line in round brackets, (Elsa), is taken as one and left out. "[?]" stands for speech nobody could make out: it is left out
of the game.
"""
import argparse, glob, json, os, re, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # python -I leaves the script's folder out
import translation as T

FOLDER = os.path.join(T.ROOT, 'anime-sahneleri', 'konusmali')
UNHEARD = '[?]'
TIME = re.compile(r'(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})')


def read_srt(path):
    """[(start ms, end ms, text)]"""
    with open(path, 'rb') as f:
        raw = f.read()
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('cp1254')                 # an editor that saves in the Turkish Windows code page
    out = []
    for block in re.split(r'\n\s*\n', text.replace('\r\n', '\n').replace('\r', '\n').strip()):
        lines = block.split('\n')
        at = next((i for i, x in enumerate(lines) if TIME.search(x)), None)
        if at is None:
            if block.strip():
                raise ValueError(f'no time in {block[:40]!r}')
            continue
        h, m, s, ms, h2, m2, s2, ms2 = TIME.search(lines[at]).groups()
        ms, ms2 = int(ms.ljust(3, '0')), int(ms2.ljust(3, '0'))
        words = re.sub(r'<[^>]+>', '', '\n'.join(lines[at + 1:])).strip()
        out.append((((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + ms, ((int(h2) * 60 + int(m2)) * 60 + int(s2)) * 1000 + ms2, words))
    return sorted(out)


def speaker(text):
    m = re.match(r'[(（]([^()（）\n]+)[)）]\n(.+)', text, re.S)
    return (m[1].strip(), m[2].strip()) if m else ('', text)


def clips(folder, lang):
    """clip -> (its Japanese cues, its translated cues)"""
    out = {}
    for path in sorted(glob.glob(os.path.join(folder, f'*.{lang}.srt'))):
        clip = os.path.basename(path)[:-len(f'.{lang}.srt')]
        ja = path[:-len(f'{lang}.srt')] + 'ja.srt'
        try:
            out[clip] = (read_srt(ja) if os.path.exists(ja) else [], read_srt(path))
        except ValueError as e:
            sys.exit(f'{os.path.basename(path)}: {e}')
    if not out:
        sys.exit(f'no .{lang}.srt in {folder}')
    return out


def length(clip):
    """The clip's length in ms, when ffprobe is there; else None."""
    import shutil, subprocess
    path = os.path.join(T.ROOT, 'viewer', 'public', 'movie', clip + '.webm')
    if not shutil.which('ffprobe') or not os.path.exists(path):
        return None
    r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout) * 1000 if r.stdout.strip() else None


def check(found):
    bad = missing = 0
    for clip, (ja, tr) in found.items():
        end, before = length(clip), 0
        if end is None and not os.path.exists(os.path.join(T.ROOT, 'viewer', 'public', 'movie', clip + '.webm')):
            print(f'{clip}: no such clip in the game')
            bad += 1
        for a, b, text in tr:
            why = ('ends before it starts' if b <= a else 'overlaps the one before' if a < before
                   else 'starts after the clip has ended' if end and a >= end else None)
            if why:
                print(f'{clip} {a / 1000:.2f} s: {why}: {text!r}')
                bad += 1
            before = b
            if not text or speaker(text)[1] == UNHEARD:
                missing += 1
            elif re.search('[\u3040-\u30ff\u4e00-\u9fff]', text):
                print(f'{clip} {a / 1000:.2f} s: still Japanese: {text!r}')
                missing += 1
    print(f'{len(found)} clips, {sum(len(tr) for _, tr in found.values())} cues; {missing} without a translation, {bad} wrong')
    return not bad


def take(found, lang):
    names = {v: k for k, v in reversed(list(T.names_of(lang).items())) if v}
    path = os.path.join(T.SOURCES, lang, 'movies.json')
    rows = [e for e in T.movies(lang) if e['clip'] not in found]
    for clip, (ja, tr) in found.items():
        for a, b, text in tr:
            who, said = speaker(text)
            near = min(ja, key=lambda c: abs(c[0] - a), default=None)
            ja_who, ja_said = speaker(near[2]) if near and abs(near[0] - a) < 1500 else ('', '')
            if said == UNHEARD:
                said = ''
            row = {'clip': clip, 'at': a, 'to': b, 'who': ja_who or names.get(who, who), 'ja': ja_said, lang: said}
            if not said:
                row['unsure'] = 'duyulamadı'
            rows.append(row)
    rows.sort(key=lambda e: (e['clip'], e['at']))
    T.write(path, '[\n' + ',\n'.join(json.dumps(e, ensure_ascii=False) for e in rows) + '\n]\n')
    print(f'{len(found)} clips written to {os.path.relpath(path, T.ROOT)}')
    T.build(lang)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('do', choices=['check', 'import'])
    p.add_argument('folder', nargs='?', default=FOLDER)
    p.add_argument('--lang', default='tr')
    a = p.parse_args()
    found = clips(a.folder, a.lang)
    if not check(found):
        sys.exit('nothing written' if a.do == 'import' else 1)
    if a.do == 'import':
        take(found, a.lang)


if __name__ == '__main__':
    main()
