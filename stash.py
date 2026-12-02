"""v0.66: the safehouse cash stash ("bed stash"), Money › Safehouse stash.

Model (research/stash_probe2.py, all snapshots): a money box 0xF03AF3B9 (slot slotid_currency_cash_container) under the
character's property_storage, holding one currency_cash row in a 20,000 slot (item data: F8248DC6 limit 20,000, the
same as the wallet). Game-written saves hold it on Lucia's inventory; one game save has $3,858 in it. Only an EXISTING
cash row is changed (no records are added): put any amount in the stash in game first. Not console-tested."""
from jsav import joaat
from inventory import BLOCK, records, groups
import money
import money_data

STASH_BOX = 0xF03AF3B9
STORAGE = joaat('property_storage')
CASH = joaat('currency_cash')
LIMIT = money_data.BOXES[STASH_BOX][0][1]   # 20,000 from the game's item data
# v0.68: Jason's rainy day fund (game text 5441BD38 "Rainy Day Fund"; 30A36C9B "This is Jason's rainy day fund. You
# can't take it out right now."). Owner's dec (13).zip: box 809F0363 under property_storage gets $1,200 in SARC0007
# and keeps it. Its cash slot has no stack limit in the item data (-1); the editor caps it at RAINY_LIMIT.
RAINY_BOX = 0x809F0363
RAINY_LIMIT = 1_000_000


def _rows(obj, box_item=STASH_BOX):
    recs = list(records(obj)); gs = groups(obj)
    by = {(r.group, r.uid): r for r in recs}

    def parent(r):
        ps = money._data(gs[r.group][money.PARENTS])
        return by.get((r.group, ps[r.container])) if 0 <= r.container < len(ps) else None
    out = []
    for r in recs:
        if r.item & 0xffffffff != CASH: continue
        box = parent(r)
        if box is None or box.item & 0xffffffff != box_item: continue
        holder = parent(box)
        if holder is None or holder.item & 0xffffffff != STORAGE: continue
        owner = gs[r.group][money.OWNER] & 0xffffffff
        out.append((r, money.LIKELY_CHARACTER.get(owner - 0xC0000001, f'{owner:08X}')))
    return out


def stashes(save):
    """[{'character', 'amount', 'limit', 'uid', 'group'}] — one per stash cash row in this slot."""
    return [{'character': who, 'amount': r.quantity, 'limit': LIMIT, 'uid': r.uid, 'group': r.group}
            for r, who in _rows(save.block(BLOCK))]


def set_amount(save, amount, group=None, uid=None):
    """Set the stash cash (0..20,000) of the only stash row, or the one given by group/uid."""
    if type(amount) is not int or not 0 <= amount <= LIMIT:
        raise ValueError(f'Stash cash must be a whole number from 0 to {LIMIT:,}')
    obj = save.block(BLOCK)
    rows = [(r, w) for r, w in _rows(obj) if uid is None or (r.group, r.uid) == (group, uid)]
    if not rows: raise ValueError('This slot has no cash in a safehouse stash. Put some cash in the stash in game first.')
    if len(rows) > 1: raise ValueError('More than one stash cash row; pick one')
    r = rows[0][0]
    if r.quantity == amount: return False
    groups(obj)[r.group][r.section]['$0xe3fead7a']['$data'][r.index] = amount
    save.stage(BLOCK, obj)
    return True


def rainy_fund(save):
    """[{'amount', 'limit', 'uid', 'group'}] for Jason's rainy day fund cash row(s) in this slot."""
    return [{'amount': r.quantity, 'limit': RAINY_LIMIT, 'uid': r.uid, 'group': r.group}
            for r, _ in _rows(save.block(BLOCK), RAINY_BOX)]


def set_rainy_fund(save, amount):
    """Set the rainy day fund cash (0..RAINY_LIMIT); only an existing cash row is changed."""
    if type(amount) is not int or not 0 <= amount <= RAINY_LIMIT:
        raise ValueError(f'Rainy day fund must be a whole number from 0 to {RAINY_LIMIT:,}')
    obj = save.block(BLOCK)
    rows = _rows(obj, RAINY_BOX)
    if not rows: raise ValueError("This slot has no cash in Jason's rainy day fund yet. Put some in it in game first.")
    if len(rows) > 1: raise ValueError('More than one rainy day fund cash row; not supported')
    r = rows[0][0]
    if r.quantity == amount: return False
    groups(obj)[r.group][r.section]['$0xe3fead7a']['$data'][r.index] = amount
    save.stage(BLOCK, obj)
    return True
