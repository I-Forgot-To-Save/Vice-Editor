"""Weapon camo and finish (v0.99): swap the camo or metal finish fitted on a gun.

In every game-written save each gun kit holds exactly one camo row (slot 06FF21B4) and one finish row (8CF182E6) in the
main list, fitted (flag true): 520 and 569 kits, never a spare one. So the game's shape is kept: the fitted row's item
is replaced, nothing is added. Only options the game itself wrote on that same gun are offered (weapon_looks_data).
"""
import inventory, inventory_tree as it, names
from money import COL_ITEM, COL_SLOT, COL_FLAG, _data
from weapon_looks_data import OPTIONS, CAMO_SLOT, FINISH_SLOT

KIND = {CAMO_SLOT: 'Camo', FINISH_SLOT: 'Finish'}


def label(h):
    return names.GAME_TEXT.get(h) or f'{h:08X}'


def looks(save):
    """[(group, row guid, gun item, slot, current item, options)] for fitted rows that have another option."""
    out = []
    for gi, g in enumerate(inventory.groups(save.block(inventory.BLOCK))):
        seq = it.walk(g); gu = {it._guid(g, t, r): (t, r) for t, r in seq}
        for t, r in seq:
            slot = _data(g[t][COL_SLOT])[r] & 0xffffffff
            if slot not in KIND or _data(g[t][COL_FLAG])[r] is not True: continue
            kit = gu.get(it._parent_guid(g, t, r)); gun = kit and gu.get(it._parent_guid(g, *kit))
            if not gun: continue
            gid = _data(g[gun[0]][COL_ITEM])[gun[1]] & 0xffffffff
            opts = OPTIONS.get((gid, slot), ())
            cur = _data(g[t][COL_ITEM])[r] & 0xffffffff
            if len(set(opts) | {cur}) > 1: out.append((gi, it._guid(g, t, r), gid, slot, cur, tuple(opts)))
    return out


def set_look(save, group, guid, item):
    """Replace the item of the fitted camo/finish row `guid` with `item` (an option for that gun). Returns 1 or 0."""
    row = next((x for x in looks(save) if x[0] == group and x[1] == guid), None)
    if row is None: raise ValueError('That camo or finish is not on this gun any more; refresh the list.')
    if item not in row[5]: raise ValueError('The game has not shown that camo or finish on this gun; nothing changed.')
    if item == row[4]: return 0
    obj = save.block(inventory.BLOCK); g = inventory.groups(obj)[group]
    t, r = next((t, r) for t, r in it.walk(g) if it._guid(g, t, r) == guid)
    col = it._col(g[t], COL_ITEM)
    col[r] = it._store(col, item)
    save.stage(inventory.BLOCK, obj)
    return 1
