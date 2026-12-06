"""Story fixes (v0.95): "Raul won't call Lucia" (Chapter 4).

After Heavy Lifting the story says "Raul will call Lucia" and the call never comes (players stuck near 72 %). A fix
shared on r/RockstarSupport, reported working on PS5 by two players and documented in Save Garage 1.50 storyfixes.py:
flow step 0x377F9929 is stored as finished (FlowNodeSaveData) in a stuck save, while just before the call it is an
active FlowCommand {Id, ActivationCount 1, TriggeredResults 0}. Moving it back re-arms the call: load, switch to Lucia
and walk around for 2-3 minutes.

Where (checked on our saves): ScriptFlow block D9851844 -> 24D043F2/D9851844/45A134EC/B1C573D9: commands AABFE8DB
[{E30A73B2 Id, FD24CF9C ActivationCount, 7C27F103 TriggeredResults}], nodes E528EDB8 [{E30A73B2 Id}], both sorted by Id
as signed 32-bit. Completion records: block 5299E475 [{EA0DDFB4 mission, 56A4EE91 count}]. Chapter flags: block
8496351D [{964561C1 flag, ...}]. Offered only when stuck: Chapter 4 open and not complete, Heavy Lifting done, Making
Gainz not done, step a node. Nothing else is written.
"""
from jsav import joaat

FLOW_BLOCK, DONE_BLOCK, CHAPTER_BLOCK = 0xD9851844, 0x5299E475, 0x8496351D
STEP = 0x377F9929
HEAVY_LIFTING, MAKING_GAINZ = 0xC78679A8, 0x5184743F
K_CMDS, K_NODES, K_ID, K_ACT, K_TRIG = '$0xaabfe8db', '$0xe528edb8', '$0xe30a73b2', '$0xfd24cf9c', '$0x7c27f103'


def _s32(x):
    x &= 0xffffffff
    return x - (1 << 32) if x & 0x80000000 else x


def _flow(obj):
    return obj['$0x24d043f2']['$0xd9851844']['$0x45a134ec']['$0xb1c573d9']


def _hashes(obj, key):
    out = set()
    def walk(x):
        if isinstance(x, dict):
            if key in x and isinstance(x[key], dict) and '$data' in x[key]: out.add(int(x[key]['$data'], 16) & 0xffffffff)
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(obj)
    return out


def raul_state(save):
    """'stuck' | 'armed' | 'done' | 'not_reached' | 'no_sign'."""
    f = _flow(save.block(FLOW_BLOCK))
    cmds = {c[K_ID] for c in f[K_CMDS]}; nodes = {n[K_ID] for n in f[K_NODES]}
    done = _hashes(save.block(DONE_BLOCK), '$0xea0ddfb4')
    chapters = _hashes(save.block(CHAPTER_BLOCK), '$0x964561c1')
    sid = _s32(STEP)
    if MAKING_GAINZ in done: return 'done'
    if sid in cmds: return 'armed'
    if joaat('flowchapter4') & 0xffffffff not in chapters or joaat('flowchapter4complete') & 0xffffffff in chapters \
            or HEAVY_LIFTING not in done:
        return 'not_reached'
    return 'stuck' if sid in nodes else 'no_sign'


def fix_raul(save):
    """Move flow step 0x377F9929 from finished back to active. Returns 1, or raises when the save isn't stuck."""
    state = raul_state(save)
    if state != 'stuck':
        raise ValueError({'armed': 'The call is already armed in this save.', 'done': 'Raul has already called in this save.',
                          'not_reached': 'This save is not between Heavy Lifting and Making Gainz in Chapter 4.',
                          'no_sign': 'This save does not show the stuck-call sign (the step is in neither list).'}[state])
    obj = save.block(FLOW_BLOCK); f = _flow(obj); sid = _s32(STEP)
    if [n[K_ID] for n in f[K_NODES]] != sorted(n[K_ID] for n in f[K_NODES]) or \
            [c[K_ID] for c in f[K_CMDS]] != sorted(c[K_ID] for c in f[K_CMDS]):
        raise ValueError('The story flow lists are not in the game\'s order; nothing changed.')
    keys = list(f[K_CMDS][0].keys()) if f[K_CMDS] else [K_ID, K_ACT, K_TRIG]
    if sorted(keys) != sorted([K_ID, K_ACT, K_TRIG]): raise ValueError('Unexpected story flow layout; nothing changed.')
    f[K_NODES][:] = [n for n in f[K_NODES] if n[K_ID] != sid]
    rec = {k: {K_ID: sid, K_ACT: 1, K_TRIG: 0}[k] for k in keys}
    i = next((j for j, c in enumerate(f[K_CMDS]) if c[K_ID] > sid), len(f[K_CMDS]))
    f[K_CMDS].insert(i, rec)
    save.stage(FLOW_BLOCK, obj)
    return 1
