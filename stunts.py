"""Stunts (v0.78): mark stunts done the way the game records them, with every counter kept in step.

Each stunt is a stats qualifier (stunt_data.py, 397 ids; v0.86 adds stunt jump 0x60B335D5, in all 132 snapshots) with rows found (yes/no), completionstate and
numtimescompleted. Game-written saves (research/features/stunt_evidence.py / stunt_evidence2.py, 131 snapshots):
  * a done stunt is found=True, completionstate 1 or 3, numtimescompleted >= 1; never done without found;
  * uniquestuntscompleted.<type> = done rows of that type (stuntjumps, basejumps; underthebridge + knifeflights
    together, the two cannot be told apart in the save), 129-131/131;
  * TotalProgressMade.TotalStunts = min(uniquestuntscompleted.totalstunts / 300, 1) x 100, 129/131;
  * numfound.<type> = found rows = popcount of the type's Discovery (940E954D) record bits, 119-129/131.
Default: finish the stunts the player has already found (only states the game writes; found and discovery bits stay).
everything=True also finds every stunt: found rows, numfound and the discovery record bits (masked to $bits) all
move together. No game save holds a whole stunt type done, so that state is unproven (KNOWN_ISSUES.md).
"""
from jsav import joaat
import stats
from stunt_data import STUNT_JUMPS, BASE_JUMPS, BRIDGES_AND_KNIFE_FLIGHTS

FOR_100 = 300
DISCOVERY = 0x940E954D
_R = '$0x7a47cb05'
_RECORDS, _NAME, _BITS = '$0x713b0597', '$0xacec22be', '$0x78807d00'
# kind: (ids, ((counter item, game total), ...), discovery category id per counter). The stunt-jump record has 130
# bits for the 130 stunt jumps (the 130th, 0x60B335D5, added in v0.86); numfound follows the record's popcount.
KINDS = {
    'jumps': (STUNT_JUMPS, (('stuntjumps', 130),), (0x07B59C95,)),
    'base': (BASE_JUMPS, (('basejumps', 25),), (0xEC841E35,)),
    'bridges': (BRIDGES_AND_KNIFE_FLIGHTS, (('underthebridge', 202), ('knifeflights', 40)), (0x0F25B442, 0xC8C1866F)),
}
# v0.86: Progress > Stunts lists each county: uniquestuntscompleted.<prefix><county>countylocations. In every game
# save they add up to the type's counter (research/stunt_county.py: 20/20 distinct states). Which stunt lies in which
# county isn't known, so they are set (to the game menu's totals, Save Garage 1.50) only when the whole type is done.
COUNTIES = {'stuntjumps': ('stuntjump', {'vicedale': 55, 'mariana': 17, 'leonard': 13, 'lummox': 16, 'kelly': 29}),
            'underthebridge': ('underthebridge', {'vicedale': 67, 'mariana': 35, 'leonard': 32, 'lummox': 17, 'kelly': 51})}
H = {n: joaat(n) for n in ('found', 'completionstate', 'numtimescompleted', 'uniquestuntscompleted', 'numfound',
                           'totalprogressmade', 'totalstunts', 'story000')}


def _index(save):
    """{(stat hash, item hash): (table, index, value)}, Story000 scope preferred."""
    out = {}
    for r in stats.all_rows(save):
        i = r['identity']
        if not i: continue
        key = (i[1], i[2])
        if key not in out or i[3] == H['story000']:
            out[key] = (r['table'], r['index'], r['value'])
    return out


def summary(save):
    """{kind: (done, found, rows in this save)} and the total done."""
    idx = _index(save); out = {}
    for kind, (ids, _, _) in KINDS.items():
        st = [idx.get((H['completionstate'], q)) for q in ids]
        fd = [idx.get((H['found'], q)) for q in ids]
        out[kind] = (sum(1 for s in st if s and s[2]), sum(1 for f in fd if f and f[2] is True), sum(1 for s in st if s))
    return out


def _split(n, totals):
    """Share n done stunts between counters that the save cannot tell apart, filling the first up to its total."""
    out = []
    for t in totals[:-1]:
        out.append(min(n, t)); n -= out[-1]
    return out + [n]


def complete(save, everything=False):
    """Stage the stunt edit; returns the number of stunts newly marked done."""
    idx = _index(save)
    obj = save.block(stats.STATS_BLOCK)
    added = 0; uniques = {}; found_now = {}
    for kind, (ids, counters, _) in KINDS.items():
        done = found = 0
        for q in ids:
            f, s, t = (idx.get((H[n], q)) for n in ('found', 'completionstate', 'numtimescompleted'))
            if not s or not f: continue
            is_found = f[2] is True or everything
            if is_found and f[2] is not True: stats._set_typed(obj, f[0], f[1], True)
            if is_found and not s[2]:
                stats._set_typed(obj, s[0], s[1], 1); added += 1
                if t and not t[2]: stats._set_typed(obj, t[0], t[1], 1)
            done += bool(s[2]) or is_found; found += is_found
        old = [(idx.get((H['uniquestuntscompleted'], joaat(c))) or (None, None, 0))[2] for c, _ in counters]
        if len(counters) == 1: uniques[kind] = [done]
        else:   # the newly done ones go to the first counter while it has room (the game totals cap each)
            delta, new = done - sum(old), []
            for (_, top), o in zip(counters, old):
                room = max(0, top - o) if len(new) < len(counters) - 1 else delta
                step = max(0, min(delta, room)); new.append(o + step); delta -= step
            uniques[kind] = new
        found_now[kind] = _split(found, [t for _, t in counters]) if len(counters) > 1 else [found]
    if not added and not everything: return 0

    def put(stat, item, value):
        r = idx.get((H[stat], joaat(item)))
        if r and r[2] != value and type(r[2]) is type(value): stats._set_typed(obj, r[0], r[1], value)

    before = dict(save.edits)
    pops = _fill_discovery(save) if everything else {}
    total = 0
    for kind, (_, counters, cats) in KINDS.items():
        for (item, _), n, nf, cat in zip(counters, uniques[kind], found_now[kind], cats):
            put('uniquestuntscompleted', item, n); total += n
            if item in COUNTIES and n == dict(counters)[item]:
                pre, parts = COUNTIES[item]
                if sum(parts.values()) == n:
                    for county, k in parts.items(): put('uniquestuntscompleted', f'{pre}{county}countylocations', k)
            if everything: put('numfound', item, pops.get(cat, nf))
    put('uniquestuntscompleted', 'totalstunts', total)
    pct = idx.get((H['totalprogressmade'], H['totalstunts']))
    if pct and isinstance(pct[2], float):
        stats._set_typed(obj, pct[0], pct[1], min(total / FOR_100, 1.0) * 100)
    try:
        save.stage(stats.STATS_BLOCK, obj)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return added


def _fill_discovery(save):
    """Set every bit of the stunt categories' Discovery records (bits at or above $bits stay clear); returns
    {category: popcount} for the records the save has (a category not started has none and is left alone)."""
    cats = {c for _, _, cs in KINDS.values() for c in cs}
    obj = save.block(DISCOVERY)
    changed = False; pops = {}
    for rec in obj[_R]['$0x%08x' % DISCOVERY][_RECORDS]:
        if int(rec[_NAME]['$data'], 16) not in cats: continue
        b = rec[_BITS]; n = b['$bits']; words = b['$data']
        upper = any(c.isupper() for w in words for c in w[2:])
        for i in range(len(words)):
            full = 0xFFFFFFFF if (i + 1) * 32 <= n else (1 << (n - i * 32)) - 1
            new = ('0x%08X' if upper else '0x%08x') % full
            if words[i] != new: words[i] = new; changed = True
        pops[int(rec[_NAME]['$data'], 16)] = n
    if changed: save.stage(DISCOVERY, obj)
    return pops
