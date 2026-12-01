"""Vehicle modifications (v0.31, experimental): swap a stored vehicle's spoiler, rims, paint, seats and so on for
another option from the same list in the game's vehicle data.

Model (both sample snapshots; RESEARCH.md v0.31): a vehicle record (sub-table 6EBBCCB1) holds its parts directly
as main-table records, one per slot. The game's vehicle metadata groups part ids into option lists ("kits"), each
with an English mod type. A fitted part is replaced only by another part of the kit it belongs to: the vehicle
already accepts that kit. Options have no English names in the game's text (except a few colours), so they are
shown as "<mod type> <n> of <count>" in the game's list order. Only the item id of the existing record changes.
Restoration items, the trunk and parts outside any kit are not touched.
"""
from inventory import BLOCK, MAIN_TABLE, groups, records
from inventory_tree import insert
from money import COL_FLAG, PARENTS, _data
from vehicle_parts_data import MOD_TYPES, KITS, AMBIGUOUS
from names import text as game_text

VEHICLE_TABLE = '$0x6ebbccb1'
_KIT_OF = {p: k for k, (_, ps) in enumerate(KITS) for p in ps if p not in AMBIGUOUS}


def option_name(part):
    """'Black', or 'Spoiler 3 of 7' (position in the game's list)."""
    part &= 0xffffffff
    k = _KIT_OF.get(part)
    if k is None: return game_text(part, '') or f'Part {part:08X}'
    label, ps = KITS[k]
    return game_text(part, '') or f'{MOD_TYPES[label]} {ps.index(part) + 1} of {len(ps)}'


def options(part):
    """[(part id, display name)] that may replace `part`, current part excluded, in the game's list order."""
    k = _KIT_OF.get(part & 0xffffffff)
    if k is None: return []
    return [(p, option_name(p)) for p in KITS[k][1] if p != part & 0xffffffff and p not in AMBIGUOUS]


def mods(save, group, uid):
    """Kit parts fitted to vehicle (group, uid): [{uid, item, slot, type, name, options}], sorted by type."""
    obj = save.block(BLOCK); gs = groups(obj); ps = _data(gs[group][PARENTS])
    if uid not in ps: return []
    pi = ps.index(uid)
    kids = [r for r in records(obj) if r.group == group and r.section == MAIN_TABLE and r.container == pi]
    fitted = {r.item & 0xffffffff for r in kids}; out = []
    for r in kids:
        item = r.item & 0xffffffff
        if item not in _KIT_OF: continue
        shared = sum(1 for q in kids if q.secondary == r.secondary) > 1
        out.append({'uid': r.uid, 'item': item, 'slot': r.secondary & 0xffffffff, 'type': MOD_TYPES[KITS[_KIT_OF[item]][0]],
                    'name': option_name(item), 'options': [] if shared else [o for o in options(item) if o[0] not in fitted],
                    'note': 'Two parts share this slot; left unchanged' if shared else ''})
    return sorted(out, key=lambda x: (x['type'], x['name']))


def set_mod(save, group, vehicle_uid, part_uid, part):
    """Replace the part in record (group, part_uid) under vehicle `vehicle_uid` with `part`. False if already fitted."""
    part &= 0xffffffff
    obj = save.block(BLOCK); gs = groups(obj); ps = _data(gs[group][PARENTS])
    vehicles = [r for r in records(obj) if r.group == group and r.section == VEHICLE_TABLE and r.uid == vehicle_uid]
    if len(vehicles) != 1 or vehicle_uid not in ps: raise ValueError('Vehicle not found; refresh the vehicle list')
    pi = ps.index(vehicle_uid)
    kids = [r for r in records(obj) if r.group == group and r.section == MAIN_TABLE and r.container == pi]
    rows = [r for r in kids if r.uid == part_uid]
    if len(rows) != 1: raise ValueError('That part is not on this vehicle; refresh the vehicle list')
    r = rows[0]; cur = r.item & 0xffffffff
    if cur == part: return False
    if part not in {p for p, _ in options(cur)}: raise ValueError('That option is not in the same list as the fitted part')
    if any(q.secondary == r.secondary and q.uid != r.uid for q in kids): raise ValueError('Two parts share this slot; it is left unchanged')
    if any((q.item & 0xffffffff) == part for q in kids): raise ValueError('This vehicle already has that part')
    col = gs[group][MAIN_TABLE]['$0xbe8e255c']['$data']
    col[r.index] = part if col[r.index] >= 0 else part - 2**32 if part >= 2**31 else part
    save.stage(BLOCK, obj)
    return True


def _missing_templates(obj, group, vehicle_uid):
    """Use leaves in matching model records as evidence for otherwise empty slots."""
    gs = groups(obj)
    rows = list(records(obj))
    vehicle = next((r for r in rows if r.group == group and r.uid == vehicle_uid and r.section == VEHICLE_TABLE), None)
    if vehicle is None:
        raise ValueError('Vehicle not found; refresh the vehicle list')
    children = {}
    for row in rows:
        parents = _data(gs[row.group][PARENTS])
        if 0 <= row.container < len(parents) and parents[row.container] != row.uid:
            children.setdefault((row.group, parents[row.container]), []).append(row)
    fitted = children.get((group, vehicle_uid), ())
    taken = {r.secondary & 0xffffffff for r in fitted}
    fitted_parts = {r.item & 0xffffffff for r in fitted}
    exemplars = {}
    for peer in rows:
        if peer.section != VEHICLE_TABLE or (peer.group, peer.uid) == (group, vehicle_uid):
            continue
        if (peer.item & 0xffffffff) != (vehicle.item & 0xffffffff):
            continue
        parts = children.get((peer.group, peer.uid), ())
        for row in parts:
            slot, item = row.secondary & 0xffffffff, row.item & 0xffffffff
            if slot in taken or item not in _KIT_OF:
                continue
            if row.section != MAIN_TABLE or children.get((row.group, row.uid)) or row.quantity != 1:
                continue
            if sum((p.secondary & 0xffffffff) == slot for p in parts) != 1:
                continue
            flag = _data(gs[row.group][MAIN_TABLE][COL_FLAG])[row.index]
            exemplars.setdefault(slot, set()).add((_KIT_OF[item], flag))
    out = {}
    for slot, configurations in exemplars.items():
        if len(configurations) != 1:
            continue
        kit, flag = next(iter(configurations))
        category, items = KITS[kit]
        choices = [(p, option_name(p)) for p in items if p not in AMBIGUOUS and p not in fitted_parts]
        if choices:
            out[slot] = (MOD_TYPES[category], choices, flag)
    return out


def missing_mods(save, group, vehicle_uid):
    return [(slot, category, choices) for slot, (category, choices, _) in
            sorted(_missing_templates(save.block(BLOCK), group, vehicle_uid).items())]


def add_mods(save, group, vehicle_uid, selections):
    """Fit one part per evidenced empty slot in a single inventory edit."""
    obj = save.block(BLOCK)
    templates = _missing_templates(obj, group, vehicle_uid)
    nodes = []
    selected = set()
    for slot, part in selections.items():
        if slot not in templates or part not in {p for p, _ in templates[slot][1]} or part in selected:
            raise ValueError('Choose one distinct compatible part for each empty slot')
        selected.add(part)
        nodes.append({'table': MAIN_TABLE, 'item': part, 'slot': slot, 'qty': 1, 'flag': templates[slot][2]})
    if nodes:
        insert(obj, group, vehicle_uid, nodes)
        save.stage(BLOCK, obj)
    return len(nodes)
