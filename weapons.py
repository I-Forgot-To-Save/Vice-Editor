"""Weapon parts (v0.30, experimental): swap a weapon's barrel, muzzle, stock, finish and so on for another part the
game lists as valid for that weapon.

Model (both sample snapshots; RESEARCH.md v0.30):
  weapon record (sub-table C500DDF4, weaponspec_<class>_<model>_<variant>)
  -> attachment container (main table; the item named by the weapon definition's B5FBECAB field)
  -> one record per attachment slot; its item is a part id from the game's weapon metadata.
Every attachment record in the samples has a part definition, and slot <-> part category is one-to-one, so a part
may be replaced by another part of the same category. Options: parts the weapon definition lists as compatible
(or any part of a global category such as Finish) that have an English name. Only the item id of the existing
record changes; nothing is inserted or removed.
"""
from inventory import BLOCK, MAIN_TABLE, groups, records
from money import PARENTS, OWNER, LIKELY_CHARACTER, _data
from weapon_parts_data import CATEGORIES, GLOBAL, PARTS, WEAPON_PARTS
from names import text as game_text, name as id_name

WEAPON_TABLE = '$0xc500ddf4'


def _internal_label(item):
    """v0.65: readable label from the part's internal name (weaponmod_smg_heavy_hguard_regular_01 ->
    'Hguard regular 01 (no in-game name)'), or None."""
    n = id_name(item) or ''
    if not n.startswith('weaponmod_'): return None
    words = n[len('weaponmod_'):].split('_')
    words = words[2:] if len(words) > 3 else words   # drop the weapon class + model ("smg_heavy")
    return ' '.join(words).capitalize() + ' (no in-game name)'


def part_name(item):
    item &= 0xffffffff
    p = PARTS.get(item)
    return (p[1] if p else '') or game_text(item, '') or _internal_label(item) or f'Part {item:08X} (no name)'


def options(container, part, include_unnamed=True):
    """[(part id, name)] that may replace `part` in an attachment container, current part excluded.
    v0.65: compatible parts without an English name are offered too (labelled from their internal name or id),
    after the named ones."""
    container &= 0xffffffff; part &= 0xffffffff
    if container not in WEAPON_PARTS or part not in PARTS: return []
    cat = PARTS[part][0]
    pool = (k for k, (c, _) in PARTS.items() if c == cat) if cat in GLOBAL else WEAPON_PARTS[container]
    out = [(k, PARTS[k][1] or part_name(k)) for k in pool
           if k != part and PARTS[k][0] == cat and (PARTS[k][1] or include_unnamed)]
    return sorted(out, key=lambda x: (not PARTS[x[0]][1], x[1].lower(), x[0]))


def character(owner):
    return LIKELY_CHARACTER.get((owner & 0xffffffff) - 0xC0000001, f'Owner {owner & 0xffffffff:08X}')


def loadouts(save):
    """Weapons that carry an attachment container: [{group, uid, weapon, weapon_name, character, container,
    container_uid, parts: [{uid, item, slot, category, label, name, options}]}]."""
    obj = save.block(BLOCK); gs = groups(obj); recs = list(records(obj)); kids = {}
    for r in recs:
        ps = _data(gs[r.group][PARENTS])
        if 0 <= r.container < len(ps): kids.setdefault((r.group, ps[r.container]), []).append(r)
    out = []
    for w in recs:
        if w.section != WEAPON_TABLE: continue
        for c in kids.get((w.group, w.uid), []):
            if c.section != MAIN_TABLE or (c.item & 0xffffffff) not in WEAPON_PARTS: continue
            parts = []; inside = kids.get((c.group, c.uid), []); fitted = {p.item & 0xffffffff for p in inside}
            for p in inside:
                item = p.item & 0xffffffff; cat = PARTS.get(item, (None,))[0]
                if p.section != MAIN_TABLE or cat is None: continue
                shared = sum(1 for q in inside if q.secondary == p.secondary) > 1
                opts = [] if shared else [o for o in options(c.item, item) if o[0] not in fitted]
                parts.append({'uid': p.uid, 'item': item, 'slot': p.secondary & 0xffffffff, 'category': cat,
                              'label': CATEGORIES[cat], 'name': part_name(item), 'options': opts,
                              'note': 'Two parts share this slot; left unchanged' if shared else ''})
            if not parts: continue
            parts.sort(key=lambda x: (x['label'], x['name']))
            wi = w.item & 0xffffffff
            out.append({'group': w.group, 'uid': w.uid, 'weapon': wi,
                        'weapon_name': game_text(wi, '') or id_name(wi) or f'{wi:08X}',
                        'character': character(gs[w.group][OWNER]), 'container': c.item & 0xffffffff,
                        'container_uid': c.uid, 'parts': parts})
    return sorted(out, key=lambda x: (x['character'], x['weapon_name'], x['uid']))


def set_part(save, group, uid, part):
    """Replace the part in attachment record (group, uid) with `part` (v0.30, experimental). Returns False when the
    record already holds it."""
    part &= 0xffffffff
    obj = save.block(BLOCK); gs = groups(obj)
    rows = [r for r in records(obj) if r.section == MAIN_TABLE and r.group == group and r.uid == uid]
    if len(rows) != 1: raise ValueError('Part not found; refresh the weapon list')
    r = rows[0]; ps = _data(gs[group][PARENTS])
    parent = [p for p in records(obj) if p.group == group and 0 <= r.container < len(ps) and p.uid == ps[r.container]]
    if len(parent) != 1 or parent[0].section != MAIN_TABLE or (parent[0].item & 0xffffffff) not in WEAPON_PARTS:
        raise ValueError('This record is not a weapon attachment')
    cur = r.item & 0xffffffff
    if cur == part: return False
    if part not in {k for k, _ in options(parent[0].item, cur)}:
        raise ValueError('That part does not fit this slot of this weapon')
    siblings = [q for q in records(obj) if q.group == group and q.section == MAIN_TABLE and q.container == r.container and q.uid != r.uid]
    if any(q.secondary == r.secondary for q in siblings): raise ValueError('Two parts share this slot; it is left unchanged')
    if any((q.item & 0xffffffff) == part for q in siblings): raise ValueError('This weapon already has that part')
    col = gs[group][MAIN_TABLE]['$0xbe8e255c']['$data']
    col[r.index] = part if col[r.index] >= 0 else part - 2**32 if part >= 2**31 else part
    save.stage(BLOCK, obj)
    return True
