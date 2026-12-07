"""v0.65 (EXPERIMENTAL): vehicle spaces, named presets, and shareable vehicle codes.

- A vehicle's preset (special version, e.g. "Firebug Dominator") is the hash in column CBA9E511; the name comes from
  vehicle_presets_data (Neon Tide / SixStarMods list, joaat-verified). Column 851442D9 is the stock configuration.
- Space = the vehicle row's slot id (slotid_vehicle_N). Game-written saves only use spaces 0, 1, 2 and 13, reuse a
  space inside one storage (most cars sit in space 0), and give spaces no names; set_space() only changes the slot id.
- share_code() packs one vehicle (model, every column except identity/parent, and its customisation payload) into a
  text code. insert_code() adds it as a NEW vehicle: new inventory row via inventory_tree.insert (all columns kept
  parallel), new payload record with a fresh id and CRC-32. A preset cannot be built from its id alone (its look
  lives in the payload), which is why the code carries the payload. Untested on a console; Neon Tide reports cars it
  added could not be modded or refuelled.
"""
import base64, json, random, re, zlib
from jsav import joaat
import inventory_tree, vehicles
from inventory import BLOCK, groups
from vehicle_presets_data import PRESETS

NAMED_PRESET = '$0xcba9e511'
STOCK_CONFIG = '$0x851442d9'
UNIQUE_ID = '$0x6a775761'
COL_GUID, COL_PARENT, COL_ITEM, COL_SLOT, COL_QTY, COL_FLAG = (
    '$0xb4bfeab1', '$0xc5730137', '$0xbe8e255c', '$0x12ae4287', '$0xe3fead7a', '$0x63b44f39')
PREFIX = 'VICECAR1:'
MAX_SPACE = 39
SPACES = (0, 1, 2, 13)   # v0.65: the only spaces game-written saves use (34 snapshots); the game gives them no names
VEHICLE_LIMIT = 40   # the phone lists at most 40 vehicles (Neon Tide)


def preset_name(h):
    row = PRESETS.get((h or 0) & 0xffffffff)
    return row[2] if row else None


SPACE_BY_HASH = {joaat(f'slotid_vehicle_{n}'): n for n in range(MAX_SPACE + 1)}


def space_number(slot_name):
    m = re.fullmatch(r'slotid_vehicle_(\d+)', slot_name or '')
    if m: return int(m.group(1))
    m = re.match(r'([0-9A-Fa-f]{8})\b', slot_name or '')
    return SPACE_BY_HASH.get(int(m.group(1), 16)) if m else None


def _table(save, group):
    obj = save.block(BLOCK)
    t = groups(obj)[group].get(vehicles.VEHICLE_TABLE)
    if not t: raise ValueError('This inventory group has no vehicle table')
    return obj, t


def _col(t, key):
    v = t[key]
    return v['$data'] if isinstance(v, dict) else v


def _row(t, uid):
    guids = _col(t, COL_GUID)
    if uid not in guids: raise ValueError('Vehicle not found; refresh the list')
    return guids.index(uid)


def details(save):
    """vehicles.vehicles() rows plus 'preset_name', 'named_preset', 'space'."""
    out = []
    obj = save.block(BLOCK); gs = groups(obj)
    for v in vehicles.vehicles(save):
        t = gs[v['group']].get(vehicles.VEHICLE_TABLE)
        i = _col(t, COL_GUID).index(v['uid'])
        named = _col(t, NAMED_PRESET)[i] & 0xffffffff if NAMED_PRESET in t else 0
        out.append(dict(v, named_preset=f'{named:08X}' if named else None, preset_name=preset_name(named),
                        space=space_number(v['slot'])))
    return out


def set_space(save, group, uid, n):
    """EXPERIMENTAL: move a vehicle to space n (slotid_vehicle_n) in the same storage."""
    if n not in SPACES: raise ValueError(f'Use a space the game uses: {", ".join(map(str, SPACES))}')
    obj, t = _table(save, group); i = _row(t, uid)
    col = _col(t, COL_SLOT); new = joaat(f'slotid_vehicle_{n}')
    old = col[i]
    if old & 0xffffffff == new: return False
    col[i] = new - 2**32 if old < 0 and new > 2**31 - 1 else (new if new <= 2**31 - 1 else new - 2**32)
    save.stage(BLOCK, obj)
    return True


def share_code(save, group, uid):
    """Text code for one vehicle (model, columns, customisation payload)."""
    obj, t = _table(save, group); i = _row(t, uid)
    cols = {k: _col(t, k)[i] for k in t if k not in (COL_GUID, COL_PARENT) and isinstance(t[k], (dict, list))}
    ref = cols.get(vehicles.PAYLOAD_REF, 0) & 0xffffffff
    payload = None
    if ref:
        rows = [r for r in vehicles._rows(save.block(vehicles.PAYLOAD_BLOCK)) if r[vehicles.P_ID] & 0xffffffff == ref]
        if len(rows) != 1: raise ValueError('Vehicle customisation not found')
        payload = bytes(rows[0][vehicles.P_DATA]['$data']).hex()
    return _encode({'v': 1, 'cols': cols, 'payload': payload})


def read_code(code):
    """Decode and check a vehicle code. Returns the document; raises ValueError on anything unexpected."""
    code = (code or '').strip()
    if not code.startswith(PREFIX): raise ValueError('Not a Vice vehicle code (it should start with VICECAR1:)')
    body = code[len(PREFIX):]
    try:
        doc = json.loads(zlib.decompress(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)), bufsize=65536))
    except Exception as e:
        raise ValueError(f'The vehicle code is damaged ({type(e).__name__})')
    if not isinstance(doc, dict) or doc.get('v') != 1 or not isinstance(doc.get('cols'), dict): raise ValueError('Unsupported vehicle code')
    cols = doc['cols']
    if any(not re.fullmatch(r'\$0x[0-9a-f]{8}', k) for k in cols) or COL_ITEM not in cols or COL_SLOT not in cols:
        raise ValueError('Vehicle code is missing its model or space')
    for k, v in cols.items():
        if not (type(v) is bool or (type(v) is int and -(2**63) <= v < 2**64)): raise ValueError('Vehicle code holds an invalid value')
    p = doc.get('payload')
    if p is not None and (not isinstance(p, str) or not re.fullmatch(r'(?:[0-9a-f]{2}){1,65536}', p)): raise ValueError('Vehicle code payload is invalid')
    return doc


def describe_code(code):
    doc = read_code(code); c = doc['cols']
    name = vehicles.model_name(c[COL_ITEM]); preset = preset_name(c.get(NAMED_PRESET, 0))
    return f'{name}' + (f' · {preset}' if preset else '') + (' · with customisation' if doc.get('payload') else ' · stock')


def storages(save):
    """[(group, parent guid, label)] where vehicles already sit (insert targets)."""
    seen = {}
    obj = save.block(BLOCK); gs = groups(obj)
    for v in vehicles.vehicles(save):
        t = gs[v['group']][vehicles.VEHICLE_TABLE]; i = _col(t, COL_GUID).index(v['uid'])
        parents = _col(gs[v['group']], '$0xd558e4da')
        parent = parents[_col(t, COL_PARENT)[i]]
        seen.setdefault((v['group'], parent), v['storage'])
    return [(g, p, label) for (g, p), label in seen.items()]


# v0.90: aircraft and boats don't spawn from a car garage (Save Garage notes); in our saves the game parks aircraft only
# in vehicle_storage_exclusive (5 of 5), never in garage_0x or personal storage. Such a code goes only into a storage
# that already holds a vehicle of the same class.
SPECIAL_CLASSES = ('PROG_VEHICLES_AIRCRAFT', 'PROG_VEHICLES_WATERCRAFT')


def _model_class(item):
    return next((c for h, _, c, _ in vehicles.all_models() if h == item & 0xffffffff), None)


def _check_storage(save, doc, group, parent_guid):
    cls = _model_class(doc['cols'][COL_ITEM])
    if cls not in SPECIAL_CLASSES: return
    for v in vehicles.vehicles(save):
        if v['group'] != group or _model_class(int(v['model'], 16)) != cls: continue
        t = groups(save.block(BLOCK))[group][vehicles.VEHICLE_TABLE]; i = _col(t, COL_GUID).index(v['uid'])
        if _col(groups(save.block(BLOCK))[group], '$0xd558e4da')[_col(t, COL_PARENT)[i]] == parent_guid: return
    kind = 'an aircraft' if cls.endswith('AIRCRAFT') else 'a boat'
    raise ValueError(f"This code holds {kind}, which doesn't spawn from a car garage. Pick a storage that already holds {kind}.")


def _encode(doc):
    raw = zlib.compress(json.dumps(doc, separators=(',', ':')).encode(), 9)
    return PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip('=')


def call_in(save, group, uid, raw):
    """v1.48, Save Garage's PS5-tested shape: add a NEW vehicle beside a road car parked in a garage, with that car's model
    (the phone app lists and delivers it under the car's name) and the donor's record, an aircraft's or military
    vehicle's own build, which is what comes when it is called. No preset (the aircraft's own is not known: 0, as the
    game writes for none); no parts rows. The car itself is left as it is. Returns a description."""
    raw = bytes(raw); b = vehicles.record_model(raw)
    if not b or not (b[2] in vehicles.CALLABLE or b[0] in vehicles.WARN): raise ValueError('That record is not an aircraft or military vehicle')
    v = next((x for x in vehicles.vehicles(save) if x['group'] == group and x['uid'] == uid), None)
    if v is None: raise ValueError('Vehicle not found; refresh the vehicle list')
    if int(v['model'], 16) not in {m for m, _, _ in vehicles.swap_models(True)}:
        raise ValueError('Pick a car, bike or van: the phone app delivers road vehicles')
    if 'garage_' not in v['storage'] or 'vehicle_storage_' in v['storage']:
        raise ValueError('Pick a car parked in one of your garages (Move to garage first if it is a personal or edition car, or out on the street)')
    vehicles.parse(raw, zlib.crc32(raw))
    obj = save.block(BLOCK); gs = groups(obj); t = gs[group][vehicles.VEHICLE_TABLE]; i = _row(t, uid)
    parent = _col(gs[group], '$0xd558e4da')[_col(t, COL_PARENT)[i]]
    used = {space_number(x['slot']) for x in vehicles.vehicles(save)
            if x['group'] == group and _col(gs[group], '$0xd558e4da')[_col(t, COL_PARENT)[_row(t, x['uid'])]] == parent}
    free = [n for n in SPACES if n not in used]
    if not free: raise ValueError('That garage has no free space (the game uses spaces 0, 1, 2 and 13); move a car out first')
    doc = read_code(share_code(save, group, uid))
    doc['payload'] = raw.hex()
    for k in (STOCK_CONFIG, NAMED_PRESET):
        if k in doc['cols']: doc['cols'][k] = 0
    insert_code(save, _encode(doc), group, parent, free[0])
    return f"Added a {v['model_name']} that calls in a {b[1]} (space {free[0]} of {friendly(v['storage'])})"


def friendly(storage):
    return storage.split(' ', 1)[-1]


def insert_code(save, code, group, parent_guid, space=0):
    """Add the vehicle in `code` as a new vehicle under parent_guid (a storage that holds vehicles)."""
    doc = read_code(code)
    _check_storage(save, doc, group, parent_guid)
    if len(vehicles.vehicles(save)) >= VEHICLE_LIMIT: raise ValueError(f'This save already has {VEHICLE_LIMIT} vehicles (the phone limit)')
    if space not in SPACES: raise ValueError(f'Use a space the game uses: {", ".join(map(str, SPACES))}')
    obj = save.block(BLOCK); g = groups(obj)[group]; t = g.get(vehicles.VEHICLE_TABLE)
    if not t: raise ValueError('No vehicle table in that inventory group')
    cols = dict(doc['cols'])
    have = {k for k in t if isinstance(t[k], (dict, list))} - {COL_GUID, COL_PARENT}
    if set(cols) != have: raise ValueError('This vehicle code comes from a different save layout')
    pobj = save.block(vehicles.PAYLOAD_BLOCK); prow = None
    if doc.get('payload'):
        data = bytes.fromhex(doc['payload'])
        used = {r[vehicles.P_ID] & 0xffffffff for r in vehicles._rows(pobj)} | {x & 0xffffffff for x in _col(t, vehicles.PAYLOAD_REF)}
        rng = random.SystemRandom(); new_id = 0
        while not new_id or new_id in used: new_id = rng.randrange(1, 2**32)
        sections = vehicles.parse(data, zlib.crc32(data))['sections']
        plate = sections.get(vehicles.PLATE_TAG)
        if plate and plate['length'] == 8:
            offset = plate['offset']
            data = data[:offset] + vehicles.plate_bytes('NEW1') + data[offset + 8:]
            data = vehicles.drop_plate_words(data)[0]   # v1.48: else the game shows the part's fixed plate
        crc = zlib.crc32(data)
        prow = {vehicles.P_ID: new_id - 2**32 if new_id > 2**31 - 1 else new_id, '$0x68c27e33': 1,
                vehicles.P_CRC: crc, vehicles.P_DATA: {'$content': 'char_array', '$data': list(data)}}
        cols[vehicles.PAYLOAD_REF] = prow[vehicles.P_ID]
    else:
        cols[vehicles.PAYLOAD_REF] = 0
    if UNIQUE_ID in cols:
        taken = {x & 0xffffffff for x in _col(t, UNIQUE_ID)}; u = 0
        while not u or u in taken: u = random.SystemRandom().randrange(1, 2**31)
        cols[UNIQUE_ID] = u
    slot = joaat(f'slotid_vehicle_{space}')
    node = {'table': vehicles.VEHICLE_TABLE, 'item': cols.pop(COL_ITEM), 'slot': slot,
            'qty': cols.pop(COL_QTY, 1), 'flag': bool(cols.pop(COL_FLAG, False)), 'extra': {}}
    cols.pop(COL_SLOT, None)
    node['extra'] = cols
    inventory_tree.insert(obj, group, parent_guid, [node])
    before = dict(save.edits)
    try:
        if prow is not None:
            vehicles._rows(pobj).append(prow); save.stage(vehicles.PAYLOAD_BLOCK, pobj)
        save.stage(BLOCK, obj)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return describe_code(code)
