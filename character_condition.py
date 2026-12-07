"""Character condition fields validated against decoded story saves.

The active-player block names health as fHealth. The PlayerCharacter block
holds relationship, relationshipLevel, relationshipLocked, and each
character's temperamentLevelProgress. Those names were verified against
their case-sensitive save key hashes.

The wardrobe records store fArmour and fMaxArmour for each armor slot.
The supplied saves have either no armor capacity or one 150-point slot
per character. A refill uses the capacity in that save's existing slot.
"""

from dataclasses import dataclass
import math
import re

import character
from jsav import decode, encode, joaat
import stats


_PLAYER_BLOCK = 0xE528FE31
_HEALTH = '$0x0834e1d0'
_HEALTH_RANGE = (0, 240)
_CHARACTER_BLOCK = 0x22A87829
_CHARACTERS = '$0xdad204f6'
_NAME = '$0xacec22be'
_TEMPERAMENT = '$0x177caa16'
_TEMPERAMENT_RANGE = (-100.0, 4.0)
_RELATIONSHIP = '$0xab1347a3'
_RELATIONSHIP_LEVEL = '$0x650b110b'
_RELATIONSHIP_LOCKED = '$0x5a51aa09'
_RELATIONSHIP_DISABLED = '$0xa166f47a'
# v0.78: relationshipScriptCap / relationshipScriptLowerCap (joaat-verified). The story raises the cap: 131 game
# snapshots hold cap 69 (low 22) early and cap 100 later; the score never left [low, cap]. Level 3 at score >= 95 and
# never above 3 in game-written saves (Save Garage's 4/4 is the in-game display).
_RELATIONSHIP_CAP = '$0x41319109'
_RELATIONSHIP_LOW = '$0xe32a3fbf'
_COUPLE = 'Jason and Lucia'
_WARDROBE_BLOCK = 0x9653B39D
_WARDROBE_CHARACTERS = '$0x32fe6867'
_ARMOR_SLOTS = '$0x5e8a4ee1'
_ARMOR = '$0x45b925e3'
_MAX_ARMOR = '$0x9f8e2fa0'
_WARDROBE_OWNER = re.compile(rb'"\$key"\s*:\s*"(0x[0-9a-fA-F]{8})"\s*,\s*"\$0x05d6ce7c"\s*:')
_ARMOR_ARRAY = re.compile(rb'"\$0x5e8a4ee1"\s*:\s*(\[[^\[\]]*\])')
_ARMOR_NUMBER = re.compile(rb'"\$0x45b925e3"\s*:\s*(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)')

_ARMOR_CAPACITY_NUMBER = re.compile(
    rb'"\$0x9f8e2fa0"\s*:\s*(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)'
)
_OBSERVED_ARMOR_CAPACITY = 150.0
_PHYSIQUE = 0x46F14889
_PHYSIQUE_OWNER = {'Lucia': '$0x149f1b42', 'Jason': '$0x6e3c5198'}
# v0.84: Jason's strength stops at save level 3 (level 4 on screen): a 4 written by an editor was reported stuck in
# game (low muscle, gym bugs, no way down; Save Garage 1.50 notes) and no game-written save shows Jason at 4.
_CHAR_LIMIT = {('Jason', 'strength_level'): 3}
_FITNESS = {
    'strength_level': ('muscle', 'Strength level', '$0x2c4379f2', '$0x6d5fdcac', 4),
    'cardio_level': ('cardio', 'Cardio level', '$0x381bd0ae', '$0xbbacaf36', 3),
    'focus_level': ('focus', 'Focus level', '$0xd3de8c6b', '$0x168792d9', 3),
}
_ATTRIBUTES = '$0x749dbb9e'
_MUSCLE_MASS, _MUSCLE_PER_LEVEL = '$0x98a91935', 4   # v0.66: physique muscle mass, 4 per strength level
_WEIGHT_TOP = 3   # v1.48: the weight part of the body value runs 0..3


def body_value(strength, weight):
    """The physique body value the game keeps: 4 x strength level + weight (0..3; anything else is clamped)."""
    return _MUSCLE_PER_LEVEL * strength + max(0, min(_WEIGHT_TOP, weight))


_CAPACITIES = {
    'health_capacity': (0, 'healthmax', 'Health capacity'),
    'stamina_capacity': (1, 'staminamax', 'Stamina capacity'),
    'melee_stamina_capacity': (2, 'meleestaminamax', 'Melee stamina capacity'),
    'focus_capacity': (3, 'specialabilitymax', 'Focus capacity'),
}


@dataclass(frozen=True)
class ConditionRow:
    character: str
    key: str
    label: str
    value: int | float
    minimum: float | None = None
    maximum: float | None = None
    note: str = ''

    @property
    def editable(self):
        return self.minimum is not None and self.maximum is not None


def _payload(save, block):
    return save.block(block)['$0x7a47cb05'][f'$0x{block:08x}']


def _characters(data):
    """Resolve character rows by Name without depending on their order."""
    names = {f'0x{joaat(name):08x}': name for name in character.CHARACTERS}
    result = {}
    seen = set()
    for record in data[_CHARACTERS]:
        if not isinstance(record, dict) or not isinstance(record.get(_NAME), dict):
            continue
        identifier = record[_NAME].get('$data')
        name = names.get(identifier.lower()) if isinstance(identifier, str) else None
        if name in seen:
            result.pop(name, None)
        elif name is not None:
            seen.add(name)
            result[name] = record
    return result


def _armor_records(data, name):
    owner = f'0x{character.CHARACTERS[name]:08x}'
    records = [row[_ARMOR_SLOTS] for row in data[_WARDROBE_CHARACTERS]
               if row['$key'].lower() == owner]
    if len(records) != 1 or type(records[0]) is not list:
        raise ValueError('Unrecognized armor layout')
    return records[0]


def _armor_slot(records):
    owned = []
    for index, record in enumerate(records):
        level, capacity = record[_ARMOR], record[_MAX_ARMOR]
        if type(level) is not float or type(capacity) is not float or not (math.isfinite(level) and math.isfinite(capacity) and level >= 0 and capacity >= 0):
            raise ValueError('Invalid armor values')
        if capacity > 0:
            owned.append((index, level, capacity))
    if len(owned) > 1:
        raise ValueError('More than one armor slot has a capacity')
    return next(iter(owned), None)


def _armor_array_span(raw, name, records):
    """Locate the armor array without serializing duplicate keys elsewhere in the block."""
    owner = f'0x{character.CHARACTERS[name]:08x}'.encode('ascii')
    markers = list(_WARDROBE_OWNER.finditer(raw))
    indexes = [index for index, marker in enumerate(markers) if marker[1].lower() == owner]
    if len(indexes) != 1:
        raise ValueError('Unable to locate a unique character in the raw wardrobe block')
    index = indexes[0]
    end = markers[index + 1].start() if index + 1 < len(markers) else len(raw)
    arrays = list(_ARMOR_ARRAY.finditer(raw, markers[index].end(), end))
    if len(arrays) != 1 or decode(arrays[0][1]) != records:
        raise ValueError('Unable to locate a unique armor array in the raw wardrobe block')
    return arrays[0].span(1)


def _stage_armor(save, name, field, value):
    records = _armor_records(_payload(save, _WARDROBE_BLOCK), name)
    slot, _, _ = _armor_slot(records)
    raw = save.block_bytes(_WARDROBE_BLOCK)
    start, end = _armor_array_span(raw, name, records)
    pattern = _ARMOR_NUMBER if field == _ARMOR else _ARMOR_CAPACITY_NUMBER
    numbers = list(pattern.finditer(raw, start, end))
    if len(numbers) != len(records):
        raise ValueError('Unrecognized armor number layout')
    first, last = numbers[slot].span(1)
    replacement = encode(value)
    records[slot][field] = value
    if decode(raw[start:first] + replacement + raw[last:end]) != records:
        raise ValueError('Armor edit failed read-back')
    save.stage_raw(_WARDROBE_BLOCK, raw[:first] + replacement + raw[last:])



def _capacity_entries(save, stat_rows):
    """Resolve both attribute positions and the two typed statistic rows per capacity."""
    lookup = {}
    for row in stat_rows:
        lookup.setdefault(row['identity'], []).append(row)
    entries = {}
    for name, record in _characters(_payload(save, _CHARACTER_BLOCK)).items():
        attributes = record.get(_ATTRIBUTES)
        if not isinstance(attributes, dict) or attributes.get('$content') != 'int_array':
            continue
        values = attributes.get('$data')
        if not isinstance(values, list) or len(values) != 37:
            continue
        scope = joaat('char' + name.lower())
        for key, (index, item, _) in _CAPACITIES.items():
            matches = [lookup.get(('$0x085ee24c', joaat(stat), joaat(item), scope), [])
                       for stat in ('points', 'rank')]
            if any(len(group) != 1 for group in matches):
                continue
            rows = [group[0] for group in matches]
            copies = (values[index], values[index + 30], *(row['value'] for row in rows))
            if all(type(value) is int and 0 <= value <= 100 for value in copies):
                entries[name, key] = (copies, rows)
    return entries


def _physique(obj):
    return obj['$0x24d043f2']['$0x46f14889']['$0x45a134ec']


def _fitness_entries(save, stat_rows):
    if _PHYSIQUE not in save.entries:
        return {}
    physique = _physique(save.block(_PHYSIQUE))
    lookup = {}
    for row in stat_rows:
        lookup.setdefault(row['identity'], []).append(row)
    result = {}
    for name, owner in _PHYSIQUE_OWNER.items():
        record = physique.get(owner, {})
        scope = joaat('char' + name.lower())
        for key, (item, _, level_key, points_key, limit) in _FITNESS.items():
            counters = ('currentlevel',) if item == 'muscle' else ('currentlevel', 'numlevelups', 'numleveldowns')
            found = [lookup.get(('$0x085ee24c', joaat(stat), joaat(item), scope), []) for stat in counters]
            if any(len(matches) != 1 or type(matches[0]['value']) is not int for matches in found):
                continue
            level, points = record.get(level_key), record.get(points_key)
            if type(level) is int and 0 <= level <= limit and type(points) is int and points >= 0:
                result[name, key] = (level, [matches[0] for matches in found])
    return result


def _stat(save, name, counter, item, stat_rows=None):
    """One character's leveled-stat row (stats.all_rows dict), or None."""
    rows = stats.all_rows(save) if stat_rows is None else stat_rows
    key = ('$0x085ee24c', joaat(counter), joaat(item), joaat('char' + name.lower()))
    found = [r for r in rows if r['identity'] == key and type(r['value']) is int]
    return found[0] if len(found) == 1 else None


def weight_level(save, name, stat_rows=None):
    """The weight level the game keeps in the stats (currentlevel.weight, 0..3), or None if the save has no such row."""
    r = _stat(save, name, 'currentlevel', 'weight', stat_rows)
    return max(0, min(_WEIGHT_TOP, r['value'])) if r else None


def body_problem(save, name):
    """v1.48: (strength, body value, what it should be) when the body value isn't 4 x strength + weight, else None.
    The game never works the body value out again, so a wrong one leaves the character unable to gain or lose muscle
    or fat (Save Garage, Dec 2026). Every game-written sample matches; the editors of the time left the mismatches."""
    if _PHYSIQUE not in save.entries: return None
    record = _physique(save.block(_PHYSIQUE)).get(_PHYSIQUE_OWNER[name], {})
    level, body = record.get(_FITNESS['strength_level'][2]), record.get(_MUSCLE_MASS)
    if type(level) is not int or type(body) is not int: return None
    want = body_value(level, weight_level(save, name) or 0)
    return None if body == want else (level, body, want)


def repair_body(save, name):
    """Write the body value from the strength and weight levels the save holds, and the strength into the stats copy."""
    problem = body_problem(save, name)
    if problem is None: return False
    level, _, want = problem
    obj = save.block(_PHYSIQUE); record = _physique(obj)[_PHYSIQUE_OWNER[name]]
    record[_MUSCLE_MASS] = want; record[_FITNESS['strength_level'][3]] = 0
    save.stage(_PHYSIQUE, obj)
    muscle = _stat(save, name, 'currentlevel', 'muscle')
    if muscle and muscle['value'] != level:
        stat_obj = save.block(stats.STATS_BLOCK)
        stats._set_typed(stat_obj, muscle['table'], muscle['index'], level, muscle['value'])
        save.stage(stats.STATS_BLOCK, stat_obj)
    return True


def _stage_fitness(save, name, pending):
    entries = _fitness_entries(save, stats.all_rows(save))
    body = save.block(_PHYSIQUE)
    record = _physique(body)[_PHYSIQUE_OWNER[name]]
    stat_obj = save.block(stats.STATS_BLOCK)
    for key, shown in pending.items():
        previous, stat_rows = entries[name, key]
        _, _, level_key, points_key, _ = _FITNESS[key]
        level = shown - 1
        if level != previous:
            record[level_key] = level
            record[points_key] = 0
            if key == 'strength_level' and type(record.get(_MUSCLE_MASS)) is int:
                # v1.48: the body value is 4 x strength + weight (weight 0..3; Save Garage dev notes, Dec 2026). The game
                # never works it out again, so a strength edit that drops the weight part leaves the body stuck (low
                # muscle and fat, no gain or loss). Keep the weight part and move only the strength part.
                w = weight_level(save, name)
                record[_MUSCLE_MASS] = body_value(level, record[_MUSCLE_MASS] - _MUSCLE_PER_LEVEL * previous if w is None else w)
        current = stat_rows[0]
        stats._set_typed(stat_obj, current['table'], current['index'], level, current['value'])
        if len(stat_rows) == 3:
            _, ups, downs = stat_rows
            stats._set_typed(stat_obj, ups['table'], ups['index'], level + downs['value'], ups['value'])
    save.stage(stats.STATS_BLOCK, stat_obj)
    save.stage(_PHYSIQUE, body)

def rows(save):
    """Read fields independently so an unrecognized block doesn't hide other fields."""
    result = []
    try:
        active = character.active(save)
        health = _payload(save, _PLAYER_BLOCK)[_HEALTH]
        if type(health) is float and math.isfinite(health):
            if _PLAYER_BLOCK not in save.readonly:
                lo, hi = _HEALTH_RANGE
                result.append(ConditionRow(active, 'health', 'Health on load', health, lo, hi,
                                           'Expected range. Health belongs to the active player.'))
            else:
                result.append(ConditionRow(active, 'health', 'Health on load', health,
                                           note='The active-player block cannot be rewritten in this snapshot.'))
    except (KeyError, TypeError, ValueError):
        pass

    try:
        wardrobe = _payload(save, _WARDROBE_BLOCK)
    except (KeyError, TypeError, ValueError):
        wardrobe = None
    if wardrobe is not None:
        raw = save.block_bytes(_WARDROBE_BLOCK)
        for name in character.CHARACTERS:
            try:
                records = _armor_records(wardrobe, name)
                armor = _armor_slot(records)
                if armor is None:
                    result.append(ConditionRow(name, 'armor', 'Body armor', 0.0,
                                               note='This character has no armor capacity in this snapshot.'))
                    result.append(ConditionRow(name, 'armor_capacity', 'Vest capacity', 0.0,
                                               note='Requires an existing armor slot.'))
                    continue
                _, level, capacity = armor
                _armor_array_span(raw, name, records)
                result.append(ConditionRow(name, 'armor', 'Body armor', level, 0.0, capacity,
                                           'Change the amount in the existing armor slot.'))
                limit = max(capacity, _OBSERVED_ARMOR_CAPACITY)
                bounds = (max(1.0, level), limit) if level <= limit else (None, None)
                result.append(ConditionRow(name, 'armor_capacity', 'Vest capacity', capacity, *bounds,
                                           'Capacity of the existing armor slot.'))
            except (KeyError, TypeError, ValueError, AttributeError):
                continue

    try:
        for name, record in _characters(_payload(save, _CHARACTER_BLOCK)).items():
            progress = record.get(_TEMPERAMENT)
            if type(progress) is float and math.isfinite(progress):
                bounds = (None, None) if _CHARACTER_BLOCK in save.readonly else _TEMPERAMENT_RANGE
                result.append(ConditionRow(name, 'criminal_profile', 'Criminal profile progress',
                                           progress, *bounds,
                                           note='+4 = Professional (the best), about -25 = Hardened (both read on a PS5). Lower: Violent, Psycho, Irredeemable (thresholds unknown). Lucia’s may be held by the story.'))
    except (KeyError, TypeError, ValueError):
        pass

    try:
        data = _payload(save, _CHARACTER_BLOCK)
        score, level = data[_RELATIONSHIP], data[_RELATIONSHIP_LEVEL]
        locked, disabled = data.get(_RELATIONSHIP_LOCKED), data.get(_RELATIONSHIP_DISABLED)
        if type(score) is int and type(level) is int:
            note = 'Relationship progress depends on story state.'
            if disabled is True:
                note += ' Relationship is disabled in this snapshot.'
            elif locked is True:
                note += ' Relationship is locked by story progress.'
            # v0.65: editable. Range 0-100 / 0-3 (Save Garage, Neon Tide). Score and level are written as given: in 105
            # game snapshots the level does not follow fixed score thresholds (62 and 70 are both level 2).
            cap, low = _relationship_caps(data)
            for key, label, value, bottom, top in (
                ('relationship', 'Relationship score', score, min(low, score), max(cap, score)),
                ('relationship_level', 'Relationship level', level, 0, max(3, level)),
            ):
                result.append(ConditionRow(_COUPLE, key, label, value, bottom, top, note=note))
    except (KeyError, TypeError, ValueError):
        pass
    stat_rows = []
    try:
        stat_rows = stats.all_rows(save)
        fitness = _fitness_entries(save, stat_rows)
        read_only = {_PHYSIQUE, stats.STATS_BLOCK} & save.readonly
        for (name, key), (level, _) in fitness.items():
            _, label, _, _, limit = _FITNESS[key]
            limit = _CHAR_LIMIT.get((name, key), limit)
            bounds = (None, None) if read_only else (1, max(limit, level) + 1)   # a stuck higher level stays readable
            result.append(ConditionRow(name, key, label, level + 1, *bounds,
                                       'Experimental. Updates physique and stat records.'))
    except (KeyError, TypeError, ValueError, IndexError):
        pass
    try:
        capacities = _capacity_entries(save, stat_rows)
    except (KeyError, TypeError, ValueError, IndexError):
        capacities = {}
    read_only = {_CHARACTER_BLOCK, stats.STATS_BLOCK} & save.readonly
    for (name, key), (copies, _) in capacities.items():
        bounds = (None, None) if read_only else (0, 100)
        note = 'Updates both character attributes and the points and rank statistics.'
        if len(set(copies)) != 1:
            note = 'Stored copies disagree. Applying a value synchronizes all four.'
        result.append(ConditionRow(name, key, _CAPACITIES[key][2], copies[0], *bounds, note))
    return result


def _relationship_caps(data):
    """(cap, lower cap) of the couple's score; 100 / 0 when the save has no caps."""
    cap, low = data.get(_RELATIONSHIP_CAP), data.get(_RELATIONSHIP_LOW)
    cap = cap if type(cap) is int and 0 < cap <= 100 else 100
    low = low if type(low) is int and 0 <= low <= cap else 0
    return cap, low


def max_relationship(save):
    """v0.78: the couple's relationship to the highest the story allows now: score = relationshipScriptCap, level 3
    at a cap of 95+ (else 2 from 62, as game saves show), and the locked/disabled flags cleared (Save Garage's
    override, tested on a PS5: it holds until the final mission is replayed). Returns (score, level) or None."""
    obj = save.block(_CHARACTER_BLOCK)
    data = obj['$0x7a47cb05'][f'$0x{_CHARACTER_BLOCK:08x}']
    score, level = data.get(_RELATIONSHIP), data.get(_RELATIONSHIP_LEVEL)
    if type(score) is not int or type(level) is not int:
        return None
    cap, _ = _relationship_caps(data)
    new_score = max(score, cap)
    new_level = max(level, 3 if new_score >= 95 else 2 if new_score >= 62 else level)
    flags = [k for k in (_RELATIONSHIP_LOCKED, _RELATIONSHIP_DISABLED) if data.get(k) is True]
    if (new_score, new_level) == (score, level) and not flags:
        return None
    data[_RELATIONSHIP], data[_RELATIONSHIP_LEVEL] = new_score, new_level
    for k in flags:
        data[k] = False
    save.stage(_CHARACTER_BLOCK, obj)
    return new_score, new_level


def apply(save, name, *, allow_extended=False, **changes):
    """Stage condition edits for the active player, story character, or couple."""
    if not changes:
        return False
    fields = {row.key: row for row in rows(save) if row.character == name and row.editable}
    capacity_edits = _CAPACITIES.keys() & changes.keys()
    capacities = _capacity_entries(save, stats.all_rows(save)) if capacity_edits else {}
    pending = {}
    for key, value in changes.items():
        row = fields.get(key)
        if row is None:
            raise ValueError(f'{key.replace("_", " ").capitalize()} is unavailable for this character and save layout')
        lower, upper = row.minimum, row.maximum
        integer = type(row.value) is int
        if allow_extended and key not in _CAPACITIES and key not in _FITNESS:
            if integer:
                lower, upper = 0, 2**31 - 1
            else:
                upper = float.fromhex('0x1.fffffep127')
                lower = (row.minimum if key == 'armor_capacity'
                         else -upper if key == 'criminal_profile' else 0.0)
        allowed_types = (int,) if integer else (int, float)
        if type(value) not in allowed_types or not lower <= value <= upper:
            unit = 'a whole number' if integer else 'a number'
            raise ValueError(f'{row.label} requires {unit} between {lower:g} and {upper:g}')
        if not integer:
            value = round(float(value), 6)
        current = capacities[name, key][0] if key in capacity_edits else (row.value,)
        if any(value != previous for previous in current):
            pending[key] = value

    original = dict(save.edits)
    try:
        if 'health' in pending:
            obj = save.block(_PLAYER_BLOCK)
            obj['$0x7a47cb05'][f'$0x{_PLAYER_BLOCK:08x}'][_HEALTH] = pending['health']
            save.stage(_PLAYER_BLOCK, obj)
        rel = pending.keys() & {'relationship', 'relationship_level'}
        if rel:   # v0.65: the couple's relationship lives in the PlayerCharacter block
            obj = save.block(_CHARACTER_BLOCK)
            data = obj['$0x7a47cb05'][f'$0x{_CHARACTER_BLOCK:08x}']
            if 'relationship' in pending: data[_RELATIONSHIP] = int(pending['relationship'])
            if 'relationship_level' in pending: data[_RELATIONSHIP_LEVEL] = int(pending['relationship_level'])
            save.stage(_CHARACTER_BLOCK, obj)
        pending_capacities = pending.keys() & _CAPACITIES.keys()
        if 'criminal_profile' in pending or pending_capacities:
            obj = save.block(_CHARACTER_BLOCK)
            data = obj['$0x7a47cb05'][f'$0x{_CHARACTER_BLOCK:08x}']
            if 'criminal_profile' in pending:
                _characters(data)[name][_TEMPERAMENT] = pending['criminal_profile']
            if pending_capacities:
                attributes = _characters(data)[name][_ATTRIBUTES]['$data']
                stat_obj = save.block(stats.STATS_BLOCK)
                for key in pending_capacities:
                    index = _CAPACITIES[key][0]
                    value = pending[key]
                    attributes[index] = attributes[index + 30] = value
                    for stat in capacities[name, key][1]:
                        stats._set_typed(stat_obj, stat['table'], stat['index'], value, stat['value'])
                save.stage(stats.STATS_BLOCK, stat_obj)
            save.stage(_CHARACTER_BLOCK, obj)
        fitness = {key: pending[key] for key in pending.keys() & _FITNESS.keys()}
        if fitness:
            _stage_fitness(save, name, fitness)
        if 'armor_capacity' in pending:
            amount = pending.get('armor', fields['armor'].value)
            if pending['armor_capacity'] < amount:
                raise ValueError('Vest capacity must be at least the current armor amount.')
            _stage_armor(save, name, _MAX_ARMOR, pending['armor_capacity'])
        if 'armor' in pending:
            _stage_armor(save, name, _ARMOR, pending['armor'])
    except Exception:
        save.edits.clear()
        save.edits.update(original)
        raise
    return bool(pending)


# v0.58: appearance cleanup. Dirt, sweat and wetness live in each character's record of the wardrobe block
# (9653B39D, key 86A96822), which keeps duplicate JSON keys and so is patched byte for byte like armor.
# Zero is the value the game itself writes (0 for the two dirt counters, 0.0 for sweat and wetness).
_APPEARANCE = '$0x86a96822'
_APPEARANCE_CLEAN = {
    '$0x00621e80': b'0',    # Dirtiness (clothes), 0-4001 seen
    '$0x7f35453e': b'0',    # DirtinessSkin, 0-2664 seen
    '$0x0a320cad': b'0.0',  # SweatScale, 0-0.30 seen
    '$0xb7389809': b'0.0',  # WetnessHair
    '$0xc769678b': b'0.0',  # WetnessRain
    '$0x2fd8f0da': b'0.0',  # WetnessWhole
}


def _pairs_tree(raw):
    import json
    return json.loads(raw, object_pairs_hook=lambda pairs: ('{}', pairs))


def _tree_diff(a, b, path, out):
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0] == '{}':
        if [k for k, _ in a[1]] != [k for k, _ in b[1]]:
            out.append((path, 'keys')); return
        for (k, x), (_, y) in zip(a[1], b[1]):
            _tree_diff(x, y, path + (k,), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((path, 'length')); return
        for i, (x, y) in enumerate(zip(a, b)):
            _tree_diff(x, y, path + (i,), out)
    elif type(a) is not type(b) or a != b:
        out.append((path, (a, b)))


def appearance(save, name):
    """{field key: value} for the character's dirt, sweat and wetness."""
    rows = [row for row in _payload(save, _WARDROBE_BLOCK)[_WARDROBE_CHARACTERS]
            if row['$key'].lower() == f'0x{character.CHARACTERS[name]:08x}']
    if len(rows) != 1 or not isinstance(rows[0].get(_APPEARANCE), dict):
        raise ValueError('Unrecognized appearance layout')
    record = rows[0][_APPEARANCE]
    return {key: record.get(key) for key in _APPEARANCE_CLEAN}


def clean_appearance(save, name):
    """Clear dirt, sweat and wet clothes/hair for Jason or Lucia. Returns the number of values changed."""
    if name not in character.CHARACTERS:
        raise ValueError('Only Lucia and Jason can be cleaned')
    current = appearance(save, name)
    if any(type(v) not in (int, float) or isinstance(v, bool) for v in current.values()):
        raise ValueError('Unexpected appearance value types')
    raw = save.block_bytes(_WARDROBE_BLOCK)
    owner = f'0x{character.CHARACTERS[name]:08x}'.encode('ascii')
    markers = list(_WARDROBE_OWNER.finditer(raw))
    index = [i for i, m in enumerate(markers) if m[1].lower() == owner]
    if len(index) != 1:
        raise ValueError('Unable to locate a unique character in the raw wardrobe block')
    start = markers[index[0]].end()
    end = markers[index[0] + 1].start() if index[0] + 1 < len(markers) else len(raw)
    spans = []
    for key, zero in _APPEARANCE_CLEAN.items():
        if current[key] == 0:
            continue
        pattern = re.compile(re.escape(f'"{key}"'.encode('ascii')) + rb'\s*:\s*(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)')
        found = list(pattern.finditer(raw, start, end))
        if len(found) != 1:
            raise ValueError('Unable to locate a unique appearance value')
        spans.append((found[0].span(1), zero))
    if not spans:
        return 0
    new = raw
    for (first, last), zero in sorted(spans, reverse=True):
        new = new[:first] + zero + new[last:]
    # Read-back: the only differences between the old and new block are the cleared values of this character.
    diffs = []
    _tree_diff(_pairs_tree(raw), _pairs_tree(new), (), diffs)
    if len(diffs) != len(spans) or any(not isinstance(d[1], tuple) or d[1][1] != 0 or d[0][-1] not in _APPEARANCE_CLEAN
                                        for d in diffs):
        raise ValueError('Appearance cleanup failed read-back')
    save.stage_raw(_WARDROBE_BLOCK, new)
    return len(spans)


# v0.59 EXPERIMENTAL: wounds and blood. Each character's PlayerAppearance record (9653B39D) holds ProjDecalDataList,
# the projected damage decals. Game-written saves hold 0-41 entries and an empty list in 61 records (the game clears it
# itself), so [] is a natural state. Decal type hashes are not named yet, hence experimental.
_DECALS = '$0x80f2b967'


def _list_end(raw, start):
    """Index just past the JSON array that opens at raw[start] == '['; string-aware."""
    depth, i, n, in_string = 0, start, len(raw), False
    while i < n:
        c = raw[i]
        if in_string:
            if c == 0x5C:      # backslash escapes the next byte
                i += 2; continue
            if c == 0x22:
                in_string = False
        elif c == 0x22:
            in_string = True
        elif c in (0x5B, 0x7B):
            depth += 1
        elif c in (0x5D, 0x7D):
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError('Unterminated decal list')


def decals(save, name):
    rows = [row for row in _payload(save, _WARDROBE_BLOCK)[_WARDROBE_CHARACTERS]
            if row['$key'].lower() == f'0x{character.CHARACTERS[name]:08x}']
    if len(rows) != 1 or type(rows[0].get(_DECALS)) is not list:
        raise ValueError('Unrecognized decal layout')
    return len(rows[0][_DECALS])


def clear_decals(save, name):
    """Remove wound and blood decals for Jason or Lucia. Returns the number of decals removed."""
    if name not in character.CHARACTERS:
        raise ValueError('Only Lucia and Jason can be healed')
    count = decals(save, name)
    if not count:
        return 0
    raw = save.block_bytes(_WARDROBE_BLOCK)
    owner = f'0x{character.CHARACTERS[name]:08x}'.encode('ascii')
    markers = list(_WARDROBE_OWNER.finditer(raw))
    index = [i for i, m in enumerate(markers) if m[1].lower() == owner]
    if len(index) != 1:
        raise ValueError('Unable to locate a unique character in the raw wardrobe block')
    start = markers[index[0]].end()
    end = markers[index[0] + 1].start() if index[0] + 1 < len(markers) else len(raw)
    found = list(re.compile(re.escape(f'"{_DECALS}"'.encode('ascii')) + rb'\s*:\s*(\[)').finditer(raw, start, end))
    if len(found) != 1:
        raise ValueError('Unable to locate a unique decal list')
    first = found[0].start(1); last = _list_end(raw, first)
    new = raw[:first] + b'[]' + raw[last:]
    diffs = []
    _tree_diff(_pairs_tree(raw), _pairs_tree(new), (), diffs)
    if len(diffs) != 1 or diffs[0][1] != 'length' or diffs[0][0][-1] != _DECALS:
        raise ValueError('Decal cleanup failed read-back')
    save.stage_raw(_WARDROBE_BLOCK, new)
    return count
