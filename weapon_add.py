"""Add a weapon (v0.32, experimental, opt-in): build it the way the game builds a newly acquired weapon.

Recipe (RESEARCH.md v0.32; from the item template catalogue and weapon metadata, checked against the 59 weapons the
game created between the two sample snapshots: 53 identical record for record, 6 reward-kit variants that contain
every recipe record plus extras):
  weapon record   sub-table C500DDF4, slot slotid_owned_weapons_0, under the character's weapon_container, flag False,
                  extra columns as on 53 of the 59 game-created weapons (see EXTRA)
  container       main table, the weapon definition's attachment container, flag True (only when it has default parts)
  parts           main table, one per container-template slot with a default, flag True, quantity 1
  62edb0ef        the character's sorted list of weapon definitions in the owned slot gains the weapon
Buying a weapon gives both characters a copy (consecutive purchases in the samples come in Lucia/Jason pairs), so
adding to both is the default. Records go at the end of the weapon_container subtree in the game's walk order
(inventory_tree.py). No ammunition is added; use the Ammunition page.
"""
from jsav import joaat
from inventory import BLOCK, MAIN_TABLE, groups, records
from money import OWNER, LIKELY_CHARACTER, _all_guids
from inventory_tree import insert_group, CODE_TABLES
from weapon_add_data import WEAPONS, KITS as BASE_KITS
from weapon_donor_data import DONOR_NAMES, DONOR_ROWS, DONOR_KITS, COLUMN_SCHEMA

KITS = {**BASE_KITS, **DONOR_KITS}

WEAPON_TABLE = '$0xc500ddf4'
OWNED_SLOT = joaat('slotid_owned_weapons_0')
WEAPON_CONTAINER = joaat('weapon_container')
OWNED_LIST = '$0x62edb0ef'
BASE = ('$0xb4bfeab1', '$0xc5730137', '$0xbe8e255c', '$0x12ae4287', '$0xe3fead7a', '$0x63b44f39')
EXTRA_KEYS = ('$0x4b22373a', '$0xc0251e62', '$0x73d707b5', '$0xce559722', '$0x37cd3fc1', '$0xc84eb3e9', '$0x0882cd47', '$0x590ad213')
BY_ID = {w[0]: w for w in WEAPONS}


def extra(owner):
    """Weapon columns of a newly acquired weapon (53 of 59 game-created weapons; owner = the group owner id)."""
    return dict(zip(EXTRA_KEYS, (0, 0xFFFFFFFF, 0, 0, owner & 0xffffffff, True, True, False)))


def recipe(weapon_id, owner):
    """The record tree for one new weapon, as inventory_tree.insert nodes."""
    w = BY_ID.get(weapon_id & 0xffffffff)
    if not w: raise ValueError('Not a weapon the editor can add')
    _, name, kind, cont, cslot, parts = w
    node = {'table': WEAPON_TABLE, 'item': w[0], 'slot': OWNED_SLOT, 'qty': 1, 'flag': False, 'extra': extra(owner), 'children': []}
    if cont:
        node['children'].append({'table': MAIN_TABLE, 'item': cont, 'slot': cslot, 'qty': 1, 'flag': True,
                                 'children': [{'table': MAIN_TABLE, 'item': i, 'slot': s, 'qty': 1, 'flag': True} for s, i in parts]})
    return node


def donor_recipe(weapon, group):
    """Rebuild a compatible character-specific donor tree with fresh record IDs."""
    owner = group[OWNER] & 0xffffffff
    rows = DONOR_ROWS[weapon, owner - 0xC0000002]
    tables = {CODE_TABLES[code] for code, _, _ in rows}
    for table in tables:
        shape = {key: 'bare' if isinstance(value, list) else {'$content': value.get('$content')}
                 for key, value in group[table].items() if isinstance(value, (dict, list))}
        if shape != COLUMN_SCHEMA[table]:
            raise ValueError(f'Inventory column schema differs for {DONOR_NAMES[weapon]}')
    nodes = []
    for code, parent, data in rows:
        node = {'table': CODE_TABLES[code], 'item': data[BASE[2]], 'slot': data[BASE[3]],
                'qty': data[BASE[4]], 'flag': data[BASE[5]], 'children': [],
                'extra': {key: data[key] for key in EXTRA_KEYS if key in data}}
        if parent != 'container':
            nodes[parent]['children'].append(node)
        nodes.append(node)
    return nodes[0]


def characters(save):
    """[(group index, 'Lucia'/'Jason')] that have a weapon_container (the playable characters)."""
    obj = save.block(BLOCK); out = []
    for r in records(obj):
        if r.section == MAIN_TABLE and (r.item & 0xffffffff) == WEAPON_CONTAINER:
            owner = groups(obj)[r.group][OWNER] & 0xffffffff
            if owner - 0xC0000001 in LIKELY_CHARACTER:   # groups B00000xx also hold a weapon_container; not players
                out.append((r.group, LIKELY_CHARACTER[owner - 0xC0000001]))
    return sorted(set(out))


def owned(save, group):
    """Weapon definition ids in the character's owned-weapons slot."""
    return {r.item & 0xffffffff for r in records(save.block(BLOCK))
            if r.group == group and r.section == WEAPON_TABLE and (r.secondary & 0xffffffff) == OWNED_SLOT}


def catalogue(save):
    """[(weapon id, name, kind, {character: owned?})] for every weapon the editor can add."""
    chars = characters(save); have = {g: owned(save, g) for g, _ in chars}
    entries = [(weapon, name, kind) for weapon, name, kind, *_ in WEAPONS]
    entries.extend((weapon, name, 'Donor weapons') for weapon, name in DONOR_NAMES.items())
    return [(weapon, name, kind, {n: weapon in have[g] for g, n in chars})
            for weapon, name, kind in entries]


def add(save, weapon_ids, group_indexes=None):
    """Add weapons to characters (default: both). Skips weapons a character already owns. Stages the inventory block
    once; returns the number of weapons added."""
    obj = save.block(BLOCK); gs = groups(obj); used = _all_guids(obj)
    chars = dict(characters(save))
    targets = list(chars) if group_indexes is None else list(group_indexes)
    if not targets or any(g not in chars for g in targets): raise ValueError('Character not found in this save')
    ids = [w & 0xffffffff for w in weapon_ids]
    if any(w not in BY_ID and w not in DONOR_NAMES for w in ids): raise ValueError('Not a weapon the editor can add')
    added = 0
    for g in targets:
        group = gs[g]
        t = group[WEAPON_TABLE]
        if set(k for k in t if isinstance(t[k], (dict, list))) != set(BASE + EXTRA_KEYS):
            raise ValueError('Unexpected weapon table layout; nothing added')
        have = {r.item & 0xffffffff for r in records(obj) if r.group == g and r.section == WEAPON_TABLE and (r.secondary & 0xffffffff) == OWNED_SLOT}
        wc = [r for r in records(obj) if r.group == g and r.section == MAIN_TABLE and (r.item & 0xffffffff) == WEAPON_CONTAINER]
        if len(wc) != 1: raise ValueError('Weapon container not found; nothing added')
        owner = group[OWNER]
        for w in ids:
            if w in have: continue
            node = donor_recipe(w, group) if w in DONOR_NAMES else recipe(w, owner)
            insert_group(group, wc[0].uid, [node], used); have.add(w); added += 1
            lst = group.get(OWNED_LIST)
            if isinstance(lst, list):
                vals = {int(x['$data'], 16) for x in lst}
                if w not in vals:
                    vals.add(w); lst[:] = [{'$data': f'0x{v:08x}'} for v in sorted(vals)]
    if added: save.stage(BLOCK, obj)
    return added


# --- named variants ("kits", v0.33) -------------------------------------------------------------------------------
# A variant such as "San4San K17" is unlocked by one childless main-table record under the weapon, in the weapon
# template's single empty slot (the attachment container's slot), quantity 1. The game granted San4San K17 to both
# characters between the two sample snapshots exactly that way, without touching the parts. Each weapon has at most
# one variant record flagged True (the selected one); new variants are written False so the current look stays.

def variants(save):
    """[(group, character, weapon uid, weapon id, weapon name, [(kit id, name, unlocked?)])] for owned weapons."""
    obj = save.block(BLOCK); gs = groups(obj); recs = list(records(obj)); chars = dict(characters(save)); out = []
    under = {}
    for r in recs:
        ps = _data_parents(gs, r.group)
        if r.section == MAIN_TABLE and 0 <= r.container < len(ps): under.setdefault((r.group, ps[r.container]), set()).add(r.item & 0xffffffff)
    names = {**{w[0]: w[1] for w in WEAPONS}, **DONOR_NAMES}
    for r in recs:
        w = r.item & 0xffffffff
        if r.group in chars and r.section == WEAPON_TABLE and (r.secondary & 0xffffffff) == OWNED_SLOT and w in KITS:
            have = under.get((r.group, r.uid), set())
            out.append((r.group, chars[r.group], r.uid, w, names.get(w) or KITS[w][1][0][1].rsplit(' ', 1)[-1],
                        [(k, n, k in have) for k, n in KITS[w][1]]))
    return sorted(out, key=lambda x: (x[1], x[4]))


def _data_parents(gs, g):
    from money import PARENTS, _data
    return _data(gs[g][PARENTS])


def unlock_variants(save, targets=None):
    """Unlock every named variant of the given owned weapons [(group, weapon uid)] (default: all). Returns the count."""
    obj = save.block(BLOCK); gs = groups(obj); used = _all_guids(obj); n = 0
    rows = variants(save)
    if targets is not None:
        want = set(targets); rows = [v for v in rows if (v[0], v[2]) in want]
        if len(rows) != len(want): raise ValueError('Weapon not found; refresh the weapon list')
    for g, _, uid, w, _, ks in rows:
        slot = KITS[w][0]
        new = [{'table': MAIN_TABLE, 'item': k, 'slot': slot, 'qty': 1, 'flag': False} for k, _, have in ks if not have]
        if new: insert_group(gs[g], uid, new, used); n += len(new)
    if n: save.stage(BLOCK, obj)
    return n


def sync_shared_unlocks(save):
    """Enable observed shared flags for weapons and variants present in inventory."""
    from discoveries import mark_weapon_ids

    identifiers = {identifier for group, _ in characters(save) for identifier in owned(save, group)}
    identifiers.update(identifier for *_, kits in variants(save) for identifier, _, have in kits if have)
    return mark_weapon_ids(save, identifiers)
