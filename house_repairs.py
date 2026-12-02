"""Jason's house repairs (v0.68): read the five repair tasks and complete them the way the game does.

Evidence: owner's dec (13).zip, SARC0007 (before) -> SARC0008 (after doing the repairs in game), and every game-made
save on disk: 113/113 are either fully "before" or fully "after" on all six points below (never mixed, never
partial). Rebuilding SARC0008 from SARC0007 with complete() gives the game's blocks exactly (test_v68).

1. BB410330 (house repair tasks) 17C865DC: five tasks, ObjectiveLabel 4FADC447 = game text "Fix the railing",
   "Fix the leaky roof", "Fix the steps", "Fix the wall", "Paint the wall"; Completed 6B5E08C1 False -> True.
2. D7BAB5FF ScriptEntityInteraction: list 047F70C2 (empty = one zero entry) -> the six DONE ids; BC48FC28 leaves
   BlockedInteractionSaveData 8BD0696D.
3. A59A2A6D ScriptAmbientInteraction: list 5E202B2A gains 3C7FA243 ("Paint Wall") at the end.
4. 5299E475 ScriptGameCompletion 7ED0C5AF: record 449725BE with state 2, list sorted by signed id (111/111 saves).
5. 94038A79 ScriptNewsApp FD98F03C: article 00F84F36 appended (state 0).
6. C5C89169 script globals 0924889D: {6098A50E: 1067FB72, F4E53011: game timer} appended; the timer is the
   46F14889 6E3C5198/119DC4E7 clock (game wrote 320287 when the save's clock was 321871).
Not written: Lucia's relationship score (37 -> 52 in the pair, but other play happened in between).
"""
TASKS = ((0x61B2E512, 'Fix the railing'), (0xE763B972, 'Fix the leaky roof'), (0x1B57DA67, 'Fix the steps'),
         (0x916B2443, 'Fix the wall'), (0xF2D17858, 'Paint the wall'))
DONE_INTERACTIONS = (0x812BB28B, 0x9587DED7, 0xA801DAC4, 0xBC48FC28, 0x38CB73B3, 0x4BF09D9E)
UNBLOCK = 0xBC48FC28
PAINT_WALL = 0x3C7FA243
TASK_RECORD = 0x449725BE
ARTICLE = 0x00F84F36
GLOBAL_ID = 0x1067FB72

B_TASKS, B_SEI, B_AMB, B_COMP, B_NEWS, B_GLOBALS, B_TIMER = (
    0xBB410330, 0xD7BAB5FF, 0xA59A2A6D, 0x5299E475, 0x94038A79, 0xC5C89169, 0x46F14889)


def _hex(h):
    return {'$data': f'0x{h:08x}'}


def _u(v):
    return int(v['$data'], 16) & 0xffffffff


def _s32(x):
    return x - (1 << 32) if x & 0x80000000 else x


def _inner(obj, h):
    return obj['$0x24d043f2'][f'$0x{h:08x}']['$0x45a134ec']


def _ids(lst, key='$0xe30a73b2'):
    return [_u(e[key]) for e in lst]


def status(save):
    """[(label, done)] for the five tasks, or None when the slot has no repair block."""
    if B_TASKS not in save.entries:
        return None
    rows = _inner(save.block(B_TASKS), B_TASKS)['$0x17c865dc']
    names = dict(TASKS)
    return [(names.get(_u(r['$0x4fadc447']), f"Task {_u(r['$0x4fadc447']):08X}"), bool(r['$0x6b5e08c1'])) for r in rows]


def complete(save):
    """Complete every repair task and its companion records. Returns the number of tasks newly completed (0 = done)."""
    for h in (B_TASKS, B_SEI, B_AMB, B_COMP, B_NEWS, B_GLOBALS, B_TIMER):
        if h not in save.entries:
            raise ValueError(f'This slot has no block {h:08X}; house repairs cannot be completed here.')
    tasks_obj = save.block(B_TASKS)
    rows = _inner(tasks_obj, B_TASKS)['$0x17c865dc']
    if sorted(_ids(rows, '$0x4fadc447')) != sorted(t for t, _ in TASKS):
        raise ValueError('Unexpected house repair task list; nothing changed.')
    todo = [r for r in rows if r['$0x6b5e08c1'] is not True]
    if not todo:
        return 0
    if len(todo) != len(rows):
        raise ValueError('Some repairs are done and some are not; the game never saves that state. Nothing changed.')
    for r in rows:
        r['$0x6b5e08c1'] = True

    sei_obj = save.block(B_SEI); sei = _inner(sei_obj, B_SEI)
    done = sei['$0x047f70c2']
    if _ids(done) == [0]:
        done.clear()
    have = set(_ids(done))
    done.extend({'$0xe30a73b2': _hex(h)} for h in DONE_INTERACTIONS if h not in have)
    blocked = sei['$0x8bd0696d']
    keep = [e for e in blocked if _u(e['$0xe30a73b2']) != UNBLOCK]
    if not keep:
        raise ValueError('Blocked-interaction list would become empty (never seen in game saves); nothing changed.')
    blocked[:] = keep

    amb_obj = save.block(B_AMB); amb = _inner(amb_obj, B_AMB)['$0x5e202b2a']
    if _ids(amb) == [0]:
        amb.clear()
    if PAINT_WALL not in _ids(amb):
        amb.append({'$0xe30a73b2': _hex(PAINT_WALL)})

    comp_obj = save.block(B_COMP); comp = _inner(comp_obj, B_COMP)['$0x7ed0c5af']
    if TASK_RECORD not in _ids(comp, '$0xea0ddfb4'):
        at = sum(1 for e in comp if _s32(_u(e['$0xea0ddfb4'])) < _s32(TASK_RECORD))
        comp.insert(at, {'$0xea0ddfb4': _hex(TASK_RECORD), '$0x56a4ee91': 2})

    news_obj = save.block(B_NEWS); news = _inner(news_obj, B_NEWS)['$0xfd98f03c']
    if ARTICLE not in _ids(news, '$0x4e58752b'):
        news.append({'$0x4e58752b': _hex(ARTICLE), '$0x6fe7bcc4': 0})

    timer = _inner(save.block(B_TIMER), B_TIMER)['$0x6e3c5198']['$0x119dc4e7']
    if type(timer) is not int:
        raise ValueError('Unexpected game clock type; nothing changed.')
    glob_obj = save.block(B_GLOBALS); g = _inner(glob_obj, B_GLOBALS)['$0x0924889d']
    if GLOBAL_ID not in _ids(g, '$0x6098a50e'):
        g.append({'$0x6098a50e': _hex(GLOBAL_ID), '$0xf4e53011': timer})

    original = dict(save.edits)
    try:
        for h, obj in ((B_TASKS, tasks_obj), (B_SEI, sei_obj), (B_AMB, amb_obj), (B_COMP, comp_obj),
                       (B_NEWS, news_obj), (B_GLOBALS, glob_obj)):
            save.stage(h, obj)
    except Exception:
        save.edits.clear(); save.edits.update(original)
        raise
    return len(todo)
