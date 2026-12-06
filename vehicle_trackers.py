"""Remove a car's tracker (v0.96), so a mod shop services it.

Facts (Save Garage 1.50 notes, someasshole's and the owner's PS5 tests, 2-5 Dec 2026; checked on our saves):
- A tracker is a word in the record's word list (advanced_tracker 0xBCD8A25F: "won't service stolen vehicles with
  advanced trackers"; integrated_tracker 0x3A402C7E) and/or a row under the car (vehiclemod_advanced_tracker 0x2650B00F,
  vehiclemod_integrated_tracker 0x24532939). Taking out the word and the row made a mod shop accept the car (PS5).
- The record (7E56D644): u32 length at 0, word-list size at 30 (= 4 + 4 * count), count at 38, words from 42; the
  sections after it are moved up unchanged and the CRC-32 is worked out again (binary_research.parse reads it back).
- In our saves the tracker row is a leaf under the car (main list), e.g. a game-bought '90 Elegy with an integrated row.
Only these bytes and that row change. A car without a tracker is skipped.
"""
import struct, zlib
import inventory, inventory_tree as it, vehicles
from binary_research import parse
from money import COL_ITEM, ORDER, PARENTS, _data

WORDS = {0xBCD8A25F: 'advanced', 0x3A402C7E: 'integrated'}
ROWS = {0x2650B00F: 'advanced', 0x24532939: 'integrated'}


def _words(raw):
    c = struct.unpack_from('<I', raw, 38)[0]
    return list(struct.unpack_from('<%dI' % c, raw, 42))


def drop_words(raw):
    """The record without tracker words (lengths and word count fixed). Returns raw unchanged when there are none."""
    words = _words(raw); keep = [w for w in words if w not in WORDS]
    if len(keep) == len(words): return raw
    out = bytearray(raw[:42]) + struct.pack('<%dI' % len(keep), *keep) + raw[42 + 4 * len(words):]
    struct.pack_into('<I', out, 0, len(out)); struct.pack_into('<I', out, 30, 4 + 4 * len(keep)); struct.pack_into('<I', out, 38, len(keep))
    out = bytes(out)
    a, b = parse(raw, zlib.crc32(raw)), parse(out, zlib.crc32(out))
    if [(t, v['length'], v['sha256']) for t, v in a['sections'].items()] != [(t, v['length'], v['sha256']) for t, v in b['sections'].items()]:
        raise ValueError('The record did not read back the same after removing the tracker; nothing changed.')
    return out


def _tracker_rows(g, car_guid):
    seq = it.walk(g); guids = [it._guid(g, t, r) for t, r in seq]
    out = []
    for j, (t, r) in enumerate(seq):
        if _data(g[t][COL_ITEM])[r] & 0xffffffff in ROWS and it._parent_guid(g, t, r) == car_guid:
            if any(it._parent_guid(g, *x) == guids[j] for x in seq if x != (t, r)):
                raise ValueError('A tracker row has rows under it; nothing changed.')
            out.append((t, r))
    return out


def trackers(save):
    """{car uid: kind or None} for every vehicle."""
    obj = save.block(inventory.BLOCK); gs = inventory.groups(obj)
    recs = {r[vehicles.P_ID] & 0xffffffff: bytes(r[vehicles.P_DATA]['$data']) for r in vehicles._rows(save.block(vehicles.PAYLOAD_BLOCK))}
    out = {}
    for v in vehicles.vehicles(save):
        kinds = {ROWS[_data(gs[v['group']][t][COL_ITEM])[r] & 0xffffffff] for t, r in _tracker_rows(gs[v['group']], v['uid'])}
        raw = recs.get(int(v['payload'], 16)) if v.get('payload') else None
        if raw: kinds |= {WORDS[w] for w in _words(raw) if w in WORDS}
        out[v['uid']] = 'advanced' if 'advanced' in kinds else ('integrated' if kinds else None)
    return out


def _remove_row(g, t, r):
    seq = it.walk(g)
    n = len(it._col(g[t], COL_ITEM))
    if len(_data(g[PARENTS])) and it._guid(g, t, r) in _data(g[PARENTS]): raise ValueError('A tracker row is a parent; nothing changed.')
    for key in list(g[t]):
        col = it._col(g[t], key) if isinstance(g[t][key], (dict, list)) else None
        if col is not None and len(col) == n: del col[r]
    seq = [(tt, rr - 1 if tt == t and rr > r else rr) for tt, rr in seq if (tt, rr) != (t, r)]
    it._col(g, ORDER, create=True)[:] = [(rr << 4) | it.TABLE_CODES[tt] for tt, rr in seq]


def remove(save, uid):
    """Take the tracker out of the car with this uid. Returns 1, or 0 when it has none."""
    v = next((v for v in vehicles.vehicles(save) if v['uid'] == uid), None)
    if v is None: raise ValueError('Vehicle not found; refresh the list')
    obj = save.block(inventory.BLOCK); g = inventory.groups(obj)[v['group']]
    rows = _tracker_rows(g, uid)
    pobj = save.block(vehicles.PAYLOAD_BLOCK); new_raw = None
    if v.get('payload'):
        recs = [r for r in vehicles._rows(pobj) if r[vehicles.P_ID] & 0xffffffff == int(v['payload'], 16)]
        if len(recs) != 1: raise ValueError('This car shares its record with another; nothing changed.')
        raw = bytes(recs[0][vehicles.P_DATA]['$data']); new_raw = drop_words(raw)
        if new_raw == raw: new_raw = None
    if not rows and new_raw is None: return 0
    before = dict(save.edits)
    try:
        if rows:
            for t, r in sorted(rows, key=lambda x: -x[1]): _remove_row(g, t, r)
            if not it.check_walk(g): raise ValueError('The inventory order did not check out after removing the tracker; nothing changed.')
            save.stage(inventory.BLOCK, obj)
        if new_raw is not None:
            rec = recs[0]; rec[vehicles.P_DATA]['$data'] = list(new_raw)
            old = rec[vehicles.P_CRC]; crc = zlib.crc32(new_raw)
            rec[vehicles.P_CRC] = crc - 2**32 if isinstance(old, int) and old < 0 and crc > 2**31 - 1 else crc
            save.stage(vehicles.PAYLOAD_BLOCK, pobj)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return 1
