"""What the Android app (android/) carries: the game's files made small, in two parts.

  release/_mobil/varliklar/          the app's own files: the built viewer (dist), the texts and tables (data), interface, fonts
  release/_mobil/rezelos-veri.dat    the media, one file the player picks once: backgrounds, models, pictures, clips, music, voices

Nothing in viewer/public changes. Pictures become lossless WebP (the same pixels) under their old names, so the game's code asks
for them as before; voices go from about 131 to 60 kbit/s; music, effects and clips stay. The .dat is a zip: what is played or
is compressed already is stored as it is, so the app reads any part of it in place; the rest (models, tables) is deflated.
The results are kept in release/_mobil/onbellek and made again only for a file that changed.

usage: .venv/Scripts/python.exe -I -B -X utf8 viewer/tools/build_mobile.py [--jobs 8]
"""
import argparse, concurrent.futures as cf, json, os, shutil, subprocess, sys, time, zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PUBLIC, DIST = os.path.join(ROOT, 'viewer', 'public'), os.path.join(ROOT, 'viewer', 'dist')
APP = {'data', 'ui', 'fonts', 'lib', 'clut'}                         # with the app: what changes along with the code
UNUSED = ('live2d_linear/', 'data/reference/', 'data/xcheck.json')   # read by the developer's tools only
VOICE_KBPS = 60                                                      # 64 took the one-file app (android/derle.py) over 2 GB
PLAIN = {'.json', '.moc3', '.fnt', '.xml', '.js'}                    # worth deflating


def rel(path, base):
    return os.path.relpath(path, base).replace('\\', '/')


def walk(base):
    for d, _, files in os.walk(base):
        for f in files:
            yield os.path.join(d, f)


def small(job):
    """(name, the file to ship): a smaller copy from the cache, or the original where it is no smaller."""
    name, src, cache = job
    ext = os.path.splitext(name)[1].lower()
    voice = name.startswith('voice/') and ext == '.ogg'
    if ext != '.png' and not voice:
        return name, src
    to = os.path.join(cache, name if not voice else name.replace('voice/', f'voice{VOICE_KBPS}/', 1))
    stamp = os.path.getmtime(src)
    if not (os.path.exists(to) and os.path.getmtime(to) == stamp):
        os.makedirs(os.path.dirname(to), exist_ok=True)
        tmp = to + '.tmp'
        if voice:
            run = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:a', '-c:a', 'libopus', '-b:a', f'{VOICE_KBPS}k',
                                  '-threads', '1', '-f', 'ogg', tmp], capture_output=True, text=True)
            if run.returncode or not os.path.getsize(tmp):
                raise RuntimeError(f'{name}: {run.stderr[:200]}')
        else:
            from PIL import Image
            with Image.open(src) as im:
                im.load()
                was = im.convert('RGBA')
                (im if im.mode in ('RGB', 'RGBA') else was).save(tmp, 'WEBP', lossless=True, exact=True, method=4, quality=60)
            with Image.open(tmp) as im:
                if im.convert('RGBA').tobytes() != was.tobytes():
                    raise RuntimeError(f'{name}: the WebP copy differs')
        os.utime(tmp, (stamp, stamp))
        os.replace(tmp, to)
    return name, to if os.path.getsize(to) < os.path.getsize(src) else src


def contents():
    """Every file the packages are made from, with its date and size."""
    out = {}
    for base, top in ((DIST, 'dist/'), (PUBLIC, 'public/')):
        for p in walk(base):
            n = rel(p, base)
            if top == 'dist/' or not n.startswith(UNUSED):
                s = os.stat(p)
                out[top + n] = [int(s.st_mtime), s.st_size]
    return out


def ready():
    """Stops when there is no viewer or no game to pack."""
    for p, how in ((os.path.join(DIST, 'index.html'), 'run `npm run build` in viewer/'),
                   (os.path.join(PUBLIC, 'data', 'index.json'), 'the game\'s files (viewer/public) are missing')):
        if not os.path.exists(p):
            sys.exit(f'no {rel(p, ROOT)}: {how}')
    newest = max(os.path.getmtime(p) for p in [*walk(os.path.join(ROOT, 'viewer', 'src')), os.path.join(ROOT, 'viewer', 'index.html')])
    if newest > os.path.getmtime(os.path.join(DIST, 'index.html')):
        sys.exit('viewer/src is newer than viewer/dist: run `npm run build` in viewer/')


def small_parts():
    """The two parts made here, for build_zip.py and android/derle.py: (folder, .dat, number of the build). Stops when they are not
    made from the files as they are now."""
    ready()
    out = os.path.join(ROOT, 'release', '_mobil')
    again = 'run viewer/tools/build_mobile.py'
    try:
        with open(os.path.join(out, 'icerik.json'), encoding='utf-8') as f:
            made = json.load(f)
    except OSError:
        sys.exit(f'no release/_mobil: {again}')
    now = contents()
    if made['files'] != now:
        changed = sorted(n for n in set(now) | set(made['files']) if now.get(n) != made['files'].get(n))
        sys.exit(f'release/_mobil is older than {len(changed)} files ({changed[0]}): {again} again')
    return os.path.join(out, 'varliklar'), os.path.join(out, 'rezelos-veri.dat'), made['build']


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--jobs', type=int, default=8)
    a = a.parse_args()
    ready()
    out = os.path.join(ROOT, 'release', '_mobil')
    record = os.path.join(out, 'icerik.json')
    if os.path.exists(record):
        os.remove(record)                 # until everything below is done
    before = contents()
    cache = os.path.join(out, 'onbellek')
    jobs = [(n, p, cache) for p in walk(PUBLIC) for n in [rel(p, PUBLIC)] if not n.startswith(UNUSED) and '.' in os.path.basename(n)]
    # the big pictures first, so that none is left running alone at the end
    jobs.sort(key=lambda j: (not j[0].endswith('.png'), -os.path.getsize(j[1])))
    done = {}
    with cf.ProcessPoolExecutor(a.jobs) as pool:
        for i, (name, path) in enumerate(pool.map(small, jobs, chunksize=4), 1):
            done[name] = path
            if i % 4000 == 0:
                print(f'{i} / {len(jobs)}', flush=True)
    app = os.path.join(out, 'varliklar')
    shutil.rmtree(app, ignore_errors=True)
    files = {rel(p, DIST): p for p in walk(DIST)}
    files.update({n: p for n, p in done.items() if n.split('/')[0] in APP})
    for n, p in files.items():
        os.makedirs(os.path.dirname(os.path.join(app, n)), exist_ok=True)
        shutil.copyfile(p, os.path.join(app, n))
    media = sorted(n for n in done if n.split('/')[0] not in APP)
    if len(media) > 65000:
        sys.exit('too many files for a plain zip: PackFile.java reads no zip64')
    dat = os.path.join(out, 'rezelos-veri.dat')
    with zipfile.ZipFile(dat + '.tmp', 'w', zipfile.ZIP_STORED, allowZip64=False) as z:
        z.writestr('rezelos.json', json.dumps({'format': 1, 'files': len(media)}))
        for n in media:
            z.write(done[n], n, zipfile.ZIP_DEFLATED if os.path.splitext(n)[1].lower() in PLAIN else zipfile.ZIP_STORED)
    os.replace(dat + '.tmp', dat)
    if contents() != before:
        sys.exit('files changed while they were packed: run it again')
    with open(record, 'w', encoding='utf-8') as f:
        json.dump({'build': int(time.strftime('%y%m%d%H%M')) // 10, 'files': before}, f, ensure_ascii=False)
    size = lambda ps: sum(os.path.getsize(p) for p in ps) / 1e6
    print(f'app: {len(files)} files, {size(files.values()):.0f} MB before the apk packs them')
    print(f'media: {len(media)} files, {os.path.getsize(dat) / 1e6:.0f} MB (from {size(os.path.join(PUBLIC, n) for n in media):.0f} MB)')


if __name__ == '__main__':
    main()
