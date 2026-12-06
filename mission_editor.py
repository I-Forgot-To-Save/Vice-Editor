"""Missions (v0.71): list every story mission and optional task in the slot and set it Done / Active the way the game
writes those states; list and set the story-flow unlocks.

Evidence (owner's play-through pairs, dec (13).zip SARC0003-0008 and dec (14).zip SARC0008-0012, plus a game-written
end-of-story save; research/repairs/FINDINGS.md):
- tracker 940E954D: record E7C7E525 {ACEC22BE id, 56DF0684 bits}; list 78807D00 = known, list 84A65919 = active.
  Story mission: active = 0x140 in both lists; done = |0x80 (0x1C0, or 0x180 when it finished without being active),
  out of the active list, still known. Optional task: active 0x40, done 0xC0, same lists.
- 5299E475 ScriptGameCompletion: done story mission adds {id, 1}, optional task {id, 2}; list sorted by signed id.
- TotalProgressMade (Story000): line 'story' (or 'optionaltasks') +0.99 per finished one; overall = the editor's
  projected total (equal to the recorded one in every game save).
Not written (mission-specific, no general rule): each mission's own story-flow unlocks, script globals, news
articles, world changes. The flow unlocks are listed separately so they can be set by hand.
"""
from jsav import joaat
import completion, stats, unlocks

TRACKER = 0x940E954D
COMPLETION = 0x5299E475
_ROOT = ('$0x7a47cb05', '$0x940e954d')
K_REC, K_ID, K_BITS, L_KNOWN, L_ACTIVE = '$0xe7c7e525', '$0xacec22be', '$0x56df0684', '$0x78807d00', '$0x84a65919'
STEP = 0.99
FLOW_STATES = (0, 2, 6, 15)   # values the game writes for story-flow unlocks (end-of-story save + play-throughs)


def _u(x):
    return (int(x, 16) if isinstance(x, str) else x) & 0xffffffff


def _hex(h):
    return {'$data': f'0x{h & 0xffffffff:08x}'}


def _s32(x):
    return x - (1 << 32) if x & 0x80000000 else x


def catalogue():
    from mission_list_data import MISSIONS
    return MISSIONS


def _tracker(obj):
    b = obj
    for k in _ROOT: b = b[k]
    return b


def missions(save):
    """[{'id','name','chapter','order','kind','status','bits'}] for every catalogued mission in chapter order;
    status: 'done', 'active', 'known' (listed, not active), 'not started' (not in the tracker)."""
    b = _tracker(save.block(TRACKER))
    known = {_u(e['$data']) for e in b.get(L_KNOWN, [])}
    active = {_u(e['$data']) for e in b.get(L_ACTIVE, [])}
    bits = {_u(e[K_ID]['$data']): e.get(K_BITS) for e in b.get(K_REC, [])}
    out = []
    for chapter, order, name, mid in catalogue():
        kind = 'optional' if order == 'O' else 'story'
        v = bits.get(mid)
        done = v is not None and v & 0x80
        status = 'done' if done else 'active' if mid in active else 'known' if (mid in known or v is not None) else 'not started'
        out.append({'id': mid, 'name': name, 'chapter': chapter, 'order': order, 'kind': kind, 'status': status, 'bits': v})
    return out


def _progress(save, item, delta_units):
    """Move TotalProgressMade/<item>/Story000 by delta_units * 0.99 and refresh the overall total."""
    entries = completion._stat_entries(save)
    key = (joaat('totalprogressmade'), joaat(item), joaat('story000'))
    if key not in entries: return
    table, index, old = entries[key]
    if type(old) is not float: return
    units = round(old / STEP) + delta_units
    new = max(0.0, min(100.0, round(units * STEP, 6)))
    obj = save.block(stats.STATS_BLOCK)
    stats._set_typed(obj, table, index, new, old)
    save.stage(stats.STATS_BLOCK, obj)
    proj = completion.report(save)['projected_percent']
    overall = completion._stat_entries(save).get((joaat('totalprogressmade'), 0, joaat('story000')))
    if overall and type(overall[2]) is float and proj is not None:
        obj = save.block(stats.STATS_BLOCK)
        stats._set_typed(obj, overall[0], overall[1], min(100.0, proj), overall[2])
        save.stage(stats.STATS_BLOCK, obj)


def set_status(save, mission_id, status):
    """status 'done' or 'active'. Returns True when something changed."""
    if status not in ('done', 'active'): raise ValueError('Status must be Done or Active')
    row = next((m for m in missions(save) if m['id'] == mission_id), None)
    if row is None: raise ValueError('Mission not in the catalogue')
    if row['status'] == status: return False
    story = row['kind'] == 'story'
    base = 0x140 if story else 0x40
    original = dict(save.edits)
    try:
        obj = save.block(TRACKER); b = _tracker(obj)
        recs = b.setdefault(K_REC, [])
        rec = next((e for e in recs if _u(e[K_ID]['$data']) == mission_id), None)
        known, active = b.setdefault(L_KNOWN, []), b.setdefault(L_ACTIVE, [])
        if rec is None:
            if not recs: raise ValueError('Tracker has no records to copy the layout from')
            rec = {k: v for k, v in recs[0].items()}
            rec[K_ID] = _hex(mission_id); rec[K_BITS] = base
            recs.append(rec)
        if mission_id not in {_u(e['$data']) for e in known}: known.append(_hex(mission_id))
        in_active = [e for e in active if _u(e['$data']) == mission_id]
        if status == 'done':
            rec[K_BITS] = (rec[K_BITS] or base) | 0x80 | (base & 0x100)
            for e in in_active: active.remove(e)
        else:
            rec[K_BITS] = ((rec[K_BITS] or 0) & ~0x80) | base
            if not in_active: active.append(_hex(mission_id))
        save.stage(TRACKER, obj)
        cobj = save.block(COMPLETION)
        L = cobj['$0x24d043f2']['$0x5299e475']['$0x45a134ec']['$0x7ed0c5af']
        have = [e for e in L if _u(e['$0xea0ddfb4']['$data']) == mission_id]
        if status == 'done' and not have:
            at = sum(1 for e in L if _s32(_u(e['$0xea0ddfb4']['$data'])) < _s32(mission_id))
            L.insert(at, {'$0xea0ddfb4': _hex(mission_id), '$0x56a4ee91': 1 if story else 2})
        elif status == 'active':
            for e in have: L.remove(e)
        save.stage(COMPLETION, cobj)
        was_done = row['status'] == 'done'
        if was_done != (status == 'done'):
            _progress(save, 'story' if story else 'optionaltasks', 1 if status == 'done' else -1)
    except Exception:
        save.edits.clear(); save.edits.update(original); raise
    return True


def flow_unlocks(save):
    """[(id, name, state)] for the story-flow unlocks the slot lists."""
    from mission_list_data import FLOW_UNLOCKS
    st = unlocks.status(save)
    return [(h, n, st[h][1]) for h, n in FLOW_UNLOCKS.items() if h in st]


def set_flow_unlock(save, h, value):
    if value not in FLOW_STATES: raise ValueError(f'Use one of the values the game writes: {FLOW_STATES}')
    for blk in (unlocks.UNLOCKED, unlocks.KNOWN):
        obj = save.block(blk); ids, sts = unlocks._pairs(obj, blk, mutable=True)
        if len(ids) != len(sts): raise ValueError(f'Unlock lists in block {blk:08X} differ in length ({len(ids)} ids, {len(sts)} states); refusing to edit. Was this save edited by another tool or an editor older than v0.65?')
        for i, x in enumerate(ids):
            if x & 0xffffffff == h:
                if sts[i] == value: return False
                sts[i] = value; save.stage(blk, obj); return True
    raise ValueError('That unlock is not in this slot')


def import_from(save, source, replace=False):
    """Copy mission statuses and story-flow unlock values from another snapshot.
    replace=False (default): only missions this slot has no data for ('not started') take the source's status, and
    only flow unlocks at 0 take the source's value; nothing this slot already has changes.
    replace=True: every catalogued mission matches the source (done -> done; anything else -> not completed/active),
    and every flow unlock takes the source's value.
    Returns {'done': n, 'active': n, 'flow': n}."""
    mine = {m['id']: m for m in missions(save)}
    theirs = {m['id']: m for m in missions(source)}
    counts = {'done': 0, 'active': 0, 'flow': 0}
    original = dict(save.edits)
    try:
        for mid, t in theirs.items():
            m = mine.get(mid)
            if m is None: continue
            if replace:
                want = 'done' if t['status'] == 'done' else 'active'
                if want == 'active' and m['status'] in ('not started', 'known', 'active') and t['status'] == 'not started':
                    continue          # neither has started it: leave it
            else:
                if m['status'] != 'not started' or t['status'] == 'not started': continue
                want = 'done' if t['status'] == 'done' else 'active'
            if set_status(save, mid, want): counts[want] += 1
        src_flow = {h: v for h, _, v in flow_unlocks(source)}
        for h, _, v in flow_unlocks(save):
            sv = src_flow.get(h)
            if sv is None or sv == v or sv not in FLOW_STATES: continue
            if not replace and v != 0: continue
            if set_flow_unlock(save, h, sv): counts['flow'] += 1
    except Exception:
        save.edits.clear(); save.edits.update(original); raise
    return counts
