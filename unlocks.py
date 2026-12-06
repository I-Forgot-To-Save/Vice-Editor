"""Unlocks (v0.28, experimental): cheats, story-flow gates, races, arcade games, drone-race payments, garages.

Observed on the two sample snapshots (see RESEARCH.md):
- Blocks 6DF5D2CF and 7F587594 each hold UnlockItemHashArray (c17a88eb, ids) and UnlockItemPackedDataArray
  (d681b464, one state byte per id). The two arrays are the same length in every console-written save.
- An entry is unlocked when its state has bit 2 (v0.65, corrected; Save Garage / EizoVoid tested this on a PS5 for
  the 61 cheats, 36 in 6DF5D2CF and 25 in 7F587594; v0.78 adds Super Jump 0x5469bc9c in 7F587594, present in
  131/131 game snapshots). No id is in both blocks and the game does not move ids.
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



# v0.82: entries the story sets itself. Setting one ahead of the story can keep its task from starting (Save Garage
# 1.50 notes: streetart_1010 set 0 -> 2 early likely kept the 1010 murals task, Southside Storage's keypad, from
# starting; the four others were 0 in every game save of that player before an edit and 2 only at story 97 %).
# Bulk unlocks skip them; "Unlock selected" still sets one on purpose.
STORY_SET_EXTRA = ('unlock_racing_ambrosia', 'unlock_racing_others', 'unlock_race_challenge_hamlet_bmx_stunt_run',
                   'unlock_race_challenge_waning_sands_challenge')
ACTIVITY_CATEGORIES = ('Arcade games', 'Racing', 'Race challenges', 'Drone race payments')


def story_set(name):
    """True for an unlock the story sets (every unlock_flow_ entry and STORY_SET_EXTRA)."""
    return name.startswith('unlock_flow_') or name in STORY_SET_EXTRA


def bulk_names(save, categories=None):
    """Names a bulk unlock may set: not yet unlocked, in the save, not story-set; optionally only some categories."""
    return [n for label, rows in catalogue(save) if categories is None or label in categories
            for n, _, st in rows if st == 'known' and not story_set(n) and not n.startswith('property_')]


def unlock_activities(save):
    """Unlock the activity menus (arcade games, race series, race challenges, drone venue fees), story-set ones left out."""
    return set_unlocked(save, bulk_names(save, ACTIVITY_CATEGORIES))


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
        if len(ids) != len(states): raise ValueError(f'Unlock lists in block {block:08X} differ in length ({len(ids)} ids, {len(states)} states); refusing to edit. Was this save edited by another tool or an editor older than v0.65?')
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


# v0.94: cheats before the ending. The game keeps the cheats it unlocked at state 2 (bit 2) even before the story ends
# (3-18 per game-made save with the marker at 0), but they work only after the ending; the guides say the same. The
# marker unlock_flow_story000_story_complete is 0 in every unfinished save and 15 in the finished one. Bit 2 of it is
# the "unlocked" bit the game reads for any unlock entry (Save Garage 1.50's story_flag; from a PS5-tested unlocker).
# Only that one state changes; turning it off clears the bit again. Never on a save whose marker is already 15.
STORY_COMPLETE = 0xCA39875F


def _marker(save):
    for blk in (UNLOCKED, KNOWN):
        ids, states = _pairs(save.block(blk), blk)
        for i, x in enumerate(ids):
            if x & 0xffffffff == STORY_COMPLETE: return states[i]
    raise ValueError("This save has no story-complete marker in its unlock lists; nothing changed.")


def cheats_before_ending(save):
    """True when the story-complete marker has its unlocked bit (set by the ending or by set_cheats_before_ending)."""
    return bool(_marker(save) & UNLOCK_BIT)


def set_cheats_before_ending(save, on=True):
    """Set or clear bit 2 of the story-complete marker. Returns 1 when it changed."""
    if not on and _marker(save) == 15:
        raise ValueError('The story is finished in this save; the marker is the game’s own and stays.')
    return set_unlocked(save, [STORY_COMPLETE], on)
