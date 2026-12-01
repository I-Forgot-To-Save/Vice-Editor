"""Active character (v0.28, experimental): load in as Lucia or Jason.

The game stores who you play as in two fields: E528FE31 / 4e97df33 (unsigned) and EC2A7CE9 / .../72f469e2 (signed).
In the samples the manual save (SARC0000) has player_lucia in both and the autosave (memory.dat) player_jason in
both; every other Lucia/Jason reference is a per-character record present in both saves. Switching therefore changes
those two fields only (each keeps its own sign convention). Only the two story characters are offered: the player
slot never holds another model in the samples, and an arbitrary ped model would very likely fail to load.
"""
from jsav import joaat

CHARACTERS = {'Lucia': joaat('player_lucia'), 'Jason': joaat('player_jason')}
_CODE = (0xE528FE31, ('$0x7a47cb05', '$0xe528fe31'), '$0x4e97df33')
_SCRIPT = (0xEC2A7CE9, ('$0x24d043f2', '$0xec2a7ce9', '$0x45a134ec', '$0xdee94c27'), '$0x72f469e2')


def _field(obj, path):
    for k in path: obj = obj[k]
    return obj


def active(save):
    """'Lucia', 'Jason' or 'Unknown 0x...'; raises if the two copies disagree."""
    vals = []
    for block, path, key in (_CODE, _SCRIPT):
        vals.append(_field(save.block(block), path)[key] & 0xffffffff)
    if vals[0] != vals[1]: raise ValueError('The two character fields disagree')
    return next((n for n, h in CHARACTERS.items() if h == vals[0]), f'Unknown 0x{vals[0]:08X}')


def current_model(save):
    """The model id in the player fields (raises if the two copies disagree)."""
    vals = {_field(save.block(b), path)[key] & 0xffffffff for b, path, key in (_CODE, _SCRIPT)}
    if len(vals) != 1: raise ValueError('The two character fields disagree')
    return vals.pop()


def model_name(h):
    """'Lucia', 'Jason', a named ped ('Bald Eagle (male 00)') or 'Unknown 0x...'."""
    h &= 0xffffffff
    n = next((n for n, x in CHARACTERS.items() if x == h), None)
    if n: return n
    from ped_data import PEDS, PERSONALITIES
    return next((f'{label} [{group}]' for pid, label, group, _ in PERSONALITIES if pid == h), None) or         next((f'{label} [ped model, {group}]' for pid, label, group, _ in PEDS if pid == h), f'Unknown 0x{h:08X}')


def models():
    """[(id, label, group)] the experimental player field offers. v0.35: the field holds a ped PERSONALITY id
    (pedpersonality.#mt; player_lucia / player_jason are two of its 297 entries), not a ped model id, so the list is the
    game's personalities: the two story characters, then named ones (people, gangs, law, animals), then unnamed ones."""
    from ped_data import PERSONALITIES
    return [(h, n, 'Story characters') for n, h in CHARACTERS.items()] + [(p, l, g) for p, l, g, _ in PERSONALITIES]


def parse_model(value):
    """Resolve a manual hexadecimal ID, internal name, or unique display name."""
    import re
    from ped_data import PERSONALITIES

    value = value.strip().casefold()
    if re.fullmatch(r'(?:0x)?[0-9a-f]{1,8}', value):
        result = int(value, 16)
        if result:
            return result
        raise ValueError('Model ID must be nonzero.')
    matches = {h for name, h in CHARACTERS.items() if name.casefold() == value}
    matches.update(h for h, label, _, name in PERSONALITIES
                   if value in {label.casefold(), (name or '').casefold()})
    if len(matches) == 1:
        return matches.pop()
    if len(matches) > 1:
        raise ValueError('Several personalities use that label. Enter the hexadecimal ID.')
    raise ValueError('Enter a known model name or a hexadecimal ID.')


def set_model(save, model):
    """v0.34, VERY EXPERIMENTAL: write any model id into both player-character fields. The game code compares these
    fields against player_lucia / player_jason in at least 16 places and falls back to a default branch otherwise
    (RESEARCH.md v0.34), so another model may be ignored, reset, misbehave or stop the save from loading."""
    if type(model) is not int or not 0 < model <= 0xffffffff: raise ValueError('Model id must be a non-zero 32-bit value')
    _write(save, model)


def set_active(save, name):
    """Make `name` ('Lucia' or 'Jason') the character you load in as. Stages both blocks together."""
    if name not in CHARACTERS: raise ValueError('Only Lucia and Jason can be selected')
    _write(save, CHARACTERS[name])


def _write(save, h):
    staged = {}
    for (block, path, key), signed in ((_CODE, False), (_SCRIPT, True)):
        obj = save.block(block); d = _field(obj, path); old = d[key]
        if not isinstance(old, int): raise ValueError('Unexpected character field type')
        # v0.34 fix: the script copy is always signed (the game writes Lucia as -799506017 there); before v0.34 a
        # Jason save switched to Lucia got the unsigned value, because the sign was taken from the old value.
        d[key] = h - 2**32 if signed and h >= 2**31 else h
        staged[block] = obj
    before = dict(save.edits)
    try:
        for block, obj in staged.items(): save.stage(block, obj)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
