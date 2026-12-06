"""v0.65: bulk edits for the Character condition page (per character: max all / push past max).

max_all  -> every editable field to its normal maximum (health, armour, armour capacity, fitness levels, the four
            capacity bars). v0.83: criminal profile to +4 (Professional, the best profile; read on a PS5, Save Garage
            1.50 notes; Lucia's can stay as the story holds it).
past_max -> health / armour / armour capacity to PAST_MAX (past the game's 240 / 150), fitness and capacity bars to
            their maximum (those have no extended range), and every pocket item the character already carries to
            POCKET_PAST (999). Items they do not carry are not added (story items can confuse missions).
Nothing is console-tested; the game may cut values back when it loads.
"""
import character_condition as cc
import item_add

PAST_MAX = 1000.0
POCKET_PAST = 999
_SKIP = set()   # v0.83: criminal profile included (+4 = Professional)
_EXTENDABLE = {'health', 'armor', 'armor_capacity'}


def fields(save, name):
    """Editable condition rows for one character ('Lucia' / 'Jason')."""
    return [r for r in cc.rows(save) if r.character == name and r.editable]


def _targets(save, name, past):
    out = {}
    for r in fields(save, name):
        if r.key in _SKIP or r.maximum is None:
            continue
        top = PAST_MAX if past and r.key in _EXTENDABLE else r.maximum
        out[r.key] = int(top) if type(r.value) is int else float(top)
    if 'armor' in out and 'armor_capacity' in out:   # armour cannot exceed its own capacity
        out['armor'] = min(out['armor'], out['armor_capacity'])
    return out


def max_all(save, name):
    changes = _targets(save, name, past=False)
    cc.apply(save, name, **changes)
    return changes


def past_max(save, name):
    changes = _targets(save, name, past=True)
    # armour capacity must be raised before armour can follow it past 150: apply in two steps
    first = {k: v for k, v in changes.items() if k != 'armor'}
    cc.apply(save, name, allow_extended=True, **first)
    if 'armor' in changes:
        cc.apply(save, name, allow_extended=True, armor=changes['armor'])
    groups = [g for g, n in item_add.characters(save) if n == name]
    raised = 0
    for item, _label, _lim, owned in item_add.catalogue(save, 'pocket'):
        if owned.get(name) and owned[name] < POCKET_PAST:
            item_add.add(save, 'pocket', item, POCKET_PAST, groups, extended=True); raised += 1
    return changes, raised
