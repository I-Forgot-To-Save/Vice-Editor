"""Statistics table 0x0635CBD9/0x97232209: parallel arrays (id, key, character, value).
Only a few IDs have candidate meanings (see LABELS); everything else is unlabelled research data."""
from money import STATS_BLOCK, LIKELY_CHARACTER
ROOT, TABLE = '$0x7a47cb05', '$0x97232209'
COLS = ('$0x92f37a48', '$0x4d20ff5b', '$0x46be9d78', '$0x450ce2f0')
LABELS = {262: 'Bank checking (last seen by character)', 265: 'Cash in wallet', 274: 'Cash + checking', 275: 'Family savings',
          139: 'Time played, ms (candidate; character 0 = total = 1 + 2)', 28: 'Event time, Unix seconds (candidate)'}
# Candidates from the two snapshots: stat 139 character 0 equals character 1 + character 2 exactly in both
# snapshots and grows 4.6 h between saves a day apart;
# stat 28 values decode to dates on the days of the two saves (November 2026).
FORMAT = {139: 'ms', 28: 'unix'}


def readable(stat_id, value):
    kind = FORMAT.get(stat_id)
    if kind == 'ms' and value > 0:
        minutes = value // 60000; return f'{minutes // 60}h {minutes % 60:02d}m'
    if kind == 'unix' and value > 0:
        import datetime
        try: return datetime.datetime.fromtimestamp(value, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        except (OverflowError, OSError, ValueError): return ''
    return ''

def _table(obj):
    return obj[ROOT]['$0x0635cbd9'][TABLE]

def rows(save):
    t = _table(save.block(STATS_BLOCK))
    ids, keys, chars, vals = (t[c]['$data'] for c in COLS)
    if not len(ids) == len(keys) == len(chars) == len(vals): raise ValueError('Statistics columns differ in length')
    named = {}
    try:   # v0.36: the decoded name of each row of this table (stats screen label, else stat · item)
        for r in all_rows(save):
            if r['table'] == TABLE: named[r['index']] = r['label'] + (f" · {r['item_text']}" if r['item_text'] else '')
    except Exception: pass
    return [{'index': i, 'id': a, 'key': b, 'character': c, 'who': LIKELY_CHARACTER.get(c, ''), 'value': v, 'label': LABELS.get(a) or named.get(i, ''), 'readable': readable(a, v)}
            for i, (a, b, c, v) in enumerate(zip(ids, keys, chars, vals))]

def set_value(save, index, value, expected=None):
    obj = save.block(STATS_BLOCK); vals = _table(obj)[COLS[3]]['$data']
    if not 0 <= index < len(vals): raise ValueError('Statistic index out of range')
    if expected is not None and vals[index] != expected: raise ValueError('Statistic changed; refresh first')
    if type(value) is not int or not -2**63 <= value < 2**63: raise ValueError('Statistics values are 64-bit integers')
    vals[index] = value
    save.stage(STATS_BLOCK, obj)


def time_played(save):
    """{character: milliseconds} from stat 139 key 0 (0 = total, 1/2 = characters); empty if absent."""
    # v0.65: read the four columns directly; building every named row (rows()) for one stat cost ~0.25 s per call.
    try:
        t = _table(save.block(STATS_BLOCK))
        ids, keys, chars, vals = (t[c]['$data'] for c in COLS)
        return {c: v for a, k, c, v in zip(ids, keys, chars, vals) if a == 139 and k == 0 and c in (0, 1, 2)}
    except Exception: return {}


# --- v0.36: every statistics table, named ------------------------------------------------------------------------
# Block 0635CBD9 holds nine typed tables with the same columns (92F37A48 stat index, 4D20FF5B item index, 46BE9D78
# scope index, 450CE2F0 value) and three name tables of JOAAT hashes: 50983A95 stat names (386), 592F1D24 items (3,763),
# E93457EA scopes (239: 0 Story000, 1 CharLucia, 2 CharJason, then arcade games, golf courses, ranges, compounds...).
# Names come from the in-game stats screen (ui_content 000253) and the hash dictionary (stat_names_data.py).
STAT_NAMES, ITEM_NAMES, SCOPE_NAMES = '$0x50983a95', '$0x592f1d24', '$0xe93457ea'
TYPED = {'$0x085ee24c': ('whole number', -2**31, 2**31 - 1), '$0x40ee3695': ('whole number (unsigned)', 0, 2**32 - 1),
         '$0x97232209': ('whole number (64-bit)', -2**63, 2**63 - 1), '$0x0d49085d': ('decimal', None, None),
         '$0x77096582': ('yes / no', None, None), '$0x456ae73c': ('small number (0-255)', 0, 255),
         '$0xa17a2c2b': ('short number', -32768, 32767), '$0x21b27639': ('yes / no', None, None), '$0x35e4daa8': ('whole number (64-bit)', -2**63, 2**63 - 1)}


def _names():
    from stat_names_data import NAMES, LABELS
    return NAMES, LABELS


SCOPE_TEXT = {'story000': 'Total', 'charlucia': 'Lucia', 'charjason': 'Jason'}


def _pretty(name):
    """'WEAPONSPEC_PISTOL_POLYMER_DEFAULT' -> 'Klose K17' (game text) ; 'StolenVehicleType' -> 'Stolen Vehicle Type'."""
    if not name: return ''
    from stat_names_data import TEXT
    if name in TEXT: return TEXT[name]
    import re
    return re.sub(r'(?<=[a-z])(?=[A-Z])|_', ' ', name).strip()


def all_rows(save):
    """Every statistic: [{'table', 'kind', 'index', 'stat', 'item', 'scope', 'value', 'label'}]."""
    NAMES, LABELS = _names()
    from stat_names_data import CARDS
    b = save.block(STATS_BLOCK)[ROOT]['$0x0635cbd9']
    st, it, sc = ([x & 0xffffffff for x in b[k]['$data']] for k in (STAT_NAMES, ITEM_NAMES, SCOPE_NAMES))
    out = []
    for key, (kind, _, _) in TYPED.items():
        t = b.get(key)
        if not isinstance(t, dict): continue
        cols = [t[c].get('$data', []) if isinstance(t[c], dict) else t[c] for c in COLS]
        for i, (a, k, s_, v) in enumerate(zip(*cols)):
            stat = NAMES.get(st[a], f'Stat {a}') if 0 <= a < len(st) else f'Stat {a}'
            item = (NAMES.get(it[k], f'Item {k}') if 0 <= k < len(it) else f'Item {k}') if k else ''
            scope = NAMES.get(sc[s_], f'Scope {s_}') if 0 <= s_ < len(sc) else f'Scope {s_}'
            lk = (stat, item, scope) if (stat, item, scope) in LABELS else (stat, item, 'Story000')
            lab = LABELS.get(lk, '')
            out.append({'table': key, 'kind': kind, 'index': i, 'stat': stat, 'item': item, 'scope': scope, 'value': v,
                        'label': lab or _pretty(stat), 'item_text': _pretty(item), 'scope_text': SCOPE_TEXT.get(scope.lower(), _pretty(scope)),
                        'on_screen': bool(lab), 'card': CARDS.get(lk, 'Other'),
                        'identity': (key, st[a], it[k] if k else 0, sc[s_])
                        if 0 <= a < len(st) and 0 <= k < len(it) and 0 <= s_ < len(sc) else None})
    return out


def _set_typed(obj, table, index, value, expected=None):
    if table not in TYPED: raise ValueError('Unknown statistics table')
    kind, lo, hi = TYPED[table]
    col = obj[ROOT]['$0x0635cbd9'][table][COLS[3]]
    vals = col['$data'] if isinstance(col, dict) else col
    if not 0 <= index < len(vals): raise ValueError('Statistic index out of range')
    if expected is not None and vals[index] != expected: raise ValueError('Statistic changed; refresh first')
    if kind == 'yes / no':
        if type(value) is not bool: raise ValueError('This statistic is yes / no')
    elif kind == 'decimal':
        import math
        if type(value) not in (int, float) or not math.isfinite(value): raise ValueError('Enter a number')
        value = float(value)
    elif type(value) is not int or not lo <= value <= hi: raise ValueError(f'This statistic is a {kind}: {lo} to {hi}')
    vals[index] = value



def set_any(save, table, index, value, expected=None):
    """Set one statistic in any typed table, keeping the table's type and range."""
    obj = save.block(STATS_BLOCK)
    _set_typed(obj, table, index, value, expected)
    save.stage(STATS_BLOCK, obj)


def set_bulk(save, value, rows=None):
    """Stage one bulk edit. When provided, rows limits it to specific (table, index) pairs."""
    if type(value) is not bool and (type(value) is not int or value != 0):
        raise ValueError('Unknown statistics preset')
    obj = save.block(STATS_BLOCK)
    block = obj[ROOT]['$0x0635cbd9']
    scope = set(rows) if rows is not None else None
    changed = skipped = 0
    for table, (kind, minimum, maximum) in TYPED.items():
        target = value
        if table not in block or (kind == 'yes / no') != (type(value) is bool):
            continue
        column = block[table][COLS[3]]
        values = column.get('$data', []) if isinstance(column, dict) else column
        compatible = minimum is None or minimum <= target <= maximum
        for index, old in enumerate(values):
            if scope is not None and (table, index) not in scope:
                continue
            if not compatible:
                skipped += 1
            elif old != target:
                _set_typed(obj, table, index, target, old)
                changed += 1
    if changed:
        save.stage(STATS_BLOCK, obj)
    return changed, skipped
