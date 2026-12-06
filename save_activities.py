"""Story activity records for the selected snapshot."""

from math import fsum
from struct import pack, unpack

import challenges
import completion
import character
import collectibles
from hashdb_structure_data import ROBBERY_LOCATIONS
from inventory import BLOCK, MAIN_TABLE, groups, records
from inventory_tree import insert_group
from jsav import joaat
from money import _all_guids
import stats


_GYMS = tuple(joaat('document_membership_gym_' + name) for name in (
    'ajax', 'bayside', 'aichi', 'majestic_hotel', 'ocean_beach', 'vice7', 'zenith', 'zenith_y_hotel'))
_SPOTS = (
    0x2EEB9DDD, 0x4E7CB866, 0x555FEAC5, 0x64A7F37A, 0x67C08F86, 0x7C6A1448,
    0x8335543E, 0x8C9BB4AB, 0x9132E266, 0xA0CFDD13, 0xA3088621, 0xAAACF0CD,
    0xB448A8A1, 0xBA2D8FCE, 0xC37FA272, 0xC7A54F5A, 0xE7DB6B29, 0xEA10142F,
)
_STORY = joaat('story000')
_HOOP_TOTAL = 'basketballhoopalllocations'
_HOOP_STATS = ('hoopfound', 'hoopscored')
# Game hoop numbering from the maps cross-referenced in Save Garage's hoop research.
_HOOP_COUNTIES = {
    'vicedale': (0, 3, 8, 10, 14, 15, 16, 17, 18, 19, 20, 23, 25, 26, 27, 28, 29, 32, 34, 36, 42, 52, 54,
                 55, 57, 58, 59, 62, 63, 64, 67, 69, 71, 72, 73, 74, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88,
                 89, 94, 98),
    'mariana': (1, 5, 6, 9, 11, 13, 33, 35, 37, 40, 41, 43, 44, 47, 48, 60, 95, 96),
    'kelly': (4, 7, 22, 31, 45, 50, 53, 68, 75, 77, 90, 91, 92, 93),
    'leonard': (12, 21, 30, 38, 46, 49, 51, 56, 61, 66, 70, 76, 78, 99),
    'lummox': (2, 24, 39, 65, 97),
}
_HOOP_COUNTY_LABELS = {
    number: ('Vice-Dale' if county == 'vicedale' else county.title())
    for county, numbers in _HOOP_COUNTIES.items() for number in numbers
}


def _stat_lookup(save):
    rows = {}
    for row in stats.all_rows(save):
        if row['identity']:
            rows.setdefault(row['identity'][1:], []).append(row)
    return rows


def _row(rows, base, item=0, scope=_STORY):
    identity = (joaat(base) if isinstance(base, str) else base,
                joaat(item) if isinstance(item, str) else item, scope)
    matches = rows.get(identity, ())
    if len(matches) != 1:
        raise ValueError(f'Missing or ambiguous activity statistic: {base}.')
    return matches[0]


def _set(obj, row, value):
    stats._set_typed(obj, row['table'], row['index'], value, row['value'])


def _hoop_columns(obj):
    world_key = collectibles.TABLES['world']
    tracker = obj['$0x7a47cb05']['$0xe4fcc5fa'][world_key]
    ids, states, dates = (tracker[key]['$data'] for key in
                         (collectibles.KEY, collectibles.STATE, collectibles.WHEN))
    if len(ids) != len(states) or len(ids) != len(dates):
        raise ValueError('Basketball tracker columns differ in length.')
    return ids, states, dates


def basketball_report(save):
    """Compare story scoring statistics with the world tracker."""
    statistics = _stat_lookup(save)
    ids, states, dates = _hoop_columns(save.block(collectibles.BLOCK))
    entries = {}
    for identifier, state, date in zip(ids, states, dates):
        identifier &= 0xffffffff
        if identifier in collectibles.HOOPS:
            entries.setdefault(identifier, []).append((state, date))

    def value(stat, item, kind):
        rows = statistics.get((joaat(stat), item, _STORY), ())
        if len(rows) == 1 and type(rows[0]['value']) is kind:
            return rows[0]['value']
        return None

    def show(flag):
        return {True: 'yes', False: 'no', None: 'unavailable'}[flag]

    details, discrepancies = [], []
    for stat in _HOOP_STATS:
        recorded = value(stat, joaat(_HOOP_TOTAL), int)
        flags = [value(stat, item, bool) for item in collectibles.HOOPS]
        count = sum(flag is True for flag in flags)
        available = sum(flag is not None for flag in flags)
        details.append(f'{stat}: {count} yes across {available}/100 readable flags. Saved total: {recorded if recorded is not None else "unavailable"}.')
        if available == 100 and recorded is not None and recorded != count:
            discrepancies.append(f'{stat}: saved total differs from the per-hoop flags.')

    for item, number in collectibles.HOOPS.items():
        found, scored = (value(stat, item, bool) for stat in ('hoopfound', 'hoopscored'))
        rows = entries.get(item, ())
        tracker_state = f'state {rows[0][0]}, timestamp {rows[0][1]}' if len(rows) == 1 else (
            'multiple entries' if rows else 'unavailable')
        details.append(f'Hoop {number:02d} ({item:08X}) · {_HOOP_COUNTY_LABELS[number]} · '
                       f'Found {show(found)} · Scored {show(scored)} · {tracker_state}')
    return '\n'.join(['Basketball hoops', 'The completion checklist target is 90 of 100 hoops.', '', *discrepancies, *details])


def _follow_scoring(lookup, stat_obj, scored):
    """v0.92: the basketball page's own stats follow the hoops scored. In every game-written save Shots = Jump shots +
    Layups, Shots >= hoops scored and the best streak is >= 1 once a shot is made (Save Garage 1.49 notes, checked on
    ours). So Shots and Jump shots are raised by the same amount to the hoops scored, a streak of 0 becomes 1, and with
    all 100 scored the Eris challenge flag is set. Never lowered; a missing row is skipped."""
    def row(stat, item):
        try: return _row(lookup, stat, item)
        except Exception: return None
    shots, jump = row('timesscored', 'basketball'), row('timesscored', 'basketballshot')
    if shots and jump and type(shots['value']) is int and type(jump['value']) is int and shots['value'] < scored:
        up = scored - shots['value']
        _set(stat_obj, shots, shots['value'] + up); _set(stat_obj, jump, jump['value'] + up)
    streak = row('streakbest', 'basketballscore')
    if streak and streak['value'] == 0 and type(streak['value']) is int: _set(stat_obj, streak, 1)
    eris = row('challengescompleted', 'basketball')
    if scored >= 100 and eris and eris['value'] is False: _set(stat_obj, eris, True)


def score_basketball_hoop(save, number):
    """Stage one scored hoop after checking the save's existing basketball records."""
    if type(number) is not int or not 0 <= number < 100:
        raise ValueError('Enter a hoop number from 0 to 99.')
    lookup = _stat_lookup(save)
    flags = {stat: [_row(lookup, stat, f'basketballhoop{i}') for i in range(100)]
             for stat in _HOOP_STATS}
    if any(type(row['value']) is not bool for rows in flags.values() for row in rows):
        raise ValueError('Unexpected basketball flag type.')
    found, scored = (flags[stat] for stat in _HOOP_STATS)
    if any(score['value'] and not seen['value'] for seen, score in zip(found, scored)):
        raise ValueError('The save marks a scored hoop as undiscovered.')

    stat_obj = save.block(stats.STATS_BLOCK)
    changed_counters = {}
    for stat, rows in flags.items():
        for qualifier, indices in [
            (_HOOP_TOTAL, range(100)),
            *((f'basketballhoops{county}county', indices) for county, indices in _HOOP_COUNTIES.items()),
        ]:
            counter = _row(lookup, stat, qualifier)
            old = counter['value']
            if type(old) is not int or old != sum(rows[i]['value'] for i in indices):
                raise ValueError(f'{stat} / {qualifier} differs from the per-hoop flags.')
            if number in indices and not rows[number]['value']:
                _set(stat_obj, counter, old + 1)
                changed_counters[(joaat(stat), joaat(qualifier), _STORY)] = old
        _set(stat_obj, rows[number], True)

    world = save.block(collectibles.BLOCK)
    ids, states, dates = _hoop_columns(world)
    indices = [i for i, identifier in enumerate(ids) if identifier & 0xffffffff == joaat(f'basketballhoop{number}')]
    if len(indices) != 1:
        raise ValueError('The selected hoop has no unique world tracker entry.')
    index = indices[0]
    previous = (states[index], dates[index])
    if scored[number]['value']:
        if previous != (5, 1):
            raise ValueError('The scored hoop has an unexpected world tracker entry.')
        return 0
    if previous != (0, 0):
        raise ValueError('The unscored hoop has an unexpected world tracker entry.')
    states[index], dates[index] = 5, 1

    def percentage(count):
        fraction, = unpack('<f', pack('<f', min(count, 90) / 90))
        value, = unpack('<f', pack('<f', fraction * 100))
        return value

    count = sum(row['value'] for row in scored)
    progress = _row(lookup, 'totalprogressmade', _HOOP_TOTAL)
    old_percent, new_percent = percentage(count), percentage(count + 1)
    if type(progress['value']) is not float or not abs(progress['value'] - old_percent) <= 0.0001:
        raise ValueError('The basketball checklist percentage differs from the scored total.')
    _set(stat_obj, progress, new_percent)
    overall = _row(lookup, 'totalprogressmade')
    if type(overall['value']) is not float or not 0 <= overall['value'] <= 100:
        raise ValueError('Unexpected overall checklist percentage.')
    weight = next(row.weight for row in completion.report(save)['rows'] if row.key == 'basketball')
    _set(stat_obj, overall, min(100.0, overall['value'] + (new_percent - old_percent) * weight / 100))
    _follow_scoring(lookup, stat_obj, count + 1)

    blocks = {stats.STATS_BLOCK: stat_obj, collectibles.BLOCK: world}
    challenge_obj = save.block(challenges.BLOCK)
    for group in challenges._groups(challenge_obj):
        for entry in group['$0x272d68ad']:
            if entry['$0x5b6d61b8']:
                continue
            for tracker in challenges._parts(entry.get('$0xb7440b46') or {}):
                old = changed_counters.get(challenges._ref(tracker))
                if old is not None and challenges._type(tracker) == 0x6151FB22:
                    if type(tracker.get('$0x7f35e4f5')) is not int or tracker['$0x7f35e4f5'] != old:
                        raise ValueError('A basketball challenge counter differs from its referenced statistic.')
                    tracker['$0x7f35e4f5'] = old + 1
                    blocks[challenges.BLOCK] = challenge_obj
    _stage(save, blocks)
    return 1


def robbery_report(save):
    """Read individual robbery records alongside the recorded checklist values."""
    discovery = save.block(0x940E954D)['$0x7a47cb05']['$0x940e954d']
    flags = {}
    for entry in discovery['$0xe7c7e525']:
        identifier = int(entry['$0xacec22be']['$data'], 16)
        if identifier in ROBBERY_LOCATIONS:
            value = entry['$0x56df0684']
            if identifier in flags or type(value) is not int or not 0 <= value <= 0xffffffff:
                raise ValueError(f'Ambiguous robbery record {identifier:08X}.')
            flags[identifier] = value

    lines = ['Robberies, vaults and fencing', '', 'Saved checklist values']
    keys = {'bank_jobs', 'payday_jobs', 'smash_and_grabs', 'stick_ups', 'vaults',
            'narcotics', 'jewelry', 'marked_bills', 'vehicles_fenced'}
    for row in completion.report(save)['rows']:
        if row.key in keys:
            value = 'unavailable' if row.value is None else f'{row.value:,}'
            lines.append(f'{row.label} · {value} / {row.target:,}')

    lookup = _stat_lookup(save)
    characters = (('charlucia', 'Lucia'), ('charjason', 'Jason'))
    contacts = tuple((name.lower().replace(' ', ''), name) for name in (
        'Brian', 'Donnie', 'Dunk', 'Moses', 'Pilot Pete', 'Randy', 'Raul', 'Tyrone', 'Yasmani'))
    lines.extend(('', 'Fencing earnings by character and contact'))
    for stat, label in (('solddrugs', 'Narcotics'), ('soldjewelry', 'Jewelry'),
                        ('soldcash', 'Marked bills'), ('soldvehicles', 'Vehicles')):
        lines.append(label)
        totals = []
        for owners in ((('story000', 'Story total'),), characters, contacts):
            values = []
            for owner, name in owners:
                rows = lookup.get((joaat('lifetimemoneyearned'), joaat(stat), joaat(owner)), ())
                value = rows[0]['value'] if len(rows) == 1 else None
                if type(value) is not int or value < 0:
                    value = None
                values.append(value)
                if value or owner in {'story000', 'charlucia', 'charjason'}:
                    lines.append(f'  {name} · {f"${value:,}" if value is not None else "unavailable"}')
            totals.append(sum(values) if all(value is not None for value in values) else None)
        if None not in totals and len(set(totals)) != 1:
            lines.append('  Story, character and contact totals disagree.')

    lines.extend(('', 'Location records'))
    bits = ((0x80000, 'hit'), (0x80, 'fully hit'), (0x200, 'register'),
            (0x400, 'safe'), (0x800, 'vault'))
    for identifier, (kind, name) in sorted(ROBBERY_LOCATIONS.items(), key=lambda pair: pair[1]):
        state = flags.get(identifier)
        if state is None:
            status = 'no location record'
        else:
            status = ', '.join(label for bit, label in bits if state & bit) or 'no robbery flags'
            status += f' · flags {state:08X}'
        lines.append(f'{kind} · {name} ({identifier:08X}) · {status}')
    return '\n'.join(lines)


def add_gym_memberships(save):
    inventory = save.block(BLOCK)
    story_rows = [row for row in records(inventory)
                  if row.section == MAIN_TABLE and row.group in (0, 1)]
    owned = {row.item & 0xffffffff for row in story_rows}
    missing = [item for item in _GYMS if item not in owned]
    if not missing:
        return 0

    parents = [row.uid for row in story_rows if row.group == 0
               and (row.item & 0xffffffff) == joaat('sp_player')]
    if len(parents) != 1:
        raise ValueError('The first character inventory has no unique document parent.')
    counter = _row(_stat_lookup(save), 'gymmembershipowned')
    stat_obj = save.block(stats.STATS_BLOCK)
    _set(stat_obj, counter, counter['value'] + len(missing))
    insert_group(groups(inventory)[0], parents[0],
                 [{'table': MAIN_TABLE, 'item': item, 'slot': joaat('slotid_document')} for item in missing],
                 _all_guids(inventory))
    _stage(save, {BLOCK: inventory, stats.STATS_BLOCK: stat_obj})
    return len(missing)


def complete_meditation(save):
    owner = character.active(save)
    if owner not in character.CHARACTERS:
        raise ValueError('Choose a save with Lucia or Jason as the active character.')
    lookup = _stat_lookup(save)
    flags = [_row(lookup, 0xA74BEE3D, spot) for spot in _SPOTS]
    if any(type(row['value']) is not bool for row in flags):
        raise ValueError('Unexpected meditation flag type.')
    missing = [row for row in flags if not row['value']]
    if not missing:
        return 0
    count = len(missing)
    unique = _row(lookup, 'uniquemeditations')
    total = _row(lookup, 'totalmeditations')
    solo = _row(lookup, 'totalmeditations', scope=joaat('char' + owner.lower()))
    percent = _row(lookup, 'totalprogressmade', 'uniquemeditations')
    overall = _row(lookup, 'totalprogressmade')
    stat_obj = save.block(stats.STATS_BLOCK)
    for row in missing:
        _set(stat_obj, row, True)
    for row in (unique, total, solo):
        _set(stat_obj, row, row['value'] + count)
    ratio, = unpack('<f', pack('<f', min(unique['value'] + count, 15) / 15))
    progress, = unpack('<f', pack('<f', ratio * 100))
    _set(stat_obj, percent, progress)
    checklist = completion.report(save)['rows']
    percentages = [(progress if row.key == 'meditations' else row.percent, row.weight)
                   for row in checklist]
    if all(value is not None for value, _ in percentages):
        _set(stat_obj, overall, min(100.0, fsum(value * weight / 100 for value, weight in percentages)))

    challenge_obj = save.block(challenges.BLOCK)
    updates = {(joaat(name), 0, _STORY): (row['value'], row['value'] + count)
               for name, row in (('uniquemeditations', unique), ('totalmeditations', total))}
    for group in challenges._groups(challenge_obj):
        for entry in group['$0x272d68ad']:
            if entry['$0x5b6d61b8']:
                continue
            for tracker in challenges._parts(entry.get('$0xb7440b46') or {}):
                change = updates.get(challenges._ref(tracker))
                if change and tracker.get('$0x7f35e4f5') == change[0]:
                    tracker['$0x7f35e4f5'] = change[1]

    _stage(save, {stats.STATS_BLOCK: stat_obj, challenges.BLOCK: challenge_obj})
    return count


def _stage(save, blocks):
    previous = dict(save.edits)
    try:
        for block, obj in blocks.items():
            save.stage(block, obj)
    except Exception:
        save.edits.clear()
        save.edits.update(previous)
        raise
