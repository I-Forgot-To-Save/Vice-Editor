"""One-click "fill up" for the current snapshot, within known limits only (no new records):
wallets to their capacity, bank accounts to current box capacity, existing ammunition to observed full, and
(v0.66) carried consumables to the most a character carries (the game's pocket stack limit; existing records only)."""
import money, research, friendly
from inventory import BLOCK


def plan(save, kind=None, *, extended=False):
    steps = []
    if kind in (None, 'money'):
        for a in money.scan(save.block(BLOCK)):
            if a.nonstandard and not a.stacked: continue
            cap = a.maximum(False, extended=extended)
            if a.total < cap: steps.append(('money', a.group, a.kind, a.total, cap, a.label))
    if kind in (None, 'ammo'):
        for r in research.ammo_rows(save):
            cap = research.AMMO[r.item & 0xffffffff][1]
            if cap and r.quantity < cap: steps.append(('ammo', r.group, r.label, r.quantity, cap, f'{friendly.who(r.group)} · {friendly.ammo(r.label)}'))
    if kind in (None, 'consumables'):
        for r, label, cap in consumable_rows(save):
            if r.quantity < cap: steps.append(('consumable', r.group, (r.owner, r.section, r.uid), r.quantity, cap,
                                               f'{friendly.who(r.group)} · {label}'))
    return steps


# v0.66: consumables the character carries in slotid_pocket; caps are the game's own pocket stack limits
# (item_data.LIMITS: Adrenaline 3, Cigarettes 40, Macizo Cigar 3, Zombix 5).
CONSUMABLES = {0x11B52F05: 'Adrenaline', 0x3C9C3511: 'Cigarettes', 0x2C9435B6: 'Macizo Cigar', 0x2D06662E: 'Zombix',
               0xDBECA8C0: 'Driip Vape', 0xA1DE5A95: 'Joint', 0x06210773: 'Vitality Manifestick', 0x38586BE1: 'Pure Manifestick'}
# v0.87: the highest the game itself has written on a carried row: Joint 1 and Manifesticks 5 (game-written saves of
# three consoles, Save Garage 1.50 notes; our sample agrees), Vape 3 (our game-made sample; Save Garage saw 2). Our
# other saves hold editor values like 9,999,999. The item data allows Joint 3 and Manifestick 10, which no game-made
# row reaches. Fill up raises only, never past these.
GAME_SEEN = {0xDBECA8C0: 3, 0xA1DE5A95: 1, 0x06210773: 5, 0x38586BE1: 5}


def consumable_rows(save):
    from inventory import records
    from item_add import SLOTS, limit
    out = []
    for r in records(save.block(BLOCK)):
        item = r.item & 0xffffffff
        if item in CONSUMABLES and r.secondary & 0xffffffff == SLOTS['pocket'] and r.quantity >= 1:
            cap = limit(item, r.secondary)
            if item in GAME_SEEN: cap = min(cap or GAME_SEEN[item], GAME_SEEN[item])
            if cap and cap > 0: out.append((r, CONSUMABLES[item], cap))
    return out


def apply(save, steps=None, *, extended=False):
    steps = plan(save, extended=extended) if steps is None else steps
    before = dict(save.edits); log = []
    try:
        for kind, group, what, old, new, label in steps:
            if kind == 'money': money.set_balance(save, group, what, new, extended=extended)
            elif kind == 'consumable':
                from inventory import records, set_quantity
                rec = next(r for r in records(save.block(BLOCK)) if (r.owner, r.section, r.uid) == what)
                set_quantity(save, rec, new)
            log.append(f'{label}: {old:,} → {new:,}')
        if any(s[0] == 'ammo' for s in steps): research.refill(save)
    except Exception:
        save.edits = before; raise
    return log
