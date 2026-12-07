"""How sure we are that the game keeps an edit (v1.47 audit; table: research/feature_evidence.md).

Tiers: 'A' confirmed in the game with this editor · 'B' the same method confirmed on a PS5 by another editor ·
'C' matches what the game itself writes, not tried on a console · 'D' structural only (Export accepts it).
tier(label) looks up an undo-history label (edit_current's first argument) by prefix; unknown labels are 'D'.
"""

# (label prefix, tier, where the evidence comes from). First match wins, so longer prefixes go first.
RULES = (
    ('Balance above the PS5-tested amount', 'D', 'public PS5 reports go up to checking 1,985,000 / savings 2,000,000'),
    ('Repair body', 'C', "every game-written sample holds 4 x strength + weight; Save Garage's repair isn't PS5-tested yet"),
    ('Character condition past the normal maximum', 'D', 'Save Garage PS5 tests stayed inside the normal limits'),
    ('Call in: ', 'C', "Save Garage's PS5-tested shape (a new garage car: road model, the aircraft's record); preset and serial differ"),
    ('Licence plates', 'B', 'Save Garage PS5 tests: plates on parked cars, with any fixed plate part taken out'),
    ('Vehicle model', 'B', 'Save Garage / TwistIt PS5 tests: road cars'),
    ('Insert vehicle', 'B', 'Save Garage PS5 test: a car added with its record was delivered, its plate kept with the plate part out'),
    ('Vehicle upgrades', 'B', 'Save Garage reports turbo, transmission and nitrous working on PS5'),
    ('Remove tracker', 'B', 'Save Garage users, PS5'),
    ('Unlock all cheats', 'B', 'EizoVoid tested 61 cheats on PS5, Nemzi all 62 (same unlock-list method)'),
    ('Cheats before the ending', 'B', "Save Garage's edit; not yet with this editor"),
    ("Fix: Raul won't call Lucia", 'B', 'two players report it working on PS5'),
    ('Unlock variants', 'B', 'Save Garage: weapon variants tested on PS5'),
    ('Max weapons and variants', 'B', 'Save Garage: weapon variants tested on PS5'),
    ('Unlock all clothing', 'B', 'Save Garage: a similar full set shown on PS5'),
    ('Take off items worn outside the outfit', 'B', 'Save Garage PS5: glasses stayed off after a resave'),
    ('Wear the vest', 'B', 'Save Garage PS5: armour shows once the vest is worn'),
    ('Max all', 'B', 'Save Garage PS5: health, armour and the four bars'),
    ('Character condition', 'B', 'Save Garage PS5: health, armour and the four bars'),
    ('World clock', 'B', 'Save Garage PS5: time of day'),
    ('Reveal map', 'B', 'Save Garage PS5: map reveal'),
    ('Hit \'n\' Run VC races', 'B', 'Save Garage PS5: races'),
    ('Balance', 'B', 'public PS5 reports: checking up to 1,985,000 and savings up to 2,000,000'),
    ('Missed event', 'B', 'the 1010 x Grotti re-offer: a chapter 3 report, and players on Xbox (Save Garage, Dec 2026)'),
    ("Lucia's story hair", 'B', 'Save Garage PS5 test (4 Dec 2026) of the same styles, kit swapped the same way'),
    ('Position: ', 'C', 'positions the game saved, or map coordinates with an estimated height'),
    ('Season', 'C', 'values seen in game saves'),
    ('Ammunition', 'C', 'caps from the game data'),
    ('Set all ammo', 'C', 'caps from the game data'),
    ('Add weapons', 'C', 'reproduces the records the game writes for plain weapons'),
    ('Give items', 'C', 'pocket items inserted the way the game does (9 of 9 reproduced)'),
    ('Item amount', 'C', 'existing records only'),
    ('Complete challenges', 'C', 'clears the tracker the way the game does'),
    ('Discover vehicles', 'C', '131 of 132 page counters matched'),
    ('Discover shops and places', 'C', 'records from game saves'),
    ('Safehouse stash', 'C', 'game-written records'),
    ('Vehicle space', 'C', 'game-written slot ids'),
    ('Move vehicle to garage', 'C', 'game-written slot ids'),
    ('Import slot', 'C', 'copies game-written data between snapshots'),
    ('Import missions', 'C', 'copies game-written data between snapshots'),
    ('Copy saved outfits', 'C', 'copies game-written data between snapshots'),
    ('Unlock activity menus', 'C', 'values the game writes'),
    ('Story-flow unlock', 'C', 'values the game writes; ahead of the story it can block a task'),
    ('Stunts', 'C', 'as the game writes them; not tried on a PS5'),
    ('Shooting range gold', 'B', 'Save Garage PS5 (#117): the map shows gold; the reward gun came once every range was opened'),
    ('Robberies', 'C', 'as the game writes them'),
    ('Mark collectibles found', 'C', 'found flags as the game writes them; trading cards give no cards'),
    ('Collections', 'C', 'as the game writes them'),
    ('Complete collections', 'C', 'as the game writes them'),
    ('Mission ', 'C', 'mission states from game-written pairs'),
    ('Missions through chapter', 'C', 'mission states from game-written pairs'),
    ('Reset missions from chapter', 'C', 'mission states from game-written pairs'),
)


# v1.48: the highest balances seen working on a PS5 (public reports); above them a balance edit is untested.
TESTED_BALANCE = {'checking': 1_985_000, 'savings': 2_000_000}
# v1.48: goals.STEPS key -> the label the same edit has on its own page (a goal is as sure as its weakest step).
STEP_LABEL = {'fill': 'Fill up', 'cheats': 'Unlock all cheats', 'collections': 'Complete collections',
              'collectibles': 'Mark collectibles found', 'map': 'Reveal map', 'checklist': 'Complete checklist'}
ORDER = 'ABCDX'


def balance_label(kind, amount):
    """The undo label for a balance edit: says so when it goes past what has been seen working on a PS5."""
    cap = TESTED_BALANCE.get(kind)
    return 'Balance above the PS5-tested amount' if cap is not None and amount > cap else 'Balance'


def goal_steps(label):
    """The step labels of a 'Goal: <title>' undo label, or () if it is not a goal."""
    if not str(label).startswith('Goal: '): return ()
    import goals
    title = str(label)[6:].upper()
    for _key, t, _desc, steps in goals.GOALS:
        if t.upper() == title: return tuple(STEP_LABEL[k] for k in steps)
    return ()


def tier(label):
    """(tier, source) for one undo-history label. A goal takes the weakest tier of its steps."""
    steps = goal_steps(label)
    if steps:
        t = max((tier(x)[0] for x in steps), key=ORDER.index)
        return t, 'weakest step: ' + ', '.join(x for x in steps if tier(x)[0] == t)
    for prefix, t, why in RULES:
        if str(label).startswith(prefix): return t, why
    return 'D', 'no console test yet; Export accepts it'


def untested(labels):
    """The labels whose tier is C or D, in order, without repeats (a goal names its untested steps)."""
    out = []
    for lab in labels:
        if tier(lab)[0] not in ('C', 'D'): continue
        steps = [x for x in goal_steps(lab) if tier(x)[0] in ('C', 'D')]
        lab = f'{lab} ({", ".join(steps)})' if steps else lab
        if lab not in out: out.append(lab)
    return out
