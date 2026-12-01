"""Unlocks (v0.28, experimental): cheats, story-flow gates, races, arcade games, drone-race payments, garages.

Observed on the two sample snapshots (see RESEARCH.md):
- Blocks 6DF5D2CF and 7F587594 each hold UnlockItemHashArray (c17a88eb, ids) and UnlockItemPackedDataArray
  (d681b464, one state byte per id). The two arrays are the same length in every console-written save.
- An entry is unlocked when its state has bit 2 (v0.65, corrected; Save Garage / EizoVoid tested this on a PS5 for
  the 61 cheats, 36 in 6DF5D2CF and 25 in 7F587594). No id is in both blocks and the game does not move ids.
- Unlocking sets the bit in place; locking clears it. Every change stages both blocks together.
Nothing here has been tested in game.
"""
from catalog_data import UNLOCKS, GARAGES
from jsav import joaat
from money import _data, _mutable

UNLOCKED, KNOWN = 0x6DF5D2CF, 0x7F587594
_ROOT = '$0x7a47cb05'
_IDS, _STATES = '$0xc17a88eb', '$0xd681b464'

CATEGORIES = (  # (label, prefix) in display order; first match wins
    ('Vehicle spawn cheats', 'unlock_cheat_vehicle_spawn_'),
    ('Vehicle cheats', 'unlock_cheat_vehicle'),
    ('Player cheats', 'unlock_cheat_player'),
    ('World cheats', 'unlock_cheat_world'),
    ('Story and activities', 'unlock_flow_'),
    ('Drone race payments', 'unlock_story000_drone_racing_payment_'),
    ('Race challenges', 'unlock_race_challenge_'),
    ('Racing', 'unlock_racing_'),
    ('Arcade games', 'unlock_arcade_'),
    ('Garages', 'property_'),
    ('Other', ''),
)


def category(name):
    return next(label for label, prefix in CATEGORIES if name.startswith(prefix))


def pretty(name):
    """'unlock_cheat_vehicle_spawn_rhino_tank' -> 'Rhino Tank'; 'property_salton_garage' -> 'Salton Garage'."""
    for _, prefix in CATEGORIES:
        if prefix and name.startswith(prefix): name = name[len(prefix):]; break
    for junk in ('unlock_', '_unlocked', '_paid', 'story000_'):
        name = name.replace(junk, ' ')
    return ' '.join(w.capitalize() if not w.isdigit() else w for w in name.replace('_', ' ').split()) or name


UNLOCK_BIT = 2  # v0.65: state bit of an unlocked entry (Save Garage / EizoVoid, PS5-tested; 13/13 console saves agree)


def _pairs(obj, block, mutable=False):
    """(ids, states) of one unlock block; the two arrays are parallel in every console-written save."""
    b = obj[_ROOT]['$0x%08x' % block]
    get = _mutable if mutable else _data
    return get(b[_IDS]), get(b[_STATES])


def lists_ok(save):
    """False when an unlock block's id and state lists differ in length (left by v0.64 and older; likely corrupt)."""
    for block in (UNLOCKED, KNOWN):
        ids, states = _pairs(save.block(block), block)
        if len(ids) != len(states): return False
    return True


def status(save):
    """{id hash: ('unlocked', state) | ('known', state)} for every id in either list (unlocked = state bit 2)."""
    out = {}
    for block in (UNLOCKED, KNOWN):
        ids, states = _pairs(save.block(block), block)
        for x, st in zip(ids, states):
            out.setdefault(x & 0xffffffff, ('unlocked' if st & UNLOCK_BIT else 'known', st))
    return out


def catalogue(save):
    """Named unlocks and garages with their current status, grouped: [(category, [(name, label, status)])]."""
    st = status(save); groups = {}
    for n in UNLOCKS + GARAGES:
        s = st.get(joaat(n), ('absent', None))
        groups.setdefault(category(n), []).append((n, pretty(n), s[0]))
    return [(label, sorted(groups[label], key=lambda r: r[1])) for label, _ in CATEGORIES if label in groups]



def cheat_rows(save):
    """Saved unlock status for the cheat entries in the named catalogue."""
    return [row for _, rows in catalogue(save) for row in rows
            if row[0].startswith('unlock_cheat_')]

def set_unlocked(save, names_or_hashes, unlocked=True):
    """Unlock (or lock) ids; returns the number changed. Both blocks are staged together, or neither on error."""
    # v0.65: the game never moves ids between the two blocks. Each block keeps an id list and a parallel state list,
    # and an entry is unlocked when its state has bit 2. Older versions appended ids to 6DF5D2CF without a state and
    # removed them from 7F587594, which leaves the arrays unequal (the only console copy like that, (9) SARC0000, was
    # corrupt). Now the bit is flipped in place; ids in neither list are skipped (no game example of adding one).
    hs = {(joaat(x) if isinstance(x, str) else x) & 0xffffffff for x in names_or_hashes}
    obj_a, obj_b = save.block(UNLOCKED), save.block(KNOWN)
    changed = 0
    for obj, block in ((obj_a, UNLOCKED), (obj_b, KNOWN)):
        ids, states = _pairs(obj, block, mutable=True)
        if len(ids) != len(states): raise ValueError('Unlock id and state lists differ in length; refusing to edit')
        for i, x in enumerate(ids):
            if x & 0xffffffff in hs:
                new = states[i] | UNLOCK_BIT if unlocked else states[i] & ~UNLOCK_BIT
                if new != states[i]: states[i] = new; changed += 1
    if not changed: return 0
    old = dict(save.edits)
    try: save.stage(UNLOCKED, obj_a); save.stage(KNOWN, obj_b)
    except Exception:
        save.edits.clear(); save.edits.update(old); raise
    return changed
