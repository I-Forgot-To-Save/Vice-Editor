"""Grant garages (v0.69; story garages + in-game names v0.79): give a garage the way the game records a bought one, so cars can be moved into it.

Why: "Unlock garage" only sets the unlock-list state. A bought garage also has a record tree in the inventory, and
moving a car needs its parking row. Owner report: unlocked garages could not take cars.

Model (our game-written saves, research/repairs/garage_verify.py: 680 owned garage trees, all this exact shape):
  property_storage (item property_storage)
    property row      item = property id, slot slotid_property, qty 1, flag False      (GUID g)
      container row   item = the garage's container, slot slotid_garage_container       (GUID g+1)
        parking row   item = garage_01 / garage_02, slot slotid_garage                  (GUID g+2)
  unlock list (6DF5D2CF or 7F587594): the property's state = 15 while owned (stockyard 14);
  stat PropertiesOwned (Story000) + 1.
Ids and per-garage containers: facts listed by Save Garage 1.41 (garagedata PROPERTIES, GPL: facts only), checked
against our saves (all 680 owned trees match). Only garages seen in game-written saves are offered (12, plus Del Rio and Southside Storage in v0.79).
Not written: the $0 "Vice City Real Estate" checking-ledger line the game adds for a purchase (history only).
"""
from jsav import joaat
from inventory import BLOCK, MAIN_TABLE, groups, records
from inventory_tree import insert
from money import PARENTS, _data
import stats, unlocks

STORAGE = joaat('property_storage')
S_PROPERTY, S_CONTAINER, S_AMBIENT, S_GARAGE = (joaat('slotid_property'), joaat('slotid_garage_container'),
                                                 joaat('slotid_garage_container_ambient'), joaat('slotid_garage'))
GARAGE_01, GARAGE_02 = joaat('garage_01'), joaat('garage_02')
# property id: (label, unlock list, owned state, [(container item, container slot, parking item)])
GARAGES = {
    0x72254FB4: ('Garage 72254FB4', 0x6DF5D2CF, 15, [(0x6DBB8EDF, S_CONTAINER, GARAGE_02)]),
    0x82398B06: ('Shore Court Garage', 0x7F587594, 15, [(0x25F58E12, S_CONTAINER, GARAGE_01), (0x25F58E12, S_AMBIENT, GARAGE_01)]),
    0xBB1C2BF6: ('Stockyard garage', 0x6DF5D2CF, 14, [(0x30824FC9, S_CONTAINER, GARAGE_02)]),
    0x3CE76600: ('Mitchel Auto Center', 0x6DF5D2CF, 15, [(0xEAAF1456, S_CONTAINER, GARAGE_01)]),
    0xD11302F8: ('7th Ave Garage', 0x6DF5D2CF, 15, [(0x7B8B2CCA, S_CONTAINER, GARAGE_01)]),
    0x4035403B: ('Vela Rota Drive Garage', 0x6DF5D2CF, 15, [(0x2E05A8A7, S_CONTAINER, GARAGE_01)]),
    0x846AE545: ('Persistence Road Garage', 0x7F587594, 15, [(0xFE9710ED, S_CONTAINER, GARAGE_01)]),
    0x7223969A: ('Wyatt Motors', 0x7F587594, 15, [(0x8C8D5DF7, S_CONTAINER, GARAGE_01)]),
    0x1D2920C4: ('Bonita Court Garage', 0x6DF5D2CF, 15, [(0x3E3E4B9B, S_CONTAINER, GARAGE_01)]),
    0x25797657: ('Atlantic Court Garage', 0x6DF5D2CF, 15, [(0x204CFC5A, S_CONTAINER, GARAGE_01)]),
    0x4B6DC92F: ('Ambrosia garage (tw3 22)', 0x7F587594, 15, [(0xFE11E285, S_CONTAINER, GARAGE_01)]),
    0xBA1CA319: ('Garage BA1CA319', 0x7F587594, 15, [(0xF28B5966, S_CONTAINER, GARAGE_01)]),
    # v0.79: given by the story, not sold. Del Rio (Vanessa's quest) is owned in our game-made (2).zip; Southside
    # Storage (the 1010 murals quest) is from Save Garage 1.50's list of a player's game-written saves before/after it.
    0x03A8C82A: ('Del Rio Boulevard Garage', 0x7F587594, 15, [(0x1FAE1F1C, S_CONTAINER, GARAGE_01)]),
    0x6A1E2FA5: ('Southside Storage (1010 murals)', 0x6DF5D2CF, 15, [(0x7AF61C90, S_CONTAINER, GARAGE_01)]),
}
assert GARAGE_02 == 0x87D55CDE and GARAGE_01 == 0xB614395B


def _owned_ids(obj):
    return {r.item & 0xffffffff for r in records(obj) if r.section == MAIN_TABLE and r.secondary & 0xffffffff == S_PROPERTY}


def _storage(obj):
    """The property_storage row that holds garage properties (or the only one)."""
    rs = list(records(obj)); gs = groups(obj)
    stores = [r for r in rs if r.item & 0xffffffff == STORAGE and r.section == MAIN_TABLE]
    def holds(st):
        ps = _data(gs[st.group][PARENTS])
        return any(r.group == st.group and r.secondary & 0xffffffff == S_PROPERTY and 0 <= r.container < len(ps)
                   and ps[r.container] == st.uid for r in rs)
    with_props = [s for s in stores if holds(s)]
    pick = with_props or stores
    if len(pick) != 1: raise ValueError('Could not find the property storage record in this slot')
    return pick[0]


def status(save):
    """[(id, label, 'owned' | 'unlocked only' | 'not owned')] for the garages that can be granted."""
    owned = _owned_ids(save.block(BLOCK)); st = unlocks.status(save); out = []
    for pid, (label, *_rest) in GARAGES.items():
        if pid in owned: s = 'owned'
        elif st.get(pid, ('',))[0] == 'unlocked': s = 'unlocked only'
        else: s = 'not owned'
        out.append((pid, label, s))
    return sorted(out, key=lambda r: r[1])


def _set_state(save, pid, lst, value):
    obj = save.block(lst); ids, states = unlocks._pairs(obj, lst, mutable=True)
    if len(ids) != len(states): raise ValueError(f'Unlock lists in block {lst:08X} differ in length ({len(ids)} ids, {len(states)} states); refusing to edit. Was this save edited by another tool or an editor older than v0.65?')
    hits = [i for i, x in enumerate(ids) if x & 0xffffffff == pid]
    if len(hits) != 1: raise ValueError(f'Garage {pid:08X} is not in its unlock list; no game example of adding it')
    if states[hits[0]] != value:
        states[hits[0]] = value; save.stage(lst, obj)


def grant(save, pids):
    """Give each garage in pids (ids from GARAGES) that the slot doesn't own yet. Returns how many were given."""
    obj = save.block(BLOCK); owned = _owned_ids(obj)
    todo = [p for p in pids if p in GARAGES and p not in owned]
    if not todo: return 0
    store = _storage(obj)
    original = dict(save.edits)
    try:
        for pid in todo:
            _, lst, value, conts = GARAGES[pid]
            node = {'table': MAIN_TABLE, 'item': pid, 'slot': S_PROPERTY, 'qty': 1, 'flag': False,
                    'children': [{'table': MAIN_TABLE, 'item': c, 'slot': cs, 'qty': 1, 'flag': False,
                                  'children': [{'table': MAIN_TABLE, 'item': park, 'slot': S_GARAGE, 'qty': 1, 'flag': False}]}
                                 for c, cs, park in conts]}
            insert(obj, store.group, store.uid, [node])
        save.stage(BLOCK, obj)
        for pid in todo:
            _, lst, value, _ = GARAGES[pid]
            _set_state(save, pid, lst, value)
        row = next((r for r in stats.all_rows(save) if r['stat'] == 'PropertiesOwned' and r['scope'] == 'Story000' and not r['item']), None)
        if row is not None and type(row['value']) is int:
            stats.set_any(save, row['table'], row['index'], row['value'] + len(todo), row['value'])
    except Exception:
        save.edits.clear(); save.edits.update(original); raise
    return len(todo)
