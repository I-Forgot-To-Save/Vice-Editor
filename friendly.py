"""Friendly wording (v1.38): one place that turns save labels into words a player knows.
(names.py is the hash -> code-name dictionary; this module turns those code names into plain words.)

who(group)       inventory group index -> 'Lucia' / 'Jason' (the editor's usual group+1 guess) or 'Group 3'
slot(label)      'D140C7B7 slotid_safehouse_storage' -> 'Safehouse storage'; 'slotid_vehicle_13' -> 'Space 13'
ammo(label)      'ammo_pistol' / 'pistol' / 'thrown_flashbang' -> 'Pistol ammo' / 'Flashbang'
"""

LIKELY_CHARACTER = {1: 'Lucia', 2: 'Jason'}     # same guess as money.LIKELY_CHARACTER (group index + 1)

SLOTS = {'slotid_pocket': 'Pocket', 'slotid_tool': 'Tools', 'slotid_safehouse_storage': 'Safehouse storage',
         'slotid_none': 'Not in a slot', 'slotid_wardrobe': 'Wardrobe'}


def who(group):
    try: return LIKELY_CHARACTER.get(int(group) + 1, f'Group {int(group)}')
    except (TypeError, ValueError): return str(group)


def _is_hash(s):
    return len(s) == 8 and all(c in '0123456789abcdefABCDEF' for c in s)


def slot(label):
    parts = str(label).split(); name = parts[-1] if parts else ''
    if name in SLOTS: return SLOTS[name]
    if name.startswith('slotid_vehicle_') and name[15:].isdigit(): return f'Space {int(name[15:])}'
    if name.startswith('slotid_'): return name[7:].replace('_', ' ').capitalize()
    if not name or _is_hash(name): return str(label)        # unknown hash: keep it so nothing is hidden
    return name.replace('_', ' ').capitalize()


def ammo(label):
    parts = str(label).split(); name = (parts[-1] if parts else '').lower()
    if name.startswith('ammo_'): name = name[5:]
    for prefix in ('thrown_', 'launched_'):
        if name.startswith(prefix): return name[len(prefix):].replace('_', ' ').title()
    if not name: return str(label)
    words = [w.upper() if w in ('smg', 'mg', 'rpg', 'emp') else w.capitalize() for w in name.split('_')]
    return ' '.join(words) + ' ammo'
