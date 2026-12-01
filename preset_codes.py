"""v0.66: shareable presets. A preset is a list of steps; a preset CODE is that list as text
('VICEPRESET1:' + base64 of compressed JSON), so it can be pasted in chat and applied to anyone's own save.

A code carries no save data, only step names and a few numbers. decode() accepts only the steps in STEPS with
parameters of the right type and range, so a pasted code can never run anything else. Experimental actions are not
steps (same rule as presets.py). "My presets" are stored in one JSON file (default 'Vice Presets/my_presets.json')."""
import base64, json, os, zlib

import presets as builtin

PREFIX = 'VICEPRESET1:'
MAX_STEPS, MAX_NAME = 40, 60


def _money_set(save, account, amount):
    import money
    for a in money.summary(save):
        who = 'shared' if a['kind'] in ('checking', 'savings') else money.LIKELY_CHARACTER.get(a['character'], '').lower()
        key = a['kind'] if who == 'shared' else f"wallet_{who}"
        if key == account:
            if a['total'] == amount: return 0
            money.set_balance(save, a['group'], a['kind'], amount, False, True)
            return 1
    raise ValueError(f'This slot has no {account.replace("_", " ")} account')


def _stash(save, amount):
    import stash
    return int(bool(stash.set_amount(save, amount)))


def _consumables(save):
    import quick
    steps = quick.plan(save, 'consumables')
    if steps: quick.apply(save, steps)
    return len(steps)


def _ranges(save):
    import shooting_range
    return shooting_range.gold(save, [c['course'] for c in shooting_range.courses(save)])


def _fitness(save, who, strength, cardio, focus):
    import character_condition as cc
    changes = {k: v for k, v in (('strength_level', strength), ('cardio_level', cardio), ('focus_level', focus)) if v}
    if not changes: return 0
    cc.apply(save, who.title(), **changes)
    return len(changes)


def _wrap(fn):
    return lambda save, **_: fn(save)


B = {label: fn for _, (_, steps) in builtin.PRESETS.items() for label, fn in steps}
ACCOUNTS = ('checking', 'savings', 'wallet_lucia', 'wallet_jason')

# id: (label, function(save, **params) -> changes, {param: (type, minimum, maximum or choices)})
STEPS = {
    'clean_up': ('Clean up Jason & Lucia', _wrap(B['Clean up']), {}),
    'vehicle_upkeep': ('Clear repair bills and impounds', _wrap(B['Vehicle upkeep']), {}),
    'vehicle_deliveries': ('Reset vehicle deliveries', _wrap(B['Vehicle deliveries']), {}),
    'death_arrest': ('Reset death & arrest stats', _wrap(B['Death & arrest stats']), {}),
    'gang_retaliation': ('Clear gang retaliation', _wrap(B['Gang retaliation']), {}),
    'store_alarms': ('Clear store alarms', _wrap(B['Store alarms']), {}),
    'cheat_flags': ('Clear cheat flags', _wrap(B['Cheat flags']), {}),
    'business_cooldowns': ('Expire business cooldowns', _wrap(B['Business cooldowns']), {}),
    'challenges': ('Complete challenges', _wrap(B['Challenges']), {}),
    'collectibles': ('Mark collectibles found', _wrap(B['Collectibles']), {}),
    'realistic_stats': ('Realistic completion stats', _wrap(B['Realistic stats']), {}),
    'map': ('Reveal the map', _wrap(B['Map']), {}),
    'cheats': ('Unlock all cheats', _wrap(B['Cheats']), {}),
    'photos': ('Unlock phone photos', _wrap(B['Phone photos']), {}),
    'radio': ('Unlock radio', _wrap(B['Radio']), {}),
    'money_max': ('Money to normal limits', _wrap(B['Money']), {}),
    'ammo_max': ('Ammunition to its cap', _wrap(B['Ammunition']), {}),
    'consumables_max': ('Consumables to carry limit', _wrap(_consumables), {}),
    'shooting_ranges': ('Gold every shooting-range course', _wrap(_ranges), {}),
    'money_set': ('Set an account', _money_set, {'account': (str, ACCOUNTS), 'amount': (int, 0, 2**31 - 1)}),
    'stash': ('Safehouse stash cash', _stash, {'amount': (int, 0, 20000)}),
    'fitness': ('Fitness levels', _fitness, {'who': (str, ('lucia', 'jason')), 'strength': (int, 0, 5),
                                             'cardio': (int, 0, 4), 'focus': (int, 0, 4)}),
}


def _check(step):
    if not isinstance(step, list) or not step or not isinstance(step[0], str) or step[0] not in STEPS:
        raise ValueError(f'Unknown preset step: {str(step)[:40]}')
    sid = step[0]; params = step[1] if len(step) > 1 else {}
    if len(step) > 2 or not isinstance(params, dict): raise ValueError(f'Bad preset step: {sid}')
    schema = STEPS[sid][2]
    if set(params) != set(schema): raise ValueError(f'{sid}: expected {sorted(schema) or "no values"}')
    for k, spec in schema.items():
        v = params[k]
        if spec[0] is int:
            if type(v) is not int or not spec[1] <= v <= spec[2]: raise ValueError(f'{sid}: {k} must be {spec[1]}..{spec[2]:,}')
        elif not isinstance(v, str) or v not in spec[1]:
            raise ValueError(f'{sid}: {k} must be one of {", ".join(spec[1])}')
    return [sid, params] if schema else [sid]


def normalize(preset):
    """{'name', 'steps'} with every step checked. Raises ValueError for anything unknown or out of range."""
    if not isinstance(preset, dict): raise ValueError('Not a preset')
    name = ' '.join(str(preset.get('name', '')).split())[:MAX_NAME] or 'Shared preset'
    steps = preset.get('steps')
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS: raise ValueError(f'A preset has 1 to {MAX_STEPS} steps')
    return {'name': name, 'steps': [_check(s) for s in steps]}


def encode(preset):
    data = json.dumps(normalize(preset), separators=(',', ':')).encode()
    return PREFIX + base64.urlsafe_b64encode(zlib.compress(data, 9)).decode().rstrip('=')


def decode(code):
    code = ''.join(str(code).split())
    if not code.startswith(PREFIX): raise ValueError('Not a Vice preset code (it should start with VICEPRESET1:)')
    body = code[len(PREFIX):]
    try:
        raw = zlib.decompress(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)), bufsize=65536)
        if len(raw) > 65536: raise ValueError
        return normalize(json.loads(raw))
    except ValueError: raise
    except Exception: raise ValueError('This preset code is damaged or incomplete')


def describe(preset):
    """Readable lines, one per step."""
    out = []
    for step in preset['steps']:
        sid, params = step[0], (step[1] if len(step) > 1 else {})
        label = STEPS[sid][0]
        if sid == 'money_set': label = f"Set {params['account'].replace('_', ' ')} to ${params['amount']:,}"
        elif sid == 'stash': label = f"Safehouse stash to ${params['amount']:,}"
        elif sid == 'fitness': label = f"{params['who'].title()}: " + ', '.join(f'{k} {v}' for k, v in params.items() if k != 'who' and v) or 'no change'
        out.append(label)
    return out


def apply(save, preset):
    """Run every step on one snapshot; a step that does not fit this slot is reported, not fatal.
    Returns [(step text, changes or error text)]. The caller wraps it in one undoable edit."""
    preset = normalize(preset); out = []
    for step, text in zip(preset['steps'], describe(preset)):
        sid, params = step[0], (step[1] if len(step) > 1 else {})
        try: out.append((text, STEPS[sid][1](save, **params)))
        except ValueError as e: out.append((text, f'skipped: {e}'))
    return out


def builtin_presets():
    """The built-in presets as step lists (so they can be shared as codes too)."""
    by_label = {'Clean up': 'clean_up', 'Vehicle upkeep': 'vehicle_upkeep', 'Vehicle deliveries': 'vehicle_deliveries',
                'Death & arrest stats': 'death_arrest', 'Gang retaliation': 'gang_retaliation', 'Store alarms': 'store_alarms',
                'Cheat flags': 'cheat_flags', 'Business cooldowns': 'business_cooldowns', 'Challenges': 'challenges',
                'Collectibles': 'collectibles', 'Realistic stats': 'realistic_stats', 'Map': 'map', 'Cheats': 'cheats',
                'Phone photos': 'photos', 'Radio': 'radio', 'Money': 'money_max', 'Ammunition': 'ammo_max'}
    return {name: {'name': name, 'steps': [[by_label[label]] for label, _ in steps]} for name, (_, steps) in builtin.PRESETS.items()}


# ---- my presets (a small JSON file next to the editor) ------------------------------------------------------------
def read_mine(path):
    if not os.path.exists(path): return {}
    with open(path, encoding='utf-8') as f: data = json.load(f)
    out = {}
    for p in data if isinstance(data, list) else []:
        try: n = normalize(p); out[n['name']] = n
        except ValueError: continue
    return out


def write_mine(path, mine):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump([normalize(p) for p in mine.values()], f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)
