"""Trophies (v0.67): the 55 GTA VI story trophies and the save progress behind each one.

The trophy names, grades and requirements are public (trophy guides). Nothing here touches PlayStation trophy data:
a trophy is "set" only by completing the save progress it counts, with the editor's existing edits:
  ('line', key, need)  a Completion checklist row (completion.complete_activity), raised to at least `need`
                       (None = the whole row). Each key's game total is >= the trophy threshold.
  ('fog',)             reveal every map region (map_reveal.reveal).
  ('strength',)        both characters to strength level 4 (character_condition.apply), EXPERIMENTAL: the save holds
                       the level, but no game-written save shows when the game checks the trophy.
  None                 the save keeps no value to set; REASONS[reason] says why.
The 54 profile awards (block 3000010D group AchievementsSP, one per trophy except the Platinum) are completed all at
once by challenges.complete_achievement_flags; which award is which trophy is unknown (the ids are unnamed).
"""
from collections import namedtuple

import completion

Trophy = namedtuple('Trophy', 'key name grade need how reason hidden')

REASONS = {
    'story': 'A story or character mission: play it (mission progress is spread over many values).',
    'platinum': 'Granted by the console once every other trophy is earned.',
    'hundred': 'True 100% needs every checklist row, including story rows the editor cannot set.',
    'oneoff': 'A one-off moment; the save keeps no value for it.',
    'money': 'Spend or buy it in the game (the Money page can add the cash).',
    'waink': 'The save does not record which WAiNK spots were scanned.',
    'gangs': 'A gang clear is written in several places and hands out rewards; play it.',
    'mirror': 'Criminal Profile actions are never edited.',
    'cards': 'Collect the cards in the game: raising the card-set count without the cards did not award it on a PS5 (Save Garage).',
}


def _t(key, name, grade, need, how=None, reason=None, hidden=False):
    return Trophy(key, name, grade, need, how, reason, hidden)


P, G, S, B = 'Platinum', 'Gold', 'Silver', 'Bronze'
TROPHIES = (
    _t('vice_got_a_price', 'Vice Got a Price!', P, 'Earn every other trophy.', reason='platinum'),
    _t('just_like_paradise', 'Just Like Paradise', B, 'Finish the opening mission, Gone Fishing.', reason='story', hidden=True),
    _t('paradise_lost', 'Paradise Lost', B, 'Finish Chapter 1.', reason='story', hidden=True),
    _t('tits_ass_drug_money', 'T**s Ass Drug Money', B, 'Finish Chapter 2.', reason='story', hidden=True),
    _t('vice_city_baby', 'Vice City, Baby!', B, 'Finish Chapter 3.', reason='story', hidden=True),
    _t('top_of_the_world_ma', 'Top Of The World, Ma', B, 'Finish Chapter 4.', reason='story', hidden=True),
    _t('you_gotta_know', 'You Gotta Know When to Get Off', G, 'Finish the final story mission.', reason='story', hidden=True),
    _t('trust', 'Trust', B, 'Finish the mission Breakfast Run.', reason='story', hidden=True),
    _t('break_the_bank', 'Break the Bank', B, 'Finish The Cartel Heist.', reason='story', hidden=True),
    _t('family_matters', 'Family Matters', B, "Finish the mission Child's Play.", reason='story', hidden=True),
    _t('dwnfall', 'DWNFALL', B, 'Finish the mission Headliners.', reason='story', hidden=True),
    _t('hi_jacked', 'Hi-Jacked', B, 'Finish the mission VCIA Takedown.', reason='story', hidden=True),
    _t('snow_storm', 'Snow Storm', B, 'Finish the mission Operation Savage Glory.', reason='story', hidden=True),
    _t('a_long_road', 'A Long Road', G, 'Reach 100% completion.', reason='hundred'),
    _t('cunning_stunts', 'Cunning Stunts', S, 'Complete 250 unique stunts.', ('line', 'stunts', 250)),
    _t('master_of_none', 'Master of None', B, 'Play one round of every map activity type.', reason='oneoff'),
    _t('the_shootist', 'The Shootist', S, 'Gold medal at every shooting-range challenge.', ('line', 'range_gold', None)),
    _t('top_fun', 'Top Fun', B, 'Win a drone race at each Top Fun venue.', ('line', 'drones', None)),
    _t('earn_cash_not_kudos', 'Earn Cash, Not Kudos', B, 'Win 20 different races.', ('line', 'races', 20)),
    _t('baited_my_tackle', 'Baited My Tackle', B, 'Beat Cal in his fishing challenge.', reason='oneoff', hidden=True),
    _t('stick_fiddler', 'Stick Fiddler', B, 'Finish any one arcade game.', ('line', 'arcade', 1)),
    _t('road_to_rehabilitation', 'Road to Rehabilitation', B, "Finish Andy's last mission.", reason='story', hidden=True),
    _t('this_was_no_boat_accident', 'This Was No Boat Accident', B, "Finish Kenton's last mission.", reason='story', hidden=True),
    _t('the_lone_rider', 'The Lone Rider', B, "Finish Billy's last mission.", reason='story', hidden=True),
    _t('strangers_and_freaks', 'Strangers & Freaks', S, 'Finish eight stranger mission strands.', reason='story'),
    _t('supply_and_demand', 'Supply & Demand', B, "Finish Randy's last mission.", reason='story', hidden=True),
    _t('spin_on_this', 'Spin On This!', B, "Finish Tyrone's last mission.", reason='story', hidden=True),
    _t('positive_mental_attitude', 'Positive Mental Attitude', B, 'Meditate at every meditation spot.', ('line', 'meditations', None)),
    _t('fair_game', 'Fair Game', B, 'Hunt a unique animal for Bret.', ('line', 'target_decks', 1)),
    _t('dont_touch_my_deck', "Don't Touch My Deck", S, 'Complete three full card sets.', reason='cards'),   # v1.46 audit
    _t('you_wainker', 'You WAiNKer!', S, 'Use the WAiNK app at 100 different spots.', reason='waink'),
    _t('one_last_thing', 'One Last Thing', B, "Complete 50 of the map's challenges.", ('line', 'challenges', 50)),
    _t('hot_together', 'Hot Together', B, 'Reach 4 stars with your partner, then lose the cops.', reason='oneoff'),
    _t('retail_therapy', 'Retail Therapy', B, 'Chain three shop robberies without losing the wanted level.', reason='oneoff'),
    _t('whip_it_good', 'Whip It Good', B, 'Get in or scan 100 different vehicles.', ('line', 'vehicles', 100)),
    _t('gunslinger', 'Gunslinger', B, 'Five kills inside one Combat Focus.', reason='oneoff'),
    _t('catch_me_if_you_can', 'Catch Me If You Can', B, 'Steal a departing passenger jet.', reason='oneoff', hidden=True),
    _t('challenging_tank', 'Challenging Tank', B, 'Steal a Rhino tank and use it in combat.', reason='oneoff', hidden=True),
    _t('sneakthief', 'Sneakthief', B, 'Clear a jewelry store with no alarms or witnesses.', reason='oneoff'),
    _t('maximum_withdrawal', 'Maximum Withdrawal', S, 'Crack five bank vaults and get away.', ('line', 'vaults', 5)),
    _t('a_classic_blitz_play', 'A Classic Blitz Play', B, 'Hit an armored truck and lose the pursuit.', reason='oneoff'),
    _t('the_goodtime_state', 'The Goodtime State', B, 'Reveal every region of the map.', ('fog',)),
    _t('pest_control', 'Pest Control', B, 'Hit one illegal operation for every gang.', reason='gangs'),
    _t('in_the_beginning', 'In The Beginning…', B, 'Order a cocktail overlooking Ocean Beach.', reason='oneoff', hidden=True),
    _t('capital_offense', 'Capital Offense', B, 'Drive a car through a showroom window.', reason='oneoff', hidden=True),
    _t('lets_go_bowling', "Let's Go Bowling", B, 'Rob the Kolt & Associates bowling alley and escape.', reason='oneoff', hidden=True),
    _t('personal_best', 'Personal Best', B, 'Max out Strength for Jason and Lucia.', ('strength',), hidden=True),
    _t('actions_speak_louder', 'Actions Speak Louder', B, 'Reach 500 Criminal Profile actions.', reason='mirror', hidden=True),
    _t('bad_luck_i_guess', 'Bad Luck, I Guess', B, 'Succeed at something on a second attempt.', reason='oneoff', hidden=True),
    _t('the_truth_is_out_there', 'The Truth Is Out There', B, 'Find a strange event in Leonida.', reason='oneoff', hidden=True),
    _t('ten_pin', 'Ten Pin', B, 'Take out a target with a melee drive-by.', reason='oneoff', hidden=True),
    _t('dime_on_the_dollar', 'Dime on the Dollar', B, 'Launder $250,000 in Marked Bills.', ('line', 'marked_bills', 250_000)),
    _t('treat_yo_self', 'Treat Yo Self', B, 'Spend $100,000 across the shops.', reason='money'),
    _t('little_boxes', 'Little Boxes', B, 'Buy every garage property.', reason='money'),
    _t('on_the_spot', 'On the Spot', B, 'Register ten vehicles through Scooter Bros.', reason='oneoff'),
)
BY_KEY = {t.key: t for t in TROPHIES}
STRENGTH_TOP = 4
CHARACTERS = ('Jason', 'Lucia')


def _rows(save):
    return {r.key: r for r in completion.report(save)['rows']}


def _strength(save):
    import character_condition
    return {r.character: r.value for r in character_condition.rows(save) if r.key == 'strength_level'}


def status(save):
    """[(trophy, have, want, done)] — have/want are None when the save holds no value for it."""
    rows = _rows(save)
    out = []
    for t in TROPHIES:
        have = want = None
        done = False
        if t.how and t.how[0] == 'line':
            row = rows.get(t.how[1])
            want = t.how[2] if t.how[2] is not None else (row.target if row else None)
            if row is not None and row.value is not None:
                have = row.value
                done = have >= want
        elif t.how and t.how[0] == 'fog':
            import map_reveal
            have, want = map_reveal.status(save)[2:4]        # regions found, regions
            done = have >= want
        elif t.how and t.how[0] == 'strength':
            levels = _strength(save)
            have = min(levels.values()) if levels else None
            want = STRENGTH_TOP
            done = have is not None and len(levels) == len(CHARACTERS) and have >= want
        out.append((t, have, want, done))
    return out


def settable(trophy):
    return trophy.how is not None


def apply(save, key):
    """Stage the save progress behind one trophy. Returns a short description; raises ValueError if not settable."""
    t = BY_KEY[key]
    if not t.how:
        raise ValueError(REASONS[t.reason])
    kind = t.how[0]
    if kind == 'line':
        row = _rows(save).get(t.how[1])
        if row is None:
            raise ValueError('This save has no ' + t.how[1] + ' progress row')
        if not row.editable:
            raise ValueError(row.note or f'{row.label} cannot be edited in this save')
        want = row.target if t.how[2] is None else t.how[2]
        if row.value is not None and row.value >= want:
            return f'{row.label} already at {row.value}'
        completion.complete_activity(save, t.how[1], want)
        return f'{row.label} set to {want}'
    if kind == 'fog':
        import map_reveal
        map_reveal.reveal(save)
        return 'Map revealed'
    if kind == 'strength':
        import character_condition
        for name in CHARACTERS:
            character_condition.apply(save, name, strength_level=STRENGTH_TOP)
        return 'Strength level 4 for Jason and Lucia'
    raise ValueError('Unknown trophy action')
