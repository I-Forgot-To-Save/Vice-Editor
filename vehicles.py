"""Vehicles: inventory vehicle rows (sub-table 0x6EBBCCB1) linked to embedded customisation payloads
(block 0x7E56D644) whose section 7 holds the 8-character licence plate.

Evidence (both snapshots): every payload's section 7 is 8 printable characters in plate format
("NSC 6690", "DQ8  27S"); vehicle column 0xD65B1F97 references payload ids; each payload carries a
CRC-32 of its bytes in 0x5405A4F4. Plate edits rewrite the same 8 bytes and recompute that CRC.
"""
import re, struct, zlib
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
        out[row[P_ID] & 0xffffffff] = {'plate': plate.decode('ascii', 'replace') if plate is not None else None, 'bytes': len(raw),
                                       'sections': sorted(info['sections']), 'built': record_model(raw)}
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
    shared = {}
    for v in result:
        if v['payload']: shared[v['payload']] = shared.get(v['payload'], 0) + 1
    for v in result:
        info = plates.get(int(v['payload'], 16), {}) if v['payload'] else {}
        v['plate_why'] = plate_why(v, info.get('sections'), shared.get(v['payload'], 0) > 1)
        b = info.get('built')   # v1.48: a road car whose record is another class's build comes as that vehicle when called
        v['calls_in'] = b[1] if b and b[2] in CALLABLE and b[0] != int(v['model'], 16) else None
    return result


# v1.48 phone call (Save Garage 1.53, PS5 tests by a community tester): a new garage car whose inventory model is a
# road car, so the phone app lists and delivers it under that name, but whose record (the customisation payload) is an
# aircraft's or military vehicle's own build; called outside in an open area, that vehicle comes. Tested: helicopters,
# planes, military vehicles and tanks. Opening the garage door where it is parked can make it clip and explode.
# The edit itself is vehicle_share.call_in.
CALLABLE = ('PROG_VEHICLES_AIRCRAFT', 'PROG_VEHICLES_SERVICE_MILITARY')
MODEL_AT = 20   # the record header's model hash: joaat(internal name), e.g. banshee c1e908d2


def record_model(raw):
    """(model id, name, class) of the vehicle a record was built for, or None if the hash is unknown."""
    if len(raw) < MODEL_AT + 4: return None
    h = struct.unpack_from('<I', raw, MODEL_AT)[0]
    global _BUILT
    if _BUILT is None: _BUILT = {joaat(n): (m, t, c) for m, t, c, n in all_models()}
    return _BUILT.get(h)


_BUILT = None


def call_donors(saves):
    """Records the game wrote for an aircraft or military vehicle (or a WARN model) in the given {name: Save} snapshots:
    [{'label', 'raw', 'model', 'name', 'source'}], one per distinct record."""
    out, seen = [], set()
    for sname, s in saves.items():
        try: rows = _rows(s.block(PAYLOAD_BLOCK))
        except (KeyError, TypeError, ValueError): continue
        for row in rows:
            raw = bytes(row[P_DATA]['$data']); b = record_model(raw)
            if not b or not (b[2] in CALLABLE or b[0] in WARN) or raw in seen: continue
            try: parse(raw, row[P_CRC] & 0xffffffff)
            except ValueError: continue
            seen.add(raw)
            out.append({'label': b[1] + (f' ({WARN[b[0]]})' if b[0] in WARN else ''), 'raw': raw, 'model': b[0], 'name': b[1], 'source': sname})
    return sorted(out, key=lambda d: d['label'].lower())


PLACEHOLDER = 'BOB  RU'
PLATE_WHY = {   # v1.45: why the game would ignore a plate edit (Save Garage's PS5 test, title update 930.087.001)
    'no_record': 'This car has no plate record yet; the game makes one the first time it spawns.',
    'storage': 'Personal and edition cars keep the plate the game gives them; park the car in a garage first.',
    'street_record': 'The game is not keeping this car in a garage spot, so it swaps the plate back on the next save. '
                     'Park it in a garage, save in the game, then edit that save.',
    'placeholder': "This car still has the game's stand-in plate (BOB RU); park it in a garage in the game until it "
                   'gets a real plate, then edit that save.',
    'shared': 'Two cars share this plate record, so a change would hit both; left alone.',
}


def plate_why(v, sections, shared=False):
    """None when a plate edit sticks in the game, else a PLATE_WHY key. Sticks only for a car in a garage spot
    whose record is in garage form (the plate section alone) and holds a real plate (Save Garage, PS5 test)."""
    if not v.get('payload') or v.get('plate') is None: return 'no_record'
    if 'vehicle_storage_' in (v.get('storage') or ''): return 'storage'
    if sections is not None and list(sections) != [PLATE_TAG]: return 'street_record'
    if (v.get('plate') or '').rstrip() == PLACEHOLDER: return 'placeholder'
    if shared: return 'shared'
    return None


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


WORDS_AT = 26   # v1.48: tag 1 = the record's part words: (tag 1, size 4 + 4 x count, flag 0, count, words...)


def plate_words(raw):
    """The plate_text parts a record's word list holds (the game shows their fixed plate over the plate section)."""
    from vehicle_plate_words_data import PLATE_WORDS
    tag, size, _flag, count = struct.unpack_from('<4I', raw, WORDS_AT)
    if tag != 1 or size != 4 + 4 * count: return []
    return [w for w in struct.unpack_from(f'<{count}I', raw, WORDS_AT + 16) if w in PLATE_WORDS]


def drop_plate_words(raw):
    """(record bytes without its plate_text parts, how many went). Fixes the record length, the tag-1 size and the
    word count; the caller works out the CRC-32 again. Save Garage PS5 Pro test (6 Dec 2026): with the part gone the
    game showed the written plate and kept it in its own re-save."""
    raw = bytes(raw)
    if not plate_words(raw): return raw, 0
    from vehicle_plate_words_data import PLATE_WORDS
    _tag, size, _flag, count = struct.unpack_from('<4I', raw, WORDS_AT)
    words = struct.unpack_from(f'<{count}I', raw, WORDS_AT + 16)
    keep = [w for w in words if w not in PLATE_WORDS]
    end = WORDS_AT + 16 + 4 * count
    out = bytearray(raw[:WORDS_AT] + struct.pack(f'<4I{len(keep)}I', 1, 4 + 4 * len(keep), _flag, len(keep), *keep) + raw[end:])
    struct.pack_into('<I', out, 0, len(out))
    return bytes(out), count - len(keep)


def set_plate(save, payload_id, text):
    new = plate_bytes(text)
    obj = save.block(PAYLOAD_BLOCK)
    rows = [r for r in _rows(obj) if r[P_ID] & 0xffffffff == payload_id]
    if len(rows) != 1: raise ValueError('Vehicle payload not found')
    row = rows[0]; raw = bytearray(row[P_DATA]['$data'])
    sec = parse(bytes(raw), row[P_CRC])['sections'].get(PLATE_TAG)
    if not sec or sec['length'] != 8: raise ValueError('Payload has no 8-byte plate section')
    raw[sec['offset']:sec['offset'] + 8] = new
    raw, dropped = drop_plate_words(raw)   # v1.48: a plate_text part would show its own plate instead
    raw = bytearray(raw)
    crc = zlib.crc32(bytes(raw))
    old_crc = row[P_CRC]
    row[P_CRC] = crc - 2**32 if old_crc < 0 and crc > 2**31 - 1 else crc
    row[P_DATA]['$data'] = list(raw)
    parse(bytes(raw), crc)
    save.stage(PAYLOAD_BLOCK, obj)
    return f'Plate {payload_id:08X} set to "{new.decode()}"' + (' (its fixed plate part taken out)' if dropped else '')


ROAD = ('PROG_VEHICLES_CARS', 'PROG_VEHICLES_BIKES', 'PROG_VEHICLES_VANS')


def swap_models(road_only=False):
    """[(model id, English name, class)] for the garage swap: every vehicle class in the game's lists (v0.40: tanks,
    jets, helicopters, boats, service vehicles too). road_only keeps the v0.28 cars/bikes/vans list."""
    if road_only:
        from catalog_data import VEHICLE_MODELS   # the v0.28 list (same models as the road classes below)
        return list(VEHICLE_MODELS)
    return [(m, n, c) for m, n, c, _ in all_models()]


def all_models():
    """Every vehicle (model id, name, class, internal name): the discoverable list plus v1.48's extras (wheelchair...)."""
    from vehicle_models_data import ALL_VEHICLE_MODELS
    from vehicle_models_extra_data import EXTRA_VEHICLE_MODELS
    return ALL_VEHICLE_MODELS + EXTRA_VEHICLE_MODELS


# v1.48: shown beside the model wherever it is offered. A wheelchair called with the phone crashed a player's game
# (Save Garage, Discord 7 Dec 2026).
WARN = {0x75ADB811: 'might crash game'}


def model_picker_entries(models):
    """Display searchable names, internal identifiers, and exact save hashes."""
    tokens = {ident: token for ident, _, _, token in all_models()}
    entries = []
    for index, (ident, name, category) in enumerate(models):
        group = category.removeprefix('PROG_VEHICLES_').replace('_', ' ').title()
        parts = [name + (f' ({WARN[ident]})' if ident in WARN else '')]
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
    cls = next((c for m, _, c in swap_models() if m == model), None)
    if cls in ('PROG_VEHICLES_AIRCRAFT', 'PROG_VEHICLES_WATERCRAFT'):
        # v1.45: aircraft and boats are not delivered from a car garage (Save Garage / Neon Tide, PS5); only allow the
        # swap where the game already keeps one of that class (same rule as vehicle_share._check_storage for inserts)
        here = next((v for v in vehicles(save) if v['group'] == group and v['uid'] == uid), None)
        same = [v for v in vehicles(save) if here and v['uid'] != uid and v['group'] == group and v['storage'] == here['storage']
                and next((c for m, _, c in swap_models() if m == int(v['model'], 16)), None) == cls]
        if not same:
            kind = 'an aircraft' if cls.endswith('AIRCRAFT') else 'a boat'
            raise ValueError(f"The game doesn't deliver {kind} from this storage (it only keeps them where it already parks one). "
                             'Pick a car, bike or van, or a vehicle stored where your aircraft or boats are.')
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
