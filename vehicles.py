"""Vehicles: inventory vehicle rows (sub-table 0x6EBBCCB1) linked to embedded customisation payloads
(block 0x7E56D644) whose section 7 holds the 8-character licence plate.

Evidence (both snapshots): every payload's section 7 is 8 printable characters in plate format
("NSC 6690", "DQ8  27S"); vehicle column 0xD65B1F97 references payload ids; each payload carries a
CRC-32 of its bytes in 0x5405A4F4. Plate edits rewrite the same 8 bytes and recompute that CRC.
"""
import re, zlib
from binary_research import parse
from jsav import joaat
from inventory import BLOCK, groups, records
from inventory_tree import move_subtree, _store
from unlocks import GARAGES, status
from names import label, name as hash_name, text as game_text
import money

PAYLOAD_BLOCK = 0x7E56D644
VEHICLE_TABLE = '$0x6ebbccb1'
PAYLOAD_REF = '$0xd65b1f97'
PRESET_REF = '$0x851442d9'
P_ID, P_CRC, P_DATA = '$0x1b60404d', '$0x5405a4f4', '$0x08ccb621'
PLATE_TAG = 7
PLATE = re.compile(r'^[A-Z0-9 ]{1,8}$')


def _rows(obj):
    root = '$0x7a47cb05'
    return obj[root]['$0x7e56d644']['$0x74b31be3']


def payloads(save):
    out = {}
    for row in _rows(save.block(PAYLOAD_BLOCK)):
        raw = bytes(row[P_DATA]['$data']); info = parse(raw, row[P_CRC])
        sec = info['sections'].get(PLATE_TAG)
        plate = raw[sec['offset']:sec['offset'] + sec['length']] if sec else None
        out[row[P_ID] & 0xffffffff] = {'plate': plate.decode('ascii', 'replace') if plate is not None else None, 'bytes': len(raw)}
    return out


def vehicles(save):
    obj = save.block(BLOCK); plates = payloads(save); result = []
    by_uid = {(r.group, r.uid): r for r in records(obj)}
    for gi, g in enumerate(groups(obj)):
        t = g.get(VEHICLE_TABLE)
        if not t: continue
        refs = money._data(t.get(PAYLOAD_REF, {}))
        presets = money._data(t.get(PRESET_REF, {}))
        parents = money._data(g[money.PARENTS])
        for r in records(obj):
            if r.group != gi or r.section != VEHICLE_TABLE: continue
            ref = refs[r.index] & 0xffffffff if r.index < len(refs) else 0
            p = by_uid.get((gi, parents[r.container])) if 0 <= r.container < len(parents) else None
            preset = presets[r.index] & 0xffffffff if r.index < len(presets) else 0
            result.append({'preset': f'{preset:08X}' if preset else None, 'group': gi, 'uid': r.uid, 'model': f'{r.item & 0xffffffff:08X}', 'model_name': model_name(r.item),
                           'slot': hash_name(r.secondary, label(r.secondary)), 'storage': label(p.item) if p else '?',
                           'payload': f'{ref:08X}' if ref else None, 'plate': plates.get(ref, {}).get('plate') if ref else None})
    return result


def plate_layout(text):
    """v0.66: lay a short plate out the way the game writes it: 3 characters, 2 blanks (the state emblem covers
    positions 4-5), 3 characters ('EN4  76T'; 704 of 941 plates in the owner's unedited saves). 'ABC123' and
    'ABC 123' -> 'ABC  123'; 'AB CD' -> 'AB   CD '. Anything else (e.g. a full 8-character 'FJY 2859') is kept as typed."""
    t = text.upper()
    parts = t.split()
    if len(parts) == 2 and all(1 <= len(p) <= 3 for p in parts):
        return parts[0].ljust(3) + '  ' + parts[1].ljust(3)
    if len(parts) == 1 and 3 < len(parts[0]) <= 6 and t == parts[0]:
        # v0.87: the last 3 go right of the emblem, so the plate's last position is never blank ('ABCD' -> 'A    BCD')
        return parts[0][:-3].ljust(3) + '  ' + parts[0][-3:]
    return t


def plate_bytes(text):
    text = plate_layout(text)
    if not PLATE.match(text) or not text.strip(): raise ValueError('Plates use 1–8 characters: A–Z, 0–9 and spaces (not only spaces)')
    # v0.87: a plate whose last position is blank is read by the game as no plate: it shows the car's registered one
    # (Save Garage 1.50 notes). So the part after the emblem needs 3 characters.
    if len(text) < 8 or text[7] == ' ':
        raise ValueError('The part after the emblem needs 3 characters (e.g. "AB CDE" or "ABCDEF"), or the game keeps the registered plate')
    return text.encode('ascii')


def set_plate(save, payload_id, text):
    new = plate_bytes(text)
    obj = save.block(PAYLOAD_BLOCK)
    rows = [r for r in _rows(obj) if r[P_ID] & 0xffffffff == payload_id]
    if len(rows) != 1: raise ValueError('Vehicle payload not found')
    row = rows[0]; raw = bytearray(row[P_DATA]['$data'])
    sec = parse(bytes(raw), row[P_CRC])['sections'].get(PLATE_TAG)
    if not sec or sec['length'] != 8: raise ValueError('Payload has no 8-byte plate section')
    raw[sec['offset']:sec['offset'] + 8] = new
    crc = zlib.crc32(bytes(raw))
    old_crc = row[P_CRC]
    row[P_CRC] = crc - 2**32 if old_crc < 0 and crc > 2**31 - 1 else crc
    row[P_DATA]['$data'] = list(raw)
    parse(bytes(raw), crc)
    save.stage(PAYLOAD_BLOCK, obj)
    return f'Plate {payload_id:08X} set to "{new.decode()}"'


ROAD = ('PROG_VEHICLES_CARS', 'PROG_VEHICLES_BIKES', 'PROG_VEHICLES_VANS')


def swap_models(road_only=False):
    """[(model id, English name, class)] for the garage swap: every vehicle class in the game's lists (v0.40: tanks,
    jets, helicopters, boats, service vehicles too). road_only keeps the v0.28 cars/bikes/vans list."""
    if road_only:
        from catalog_data import VEHICLE_MODELS   # the v0.28 list (same models as the road classes below)
        return list(VEHICLE_MODELS)
    from vehicle_models_data import ALL_VEHICLE_MODELS
    return [(m, n, c) for m, n, c, _ in ALL_VEHICLE_MODELS]


def model_picker_entries(models):
    """Display searchable names, internal identifiers, and exact save hashes."""
    from vehicle_models_data import ALL_VEHICLE_MODELS
    tokens = {ident: token for ident, _, _, token in ALL_VEHICLE_MODELS}
    entries = []
    for index, (ident, name, category) in enumerate(models):
        group = category.removeprefix('PROG_VEHICLES_').replace('_', ' ').title()
        parts = [name]
        token = tokens.get(ident)
        if token and token.casefold() != name.casefold():
            parts.append(token)
        parts.extend((f'0x{ident:08X}', group))
        entries.append(('  ·  '.join(parts), index, group))
    return entries


def is_special(model):
    """True for models that are not cars, bikes or vans (military, aircraft, boats, service): riskier in a garage."""
    model &= 0xffffffff
    return any(m == model and not c.startswith(ROAD) for m, _, c in swap_models())


def swap_model(save, group, uid, model):
    """Replace the model of one stored vehicle (v0.28, experimental). Only the inventory item id changes; plate,
    customisation record, storage and slot stay. The game may reset or ignore modifications that do not fit."""
    allowed = {m for m, _, _ in swap_models()}
    model &= 0xffffffff
    if model not in allowed: raise ValueError('Not a vehicle model from the game lists')
    obj = save.block(BLOCK)
    rows = [r for r in records(obj) if r.section == VEHICLE_TABLE and r.group == group and r.uid == uid]
    if len(rows) != 1: raise ValueError('Vehicle not found; refresh the vehicle list')
    r = rows[0]
    if (r.item & 0xffffffff) == model: return False
    col = groups(obj)[group][VEHICLE_TABLE]['$0xbe8e255c']['$data']
    col[r.index] = model if col[r.index] >= 0 else model - 2**32 if model >= 2**31 else model
    save.stage(BLOCK, obj)
    return True


def model_name(item):
    """English name of a vehicle model: the game text for hashes in the samples, else the swap list."""
    item &= 0xffffffff
    t = game_text(item, '')
    if t: return t
    return next((n for m, n, _ in swap_models() if m == item), '')


# v0.38 Scooter Bros (the game's vehicle-management phone app): personal vehicles by where they are.
# Garage column b4ca9f4d holds a property id; names from the name dictionary / game text where known.
GARAGE_NAMES = {0x846AE545: 'Belville Garage', 0x1D2920C4: 'Washington Beach Garage', 0xA5E222D4: 'Crosstown Garage',
                0xD11302F8: 'Salton Garage', 0x4035403B: 'Capri Garage', 0x7223969A: 'Ambrosia Garage (24)',
                0x4B6DC92F: 'Ambrosia Garage (22)', 0x25797657: 'Oceanbeach Garage', 0x3CE76600: 'Starlet Garage'}
DRIVERS = {0xD058819F: 'Lucia', 0x072B3FF4: 'Jason'}
GARAGE_COLUMN = '$0xb4ca9f4d'
GARAGE_CONTAINER = joaat('garage_01')
GARAGE_SLOT = joaat('slotid_vehicle_0')


def garage_name(h):
    h &= 0xffffffff
    if not h: return 'Out in the world'
    if h in GARAGE_NAMES: return GARAGE_NAMES[h]
    import property_grants
    if h in property_grants.GARAGES: return property_grants.GARAGES[h][0]
    n = hash_name(h, '')
    if n and n.startswith('property_'): return n[9:].replace('_', ' ').title()
    return f'Garage {h:08X}'


def scooter_bros(save):
    """[{group, uid, model_name, plate, where, slot, driver}] for every personal vehicle, garages first."""
    obj = save.block(BLOCK); out = []
    by = {(v['group'], v['uid']): v for v in vehicles(save)}
    for gi, g in enumerate(groups(obj)):
        t = g.get(VEHICLE_TABLE)
        if not isinstance(t, dict): continue
        col = lambda k: money._data(t.get(k, {}))
        guids, gar, drv = col(money.COL_GUID), col(GARAGE_COLUMN), col('$0xfb1eff6a')
        for i, u in enumerate(guids):
            v = by.get((gi, u), {})
            out.append({'group': gi, 'uid': u, 'model_name': v.get('model_name') or v.get('model', '?'), 'plate': v.get('plate') or '',
                        'where': garage_name(gar[i] if i < len(gar) else 0), 'slot': v.get('slot', ''),
                        'driver': DRIVERS.get((drv[i] if i < len(drv) else 0) & 0xffffffff, '')})
    return sorted(out, key=lambda r: (r['where'] == 'Out in the world', r['where'], r['model_name']))


def _garage_storage(inventory, owned):
    """Find the garage_01 container two levels below each property record."""
    gs = groups(inventory)
    rs = list(records(inventory))
    children = {}
    for r in rs:
        parents = money._data(gs[r.group][money.PARENTS])
        if 0 <= r.container < len(parents) and parents[r.container] != r.uid:
            children.setdefault((r.group, parents[r.container]), []).append(r)
    storage = {ident: [] for ident in owned}
    for r in rs:
        ident = r.item & 0xffffffff
        if ident not in storage:
            continue
        for branch in children.get((r.group, r.uid), ()):
            for child in children.get((r.group, branch.uid), ()):
                if child.item & 0xffffffff == GARAGE_CONTAINER:
                    storage[ident].append(child)
    return rs, children, storage


def garages(save):
    """List owned garages, even when no vehicle or storage container is present."""
    state = status(save)
    owned = {ident for name in GARAGES if state.get(ident := joaat(name), ('',))[0] == 'unlocked'}
    obj = save.block(BLOCK)
    import property_grants   # v0.69: granted / bought garages from the wider list are move targets too
    owned |= set(property_grants.GARAGES) & property_grants._owned_ids(obj)
    rs, children, storage = _garage_storage(obj, owned)
    gs = groups(obj)
    actual_counts = {ident: 0 for ident in owned}
    for r in rs:
        if r.section != VEHICLE_TABLE:
            continue
        column = money._data(gs[r.group][VEHICLE_TABLE].get(GARAGE_COLUMN, {}))
        if r.index < len(column):
            ident = column[r.index] & 0xffffffff
            if ident in actual_counts:
                actual_counts[ident] += 1
    out = []
    for ident, containers in storage.items():
        container = containers[0] if len(containers) == 1 else None
        parked = children.get((container.group, container.uid), ()) if container else ()
        out.append({'id': ident, 'name': garage_name(ident), 'container': container,
                    'count': actual_counts[ident], 'empty_space': bool(container and not parked and not actual_counts[ident])})
    return sorted(out, key=lambda garage: garage['name'])


def garage_move_sources(save):
    """Vehicle records using the observed garage_01 / slotid_vehicle_0 layout."""
    return {(v['group'], v['uid']) for v in vehicles(save)
            if v['storage'] == label(GARAGE_CONTAINER) and v['slot'] == 'slotid_vehicle_0'}


def move_to_garage(save, group, uid, destination):
    """Move a parked vehicle into an empty, recorded garage container, preserving all its records."""
    target = next((g for g in garages(save) if g['id'] == destination and g['empty_space']), None)
    if not target:
        raise ValueError('Choose an owned garage with a verified empty space')
    parent = target['container']
    if parent.group != group or (group, uid) not in garage_move_sources(save):
        raise ValueError('That vehicle does not use the same garage slot layout')
    obj = save.block(BLOCK)
    inv_group = groups(obj)[group]
    table = inv_group[VEHICLE_TABLE]
    index = money._data(table[money.COL_GUID]).index(uid)
    garage_ids = money._mutable(table[GARAGE_COLUMN])
    if len(garage_ids) != len(money._data(table[money.COL_GUID])):
        raise ValueError('Vehicle garage column has an unexpected length')
    garage_ids[index] = _store(garage_ids, destination)
    move_subtree(inv_group, uid, parent.uid)
    save.stage(BLOCK, obj)
