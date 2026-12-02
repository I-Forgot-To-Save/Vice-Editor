"""Raw save data editor (v0.74; labels + record tables v0.75): every value of a save block, labelled, editable.

Field names: the editor's own names first, then save_labels_data.KEYS (community GTA VI hash DB, case-sensitive
joaat-verified; 'likely' ones shown with a trailing '?'). Value meanings: game text / item / mission / message names,
then save_labels_data.VALUES. Record tables: every list of records (list of dicts) in a block as rows x named columns.
Types are kept on every edit: bool stays bool, a whole number stays in its signed/unsigned 32- or 64-bit range, a
decimal stays a decimal, a 0x-id keeps its width. Save.stage() (jsav.conform) refuses anything else. No game rules.
"""
import math

MAX_ROWS = 5000
_SKIP = ('$content', '$bits', '$type')


def block_names(save):
    """[(hash, label)] for every block of the snapshot."""
    return [(h, f'{h:08X}  {_lookup_key(h) or ""}'.rstrip()) for h in save.entries]


# ---- labels -------------------------------------------------------------------------------------------------------
_KEYS = None
_VALS = None


def _load():
    global _KEYS, _VALS
    if _KEYS is not None: return
    _KEYS, _VALS = {}, {}
    try:
        import hashdb_structure_data as H
        for v in vars(H).values():
            if isinstance(v, dict): _KEYS.update({a: b for a, b in v.items() if isinstance(a, int) and isinstance(b, str)})
    except Exception: pass
    try:
        import names
        for a, b in names.NAMES.items(): _KEYS.setdefault(a, b)
    except Exception: pass
    try:
        from save_labels_data import KEYS, VALUES
        for a, (n, conf) in KEYS.items(): _KEYS.setdefault(a, n if conf == 'confirmed' else n + '?')
        _VALS.update(VALUES)
    except Exception: pass


def _lookup_key(h):
    _load(); return _KEYS.get(h & 0xffffffff)


def _name(k):
    if isinstance(k, str) and k.startswith('$0x'):
        h = int(k[3:], 16)
        return _lookup_key(h) or k[3:].upper()
    return k


def path_text(p):
    return '/'.join(f'[{x}]' if isinstance(x, int) else _name(x) for x in p if x != '$data')


def meaning(v):
    """Readable meaning of an id value ('' when unknown)."""
    if isinstance(v, str) and v.startswith('0x') and len(v) == 10: h = int(v, 16)
    elif type(v) is int and abs(v) > 0xFFFF and -2**31 <= v < 2**32: h = v & 0xffffffff
    else: return ''
    if not h: return ''
    try:
        import names
        t = names.text(h, None)
        if t: return t
        from catalog_data import MISSION_TITLES
        if h in MISSION_TITLES: return MISSION_TITLES[h]
        from phone_text_data import TEXT
        if h in TEXT: return 'Text: ' + TEXT[h][:60]
        n = names.NAMES.get(h)
        if n: return n
    except Exception: pass
    _load()
    return _VALS.get(h, '')


# ---- values -------------------------------------------------------------------------------------------------------
def _walk(o, path):
    if isinstance(o, dict):
        if set(o) == {'$data'} and isinstance(o['$data'], str):
            yield path, o['$data']; return
        for k, v in o.items():
            if k in _SKIP: continue
            yield from _walk(v, path + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _walk(v, path + (i,))
    else:
        yield path, o


def leaves(save, block, query=''):
    """[(path, value)] of editable values, filtered by query (matches field names, the value or its meaning)."""
    q = query.lower().strip(); out = []
    for p, v in _walk(save.block(block), ()):
        if isinstance(v, (bool, int, float, str)):
            if q and q not in path_text(p).lower() and q not in str(v).lower() and q not in meaning(v).lower(): continue
            out.append((p, v))
            if len(out) >= MAX_ROWS: break
    return out


# ---- record tables ------------------------------------------------------------------------------------------------
def tables(save, block):
    """[(path, label, rows)] for every list of records (list of dicts) in the block."""
    out = []
    def rec(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in _SKIP: rec(v, path + (k,))
        elif isinstance(o, list):
            dicts = [x for x in o if isinstance(x, dict)]
            if dicts and len(dicts) == len(o) and not all(set(x) == {'$data'} for x in dicts):
                out.append((path, path_text(path), len(o)))
                for i, x in enumerate(o): rec(x, path + (i,))
            elif dicts and all(set(x) == {'$data'} for x in dicts):
                out.append((path, path_text(path) + ' (ids)', len(o)))
    rec(save.block(block), ())
    return out


def table(save, block, path):
    """(columns, rows) for one record list: columns = [(key, label)], rows = [[(cell path, value)|None ...]]."""
    o = save.block(block)
    for k in path: o = o[k]
    if all(isinstance(x, dict) and set(x) == {'$data'} for x in o):
        return [('$data', 'id')], [[(path + (i,), x['$data'])] for i, x in enumerate(o)]
    cols = []
    for x in o:
        for k, v in x.items():
            if k not in _SKIP and k not in cols and not isinstance(v, list) and not (isinstance(v, dict) and set(v) != {'$data'}):
                cols.append(k)
    rows = []
    for i, x in enumerate(o):
        r = []
        for k in cols:
            v = x.get(k)
            if isinstance(v, dict) and set(v) == {'$data'}: r.append((path + (i, k), v['$data']))
            elif isinstance(v, (bool, int, float, str)): r.append((path + (i, k), v))
            else: r.append(None)
        rows.append(r)
    return [(k, _name(k)) for k in cols], rows


# ---- editing ------------------------------------------------------------------------------------------------------
def _parse(old, text):
    t = text.strip()
    if type(old) is bool:
        if t.lower() in ('true', '1', 'yes'): return True
        if t.lower() in ('false', '0', 'no'): return False
        raise ValueError('Enter true or false')
    if type(old) is int:
        v = int(t, 0)
        if 0 <= old < 2**32 and old >= 2**31: lo, hi = 0, 2**32
        elif old >= 2**63: lo, hi = 0, 2**64
        elif -2**31 <= old < 2**31: lo, hi = -2**31, 2**31
        else: lo, hi = -2**63, 2**63
        if not lo <= v < hi: raise ValueError(f'Out of range for this value ({lo:,} to {hi - 1:,})')
        return v
    if type(old) is float:
        v = float(t)
        if not math.isfinite(v): raise ValueError('Enter a finite number')
        return v
    if isinstance(old, str) and old.startswith('0x'):
        width = len(old) - 2
        v = int(t, 16)
        if not 0 <= v < 16 ** width: raise ValueError(f'Use at most {width} hex digits')
        return f'0x{v:0{width}x}'
    raise ValueError('This value type cannot be edited here')


def set_value(save, block, path, text):
    """Set the value at path (from leaves() or table()) to text parsed as the old value's type. Returns (old, new)."""
    if not path: raise ValueError('Pick a value')
    obj = save.block(block)
    parent, key, cur = None, None, obj
    for k in path:
        parent, key, cur = cur, k, cur[k]
    hexwrap = isinstance(cur, dict) and set(cur) == {'$data'}
    old = cur['$data'] if hexwrap else cur
    new = _parse(old, text)
    if new == old and type(new) is type(old): return old, new
    if hexwrap: cur['$data'] = new
    else: parent[key] = new
    save.stage(block, obj)
    return old, new
