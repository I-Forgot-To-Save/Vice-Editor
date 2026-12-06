"""Take off items worn outside the outfit (v1.00).

The game records a worn garment as EquippedFlags true on its wardrobe row (inventory list 4) and, usually, as a kit
of the outfit being worn. Some items are worn but kept outside the outfit's kits (Lucia's shades and hats: held in the
character's head props). Save Garage 1.50 "Take off" (tested on the owner's PS5, 5 Dec 2026): clearing only that row's
EquippedFlags took Lucia's Octagonal Shades off, and they stayed off after the game saved and loaded again. A hat is not
tested yet. Only the flag of the chosen rows changes; head props and outfits are left as the game wrote them.
"""
import outfits, names
from money import COL_FLAG, _data
from inventory import BLOCK as INV_BLOCK


def worn_outside(save, char):
    """[(row index, item)] of wardrobe rows flagged worn whose item is not in the worn outfit's pieces."""
    _, group, rows, _ = outfits._wardrobe_parts(save, char)
    worn = next((o for o in outfits.outfits(save) if o['char'] == char and o['worn']), None)
    if worn is None: return []
    kits = {i for i, _ in worn['pieces']}
    flags = _data(group[outfits._WARDROBE][COL_FLAG])
    return [(r.index, r.item & 0xffffffff) for r in rows
            if r.section == outfits._WARDROBE and flags[r.index] is True and r.item & 0xffffffff not in kits]


def label(item):
    return names.GAME_TEXT.get(item) or outfits.display_label(item)


def take_off(save, char, items=None):
    """Clear EquippedFlags on the worn-outside rows (all, or only those whose item is in `items`). Returns the count."""
    targets = [(i, it) for i, it in worn_outside(save, char) if items is None or it in items]
    if not targets: return 0
    obj, group, _, _ = outfits._wardrobe_parts(save, char)
    flags = _data(group[outfits._WARDROBE][COL_FLAG])
    for i, _ in targets: flags[i] = False
    save.stage(INV_BLOCK, obj)
    return len(targets)
