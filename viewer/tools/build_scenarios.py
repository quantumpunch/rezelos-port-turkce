"""Rebuild the story data after an edit, on a checkout without the unpublished folders.

apply_detections.py and the scenario part of build_data.py in one command. Both read folders that are in neither the
repository nor the release:
  archive/backup/scenario_20261028  the server's speaker flags (apply_detections.tagged_speakers). Without them one line
                                    of ch005_s5032 comes out different and the lock stops every run. The release carries
                                    the table build_data.py made from them by the same rule: viewer/public/data/speakers.json
  archive/server                    the master data. Needed only for index.json, progression.json, speakers.json and the
                                    reference timelines, which stay as the release has them (index.json takes the
                                    corrections of analysis/overrides/section_links.json)

Writes archive/rebuild/annotated, archive/scenario and viewer/public/data/scenario; only files whose content changes.
The translations (translation.py) are published again after it.
The lock works as in apply_detections.py: when a section would change, nothing is written and the sections are named.
After an intended change run it with --relock, which also rewrites analysis/overrides/ch1_lock.json (commit it with the
edit). A new section, or an edit that changes the locks or the chart (scenes, choice keys), still needs build_data.py.

Needs viewer/public from the release. Only the standard library; about a minute.
usage: build_scenarios.py [--relock]       (.venv/Scripts/python.exe -I -X utf8 viewer/tools/build_scenarios.py)
"""
import contextlib, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'analysis', 'scripts')]     # python -I leaves the script's folder out
import apply_detections, build_data, translation

ARCHIVE = os.path.join(ROOT, 'archive')
ANN = os.path.join(ARCHIVE, 'rebuild', 'annotated')
DATA = os.path.join(ROOT, 'viewer', 'public', 'data')
LOG = os.path.join(ARCHIVE, 'detect', 'build_scenarios.log')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def put(path, text):
    """Write when the content changes; True when it did."""
    if os.path.exists(path) and read(path) == text:
        return False
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return True


def publish():
    """The section files of viewer/public/data/scenario, as build_data.py makes them. Returns the names that changed."""
    path = os.path.join(ROOT, 'analysis', 'overrides', 'event_merges.json')
    merges = json.loads(read(path)).get('merges', []) if os.path.exists(path) else []
    keep, drop = {m['keep']: m for m in merges}, {m['drop'] for m in merges}
    section = lambda name: int(re.search(r'_s(\d+)', name)[1])
    index = json.loads(read(os.path.join(DATA, 'index.json')))
    moved = build_data.apply_section_links(index)       # analysis/overrides/section_links.json
    names = [s['file'] for ch in index for s in ch['sections'] if re.match(r'ch\d+_s\d+\.json$', s['file'])]
    changed = ['index.json'] if moved and put(os.path.join(DATA, 'index.json'), json.dumps(index, ensure_ascii=False, indent=1)) else []
    for name in names:
        src = os.path.join(ANN, name)
        if not os.path.exists(src):
            src = os.path.join(ARCHIVE, 'scenario', name)       # a section kept as the server had it
        text, spec = read(src), keep.get(section(name))
        if spec:
            other = os.path.join(ANN, re.sub(r'_s\d+', f"_s{spec['drop']}", name))
            merged = build_data.merge_event_section(json.loads(text), json.loads(read(other)), spec)
            text = json.dumps(merged, ensure_ascii=False, indent=2)
        if put(os.path.join(DATA, 'scenario', name), text):
            changed.append(name)
        videos = src.replace('.json', '.videos.json')
        if os.path.exists(videos) and put(os.path.join(DATA, 'scenario', os.path.basename(videos)), read(videos)):
            changed.append(os.path.basename(videos))
    unlisted = [n for n in sorted(os.path.basename(p) for p in glob.glob(os.path.join(ANN, 'ch*_s*.json')))
                if not n.endswith('.videos.json') and n not in names and section(n) not in drop]
    if unlisted:
        print('not in index.json, so not in the viewer (needs build_data.py):', ', '.join(unlisted))
    return changed


def main():
    if [a for a in sys.argv[1:] if a != '--relock']:
        sys.exit(__doc__[__doc__.index('usage:'):].strip())
    for need in (os.path.join(DATA, 'index.json'), os.path.join(DATA, 'speakers.json'), apply_detections.LIVE2D):
        if not os.path.exists(need):
            sys.exit(f'missing {os.path.relpath(need, ROOT)}: put viewer/public of the release in place first')
    if not glob.glob(os.path.join(ARCHIVE, 'backup', 'scenario_20261028', 'ch*_s*.json')):
        apply_detections.tagged_speakers = lambda: json.loads(read(os.path.join(DATA, 'speakers.json')))
    print('building the sections (about a minute) ...', flush=True)
    with open(LOG, 'w', encoding='utf-8') as log, contextlib.redirect_stdout(log):
        apply_detections.main()                 # exits, with nothing written, when a locked section would change
    changed = publish()
    print(f'viewer data: {len(changed)} files changed' + (': ' + ', '.join(changed[:20]) if changed else '')
          + (' ...' if len(changed) > 20 else ''))
    print('log:', os.path.relpath(LOG, ROOT))
    translation.build_all()                     # line ids may have moved under the translations


if __name__ == '__main__':
    main()
