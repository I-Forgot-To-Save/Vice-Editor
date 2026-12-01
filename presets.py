"""v0.60: one-click preset bundles. Each preset only runs existing editor actions (no experimental ones), in an
order that keeps counters consistent: challenges before realistic stats, so the overall percentage is recalculated
from the finished checklist.
"""
import challenges
import character_condition as cc
import collectibles
import completion
import map_reveal
import unlocks
import upkeep


def _clean(save):
    return sum(cc.clean_appearance(save, who) for who in ('Jason', 'Lucia'))


def _vehicles(save):
    return sum(upkeep.vehicle_upkeep(save))


def _challenges(save):
    ids = [h for h, *_, named in challenges.rows(save) if named]
    return challenges.complete(save, ids)


def _collectibles(save):
    return collectibles.mark_found(save, None)[0]


def _stats(save):
    return completion.apply_reference_stats(save)[0]


def _map(save):
    return map_reveal.reveal(save, True, True)


def _cheats(save):
    missing = [name for name, _, status in unlocks.cheat_rows(save) if status != 'unlocked']
    if missing:
        unlocks.set_unlocked(save, missing)
    return len(missing)



def _money(save):
    """v0.64: every account to its normal capacity (no big-bank rows, no new boxes)."""
    import money
    n = 0
    for a in money.summary(save):
        if a['total'] < a['capacity']:
            money.set_balance(save, a['group'], a['kind'], a['capacity'], False, True); n += 1
    return n


def _ammo(save):
    """v0.64: existing ammunition rows to the game's cap for that type (never past it, never new rows)."""
    import research
    n = 0
    for r in list(research.ammo_rows(save)):
        cap = research.AMMO.get(r.item & 0xffffffff, (None, 0))[1]
        if cap and r.quantity < cap:
            cur = next(x for x in research.ammo_rows(save) if (x.group, x.uid) == (r.group, r.uid))
            research.set_ammo(save, cur, cap); n += 1
    return n


# name: (description, [(step label, action)])
PRESETS = {
    'Fresh start': (
        'Clean up Jason & Lucia, clear repair bills and impounds, reset death & arrest stats.',
        [('Clean up', _clean), ('Vehicle upkeep', _vehicles), ('Death & arrest stats', upkeep.clear_death_arrest)]),
    'Ghost protocol': (
        'Clear gang retaliation, store alarms and cheat flags; expire store and business cooldowns.',
        [('Gang retaliation', upkeep.clear_gang_retaliation), ('Store alarms', upkeep.clear_store_alarms),
         ('Cheat flags', upkeep.clear_cheat_flags), ('Business cooldowns', upkeep.expire_business_timers)]),
    'Garage day': (
        'Clear repair bills and impounds, and reset today\'s vehicle deliveries.',
        [('Vehicle upkeep', _vehicles), ('Vehicle deliveries', upkeep.reset_vehicle_summons)]),
    '100% progress': (
        'Complete challenges and collectibles, apply realistic completion stats (from a game-written 100% save), '
        'reveal the whole map, unlock cheats, phone photos and radio.',
        [('Challenges', _challenges), ('Collectibles', _collectibles), ('Realistic stats', _stats),
         ('Map', _map), ('Cheats', _cheats), ('Phone photos', upkeep.unlock_photos), ('Radio', upkeep.unlock_radio)]),
    'Payday': (
        'Fill checking, savings and wallets to their normal limits, and top up every ammunition type you carry to its cap.',
        [('Money', _money), ('Ammunition', _ammo)]),
    'Clean slate': (
        'Fresh start and Ghost protocol together: clean up, clear bills, impounds, death/arrest stats, retaliation, alarms and cooldowns.',
        [('Clean up', _clean), ('Vehicle upkeep', _vehicles), ('Death & arrest stats', upkeep.clear_death_arrest),
         ('Gang retaliation', upkeep.clear_gang_retaliation), ('Store alarms', upkeep.clear_store_alarms),
         ('Cheat flags', upkeep.clear_cheat_flags), ('Business cooldowns', upkeep.expire_business_timers)]),
}


def apply(save, name):
    """Run a preset on one snapshot. Returns [(step label, changes)]. Caller handles undo (one edit)."""
    if name not in PRESETS:
        raise ValueError(f'Unknown preset: {name}')
    return [(label, action(save)) for label, action in PRESETS[name][1]]
