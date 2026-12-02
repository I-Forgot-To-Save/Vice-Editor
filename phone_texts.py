"""Phone texts (v0.70; replace/delete v0.72): the text messages a slot holds, with the game's own wording.

Model (block D78473BF ScriptTextMessage): 2C453141 is a fixed table (5,280 slots; 87818725/53149A19 = 4150) of
{9525E813: message id (a key of the game's English text), 943DB143: flags}; empty slots are 0/0. Messages sit in
consecutive runs (one run per conversation) with empty slots between runs; new texts fill the next free slots
(dec (14) 0009->0010: slots 674-675). Slots are NOT placed by hash (checked: no id-modulo rule fits). 9F05E695 (200
entries, mostly 0, ids not in the table) is not a message list and is never touched.
Edits (no before/after game example; shaped like what the table already holds):
- replace: another message id the game uses, in the same slot, flags kept;
- delete: the slot becomes 0/0 like the empty slots between runs.
The save stores only which message, not its words, so custom text cannot be written.
"""
BLOCK = 0xD78473BF
_TABLE = '$0x2c453141'
_ID, _FLAGS = '$0x9525e813', '$0x943db143'


def _root_of(obj):
    return obj['$0x24d043f2']['$0xd78473bf']['$0x45a134ec']


def _text():
    from names import text as _t
    from phone_text_data import TEXT
    return lambda h: TEXT.get(h) or _t(h, None)


def texts(save, text=None):
    """[{'slot', 'id', 'text', 'flags'}] in table order (conversations stay together)."""
    text = text or _text()
    out = []
    for i, e in enumerate(_root_of(save.block(BLOCK)).get(_TABLE, [])):
        h = e.get(_ID, 0) & 0xffffffff
        if h: out.append({'slot': i, 'id': h, 'text': text(h), 'flags': e.get(_FLAGS, 0) & 0xffffffff})
    return out


def choices():
    """{id: text} of messages the editor can put in a slot (wording known from game saves)."""
    from phone_text_data import TEXT
    return dict(TEXT)


def replace(save, slot, new_id):
    """Put message new_id (from choices()) in an occupied slot; flags unchanged."""
    if new_id not in choices(): raise ValueError('Pick a message the game uses')
    obj = save.block(BLOCK); T = _root_of(obj)[_TABLE]
    if not 0 <= slot < len(T) or not T[slot].get(_ID): raise ValueError('That message slot is empty; refresh the list')
    if any(e.get(_ID, 0) & 0xffffffff == new_id for e in T): raise ValueError('That message is already in the phone')
    old = T[slot][_ID]
    if old & 0xffffffff == new_id: return False
    T[slot][_ID] = new_id - (1 << 32) if new_id >= 1 << 31 else new_id   # the table stores signed 32-bit ids
    save.stage(BLOCK, obj)
    return True


def delete(save, slots):
    """Empty the given occupied slots (0/0). Returns how many were cleared."""
    obj = save.block(BLOCK); T = _root_of(obj)[_TABLE]; n = 0
    for slot in set(slots):
        if 0 <= slot < len(T) and T[slot].get(_ID):
            T[slot][_ID] = 0; T[slot][_FLAGS] = 0; n += 1
    if n: save.stage(BLOCK, obj)
    return n
