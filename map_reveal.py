"""Map exploration (v0.36, experimental): the fog of war over Leonida.

Block 6AC593CA (RESEARCH.md v0.36) lists the map areas you have uncovered: entries (BF2C8A79 area id, 9E96C714 state).
State 1 = one of the 837 small areas, state 2 = one of the 52 regions (Vice Beach, Grassrivers...); the ids are the
map area polygons (map_data.py). Every id in both sample snapshots is one of
them, with the matching state; between the snapshots 29 areas were added and none removed. The game writes the list
in its own (hash) order, so new entries are appended. Revealing never removes or changes existing entries.
v0.38: the gated area 86BAC1F1 (extra condition record in the game data) is absent from every save, including a fully
uncovered map the game loaded and saved, so Reveal leaves it for the game; it counts once the game adds it.
"""
from map_data import AREAS, REGIONS as _REGIONS, GATED

REGION_NAMES = {  # v0.84: joaat(region_<name>) -> the game's place name (all 52 checked against REGIONS)
    0x043FCFC9: 'Richard Barebone National Park',
    0x06A92CEE: 'North Mariana County',
    0x06E05C4B: 'Hyde Island',
    0x078E106C: 'Buckskin Swamp',
    0x0B8D34D9: 'Corsair Key',
    0x17B47BC6: 'East Lummox County',
    0x19D1F577: 'Vice Beach',
    0x290261AD: 'Mile Zero Air Station',
    0x2D5A9574: 'Watson Bay',
    0x391F98C4: 'Bobcat Key',
    0x3D22D248: 'Vice City',
    0x3E87E216: 'Bel Point',
    0x3F961E26: 'Manifest Canyon',
    0x415E35D6: 'Saint Attaway Islands',
    0x4B7B641A: 'Waning Sands',
    0x4FBD2782: 'Capri',
    0x507F928E: 'Crude Islands',
    0x55329DD9: 'Little Hardin Island',
    0x56F8964B: 'West Vice-Dale County',
    0x594A3502: 'Grassrivers',
    0x5E9B9F76: 'Gellhorn',
    0x6AD3A80E: 'South Leonard County',
    0x6F6FC62E: 'VCIA',
    0x7C331E5D: 'Ambrosia',
    0x8FED0E6D: 'Maroon Key',
    0x934FB564: 'Moreau',
    0x98E72FD5: 'Grayson',
    0x9E851AB5: 'Emerald Springs',
    0xA8F27383: 'Draper Island',
    0xAB6F999E: 'Millport',
    0xABD717C3: 'Sandbars',
    0xAC9A97BB: 'Southwest Lummox County',
    0xACE4A350: 'Riquezas Keys',
    0xC27A272E: 'Wild Hog Point',
    0xC35DB71D: 'Southwind',
    0xCD4716BD: 'Belville',
    0xCDC7967F: 'South Vice-Dale County',
    0xD07BE7E5: 'Hamlet',
    0xD47916D2: 'North Kelly County',
    0xDA3BAF92: 'Frogswater',
    0xDED56FD9: 'Abismo Key',
    0xE1A9EA46: 'Kalaga',
    0xE3B082B9: 'Zephyr Islands',
    0xEA4E29FD: 'Frampton Islands',
    0xEACF7DF7: 'Port Gellhorn',
    0xECF8F604: 'Shoeless Keys',
    0xED27EEB4: 'Permit Keys',
    0xED7D8EC8: 'Bonanza',
    0xEEDD0B38: 'Key Lento',
    0xF2419C98: 'South Kelly County',
    0xF644DF84: 'North Leonard County',
    0xFD8FCA46: 'Featherstone Islands',
}
REGIONS = tuple((r, n or REGION_NAMES.get(r, '')) for r, n in _REGIONS)

BLOCK = 0x6AC593CA
PATH = ('$0x7a47cb05', '$0x6ac593ca', '$0x31bfd061')
ID, STATE = '$0xbf2c8a79', '$0x9e96c714'
AREA, REGION = 1, 2
ALTERNATE_AREA = 0x39800FAC
SCHEMA = '$0x3521b964'


def _list(obj):
    for k in PATH: obj = obj[k]
    return obj


def found(save):
    """{area id: state} uncovered in this snapshot."""
    return {e[ID] & 0xffffffff: e[STATE] for e in _list(save.block(BLOCK))}


def status(save):
    """(areas found, areas to find (836, or 837 once the game adds the gated one), regions found, 52, [(region name, found?)])."""
    f = found(save)
    active = [area for area in AREAS if area not in GATED or area in f]
    if ALTERNATE_AREA in f and not any(area in f for area in GATED):
        active.append(ALTERNATE_AREA)
    return (sum(1 for a in active if a in f), len(active), sum(1 for r, _ in REGIONS if r in f), len(REGIONS),
            [(n or f'Region {r:08X}', r in f) for r, n in REGIONS])


# v0.84: "Region visited" (stats 'Stat 82', item region_<name>, Story000, bool). In every game save a visited region is
# on the map list (15/15 distinct states), and the two game-written whole-map saves have all 52 visited, while saves
# revealed by tools hold 889 entries with 7-8 visited: the map trophy ("Reveal every region") needs the visits
# (Save Garage 1.50 notes, PS5 report). LEAVE_PREFER: a small key the highway passes, left out so the game uncovers
# it and awards the trophy when the player drives in (PS5: entering the region left popped the trophy).
VISITED = 'Stat 82'
LEAVE_PREFER = ('Saint Attaway Islands', 'Maroon Key', 'Abismo Key', 'Corsair Key', 'Bobcat Key', 'Millport',
                'Waning Sands', 'Belville', 'Emerald Springs', 'Hamlet')


def leave_choices(save):
    """[(region id, name)] regions not on the map yet (only those can be left), preferred first."""
    f = found(save)
    out = [(r, n) for r, n in REGIONS if r not in f and n]
    return sorted(out, key=lambda x: (LEAVE_PREFER.index(x[1]) if x[1] in LEAVE_PREFER else 99, x[1]))


def _visit(save, skip):
    import stats
    from jsav import joaat
    regions = {r for r, _ in REGIONS} - {skip}
    n = 0
    for r in stats.all_rows(save):
        if r['stat'] == VISITED and r['scope'] == 'Story000' and r['value'] is False and                 joaat(str(r['item']).lower()) & 0xffffffff in regions:
            stats.set_any(save, r['table'], r['index'], True, False); n += 1
    return n


def reveal(save, areas=True, regions=True, *, visit=True, leave=None):
    """Uncover every missing area and/or region. Returns the number of entries added.
    v0.84: visit=True also marks the regions visited (the trophy's condition); leave = a region id not on the map yet
    to keep out of both, so the game uncovers it itself."""
    if leave is not None and leave in found(save):
        raise ValueError('That region is already on the map; only a region not uncovered yet can be left.')
    if BLOCK not in save.entries: raise ValueError('This save has no map exploration block')
    obj = save.block(BLOCK)
    if obj[PATH[0]][PATH[1]].get(SCHEMA) != 9:
        raise ValueError('Unrecognized fog schema; expected version 9')
    lst = _list(obj); have = {e[ID] & 0xffffffff for e in lst}
    # Entries outside the two lists (e.g. 39800FAC from gameshapes 002411 in the nephew's save) are kept as they are.
    signed = any(e[ID] < 0 for e in lst)
    add = ([(a, AREA) for a in AREAS if a not in have and a not in GATED] if areas else []) + ([(r, REGION) for r, _ in REGIONS if r not in have and r != leave] if regions else [])
    for h, st in add: lst.append({ID: h - 2**32 if signed and h >= 2**31 else h, STATE: st})
    before = dict(save.edits)
    try:
        if add: save.stage(BLOCK, obj)
        if regions and visit: _visit(save, leave)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return len(add)
