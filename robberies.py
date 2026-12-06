"""Robberies (v0.80): mark robbery locations fully hit, with the checklist counters in step.

Where the game keeps it (facts from Save Garage 1.50's notes, checked on our own saves, research/rob_verify*.py):
- Discovery 940E954D FlagState list E7C7E525: {ACEC22BE name = location hash, 56DF0684 flags}.
  0x80000 location hit, 0x80 fully hit, 0x200 registers taken, 0x400 safe taken, 0x800 vault taken.
- Stats (Story000): RobUniqueHold.<type> = locations of the type with 0x80; RobbedTillsUnique / RobbedSafesUnique /
  RobbedVaultsUnique.<type> = locations with 0x200 / 0x400 / 0x800. 11/11 distinct game states for banks, payday,
  jewelry, pawn and liquor. Convenience stores run 1-2 above the table count in 4 of 11 (a location the table lacks),
  so every counter moves by the number of locations newly flagged, never recounted.
- Checklist lines (RobUniqueHold.<line>): BankRobbery = the four bank types (22), PaydayLoanRobbery (7),
  SmashNGrabsRobbery = jewelry + pawn (34), HoldupsRobbery = convenience + liquor + fast food (50); 12/15 states, the
  other 3 are tool-edited saves whose counters were raised without flags. RobUniqueHold (no qualifier) counts 0x80000.
- Banks and payday loan stores the game fully hit always also have 0x200 and 0x400 (0x80680); other types get 0x80080
  (the value the game wrote for a fully hit store with no register or safe taken).
Not written: vaults (which banks have one is not in our data), fast food (its counter moves without FlagState
entries), robbed.<location> counts, cash and every other section. Dutch Courage is a liquor store (in-game 13 -> 14).
"""
import completion
import stats
from hashdb_structure_data import ROBBERY_LOCATIONS

DISCOVERY = 0x940E954D
_LIST, _NAME, _FLAGS = '$0xe7c7e525', '$0xacec22be', '$0x56df0684'
HIT, FULL, TILLS, SAFE = 0x80000, 0x80, 0x200, 0x400

LOCATIONS = dict(ROBBERY_LOCATIONS)
LOCATIONS[0xCBCF59DD] = ('liquor', 'Dutch Courage')

# type: (label, stats qualifier, checklist line qualifier, completion key, flags written)
TYPES = {
    'fleeca': ('Fleeca banks', 'FleecaBankLocations', 'BankRobbery', 'bank_jobs', HIT | FULL | TILLS | SAFE),
    'lombank': ('Lombank banks', 'LombankBankRobberyLocations', 'BankRobbery', 'bank_jobs', HIT | FULL | TILLS | SAFE),
    'shorefront': ('ShoreFront banks', 'ShoreFrontBankRobberyLocations', 'BankRobbery', 'bank_jobs', HIT | FULL | TILLS | SAFE),
    'otherbank': ('Other banks', 'OtherBankRobberyLocations', 'BankRobbery', 'bank_jobs', HIT | FULL | TILLS | SAFE),
    'payday': ('Payday loan stores', 'PaydayLoanRobberyLocations', 'PaydayLoanRobbery', 'payday_jobs', HIT | FULL | TILLS | SAFE),
    'jewelry': ('Jewelry stores', 'JewelryStoreRobberyLocations', 'SmashNGrabsRobbery', 'smash_and_grabs', HIT | FULL),
    'pawn': ('Pawn stores', 'PawnStoreRobberyLocations', 'SmashNGrabsRobbery', 'smash_and_grabs', HIT | FULL),
    'liquor': ('Liquor stores', 'LiquorStoreRobberyLocations', 'HoldupsRobbery', 'stick_ups', HIT | FULL),
    'convenience': ('Convenience stores', 'ConvenienceStoreRobberyLocations', 'HoldupsRobbery', 'stick_ups', HIT | FULL),
}
LINE_TOTAL = {'BankRobbery': 22, 'PaydayLoanRobbery': 7, 'SmashNGrabsRobbery': 34, 'HoldupsRobbery': 50}


def _flags(save):
    obj = save.block(DISCOVERY)
    lst = obj['$0x7a47cb05']['$0x940e954d'][_LIST]
    out = {}
    for e in lst:
        h = int(e[_NAME]['$data'], 16) & 0xffffffff
        if h in out or type(e[_FLAGS]) is not int: raise ValueError(f'Unexpected discovery entry {h:08X}; nothing changed.')
        out[h] = e
    return obj, lst, out


def summary(save):
    """[(type, label, fully hit, total)] in TYPES order."""
    _, _, f = _flags(save)
    return [(t, v[0], sum(1 for h, (k, _) in LOCATIONS.items() if k == t and h in f and f[h][_FLAGS] & FULL),
             sum(1 for k, _ in LOCATIONS.values() if k == t)) for t, v in TYPES.items()]


def locations(save):
    """[(hash, type, name, flags or None)] for every known location."""
    _, _, f = _flags(save)
    return sorted(((h, k, n, f[h][_FLAGS] if h in f else None) for h, (k, n) in LOCATIONS.items()), key=lambda r: (r[1], r[2]))


def _stat_rows(save):
    rows = {}
    for r in stats.all_rows(save):
        if r['scope'] == 'Story000' and type(r['value']) is int:
            rows.setdefault((str(r['stat']).lower(), str(r['item'] or '').lower()), r)
    return rows


def fully_hit(save, types=None):
    """Mark every location of the chosen types fully hit. Returns the number of locations changed."""
    types = list(TYPES) if types is None else [t for t in types if t in TYPES]
    obj, lst, f = _flags(save)
    new_hit = 0; per = {}; changed = 0
    for h, (k, _) in sorted(LOCATIONS.items()):
        if k not in types: continue
        want = TYPES[k][4]; e = f.get(h)
        old = e[_FLAGS] if e else 0
        if old | want == old: continue
        if e is None:
            e = {_NAME: {'$data': '0x%08x' % h}, _FLAGS: 0}; lst.append(e)
        e[_FLAGS] = old | want; changed += 1
        d = per.setdefault(k, [0, 0, 0])
        d[0] += (want & FULL and not old & FULL); d[1] += bool(want & TILLS and not old & TILLS); d[2] += bool(want & SAFE and not old & SAFE)
        new_hit += not old & HIT
    if not per: return 0
    before = dict(save.edits)
    try:
        save.stage(DISCOVERY, obj)
        rows = _stat_rows(save)
        def bump(stat, item, n):
            r = rows.get((stat, item.lower()))
            if r is None or not n: return
            stats.set_any(save, r['table'], r['index'], r['value'] + n, r['value'])
            r['value'] += n
        lines = {}
        for k, (full, tills, safe) in per.items():
            q, line = TYPES[k][1], TYPES[k][2]
            bump('robuniquehold', q, full); lines[line] = lines.get(line, 0) + full
            bump('robbedtillsunique', q, tills); bump('robbedsafesunique', q, safe)
            bump('robbedtillsunique', '', tills); bump('robbedsafesunique', '', safe)
            for stat in ('robbedtills', 'robbedsafes'):   # repeats included: never below the unique count
                for item in (q, ''):
                    r, u = rows.get((stat, item.lower())), rows.get((stat + 'unique', item.lower()))
                    if r and u and r['value'] < u['value']: bump(stat, item, u['value'] - r['value'])
        bump('robuniquehold', '', new_hit)
        for line, n in lines.items():
            r = rows.get(('robuniquehold', line.lower()))
            if r is None or not n: continue
            key = next(v[3] for v in TYPES.values() if v[2] == line)
            completion.set_recorded_progress(save, key, min(r['value'] + n, LINE_TOTAL[line]))
            if r['value'] + n > LINE_TOTAL[line]:      # counter above the checklist total: keep the true count
                stats.set_any(save, r['table'], r['index'], r['value'] + n, LINE_TOTAL[line])
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return changed
