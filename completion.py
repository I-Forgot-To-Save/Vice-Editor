"""Read GTA VI's story-mode completion checklist and stage verified challenge edits."""

from dataclasses import dataclass
from math import fsum, isfinite

import challenges
from jsav import Save, joaat
import stats
from validation import validate_export


STORY = 'Story & Tasks'
EXPLORATION = 'Exploration & Activities'
DISCOVERY = 'Discovery'

# Targets: https://www.powerpyx.com/gta-6-100-completion-checklist-guide/
# Weights: https://leonidawaypoint.com/guides/100-completion
# The per-line percentages and their weighted sum were checked against owner saves.
# Unnamed entries use the game's stable item hash rather than a save-local table index.
@dataclass(frozen=True)
class _Requirement:
    key: str
    group: str
    label: str
    target: int
    weight: int
    progress_item: str | int
    counter: tuple[str, str] | None = None
    unit: str = 'count'
    scope: str = 'Story000'


_CHECKLIST = (
    _Requirement('story', STORY, 'Story completion', 100, 50, 'Story', unit='percent'),
    _Requirement('tasks', STORY, 'Optional tasks', 100, 6, 0x9CF7E52D, ('SideTasksCompleted', '')),
    _Requirement('gang_operations', STORY, 'Gang operations cleared', 39, 3, 'AllGangs', ('GangLocationsCleared', 'AllGangs')),
    _Requirement('bank_jobs', STORY, 'Bank jobs completed', 22, 2, 'BankRobbery', ('RobUniqueHold', 'BankRobbery')),
    _Requirement('payday_jobs', STORY, 'Payday loan jobs completed', 7, 2, 'PaydayLoanRobbery', ('RobUniqueHold', 'PaydayLoanRobbery')),
    _Requirement('smash_and_grabs', STORY, 'Smash-and-grabs completed', 34, 2, 'SmashNGrabsRobbery', ('RobUniqueHold', 'SmashNGrabsRobbery')),
    _Requirement('stick_ups', STORY, 'Stick-ups completed', 50, 2, 'HoldupsRobbery', ('RobUniqueHold', 'HoldupsRobbery')),
    _Requirement('narcotics', STORY, 'Narcotics fenced', 100_000, 2, 'SoldDrugs', ('LifetimeMoneyEarned', 'SoldDrugs'), 'money'),
    _Requirement('jewelry', STORY, 'Jewelry fenced', 100_000, 2, 'SoldJewelry', ('LifetimeMoneyEarned', 'SoldJewelry'), 'money'),
    _Requirement('marked_bills', STORY, 'Marked bills fenced', 250_000, 2, 'SoldCash', ('LifetimeMoneyEarned', 'SoldCash'), 'money'),
    _Requirement('vaults', STORY, 'Vaults hit', 8, 2, 0x7AEE1FA5, ('RobbedVaultsUnique', '')),
    _Requirement('vehicles_fenced', STORY, 'Vehicles fenced', 200_000, 2, 'SoldVehicles', ('LifetimeMoneyEarned', 'SoldVehicles'), 'money'),
    _Requirement('kenton_sets', EXPLORATION, 'Kenton treasure sets', 5, 1, 'SoldKentonTreasures', ('KentonTreasures', ''), scope='CompleteSetsFound'),
    _Requirement('card_sets', EXPLORATION, 'Collectible card sets', 15, 1, 0x09055145, ('SportCardSets', ''), scope='CompleteSetsFound'),
    _Requirement('waink_locations', EXPLORATION, 'WAiNK locations scanned', 100, 1, 'WainkLocations', ('WainkLocations', ''), scope='Found'),
    _Requirement('underwater', EXPLORATION, 'Underwater discoveries', 33, 1, 'PhotoOpsExConsUnderwaterDiscoveries', ('PhotoOpsExConsUnderwaterDiscoveries', ''), scope='Found'),
    _Requirement('books', EXPLORATION, 'Magazines, books and comics found', 30, 1, 'BooksAndMagazines', ('BooksAndMagazines', ''), scope='Found'),
    _Requirement('meditations', EXPLORATION, 'Meditation spots completed', 15, 1, 'UniqueMeditations', ('UniqueMeditations', '')),
    _Requirement('flamingos', EXPLORATION, 'Cocaine flamingos destroyed', 100, 1, 'DestructiblePinkFlamingos', ('DestructiblePinkFlamingos', ''), scope='Found'),
    _Requirement('playlists', EXPLORATION, 'Unique playlists completed', 2, 1, 'MusicMixSets', ('MusicMixSets', ''), scope='CompleteSetsFound'),
    _Requirement('styles', EXPLORATION, 'Styles discovered', 70, 1, 'styles', ('styles', ''), scope='Found'),
    _Requirement('races', EXPLORATION, 'Unique races won', 30, 1, 'UniqueRacesWon', ('UniqueRacesWon', '')),
    _Requirement('race_gold', EXPLORATION, 'Race challenge gold medals', 10, 1, 'RaceChallenges', ('NumGoldMedals', 'RaceChallenges')),
    _Requirement('range_gold', EXPLORATION, 'Shooting range gold medals', 42, 1, 'ShootingRangeGoldMedals', ('ShootingRangeGoldMedals', '')),
    _Requirement('arcade', EXPLORATION, 'Video games played', 4, 1, 'ArcadeGameAny', ('NumArcadeGameTypesStarted', ''), scope='ArcadeGameAny'),
    _Requirement('pool', EXPLORATION, 'Pool opponents defeated', 5, 1, 'Pool', ('OpponentsDefeated', 'Pool')),
    _Requirement('mini_golf', EXPLORATION, 'Mini golf locations played', 2, 1, 'GolfCoursesCompleted', ('GolfCoursesCompleted', '')),
    _Requirement('basketball', EXPLORATION, 'Basketball hoops scored', 90, 1, 'BasketballHoopAllLocations', ('HoopScored', 'BasketballHoopAllLocations')),
    _Requirement('drones', EXPLORATION, 'Drone time trials completed', 42, 1, 'DroneRacesRoutesCompleted', ('DroneRacesRoutesCompleted', '')),
    _Requirement('stunts', EXPLORATION, 'Stunts completed', 300, 1, 'TotalStunts', ('UniqueStuntsCompleted', 'TotalStunts')),
    _Requirement('challenges', EXPLORATION, 'Story challenges completed', challenges.PROGRESS_BASE, 1, 'ChallengesCompleted', ('ChallengesCompleted', '')),
    _Requirement('target_decks', EXPLORATION, "Bret's target decks completed", 15, 1, 'HuntingSetsCompleted', ('HuntingSetsCompleted', '')),
    _Requirement('vehicles', DISCOVERY, 'Base-model vehicles scanned', 200, 1, 0x7FDAF325, ('Studied', 'VehiclesBaseOnly')),
    _Requirement('weapons', DISCOVERY, 'Standard-issue weapons found', 50, 1, 0x7F85CC27, ('Studied', 'WeaponsBaseOnly')),
    _Requirement('animals', DISCOVERY, 'Animals studied', 100, 1, 0xE759C3F0, ('Studied', 'Animals')),
)


@dataclass(frozen=True)
class Progress:
    key: str
    group: str
    label: str
    value: int | float | None
    target: int
    weight: int
    unit: str
    percent: float | None
    editable: bool
    inferred: bool
    note: str = ''

    @property
    def earned_weight(self):
        if self.value is not None:
            return self.weight * min(1, max(0, self.value / self.target))
        if self.percent is not None:
            return self.weight * self.percent / 100
        return None


def _hash(name):
    return joaat(name) if isinstance(name, str) and name else name or 0


def _wanted_stats():
    progress = {_hash(req.progress_item) for req in _CHECKLIST} | {0}
    rows = {(_hash('TotalProgressMade'), item, _hash('Story000')) for item in progress}
    rows.update(
        (_hash(req.counter[0]), _hash(req.counter[1]), _hash(req.scope))
        for req in _CHECKLIST if req.counter
    )
    return rows


_WANTED_STATS = _wanted_stats()


def _stat_entries(save):
    """Read selected values by hash, treating absent and ambiguous rows as unavailable."""
    try:
        block = save.block(stats.STATS_BLOCK)[stats.ROOT]['$0x0635cbd9']
        keys = [block[k]['$data'] for k in (stats.STAT_NAMES, stats.ITEM_NAMES, stats.SCOPE_NAMES)]
    except KeyError:
        return {}
    values = {}
    for table in stats.TYPED:
        if table not in block:
            continue
        try:
            cols = [block[table][c] for c in stats.COLS]
            cols = [col['$data'] if isinstance(col, dict) else col for col in cols]
            if len({len(col) for col in cols}) != 1:
                continue
        except (KeyError, TypeError):
            continue
        for index, (i, j, k, value) in enumerate(zip(*cols)):
            ids = (i, j, k)
            if any(type(index) is not int or not 0 <= index < len(names)
                   for index, names in zip(ids, keys)):
                continue
            key = tuple(names[index] & 0xffffffff if col != 1 or index else 0
                        for col, (index, names) in enumerate(zip(ids, keys)))
            if key in _WANTED_STATS:
                values[key] = (table, index, value) if key not in values else None
    return values



def _stat_values(save):
    return {key: entry[2] for key, entry in _stat_entries(save).items() if entry is not None}

def _percent(value):
    if type(value) is float and isfinite(value) and value >= 0:
        return min(value, 100.0)
    return None


def _challenge_flags(save):
    if challenges.BLOCK not in save.entries:
        return None
    try:
        entries = [(h, done) for h, _, _, _, done, named in challenges.rows(save) if named]
    except (KeyError, TypeError, ValueError):
        return None
    flags = dict(entries)
    return flags if len(flags) == len(entries) else None


def report(save):
    """Return the cached total, weighted line total, and all 35 checklist rows.

    A line with neither a value nor a saved percentage leaves the weighted total unavailable.
    The read-only report makes no changes to the cached overall percentage.
    """
    values = _stat_values(save)
    stat = _hash('TotalProgressMade')
    story = _hash('Story000')
    recorded = _percent(values.get((stat, 0, story)))
    flags = _challenge_flags(save)
    rows = []
    for req in _CHECKLIST:
        percent = _percent(values.get((stat, _hash(req.progress_item), story)))
        count = None
        if req.counter:
            name, item = req.counter
            counter = values.get((_hash(name), _hash(item), _hash(req.scope)))
            if type(counter) is int and counter >= 0:
                count = counter
        inferred = False
        if req.unit == 'percent':
            count = percent
        elif count is None and percent is not None:
            scaled = percent * req.target / 100
            if abs(scaled - round(scaled)) < 1e-4:
                count = round(scaled)
                inferred = True
        note = 'Target reached; the exact total is unavailable.' if inferred and percent == 100 else ''
        if req.key == 'story':
            note = 'Story progress is driven by mission records.'
        editable = (req.key not in {'story', 'challenges'} and percent is not None
                    and stats.STATS_BLOCK not in save.readonly)
        if editable:
            note = 'Edits recorded progress. The game may recalculate it.'
        if req.key == 'challenges' and flags is not None and count is not None:
            done = sum(flags.values())
            if done != count:
                note = f'Challenge flags show {done}; the saved checklist counter shows {count}.'
            elif percent is None or abs(percent - min(count / req.target * 100, 100)) > 1e-4:
                note = 'Challenge progress percentage and counter disagree.'
            elif not inferred and count < req.target <= len(flags):
                editable = not ({challenges.BLOCK, stats.STATS_BLOCK} & save.readonly)
        rows.append(Progress(req.key, req.group, req.label, count, req.target,
                             req.weight, req.unit, percent, editable, inferred, note))
    missing = tuple(row.label for row in rows if row.earned_weight is None)
    projected = None if missing else min(100.0, fsum(row.earned_weight for row in rows))
    return {'recorded_percent': recorded, 'projected_percent': projected,
            'missing': missing, 'rows': tuple(rows)}


def complete_activity(save, key, target=None):
    """Stage a supported checklist count, preserving unrelated progression."""
    if key == 'range_gold':
        # v0.66: gold the courses themselves (recounting every medal counter) before the checklist row, so the
        # counter never claims medals no course holds (the tool-made (5).zip state).
        import shooting_range
        rows = shooting_range.courses(save)
        if len(rows) == 42:
            want = 42 if target is None else target
            have = sum(1 for r in rows if r['medal'] >= shooting_range.GOLD)
            if type(want) is int and want > have:
                before = dict(save.edits)
                try:
                    shooting_range.gold(save, [r['course'] for r in rows if r['medal'] < shooting_range.GOLD][:want - have])
                    return set_recorded_progress(save, key, target)
                except Exception:
                    save.edits.clear(); save.edits.update(before); raise
    if key == 'vehicles':
        # v0.67: list the vehicles themselves (page counters, totals and percentage follow), so the counter never
        # claims models the compendium does not hold. Falls back to the counter-only edit on an unusual save.
        import vehicle_compendium
        want = 200 if target is None else target
        before = dict(save.edits)
        try:
            vehicle_compendium.discover(save, want)
            row = next(row for row in report(save)['rows'] if row.key == key)
            if row.value is not None and row.value >= want:
                return 1
        except ValueError:
            pass
        save.edits.clear(); save.edits.update(before)
    if key == 'stunts' and target is None:
        # v0.78: mark the stunts themselves (per-type counters, percentage, numfound and discovery bits follow), so the
        # counter never claims stunts no stunt row holds. Falls back to the counter-only edit on an unusual save.
        import stunts
        before = dict(save.edits)
        try:
            stunts.complete(save, everything=True)
            if sum(d for d, _, _ in stunts.summary(save).values()) >= stunts.FOR_100:
                return 1
        except (ValueError, KeyError, TypeError):
            pass
        save.edits.clear(); save.edits.update(before)
    if key in ('bank_jobs', 'payday_jobs', 'smash_and_grabs', 'stick_ups') and target is None:
        # v0.80: flag the robbery locations themselves (counters and percentage follow), so the counter never claims
        # locations no FlagState entry holds. Falls back to the counter-only edit on an unusual save.
        import robberies
        before = dict(save.edits)
        try:
            if robberies.fully_hit(save, [t for t, v in robberies.TYPES.items() if v[3] == key]) >= 0:
                row = next(row for row in report(save)['rows'] if row.key == key)
                if row.value is not None and row.value >= row.target:
                    return 1
        except (ValueError, KeyError, TypeError):
            pass
        save.edits.clear(); save.edits.update(before)
    if key != 'challenges':
        return set_recorded_progress(save, key, target)
    row = next(row for row in report(save)['rows'] if row.key == key)
    default_goal = target is None
    target = row.target if default_goal else target
    if type(target) is not int or target < 0 or target > row.target:
        raise ValueError(f'Enter a whole number from 0 to {row.target}')
    if row.value is not None and row.value >= target and not row.note:
        if target < row.value and not default_goal:
            raise ValueError('This editor can only add completed challenges')
        return 0
    if not row.editable:
        raise ValueError(row.note or 'Challenge progress cannot be edited in this save')
    flags = _challenge_flags(save)
    needed = target - row.value
    ids = [h for h, done in flags.items() if not done][:needed]
    before = dict(save.edits)
    try:
        completed = challenges.complete(save, ids)
        result = next(row for row in report(save)['rows'] if row.key == key)
        expected_percent = target / row.target * 100
        if (completed != needed or result.note or result.value != target or result.percent is None
                or abs(result.percent - expected_percent) > 1e-4):
            raise ValueError('Challenge completion counters did not match the staged change')
        validate_export(save)
    except Exception:
        save.edits.clear()
        save.edits.update(before)
        raise
    return completed


def set_recorded_progress(save, key, target=None):
    """Edit existing checklist statistics, preserving gameplay and reward records."""
    req = next((item for item in _CHECKLIST if item.key == key), None)
    if req is None or key in {'story', 'challenges'} or stats.STATS_BLOCK in save.readonly:
        raise ValueError('This progress row cannot be edited')
    target = req.target if target is None else target
    allowed = (int, float) if req.unit == 'percent' else (int,)
    if type(target) not in allowed or not 0 <= target <= req.target:
        raise ValueError(f'Enter a value between 0 and {req.target:g}')
    entries = _stat_entries(save)
    obj = save.block(stats.STATS_BLOCK)
    _write_progress(obj, entries, req, target)
    save.stage(stats.STATS_BLOCK, obj)
    return 1


def _write_progress(obj, entries, req, target):
    progress = entries.get((_hash('TotalProgressMade'), _hash(req.progress_item), _hash('Story000')))
    if not progress or _percent(progress[2]) is None:
        raise ValueError('This snapshot has no writable checklist percentage')
    table, index, old = progress
    stats._set_typed(obj, table, index, target / req.target * 100, old)
    if req.counter:
        name, item = req.counter
        counter = entries.get((_hash(name), _hash(item), _hash(req.scope)))
        if counter and type(counter[2]) is int and counter[2] >= 0:
            table, index, old = counter
            stats._set_typed(obj, table, index, target, old)


def complete_checklist(save):
    """Fill mapped checklist rows and the corresponding challenge flags."""
    original = dict(save.edits)
    try:
        progress = report(save)
        challenge = next(row for row in progress['rows'] if row.key == 'challenges')
        if challenge.editable:
            complete_activity(save, 'challenges')
        if stats.STATS_BLOCK not in save.entries or stats.STATS_BLOCK in save.readonly:
            return report(save)
        entries = _stat_entries(save)
        obj = save.block(stats.STATS_BLOCK)
        mapped = {row.key for row in progress['rows'] if row.editable and row.key != 'challenges'}
        for req in _CHECKLIST:
            if req.key in mapped:
                _write_progress(obj, entries, req, req.target)
        if mapped:
            save.stage(stats.STATS_BLOCK, obj)
        result = report(save)
        overall = entries.get((_hash('TotalProgressMade'), 0, _hash('Story000')))
        if overall and type(overall[2]) is float and result['projected_percent'] is not None:
            table, index, old = overall
            stats._set_typed(obj, table, index, min(100.0, result['projected_percent']), old)
            save.stage(stats.STATS_BLOCK, obj)
        return report(save)
    except Exception:
        save.edits.clear()
        save.edits.update(original)
        raise


def complete_challenges(save):
    return complete_activity(save, 'challenges')


def preview_completion(save, key):
    """Project a checklist edit using an isolated copy that includes current staged edits."""
    candidate = Save(save.raw)
    candidate.edits.update(save.edits)
    complete_activity(candidate, key)
    return report(candidate)


def apply_reference_stats(save):
    """Apply the reference checklist values by stat, item and scope hash."""
    from completion_preset_data import VALUES
    import shooting_range

    # v0.66: the reference sets the Story000 gold counter to 42; gold the 42 courses first so every per-range,
    # per-location and per-tier medal counter agrees with it (the game-played rule, research/range_rule.py).
    courses = shooting_range.courses(save)
    range_changed = shooting_range.gold(save, [c['course'] for c in courses]) if len(courses) == 42 else 0
    entries = _stat_entries(save)
    obj = save.block(stats.STATS_BLOCK)
    changed = skipped = 0
    for key, value in VALUES.items():
        entry = entries.get(key)
        if entry is None or type(value) is not type(entry[2]):
            skipped += 1
            continue
        table, index, old = entry
        if value != old:
            stats._set_typed(obj, table, index, value, old)
            changed += 1

    # Derive the cache from stored checklist percentages. The reference
    # snapshot's raw activity counters can legitimately disagree with those.
    progress = _hash('TotalProgressMade')
    story = _hash('Story000')
    percentages = []
    for req in _CHECKLIST:
        key = (progress, _hash(req.progress_item), story)
        entry = entries.get(key)
        if entry is None:
            break
        value = VALUES.get(key, entry[2])
        percent = _percent(value if type(value) is type(entry[2]) else entry[2])
        if percent is None:
            break
        percentages.append(req.weight * percent / 100)
    overall = entries.get((progress, 0, story))
    if len(percentages) == len(_CHECKLIST) and overall and type(overall[2]) is float:
        table, index, old = overall
        total = round(min(100.0, fsum(percentages)), 6)
        if total != old:
            stats._set_typed(obj, table, index, total, old)
            changed += 1
    if changed:
        save.stage(stats.STATS_BLOCK, obj)
    return changed + range_changed, skipped


def repair_reference_stats(save, scope=None, *, rng=None):
    """Replace retired bulk preset values with matching named reference stats."""
    from collections import Counter
    from random import Random
    from completion_preset_data import RECOVERY_STATS
    from money import STAT_CHECKING, STAT_CASH, STAT_CASH_PLUS_CHECKING, STAT_SAVINGS

    rng = rng if rng is not None else Random()
    markers = {
        'small number (0-255)': {255},
        'short number': {99, 32767},
    }
    rows = stats.all_rows(save)
    identities = Counter(row['identity'] for row in rows)
    obj = save.block(stats.STATS_BLOCK)
    names = obj[stats.ROOT]['$0x0635cbd9'][stats.STAT_NAMES]['$data']
    money_ids = {names[index] & 0xffffffff for index in
                 (STAT_CHECKING, STAT_CASH, STAT_CASH_PLUS_CHECKING, STAT_SAVINGS)
                 if index < len(names)}
    changed = skipped = 0
    for row in rows:
        table, index = row['table'], row['index']
        if scope is not None and (table, index) not in scope:
            continue
        value = row['value']
        if type(value) not in (int, float) or value not in markers.get(row['kind'], {9_999_999}):
            continue
        identity = row['identity']
        reference = RECOVERY_STATS.get(identity)
        if (identity is None or identities[identity] != 1 or type(reference) is not type(value)
                or row['stat'] in {'TotalProgressMade', 'ChallengesCompleted'}
                or identity[1] in money_ids
                or row['stat'] in {'BankBalance', 'CashInWallet', 'CashInBank'}):
            skipped += 1
            continue
        # These activity counts are separate from checklist targets and money.
        if row['stat'] == 'Bullseyes' and row['scope'] != 'Story000' and 10 <= reference < 1000:
            spread = max(1, reference // 10)
            reference += rng.randint(-spread, spread)
        if reference != value:
            stats._set_typed(obj, table, index, reference, value)
            changed += 1
    if changed:
        save.stage(stats.STATS_BLOCK, obj)
    return changed, skipped
