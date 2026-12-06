"""Skills and special meter (v0.88): the character attribute array 749DBB9E (37 ints per character, block of
character_condition._CHARACTER_BLOCK).

Evidence (research/attr_scan.py, 264 character states in the owner's saves):
- Skill slots 9, 10, 13, 15, 19, 20, 35 are 50 or 99. The 99s (206 states) come from one GarlicSaves edit that the game
  then loaded, played and saved many times, so the game keeps 99. Slot 14 is 40 in every state: left alone.
- Slot 24, the special ability meter, is 50 or 100 (100 in 25 game states).
Names from other editors (GarlicSaves, Save Garage); the game's own names for the slots aren't known.
Raise only: a value already higher is kept.
"""
import character_condition as cc

SKILL_SLOTS = (9, 10, 13, 15, 19, 20, 35)
SPECIAL_SLOT = 24
SKILL_MAX, SPECIAL_MAX = 99, 100


def _attrs(data, name):
    a = cc._characters(data)[name].get(cc._ATTRIBUTES)
    if not isinstance(a, dict) or a.get('$content') != 'int_array' or not isinstance(a.get('$data'), list) or len(a['$data']) != 37:
        raise ValueError(f"{name}'s attribute list is not laid out as the game writes it; nothing changed.")
    return a['$data']


def status(save):
    """{character: (lowest skill, special meter)}."""
    data = cc._payload(save, cc._CHARACTER_BLOCK); out = {}
    for name in cc._characters(data):
        try: a = _attrs(data, name)
        except ValueError: continue
        out[name] = (min(a[i] for i in SKILL_SLOTS), a[SPECIAL_SLOT])
    return out


def max_out(save, names=None):
    """Raise the skills to 99 and the special meter to 100 for the named characters (default both). Returns changes."""
    obj = save.block(cc._CHARACTER_BLOCK)
    data = obj['$0x7a47cb05'][f'$0x{cc._CHARACTER_BLOCK:08x}']
    changed = 0
    for name in (names or list(cc._characters(data))):
        a = _attrs(data, name)
        for i, top in [(i, SKILL_MAX) for i in SKILL_SLOTS] + [(SPECIAL_SLOT, SPECIAL_MAX)]:
            if type(a[i]) is int and a[i] < top: a[i] = top; changed += 1
    if changed: save.stage(cc._CHARACTER_BLOCK, obj)
    return changed
