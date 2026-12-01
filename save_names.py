"""v0.66: your own names for save slots, shown in the slot dropdown ("Before the heist — Manual save · SARC0003").

A name belongs to the slot AND the moment the game wrote it (the save's own real-world save time), so it follows the
save when the ZIP is renamed, moved or re-exported by this editor, and a newer save in the same slot is not mislabelled.
Saves without a save time fall back to the file name + slot. Names live in one small JSON file (default:
'Vice Names/save_names.json' beside the editor); it is written only when you name or rename a slot."""
import json
import os

MAX_LEN = 60


def key(save, slot_key, file_name=''):
    from world import saved_at
    base = str(slot_key).replace('\\', '/').rsplit('/', 1)[-1]
    try: when = saved_at(save)
    except Exception: when = None
    if when is not None:
        return f'{base}@{int(when.timestamp())}'
    return f'{os.path.basename(str(file_name))}|{slot_key}'


LOC = '@where:'   # v0.66: '@where:<key>' -> [file path, slot member], so the Saves list can search names unopened


def _raw(path):
    if not os.path.exists(path): return {}
    with open(path, encoding='utf-8') as f: data = json.load(f)
    if not isinstance(data, dict): raise ValueError('Save names file is not a JSON object')
    return data


def read(path):
    """{key: name} (location entries left out)."""
    return {str(k): str(v) for k, v in _raw(path).items()
            if not str(k).startswith(LOC) and isinstance(v, str) and v.strip()}


def locations(path):
    """{key: (file path, member)} for named slots whose place is known."""
    out = {}
    for k, v in _raw(path).items():
        if str(k).startswith(LOC) and isinstance(v, list) and len(v) == 2: out[str(k)[len(LOC):]] = (str(v[0]), str(v[1]))
    return out


def write(path, names, where=None):
    """Write names; where = {key: (file path, member)} updates the location index (dropped for removed names)."""
    old = locations(path); old.update(where or {})
    data = dict(sorted(names.items()))
    for k, (p, m) in sorted(old.items()):
        if k in names: data[LOC + k] = [os.path.abspath(p), m]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def matches(path, text):
    """{file path: {member, ...}} of named slots whose name contains text (case-insensitive)."""
    q = text.strip().lower(); names = read(path); out = {}
    if not q: return out
    for k, (p, m) in locations(path).items():
        if q in names.get(k, '').lower(): out.setdefault(os.path.normcase(os.path.abspath(p)), set()).add(m)
    return out


def rename(names, k, name):
    """Return a new mapping with k named `name` (empty removes the name)."""
    name = ' '.join(str(name).split())
    if len(name) > MAX_LEN: raise ValueError(f'Use at most {MAX_LEN} characters')
    out = dict(names)
    if name: out[k] = name
    else: out.pop(k, None)
    return out


def label(friendly, name):
    return f'{name} — {friendly}' if name else friendly
