"""Map exploration (v0.36, experimental): the fog of war over Leonida.

Block 6AC593CA (RESEARCH.md v0.36) lists the map areas you have uncovered: entries (BF2C8A79 area id, 9E96C714 state).
State 1 = one of the 837 small areas, state 2 = one of the 52 regions (Vice Beach, Grassrivers...); the ids are the
map area polygons (map_data.py). Every id in both sample snapshots is one of
them, with the matching state; between the snapshots 29 areas were added and none removed. The game writes the list
in its own (hash) order, so new entries are appended. Revealing never removes or changes existing entries.
v0.38: the gated area 86BAC1F1 (extra condition record in the game data) is absent from every save, including a fully
uncovered map the game loaded and saved, so Reveal leaves it for the game; it counts once the game adds it.
"""
from map_data import AREAS, REGIONS, GATED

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


def reveal(save, areas=True, regions=True):
    """Uncover every missing area and/or region. Returns the number of entries added."""
    if BLOCK not in save.entries: raise ValueError('This save has no map exploration block')
    obj = save.block(BLOCK)
    if obj[PATH[0]][PATH[1]].get(SCHEMA) != 9:
        raise ValueError('Unrecognized fog schema; expected version 9')
    lst = _list(obj); have = {e[ID] & 0xffffffff for e in lst}
    # Entries outside the two lists (e.g. 39800FAC from gameshapes 002411 in the nephew's save) are kept as they are.
    signed = any(e[ID] < 0 for e in lst)
    add = ([(a, AREA) for a in AREAS if a not in have and a not in GATED] if areas else []) + ([(r, REGION) for r, _ in REGIONS if r not in have] if regions else [])
    for h, st in add: lst.append({ID: h - 2**32 if signed and h >= 2**31 else h, STATE: st})
    if add: save.stage(BLOCK, obj)
    return len(add)
