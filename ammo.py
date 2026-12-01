"""Experimental: add an ammunition type a character does not carry yet.

Ammunition rows are game-created on pickup: `ammo_<type>` items in slot `slotid_ammo`, children of the
character's `character` row (slot slotid_character_<n>). Both supplied snapshots show the same layout,
with types appearing between saves (e.g. sniper ammo for one character). Insertion copies that layout
via the same row writer as money capacity boxes. Whether ammunition without the matching weapon is
usable in game is untested.
"""
from jsav import joaat
from inventory import BLOCK, groups
from research import AMMO, ammo_rows
import money

SLOT_AMMO = joaat('slotid_ammo')
CHARACTER = joaat('character')


CHARACTER_TABLE = '$0x1085013f'   # the character root lives in this subtable (code 5)


def _character_guid(obj, group):
    t = groups(obj)[group].get(CHARACTER_TABLE, {})
    items = money._data(t.get(money.COL_ITEM, {})); guids = money._data(t.get(money.COL_GUID, {}))
    rows = [r for r, it in enumerate(items) if it & 0xffffffff == CHARACTER]
    return guids[rows[0]] if len(rows) == 1 else None


def candidates(save):
    """[(group, ammo_hash, name, cap)] that could be added: the group has a character row and lacks the type."""
    obj = save.block(BLOCK)
    have = {(r.group, r.item & 0xffffffff) for r in ammo_rows(save)}
    observed = {}
    for r in ammo_rows(save): observed[r.item & 0xffffffff] = max(observed.get(r.item & 0xffffffff, 0), r.quantity)
    out = []
    for g in sorted({r.group for r in ammo_rows(save)}):
        if _character_guid(obj, g) is None: continue
        for h, (name, cap) in AMMO.items():
            if (g, h) in have: continue
            limit = cap or observed.get(h, 0)
            if limit: out.append((g, h, name, limit))
    return out


def add(save, group, ammo_hash, quantity):
    match = [c for c in candidates(save) if c[0] == group and c[1] == ammo_hash]
    if not match: raise ValueError('That ammunition type cannot be added here (already present, or no known cap)')
    _, _, name, cap = match[0]
    if type(quantity) is not int or not 1 <= quantity <= cap: raise ValueError(f'{name}: quantity must be 1 to {cap}')
    obj = save.block(BLOCK); g = groups(obj)[group]
    guid = _character_guid(obj, group)
    existing = [r for r in ammo_rows(save) if r.group == group]
    parents = money._data(g[money.PARENTS])
    if existing and parents[existing[0].container] != guid: raise ValueError('Unexpected ammunition parent; refusing to insert')
    money._add_row(g, guid, ammo_hash, SLOT_AMMO, quantity, money._all_guids(obj))
    save.stage(BLOCK, obj)
    added = [r for r in ammo_rows(save) if r.group == group and r.item & 0xffffffff == ammo_hash]
    if len(added) != 1 or added[0].quantity != quantity: raise ValueError('Ammunition insertion failed read-back')
    return f'Added {name} x{quantity} to inventory group {group}'


def add_all(save, group=None):
    """v0.40: add every missing ammunition type (all 32 in the game's slotid_ammo list) at its cap, for one group or
    every character. Returns the number of rows added."""
    n = 0
    for g, h, _, cap in candidates(save):
        if group is None or g == group: add(save, g, h, cap); n += 1
    return n
