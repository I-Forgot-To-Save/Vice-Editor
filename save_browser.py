"""v0.65: save library browser. Finds decrypted GTA VI save sets under a default folder and its subfolders.

What counts (the owner's rule):
- A decrypted slot is an sdimg_* FOLDER holding a story file (SARC0000-SARC0014 or memory.dat).
- An sdimg_* FILE is an encrypted PS5 image: a ZIP or folder holding one is skipped.
- A save set is a folder whose sdimg_* subfolders hold story files, or a ZIP with that layout. The scan never
  descends into a save set and never treats the default folder itself as a save, so it is never loaded whole.
Nothing is parsed here: only names are listed (folder listing / ZIP directory). A save is loaded when it is opened.
"""
import os, re, zipfile

STORY = re.compile(r'^(SARC\d{4}|memory\.dat)$', re.I)
SKIP_DIRS = {'$recycle.bin', 'system volume information', 'windows', 'program files', 'program files (x86)',
             'appdata', 'node_modules', '.git', '__pycache__', 'shader_cache', 'vice backups'}
MAX_DEPTH = 6
# v0.65: names marked as encrypted ("..._enc (3).zip", "enc saves") are skipped without being opened. "enc" must stand
# alone (between non-letters), so words like "encounter" are not caught.
ENC_NAME = re.compile(r'(?<![a-z])enc(?:rypted)?(?![a-z])', re.I)
MAX_DIRS = 20000


def _is_slot_dir(name):
    return name.lower().startswith('sdimg_')


def zip_members(path):
    """Story members of a decrypted save ZIP ('sdimg_X/SARC0000'), [] if it is not one, None if encrypted/unreadable."""
    try:
        with zipfile.ZipFile(path) as z:
            names = [i.filename for i in z.infolist() if not i.is_dir()]
    except (OSError, zipfile.BadZipFile, ValueError):
        return None
    if any(_is_slot_dir(n.rsplit('/', 1)[-1]) for n in names):
        return None                                   # an sdimg_* FILE: encrypted
    return story_members(n for n in names if '/' in n and _is_slot_dir(n.split('/')[-2]))


def folder_members(path):
    """Story members of a decrypted save folder, [] if it is not one, None if it holds encrypted images."""
    members = []
    try:
        entries = list(os.scandir(path))
    except OSError:
        return []
    for e in entries:
        if not _is_slot_dir(e.name): continue
        try:
            if e.is_file(): return None               # encrypted image next to the slots
            if not e.is_dir(): continue
            for f in os.scandir(e.path):
                if f.is_file() and STORY.match(f.name): members.append(f'{e.name}/{f.name}')
        except OSError:
            continue
    return story_members(members)


def story_members(names):
    """Story files (slots), manual saves by number, autosave last."""
    found = [n for n in names if STORY.match(n.rsplit('/', 1)[-1])]
    return sorted(set(found), key=lambda n: (n.lower().endswith('memory.dat'), n.lower()))


def candidates(root, max_depth=MAX_DEPTH):
    """[(path, kind 'zip'|'folder', [story members])] decrypted save sets under root, newest first."""
    found, visited = [], 0
    root = os.path.abspath(root)

    def walk(folder, depth):
        nonlocal visited
        visited += 1
        if visited > MAX_DIRS: return
        try:
            entries = list(os.scandir(folder))
        except OSError:
            return
        for e in entries:
            try:
                is_dir = e.is_dir(follow_symlinks=False)
            except OSError:
                continue
            low = e.name.lower()
            if ENC_NAME.search(e.name): continue                 # encrypted by name: skip (and do not descend)
            if not is_dir:
                if low.endswith('.zip'):
                    m = zip_members(e.path)
                    if m: found.append((e.path, 'zip', m))
                continue
            if low in SKIP_DIRS or e.name.startswith('.') or _is_slot_dir(e.name):
                continue
            m = folder_members(e.path)
            if m: found.append((e.path, 'folder', m))           # its slot folders are the save (opened alone)
            if m is None: continue                              # encrypted images
            if depth < max_depth: walk(e.path, depth + 1)       # it may also hold other saves (ZIPs, subfolders)

    # loose slot folders directly in the default folder count as a save too; only those folders are ever loaded
    own = folder_members(root)
    if own: found.append((root, 'folder', own))
    walk(root, 0)

    def mtime(p):
        try: return os.path.getmtime(p)
        except OSError: return 0
    return sorted(found, key=lambda x: -mtime(x[0]))


def slot_label(member):
    name = member.rsplit('/', 1)[-1]
    return 'Autosave (memory.dat)' if name.lower() == 'memory.dat' else f'Manual save · {name.upper()}'


# ---- v0.65: per-slot summaries, so saves can be told apart before opening ------------------------------------------
_CACHE = {}


def _read(path, name):
    """Bytes of one member of a save ZIP or folder, or None."""
    try:
        if os.path.isdir(path):
            with open(os.path.join(path, *name.split('/')), 'rb') as f: return f.read()
        with zipfile.ZipFile(path) as z: return z.read(name)
    except (OSError, KeyError, zipfile.BadZipFile, ValueError):
        return None


def subtitle(path, member):
    """The PS5 save-list subtitle of a slot (e.g. 'Cooties'), read from its param.sfo. '' when absent."""
    import struct
    folder = member.rsplit('/', 1)[0] if '/' in member else ''
    data = _read(path, f'{folder}/sce_sys/param.sfo' if folder else 'sce_sys/param.sfo')
    if not data or data[:4] != b'\x00PSF': return ''
    try:
        _, _, keys, values, count = struct.unpack_from('<4sIIII', data, 0)
        for i in range(count):
            ko, fmt, ln, _, vo = struct.unpack_from('<HHIII', data, 20 + 16 * i)
            if data[keys + ko:data.index(b'\0', keys + ko)] == b'SUBTITLE':
                return data[values + vo:values + vo + ln].rstrip(b'\0').decode('utf-8', 'replace')
    except (struct.error, ValueError):
        pass
    return ''


def details(path, member):
    """{'character','in_game','saved','bank','cash','played_h','subtitle'} for one slot (parses that slot only,
    ~50 ms). Cached until the file changes. Returns {'error': text} when the slot cannot be read."""
    try: key = (path, os.path.getmtime(path), member)
    except OSError: key = None
    if key in _CACHE: return _CACHE[key]
    out = {'subtitle': subtitle(path, member)}
    raw = _read(path, member)
    try:
        from jsav import Save
        import slots, stats
        save = Save(raw)
        out.update(slots.describe(save))
        import save_names
        out['name_key'] = save_names.key(save, member, path)   # v0.66: your name for this slot, if any
        ms = stats.time_played(save).get(0)
        if ms: out['played_h'] = ms / 3_600_000
    except Exception as e:
        out['error'] = 'not an editable decrypted slot' if raw else f'unreadable ({type(e).__name__})'
    if key: _CACHE[key] = out
    return out


def summary_text(info):
    """One line for the panel: 'Lucia · 25 Aug 2019 17:37 · bank $998.7M · cash $20,866 · 41 h played'."""
    if info.get('error'): return info['error']
    def money(v):
        return f'${v / 1e6:.1f}M' if v >= 10_000_000 else f'${v:,}'
    parts = [info.get('character', '?'), info.get('in_game', '?')]
    if isinstance(info.get('bank'), int): parts.append('bank ' + money(info['bank']))
    if isinstance(info.get('cash'), int): parts.append('cash ' + money(info['cash']))
    if info.get('played_h'): parts.append(f"{info['played_h']:.0f} h played")
    return '  ·  '.join(p for p in parts if p)
