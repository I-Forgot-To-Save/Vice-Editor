"""Hit 'n' Run VC races (v0.93): win all nine races the way the game records it.

Game-made evidence: the tester's save decrypted.zip SARC0001 has all nine VC races won (vcgroup uniqueraceswon 9):
- Stats (Story000): raceswon/racesplayed.<race> for the nine races below (their identity hashes). In the game-made
  saves (sample (1), (2) SARC0001, decrypted) vcgroup raceswon / racesplayed = the sums of the race rows, and
  uniqueraceswon = uniqueracesplayed = firstplacereached = races won. The story counter uniqueraceswon is the
  checklist's 'Unique races won' (30).
- ContentPools BA7A26CA, pool 84F50707 (streetracingvicecity): contentUnlocks EE18971A = [{7BA4461C ContentId,
  98BAB591 result}]. The 9/9 save holds the ten ContentIds Save Garage lists, each with finished, 3rd, 2nd and 1st.
  The pool's own unlock 03C08E80 marks the series as opened; without it records are not written.
- ScriptContentPersistent C5C89169 list 0924889D {6098A50E key, F4E53011 value}: eight keys at 'first' in the 9/9 save.
Not written: cashwon, raceslost, racescompleted per race, other series.
"""
import completion
import stats

RACES = (0x1CD960C4, 0x35DFE3CC, 0x3CB1207F, 0x45ED32EB, 0x62FC6D09, 0xBA1E9B50, 0xC84CB7AC, 0xC85C8052, 0xD88CA927)
CONTENT = (566092368577751366, 5011198388505251623, 521774534752102351, 3450806930772571095, 6317117338289436623,
           6334385001094751131, 2413104552787650522, 373054022393986083, 3380810845478347079, 5902656830207047447)
FIN, THIRD, SECOND, FIRST = 0x5BF7F75E, 0xAFE8C284, 0x7437B693, 0x6D65FFF1
BEST_KEYS = (0x7A5097FC, 0x46C130E2, 0xA798728B, 0x6AD2F905, 0x6FCC02F7, 0xB4C441AA, 0x13977F4F, 0x19875667)
POOLS_BLOCK, POOL, OPENED = 0xBA7A26CA, '0x84f50707', 0x03C08E80
INTS_BLOCK = 0xC5C89169
K_CID, K_RES = '$0x7ba4461c', '$0x98bab591'


def _rows(save):
    out = {}
    for r in stats.all_rows(save):
        if r['scope'] == 'Story000' and type(r['value']) is int:
            out.setdefault((str(r['stat']).lower(), r['identity'][2] & 0xffffffff), r)
    return out


def _pool(save):
    obj = save.block(POOLS_BLOCK)
    pools = [p for p in obj['$0x7a47cb05']['$0xba7a26ca']['$0x86ed7191'] if p.get('$key') == POOL]
    if len(pools) != 1: return obj, None
    p = pools[0]
    opened = any(int(e['$data'], 16) & 0xffffffff == OPENED for e in p['$0x9147ec30'])
    return obj, (p if opened else None)


def _ints(obj):
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == '$0x0924889d' and isinstance(v, list): return v
                r = walk(v)
                if r is not None: return r
    return walk(obj)


def status(save):
    """(races won of 9, series opened)."""
    rows = _rows(save)
    return sum(1 for h in RACES if rows.get(('raceswon', h), {}).get('value')), _pool(save)[1] is not None


def win_all(save):
    """Win the nine VC races. Returns the number of races newly won (records filled even when 0)."""
    from jsav import joaat
    rows = _rows(save)
    missing = [h for h in RACES for st in ('raceswon', 'racesplayed') if (st, h) not in rows]
    if missing: raise ValueError("This save has no Hit 'n' Run VC race rows; nothing changed.")
    pobj, pool = _pool(save)
    if pool is None: raise ValueError("Hit 'n' Run VC isn't open in this save yet (the game opens it in the story); nothing changed.")
    before = dict(save.edits)
    try:
        new = 0
        for h in RACES:
            w, p = rows[('raceswon', h)], rows[('racesplayed', h)]
            if w['value'] < 1:
                stats.set_any(save, w['table'], w['index'], 1, w['value']); w['value'] = 1; new += 1
                stats.set_any(save, p['table'], p['index'], p['value'] + 1, p['value']); p['value'] += 1
        g = joaat('vcgroup') & 0xffffffff
        def raise_to(stat, item, value):
            r = rows.get((stat, item))
            if r and r['value'] < value: stats.set_any(save, r['table'], r['index'], value, r['value']); r['value'] = value
        if new:
            for st in ('raceswon', 'racesplayed', 'firstplacereached', 'racescompleted'):
                r = rows.get((st, g))
                if r: raise_to(st, g, r['value'] + new)
        for st in ('uniqueraceswon', 'uniqueracesplayed'): raise_to(st, g, len(RACES))
        story = rows.get(('uniqueraceswon', 0))
        if story is None:
            story = next((r for r in stats.all_rows(save) if r['scope'] == 'Story000' and str(r['stat']).lower() == 'uniqueraceswon' and not r['item']), None)
        if new and story:
            total = story['value'] + new
            completion.set_recorded_progress(save, 'races', min(total, 30))
            if total > 30:
                r = next(r for r in stats.all_rows(save) if r['identity'] == story['identity'])
                stats.set_any(save, r['table'], r['index'], total, r['value'])
        # race records (the game's own results) and best finishes
        pobj, pool = _pool(save)
        have = {(e[K_CID], int(e[K_RES]['$data'], 16) & 0xffffffff) for e in pool['$0xee18971a']}
        added = 0
        for cid in CONTENT:
            for res in (FIN, THIRD, SECOND, FIRST):
                if (cid, res) not in have: pool['$0xee18971a'].append({K_CID: cid, K_RES: {'$data': '0x%08x' % res}}); added += 1
        if added: save.stage(POOLS_BLOCK, pobj)
        iobj = save.block(INTS_BLOCK); lst = _ints(iobj)
        if lst is not None:
            cur = {int(e['$0x6098a50e']['$data'], 16) & 0xffffffff: e for e in lst}
            changed = False
            for k in BEST_KEYS:
                e = cur.get(k)
                if e is None: lst.append({'$0x6098a50e': {'$data': '0x%08x' % k}, '$0xf4e53011': FIRST}); changed = True
                elif e['$0xf4e53011'] & 0xffffffff != FIRST: e['$0xf4e53011'] = FIRST; changed = True
            if changed: save.stage(INTS_BLOCK, iobj)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return new
