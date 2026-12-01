"""Carried items (v0.33, experimental, opt-in): give a character pocket items (drugs, jewellery, cards, data, snacks…)
and tools (lockpick, bolt cutters, jammers, lures…), stock the safehouse storage with food and drink, and the game's
stack limits for every named item.

Model (RESEARCH.md v0.33): a carried item is one main-table record under the character root (sub-table 1085013F,
item `character`), in slot slotid_pocket or slotid_tool, flag False, with no child records (every pocket/tool record
in the samples; their templates have no defaults). The game never keeps two records of one item in the same parent
and slot, so adding an item the character already carries sets that record's amount instead. Stack limits come from
the item definitions (every limited record in the samples is within its limit).
"""
from jsav import joaat
from inventory import BLOCK, MAIN_TABLE, groups, records
from money import OWNER, LIKELY_CHARACTER, _data, _all_guids, PARENTS
from inventory_tree import insert_group
from ammo import _character_guid
from item_data import LIMITS, POCKET, TOOLS, STORAGE, STORAGE_SLOT, STORAGE_CONTAINERS

SLOTS = {'pocket': joaat('slotid_pocket'), 'tool': joaat('slotid_tool'), 'storage': STORAGE_SLOT}
LISTS = {'pocket': POCKET, 'tool': TOOLS, 'storage': STORAGE}
DEFAULT_CAP = 99           # items whose limit is unknown (previous behaviour)
UNLIMITED_CAP = 999        # limit -1 in the game data: no stack limit; keep amounts plausible


def limit(item, slot):
    """Stack limit of `item` in `slot` from the game data: the slot's own entry, else the generic one; None if unknown.
    -1 means unlimited, 0 special (not stackable)."""
    fl = dict(LIMITS.get(item & 0xffffffff, ()))
    if not fl: return None
    return fl.get(slot & 0xffffffff, fl.get(0xD7E2D44A))


def max_amount(item, slot):
    """The largest amount the editor allows for item in slot."""
    lim = limit(item, slot)
    if lim is None: return DEFAULT_CAP
    if lim < 0: return UNLIMITED_CAP
    return max(lim, 1)


def characters(save):
    obj = save.block(BLOCK); out = []
    for gi, g in enumerate(groups(obj)):
        owner = g[OWNER] & 0xffffffff
        if owner - 0xC0000001 in LIKELY_CHARACTER and _character_guid(obj, gi) is not None:
            out.append((gi, LIKELY_CHARACTER[owner - 0xC0000001]))
    return out


def places(save, kind):
    """[(group, parent uid, label)] where items of `kind` go: each character's root for pocket/tool, each safehouse
    storage container (v0.33; 7B3E590A in group 0 in the samples, shared by both characters) for storage."""
    if kind != 'storage':
        obj = save.block(BLOCK); return [(g, _character_guid(obj, g), n) for g, n in characters(save)]
    rows = [r for r in records(save.block(BLOCK)) if r.section == MAIN_TABLE and (r.item & 0xffffffff) in STORAGE_CONTAINERS]
    return [(r.group, r.uid, 'Safehouse' if len(rows) == 1 else f'Safehouse {i + 1}') for i, r in enumerate(rows)]


def held(save, group, parent, kind):
    """{item: (uid, quantity)} under `parent` in the kind's slot."""
    obj = save.block(BLOCK); ps = _data(groups(obj)[group][PARENTS])
    if parent not in ps: return {}
    pi = ps.index(parent); slot = SLOTS[kind]
    return {r.item & 0xffffffff: (r.uid, r.quantity) for r in records(obj)
            if r.group == group and r.section == MAIN_TABLE and r.container == pi and (r.secondary & 0xffffffff) == slot}


def carried(save, group, kind):
    """{item: (uid, quantity)} the character carries in the pocket or tool slot."""
    obj = save.block(BLOCK); root = _character_guid(obj, group); ps = _data(groups(obj)[group][PARENTS])
    if root not in ps: return {}
    pi = ps.index(root); slot = SLOTS[kind]
    return {r.item & 0xffffffff: (r.uid, r.quantity) for r in records(obj)
            if r.group == group and r.section == MAIN_TABLE and r.container == pi and (r.secondary & 0xffffffff) == slot}


def catalogue(save, kind):
    """[(item, English name, stack limit, {place: amount held})] for 'pocket', 'tool' (places = characters) or
    'storage' (places = safehouse storage). Unlimited items (-1) are reported with the editor cap."""
    pl = places(save, kind); have = {(g, p): held(save, g, p, kind) for g, p, _ in pl}
    return [(i, n, UNLIMITED_CAP if lim < 0 else lim, {lab: have[(g, p)].get(i, (None, 0))[1] for g, p, lab in pl}) for i, n, lim in LISTS[kind]]


EXTENDED_CAP = 9_999_999


def add(save, kind, item, amount, group_indexes=None, *, extended=False):
    """Give characters (default: both) `amount` of a pocket item or tool. A character who already carries it gets that
    record's amount set; otherwise one record is inserted the way the game does. Returns (inserted, updated)."""
    if kind not in SLOTS: raise ValueError('Kind must be pocket, tool or storage')
    entry = {i: (n, lim) for i, n, lim in LISTS[kind]}.get(item & 0xffffffff)
    if not entry: raise ValueError('Not an item the editor can add here')
    name, lim = entry
    if lim < 0: lim = UNLIMITED_CAP
    if extended: lim = EXTENDED_CAP
    if type(amount) is not int or not 1 <= amount <= lim: raise ValueError(f'{name}: amount must be 1 to {lim}')
    obj = save.block(BLOCK); gs = groups(obj); used = _all_guids(obj)
    pl = places(save, kind)
    if kind == 'storage':
        if group_indexes is not None: raise ValueError('Safehouse storage is shared; no character to choose')
        targets = [(g, p) for g, p, _ in pl]
        if not targets: raise ValueError('No safehouse storage in this save')
    else:
        chars = {g: p for g, p, _ in pl}
        sel = list(chars) if group_indexes is None else list(group_indexes)
        if not sel or any(g not in chars for g in sel): raise ValueError('Character not found in this save')
        targets = [(g, chars[g]) for g in sel]
    inserted = updated = 0; slot = SLOTS[kind]
    for g, root in targets:
        ps = _data(gs[g][PARENTS])
        have = [r for r in records(obj) if r.group == g and r.section == MAIN_TABLE and 0 <= r.container < len(ps)
                and ps[r.container] == root and (r.secondary & 0xffffffff) == slot and (r.item & 0xffffffff) == item & 0xffffffff]
        if len(have) > 1: raise ValueError(f'{name}: several stacks found; change it on the Inventory page')
        if have:
            if have[0].quantity != amount:
                gs[g][MAIN_TABLE]['$0xe3fead7a']['$data'][have[0].index] = amount; updated += 1
        else:
            insert_group(gs[g], root, [{'table': MAIN_TABLE, 'item': item & 0xffffffff, 'slot': slot, 'qty': amount, 'flag': False}], used)
            inserted += 1
    if inserted or updated: save.stage(BLOCK, obj)
    return inserted, updated
