"""Vehicle compendium (v0.67, experimental): discover base-model vehicles the way the game records it.

A vehicle is discovered when its compendium key (joaat of its compendium name, usually the model name; GAME_NAMES
lists the exceptions) is in the type-3 list of block DBF71C51. The game keeps these counters in step (Studied,
scope Story000), checked on the owner's game-written saves (research/features/vehicle_pages_check.py, 11 states):
  * studied.<page> = listed models of that compendium page (131 of 132 page checks; the miss is an unlisted boat);
  * studied.vehicles = the list length (or one less: the uncounted Police Lowline);
  * studied.VehiclesBaseOnly = base models (every page model is one), TotalProgressMade.VehiclesDiscovered =
    min(base, 200) / 200 x 100 (completion.py 'vehicles' row).
Incomplete challenge trackers reading studied.vehicles / VehiclesBaseOnly follow the counter when they held its old
value. Page membership and compendium names come from Save Garage (facts only, vehicle_compendium_data.py).
New entries get flag 1 (discovered, not driven). Models already listed are skipped; HELD models are never added.
"""
from jsav import joaat
import discoveries
import stats
from money import _data, _mutable
from vehicle_compendium_data import PAGES, GAME_NAMES, HELD

TYPE = 3
FLAG = 1
FOR_100 = 200
STUDIED = joaat('studied')
STORY = joaat('story000')
TOTAL, BASE = joaat('vehicles'), joaat('vehiclesbaseonly')
PROGRESS = (joaat('totalprogressmade'), joaat('vehiclesdiscovered'))


def key_of(model):
    return joaat(GAME_NAMES.get(model, model))


def _list(save, obj=None):
    obj = obj or save.block(discoveries.BLOCK)
    found = [e for e in discoveries._entries(obj) if e.get(discoveries._TYPE) == TYPE]
    if len(found) != 1:
        raise ValueError('Expected one vehicle discovery list.')
    return obj, found[0]


def _studied_rows(save):
    """{item hash: (table, index, value)} for Studied rows of scope Story000, plus PROGRESS."""
    out = {}
    for r in stats.all_rows(save):
        ident = r['identity']
        if not ident or ident[3] != STORY:
            continue
        if ident[1] == STUDIED or (ident[1], ident[2]) == PROGRESS:
            key = ident[2] if ident[1] == STUDIED else PROGRESS
            out[key] = None if key in out else (r['table'], r['index'], r['value'])
    return out


def status(save):
    """{'listed', 'base', 'missing': [(category, model)], 'pages': [(category, listed, total)]}."""
    _, entry = _list(save)
    ids = {x & 0xffffffff for x in _data(entry[discoveries._IDS])}
    rows = _studied_rows(save)
    missing, pages = [], []
    for cat, _, models in PAGES:
        pages.append((cat, sum(1 for m in models if key_of(m) in ids), len(models)))
        missing += [(cat, m) for m in models if m not in HELD and key_of(m) not in ids]
    base = rows.get(BASE)
    return {'listed': len(ids), 'base': base[2] if base else None, 'missing': missing, 'pages': pages}


def discover(save, target=None, models=None):
    """Add missing page models until the base-model counter reaches `target` (None = every offered model).
    Returns the number of models added. Raises ValueError when a counter the game keeps is absent or ambiguous."""
    import challenges
    if stats.STATS_BLOCK in save.readonly or discoveries.BLOCK in save.readonly:
        raise ValueError('This snapshot cannot be edited.')
    rows = _studied_rows(save)
    need = [TOTAL, BASE, PROGRESS] + [q for _, q, _ in PAGES]
    bad = [k for k in need if not rows.get(k) or (k != PROGRESS and type(rows[k][2]) is not int)]
    if bad:
        raise ValueError('The vehicle compendium counters are missing or duplicated in this save.')
    st = status(save)
    base = rows[BASE][2]
    todo = st['missing'] if target is None else st['missing'][:max(0, target - base)]
    if models is not None:                       # exactly these models (tests replay the game's own additions)
        todo = [(c, m) for c, m in st['missing'] if m in set(models)]
    if not todo:
        return 0
    obj, entry = _list(save)
    ids, vals = _mutable(entry[discoveries._IDS]), _mutable(entry[discoveries._VALS])
    if len(ids) != len(vals):
        raise ValueError('Vehicle discovery lists differ in length; refusing to edit')
    from inventory_tree import _store
    per_page = {}
    page_of = {m: q for _, q, models in PAGES for m in models}
    for _, m in todo:
        ids.append(_store(ids, key_of(m))); vals.append(FLAG)
        per_page[page_of[m]] = per_page.get(page_of[m], 0) + 1
    n = len(todo)
    moved = {TOTAL: (rows[TOTAL][2], rows[TOTAL][2] + n), BASE: (base, base + n)}
    sobj = save.block(stats.STATS_BLOCK)
    for k, (old, new) in moved.items():
        stats._set_typed(sobj, rows[k][0], rows[k][1], new, old)
    for q, add in per_page.items():
        t, i, v = rows[q]
        stats._set_typed(sobj, t, i, v + add, v)
    t, i, v = rows[PROGRESS]
    stats._set_typed(sobj, t, i, min(base + n, FOR_100) / FOR_100 * 100, v)
    save.stage(discoveries.BLOCK, obj)
    save.stage(stats.STATS_BLOCK, sobj)
    # incomplete trackers reading a moved counter follow it when they held its old value
    cobj = save.block(challenges.BLOCK); changed = 0
    for g in challenges._groups(cobj):
        for e in g['$0x272d68ad']:
            if e.get('$0x5b6d61b8'):
                continue
            for x in challenges._parts(e.get(challenges.TRACKER) or {}):
                ref = challenges._ref(x)
                if not ref or ref[0] != STUDIED or ref[1] not in moved or ref[2] not in (0, STORY):
                    continue
                old, new = moved[ref[1]]
                if x.get('$0x7f35e4f5') == old:
                    x['$0x7f35e4f5'] = new; changed += 1
    if changed:
        save.stage(challenges.BLOCK, cobj)
    return n
