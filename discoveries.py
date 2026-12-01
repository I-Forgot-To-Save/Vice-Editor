"""Collections (v0.28, experimental): animals, hunting and fishing, vehicles, weapons and equipment the player has
discovered, as listed in the game's discoverableCollections.meta (catalog_data.COLLECTIONS).

Block DBF71C51 holds a list (1b02caf4) of typed entries; each has a type (53786a88), ids (872289a1) and a value per
id (4b621302). On the samples: type 1 = animals/hunting/fishing (values 1 or 3), type 3 = vehicles (mostly 3),
type 5 = weapons (1), type 6 = equipment (1). Type 0 holds pet/contact names and is not touched. Marking an entry
discovered appends its id with the value most used for that type. Nothing here has been tested in game.
"""
from collections import Counter
from catalog_data import COLLECTIONS
from jsav import joaat
from money import _data, _mutable

BLOCK = 0xDBF71C51
_LIST = ('$0x7a47cb05', '$0xdbf71c51', '$0x1b02caf4')
_TYPE, _IDS, _VALS = '$0x53786a88', '$0x872289a1', '$0x4b621302'


def list_type(category):
    c = category.upper()
    if c.startswith('PROG_VEHICLES'): return 3
    if c.startswith('PROG_WEAPONS'): return 5
    if c == 'PROG_EQUIP': return 6
    return 1                      # animals, hunting, fishing


def label(category):
    """'PROG_VEHICLES_CARS_SEDAN' -> 'Vehicles · Cars · Sedan'."""
    parts = [p for p in category.split('_') if p.upper() != 'PROG']
    return ' · '.join(p.capitalize() for p in parts) if parts else category


def _entries(obj):
    o = obj
    for k in _LIST: o = o[k]
    return o


def found(save):
    """{list type: set of discovered ids}."""
    out = {}
    for e in _entries(save.block(BLOCK)):
        out.setdefault(e.get(_TYPE), set()).update(x & 0xffffffff for x in _data(e[_IDS]))
    return out


def catalogue(save):
    """[(category, label, [(name, english label, discovered)])] in the game's order."""
    f = found(save)
    return [(c, label(c), [(n, t or n, joaat(n) in f.get(list_type(c), set())) for n, t in entries]) for c, entries in COLLECTIONS]


def mark(save, names):
    """Mark the given entry names discovered. Returns how many were added. Unknown names are refused."""
    by_name = {n: c for c, entries in COLLECTIONS for n, _ in entries}
    bad = [n for n in names if n not in by_name]
    if bad: raise ValueError(f'Not in the game collections: {bad[:3]}')
    obj = save.block(BLOCK); entries = _entries(obj); added = 0
    for n in names:
        t = list_type(by_name[n]); e = next((x for x in entries if x.get(_TYPE) == t), None)
        if e is None: raise ValueError(f'The save has no collection list of type {t}')
        ids, vals = _mutable(e[_IDS]), _mutable(e[_VALS])
        if len(ids) != len(vals): raise ValueError('Collection lists differ in length; refusing to edit')
        h = joaat(n)
        if h in {x & 0xffffffff for x in ids}: continue
        common = Counter(vals).most_common(1)
        ids.append(h); vals.append(common[0][0] if common else 1); added += 1
    if added: save.stage(BLOCK, obj)
    return added


def mark_weapon_ids(save, identifiers):
    """Enable shared category-five flags for verified weapon or variant IDs."""
    from inventory_tree import _store
    from weapon_donor_data import SHARED_WEAPON_IDS

    wanted = set(identifiers) & SHARED_WEAPON_IDS
    if not wanted:
        return 0
    obj = save.block(BLOCK)
    matches = [entry for entry in _entries(obj) if entry.get(_TYPE) == 5]
    if len(matches) != 1:
        raise ValueError('Expected one shared weapon discovery list.')
    row = matches[0]
    ids, values = _mutable(row[_IDS]), _mutable(row[_VALS])
    if len(ids) != len(values):
        raise ValueError('Shared weapon IDs and flags have different lengths.')
    found = set()
    updates = 0
    for index, raw in enumerate(ids):
        identifier = raw & 0xffffffff
        if identifier in wanted:
            if identifier in found:
                raise ValueError('Duplicate ID in shared weapon discoveries.')
            found.add(identifier)
            if values[index] == 0:
                values[index] = 1
                updates += 1
    for identifier in sorted(wanted - found):
        ids.append(_store(ids, identifier))
        values.append(1)
        updates += 1
    if updates:
        save.stage(BLOCK, obj)
    return updates
