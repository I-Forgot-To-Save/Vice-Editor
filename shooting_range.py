"""v0.66: shooting-range courses, one at a time (Completion › Shooting ranges).

Model (RESEARCH.md v0.66): 42 courses = 12 ranges x tiers. Each course is a set of statistics with item = tier and
scope = range: HighestMedal (0 none, 1 passed, 2 bronze, 3 silver, 4 gold), unlocked, timescompleted, scores...
Medal counters (bronze/silver/gold/total) exist per range, per location (griffin/rodgers), per location + tier and
for Story000; they are cumulative (a gold course counts once in bronze, silver and gold; total = medal - 1).
Rule check (research/range_rule.py): every medal counter at every level equals the recount from the courses in the
game-played state (2).zip SARC0013 (mixed bronze/silver/gold). ShootingRangeCoursesUnlocked does NOT follow the
unlocked flags, so it is only raised by the number of courses this edit unlocks. Scores are never written.
Medal scale and course list: Save Garage docs/API.md (facts only)."""
from jsav import joaat
import stats

RANGES = ('griffin3pointrange', 'griffinhookrange', 'griffinlooprange', 'griffincompoundrange', 'griffinmazerange',
          'griffinvillarange', 'rodgersalienrange', 'rodgerscopsandrobbersrange', 'rodgershuntingrange',
          'rodgersmarketrange', 'rodgerssaloonrange', 'rodgersundeadrange')
TIERS = ('beginner', 'intermediate', 'advanced', 'master')
LOCATIONS = ('griffin', 'rodgers')
GOLD = 4
MEDALS = {0: 'None', 1: 'Passed', 2: 'Bronze', 3: 'Silver', 4: 'Gold'}

_N = {joaat(x): x for x in RANGES + TIERS + LOCATIONS + ('story000',)}
_HM, _UNL, _DONE = joaat('highestmedal'), joaat('unlocked'), joaat('timescompleted')
_COUNTERS = {joaat('shootingrangebronzemedals'): 2, joaat('shootingrangesilvermedals'): 3,
             joaat('shootingrangegoldmedals'): 4, joaat('shootingrangetotalmedals'): 'total'}
_UNLOCKED_COUNTER = joaat('shootingrangecoursesunlocked')
_PRETTY = {'3point': '3-Point', 'copsandrobbers': 'Cops and Robbers'}


def label(course):
    rng, tier = course
    loc = next(l for l in LOCATIONS if rng.startswith(l))
    body = rng[len(loc):-len('range')]
    return f'{loc.title()} {_PRETTY.get(body, body.title())} Range — {tier.title()}'


def _index(save):
    """{course: {stat hash: (table, index, value)}} and counter rows [(stat, item name, scope name, table, index, value)]."""
    courses, counters = {}, []
    for r in stats.all_rows(save):
        i = r['identity']
        if not i: continue
        _, stat, item, scope = i
        it, sc = ('' if item == 0 else _N.get(item)), _N.get(scope)
        if it in TIERS and sc in RANGES:
            courses.setdefault((sc, it), {})[stat] = (r['table'], r['index'], r['value'])
        elif (stat in _COUNTERS or stat == _UNLOCKED_COUNTER) and it is not None and sc is not None:
            counters.append((stat, it, sc, r['table'], r['index'], r['value']))
    return courses, counters


def courses(save):
    """[{'course', 'label', 'medal', 'medal_text', 'unlocked', 'completed'}] for the courses this save has."""
    found, _ = _index(save)
    out = []
    for c in sorted(found, key=lambda c: (RANGES.index(c[0]), TIERS.index(c[1]))):
        d = found[c]
        if _HM not in d: continue
        m = d[_HM][2]
        out.append({'course': c, 'label': label(c), 'medal': m, 'medal_text': MEDALS.get(m, str(m)),
                    'unlocked': bool(d.get(_UNL, (0, 0, False))[2]), 'completed': d.get(_DONE, (0, 0, 0))[2]})
    return out


def _recount(kind, item, scope, medal):
    sel = [c for c in medal if (scope == 'story000' or c[0] == scope or (scope in LOCATIONS and c[0].startswith(scope)))
           and (not item or c[1] == item)]
    if kind == 'total': return sum(max(medal[c] - 1, 0) for c in sel)
    return sum(1 for c in sel if medal[c] >= kind)


def gold(save, wanted):
    """Stage gold for the given courses ((range, tier) pairs): HighestMedal 4 where lower, unlocked, at least one
    completion. Medal counters are recounted from all courses (never lowered); the courses-unlocked counter rises by
    the number of courses newly unlocked. Returns the number of courses changed."""
    found, counters = _index(save)
    wanted = list(dict.fromkeys(tuple(c) for c in wanted))
    bad = [c for c in wanted if c not in found or _HM not in found[c]]
    if bad: raise ValueError(f'Not a shooting-range course in this save: {bad[0]}')
    obj = save.block(stats.STATS_BLOCK)
    medal = {c: d[_HM][2] for c, d in found.items() if _HM in d}
    changed = 0
    for c in wanted:
        d = found[c]; touched = False
        if medal[c] < GOLD:
            stats._set_typed(obj, d[_HM][0], d[_HM][1], GOLD, d[_HM][2]); medal[c] = GOLD; touched = True
        if _UNL in d and not d[_UNL][2]:
            stats._set_typed(obj, d[_UNL][0], d[_UNL][1], True, d[_UNL][2]); touched = True
        if _DONE in d and d[_DONE][2] < 1:
            stats._set_typed(obj, d[_DONE][0], d[_DONE][1], 1, d[_DONE][2]); touched = True
        changed += touched
    if not changed: return 0
    for stat, item, scope, table, index, value in counters:
        if stat == _UNLOCKED_COUNTER:
            if scope != 'story000' and scope not in LOCATIONS: continue
            add = sum(1 for c in wanted if (scope == 'story000' or c[0].startswith(scope)) and _UNL in found[c]
                      and not found[c][_UNL][2] and (not item or c[1] == item))
            new = value + add
        else:
            new = max(value, _recount(_COUNTERS[stat], item, scope, medal))
        if new != value: stats._set_typed(obj, table, index, new, value)
    save.stage(stats.STATS_BLOCK, obj)
    return changed
