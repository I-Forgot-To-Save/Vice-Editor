"""Crash recovery of staged edits (v1.33).

While edits are staged, the editor keeps a copy of them in one file (recovery.zip in the app's data folder): which
save they belong to (path + SHA-256 of the bytes that were opened) and each changed block. A clean close removes it.
If the editor crashed or the PC switched off, the start screen offers the edits back. They go back only onto the very
same save (same fingerprint); otherwise nothing is restored.
"""
import datetime
import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

NAME = 'recovery.zip'


def write(path, source, source_bytes, saves):
    """Keep the staged edits of every snapshot; remove the file when nothing is staged. Returns True if written."""
    path = Path(path)
    staged = {n: s.edits for n, s in saves.items() if s.edits}
    if not staged:
        clear(path); return False
    meta = {'source': str(source), 'sha256': hashlib.sha256(source_bytes).hexdigest(),
            'saved': datetime.datetime.now().isoformat(timespec='seconds'),
            'saves': {n: [f'{h:08x}' for h in e] for n, e in staged.items()}}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('meta.json', json.dumps(meta))
        for i, (n, e) in enumerate(staged.items()):
            for h, data in e.items(): z.writestr(f'{i}/{h:08x}.bin', bytes(data))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp'); tmp.write_bytes(buf.getvalue()); os.replace(tmp, path)
    return True


def read(path):
    """meta dict (source, sha256, saved, saves {name: [hex hashes]}, count) or None when there is nothing usable."""
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as z: meta = json.loads(z.read('meta.json'))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile): return None
    meta['count'] = sum(len(v) for v in meta.get('saves', {}).values())
    return meta


def apply(path, source_bytes, saves):
    """Put the kept edits back on saves. Refuses unless source_bytes is the same save. Returns the names restored."""
    meta = read(path)
    if not meta: raise ValueError('The recovery file is damaged.')
    if hashlib.sha256(source_bytes).hexdigest() != meta['sha256']:
        raise ValueError('That save has changed since the edits were made, so they were not put back.')
    names = list(meta['saves'])
    missing = [n for n in names if n not in saves]
    if missing: raise ValueError('The save no longer holds ' + ', '.join(missing))
    with zipfile.ZipFile(path) as z:
        for i, n in enumerate(names):
            edits = {int(h, 16): z.read(f'{i}/{h}.bin') for h in meta['saves'][n]}
            for h in edits:
                if h not in saves[n].entries: raise ValueError(f'Block {h:08X} is not in {n}')
            saves[n].edits.clear(); saves[n].edits.update(edits)
    return names


def clear(path):
    try: Path(path).unlink()
    except FileNotFoundError: pass
