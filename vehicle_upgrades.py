"""Turbo, transmission and nitrous for stored cars (v0.69).

Model (all game-written saves on disk; research/repairs/upgrade_verify.py): an upgrade is two things that always come
together (893 vehicle records, never one without the other):
1. a main-table row under the vehicle row: item (turbo D543D54B, transmission D82793DF, nitrous
   vehiclemod_nitrous_boost_basic), slot joaat('slotid_vmod_<model>_base_<induction|transmission|boost>') (198/198
   where the model id is known), quantity 1, flag False;
2. the upgrade's word (03B0DBD7, 20D4DD0A, nitrous_boost_basic) in the vehicle payload's tag-1 word list
   (block 7E56D644; payload bytes: u32 total length at 0, tag-1 TLV at 26 = tag 1, length 4*wc+4, flag 0, u32 wc,
   words). The game's word lists are unordered; a new word is appended. The payload CRC-32 is recomputed.
Facts cross-checked with Save Garage 1.41 (turbo/transmission/nitrous on parked cars, PS5-confirmed); no code taken.
"""
import struct
import zlib
from jsav import joaat
from inventory import BLOCK, MAIN_TABLE, groups, records
from inventory_tree import insert
from money import PARENTS, _data
import names
import vehicles

UPGRADES = {
    'turbo': ('Turbo', 0xD543D54B, 0x03B0DBD7, 'induction'),
    'transmission': ('Transmission', 0xD82793DF, 0x20D4DD0A, 'transmission'),
    'nitrous': ('Nitrous', joaat('vehiclemod_nitrous_boost_basic'), joaat('nitrous_boost_basic'), 'boost'),
}
ORDER = ('turbo', 'transmission', 'nitrous')


def _model(item):
    n = names.NAMES.get(item & 0xffffffff, '')
    a, b = 'vehiclespec_', '_base_spec_item'
    return n[len(a):-len(b)] if n.startswith(a) and n.endswith(b) and len(n) > len(a) + len(b) else None


def _words(raw):
    if len(raw) < 42 or struct.unpack_from('<I', raw, 0)[0] != len(raw):
        return None
    tag, n, flag, wc = struct.unpack_from('<IIII', raw, 26)
    if tag != 1 or flag != 0 or n != 4 * wc + 4 or 42 + 4 * wc > len(raw):
        return None
    return list(struct.unpack_from(f'<{wc}I', raw, 42))


def _add_words(raw, extra):
    words = _words(raw)
    wc = len(words); add = b''.join(struct.pack('<I', w) for w in extra)
    end = 42 + 4 * wc
    out = bytearray(raw[:end] + add + raw[end:])
    struct.pack_into('<I', out, 0, len(out))
    struct.pack_into('<II', out, 30, 4 * (wc + len(extra)) + 4, 0)
    struct.pack_into('<I', out, 38, wc + len(extra))
    return bytes(out)


def _children(obj):
    gs = groups(obj); kids = {}
    for r in records(obj):
        ps = _data(gs[r.group][PARENTS])
        if 0 <= r.container < len(ps) and ps[r.container] != r.uid:
            kids.setdefault((r.group, ps[r.container]), []).append(r)
    return kids


def _payload_rows(save):
    return {row[vehicles.P_ID] & 0xffffffff: row for row in vehicles._rows(save.block(vehicles.PAYLOAD_BLOCK))}


def status(save):
    """{(group, uid): {'model', 'installed': [...], 'can_add': [...], 'why': str|None}} for every vehicle row."""
    obj = save.block(BLOCK); kids = _children(obj); pays = _payload_rows(save); out = {}
    for gi, g in enumerate(groups(obj)):
        t = g.get(vehicles.VEHICLE_TABLE)
        if not t: continue
        refs = _data(t.get(vehicles.PAYLOAD_REF, {}))
        for r in records(obj):
            if r.group != gi or r.section != vehicles.VEHICLE_TABLE: continue
            ref = refs[r.index] & 0xffffffff if r.index < len(refs) else 0
            model = _model(r.item); row = pays.get(ref)
            words = _words(bytes(row[vehicles.P_DATA]['$data'])) if row else None
            e = {'model': model, 'installed': [], 'can_add': [], 'why': None}
            if model is None: e['why'] = 'unknown model'
            elif words is None: e['why'] = 'no vehicle record (only stored garage cars have one)'
            else:
                have = kids.get((gi, r.uid), ())
                for key in ORDER:
                    _, item, word, slot = UPGRADES[key]
                    sh = joaat(f'slotid_vmod_{model}_base_{slot}')
                    in_slot = [c for c in have if c.secondary & 0xffffffff == sh]
                    if any(c.item & 0xffffffff == item for c in in_slot) and word in words: e['installed'].append(key)
                    elif not in_slot and word not in words: e['can_add'].append(key)
            out[(gi, r.uid)] = e
    return out


def add(save, group, uid, keys):
    """Fit the given upgrades (subset of ORDER) to one vehicle. Returns how many were added."""
    st = status(save).get((group, uid))
    if st is None: raise ValueError('Vehicle not found; refresh the list')
    if st['why']: raise ValueError(f"Upgrades can't be added to this vehicle: {st['why']}")
    keys = [k for k in ORDER if k in keys and k not in st['installed']]
    bad = [k for k in keys if k not in st['can_add']]
    if bad: raise ValueError(f"That slot already holds something else: {', '.join(bad)}")
    if not keys: return 0
    obj = save.block(BLOCK)
    nodes = [{'table': MAIN_TABLE, 'item': UPGRADES[k][1], 'slot': joaat(f"slotid_vmod_{st['model']}_base_{UPGRADES[k][3]}"),
              'qty': 1, 'flag': False} for k in keys]
    # payload of this vehicle
    t = groups(obj)[group][vehicles.VEHICLE_TABLE]; refs = _data(t[vehicles.PAYLOAD_REF])
    row_rec = next(r for r in records(obj) if r.group == group and r.uid == uid and r.section == vehicles.VEHICLE_TABLE)
    ref = refs[row_rec.index] & 0xffffffff
    pobj = save.block(vehicles.PAYLOAD_BLOCK)
    prow = next(p for p in vehicles._rows(pobj) if p[vehicles.P_ID] & 0xffffffff == ref)
    raw = _add_words(bytes(prow[vehicles.P_DATA]['$data']), [UPGRADES[k][2] for k in keys])
    crc = zlib.crc32(raw)
    prow[vehicles.P_CRC] = crc - 2**32 if prow[vehicles.P_CRC] < 0 and crc > 2**31 - 1 else crc
    prow[vehicles.P_DATA]['$data'] = list(raw)
    vehicles.parse(raw, crc)  # structural check (plate section still found)
    insert(obj, group, uid, nodes)
    original = dict(save.edits)
    try:
        save.stage(BLOCK, obj); save.stage(vehicles.PAYLOAD_BLOCK, pobj)
    except Exception:
        save.edits.clear(); save.edits.update(original); raise
    return len(keys)
