"""Challenges (v0.36, experimental): the 80 story challenges (Combat, Criminal, Exploration, Fitness, High Roller,
Sports, Survivalist, Vehicle) with their in-game titles, and completing them the way the game records it.

Block 3000010D (RESEARCH.md v0.36): `0D01AA6B` groups (`E3232852` group id) of entries (`B96168EE` challenge id,
`5B6D61B8` done). Completing a challenge in the owner's snapshots (High Roller 2 -> 4) also changed three statistics:
ChallengesCompleted · <group> (2 -> 4), ChallengesCompleted total (12 -> 14) and the decimal TotalProgressMade ·
ChallengesCompleted (17.142859 -> 20.0 = completed / 70 x 100). complete() writes all of them. Three unnamed groups
(132 entries, no titles in the game data) are listed but not changed.

v0.37: group 348D4BE2 is `AchievementsSP` (JOAAT of the lower-case name, same pattern as the challenge groups); the
platform achievement titles are not in the game's text tables. Entries carry trackers (`B7440B46`): a value
(`7F35E4F5`) and a statistic reference (`371C022C`: base `F489D8BA`, item `F50C1B43`, scope `24D122E8`, named by the
statistics name tables). Trackers that point at ChallengesCompleted · <group> equal that statistic in both owner
snapshots, and the game raised them together with the counter (High Roller 2 -> 4), so complete() updates them too.
Other trackers are not mirrors (time-windowed distances, streaks) and are never changed.
"""
from struct import pack, unpack

from jsav import joaat
from challenge_data import CHALLENGES
import stats

BLOCK = 0x3000010D
PROGRESS_BASE = 70          # TotalProgressMade = completed / 70 x 100 in both owner snapshots (12 -> 17.142859, 14 -> 20.0)
GROUP_TEXT = {'CombatChallengesSP': 'Combat', 'CriminalChallengesSP': 'Criminal', 'ExplorationChallengesSP': 'Exploration',
              'FitnessChallengesSP': 'Fitness', 'HighRollerChallengesSP': 'High Roller', 'SportsChallengesSP': 'Sports',
              'SurvivalistChallengesSP': 'Survivalist', 'VehicleChallengesSP': 'Vehicle'}


GROUP_NAMES = {0x348D4BE2: 'Achievements', 0xE7C89BFD: 'Tracked goals A', 0xD6D53427: 'Tracked goals B'}
TRACKER_KINDS = {0x209F39E2: 'none', 0xCC131657: 'count', 0x6648CC39: 'decimal', 0x6151FB22: 'counter',
                 0xEF1E099C: 'all of', 0x420EE8A9: 'yes / no'}
_REF = ('$0xf489d8ba', '$0xf50c1b43', '$0x24d122e8')
_CC = 0xA1A4B648            # ChallengesCompleted


def _type(t):
    v = t.get('$type'); return int(v, 16) if isinstance(v, str) else (v or 0) & 0xffffffff


def _parts(t):
    """The single trackers inside one entry tracker (an 'all of' tracker holds a list)."""
    return list(t.get('$0xa0f018c6', [])) if _type(t) == 0xEF1E099C else [t]


def _ref(x):
    r = x.get('$0x371c022c')
    if not isinstance(r, dict) or _REF[0] not in r: return None
    return tuple(int(r[c]['$data'], 16) for c in _REF)


def describe(x):
    """'ChallengesCompleted · High Roller (Total) = 4' for one single tracker."""
    from stat_names_data import NAMES
    kind = TRACKER_KINDS.get(_type(x), f'{_type(x):08X}')
    if kind == 'none': return ''
    ref, v = _ref(x), x.get('$0x7f35e4f5')
    if isinstance(v, float): v = f'{v:,.1f}'
    elif isinstance(v, int) and not isinstance(v, bool): v = f'{v:,}'
    if not ref: return f'{kind}: {v}'
    base, item, scope = (NAMES.get(h, f'{h:08X}') if h else '' for h in ref)
    name = ' · '.join(stats._pretty(n) for n in (base, GROUP_TEXT.get(item, item)) if n)
    sc = stats.SCOPE_TEXT.get(scope.lower(), stats._pretty(scope)) if scope else 'Total'
    return f'{name} ({sc}) = {v}'


def trackers(save):
    """[(group text, entry id, done?, tracker text)] for the entries that are not titled story challenges."""
    out = []
    for g in _groups(save.block(BLOCK)):
        gid = int(g['$0xe3232852']['$data'], 16)
        for e in g['$0x272d68ad']:
            h = int(e['$0xb96168ee']['$data'], 16)
            if h in CHALLENGES: continue
            t = e.get('$0xb7440b46') or {}
            text = '; '.join(d for d in (describe(x) for x in _parts(t)) if d)
            out.append((GROUP_NAMES.get(gid, f'Other ({gid:08X})'), h, bool(e['$0x5b6d61b8']), text))
    return out


def _flag_groups(obj, names):
    """Select the recognized groups and verify the shared boolean record format."""
    result = {}
    for group in _groups(obj):
        name = GROUP_NAMES.get(int(group['$0xe3232852']['$data'], 16))
        if name not in names:
            continue
        entries = group['$0x272d68ad']
        ids = {int(entry['$0xb96168ee']['$data'], 16) for entry in entries}
        if name in result or len(ids) != len(entries) or any(
            type(entry.get('$0x5b6d61b8')) is not bool for entry in entries
        ):
            raise ValueError(f'Expected unique {name} entries with boolean completion flags')
        result[name] = entries
    if set(result) != set(names):
        raise ValueError('One or more requested tracker groups are missing')
    return result


def set_tracker_flag(save, name, entry_id, complete):
    """Stage one completion flag. Completing also empties its tracker, as the game does (v0.61)."""
    if type(complete) is not bool:
        raise ValueError('Tracker completion must be a boolean')
    obj = save.block(BLOCK)
    entries = _flag_groups(obj, (name,))[name]
    entry = next((e for e in entries if int(e['$0xb96168ee']['$data'], 16) == entry_id), None)
    if entry is None:
        raise ValueError('Tracker entry no longer exists')
    stale = complete and TRACKER in entry and entry[TRACKER] != EMPTY_TRACKER
    if entry['$0x5b6d61b8'] == complete and not stale:
        return False
    entry['$0x5b6d61b8'] = complete
    if stale:
        entry[TRACKER] = dict(EMPTY_TRACKER)
    save.stage(BLOCK, obj)
    return True


def set_achievement_flag(save, entry_id, complete):
    """Stage one AchievementsSP boolean (completing empties its tracker, as the game does)."""
    return set_tracker_flag(save, 'Achievements', entry_id, complete)


def complete_tracker_flags(save, names, *, preview=False):
    """Return each group's (pending, total) counts and optionally stage all flags."""
    obj = save.block(BLOCK)
    counts = {}
    repaired = False
    for name, entries in _flag_groups(obj, names).items():
        pending = [entry for entry in entries if not entry['$0x5b6d61b8']]
        stale = [entry for entry in entries if entry['$0x5b6d61b8'] and TRACKER in entry
                 and entry[TRACKER] != EMPTY_TRACKER]
        counts[name] = (len(pending), len(entries))
        for entry in pending + stale:
            entry['$0x5b6d61b8'] = True
            if TRACKER in entry:
                entry[TRACKER] = dict(EMPTY_TRACKER)
        repaired = repaired or bool(stale)
    if not preview and (any(pending for pending, _ in counts.values()) or repaired):
        save.stage(BLOCK, obj)
    return counts


def complete_achievement_flags(save, *, preview=False):
    """Return incomplete and total achievement counts; optionally stage the flags."""
    return complete_tracker_flags(save, ('Achievements',), preview=preview)['Achievements']


def _sync_trackers(obj, new):
    """Set trackers of ChallengesCompleted · <group> (or the total) to the new counter to the supplied counters.
    Returns the number changed."""
    n = 0
    for g in _groups(obj):
        for e in g['$0x272d68ad']:
            for x in _parts(e.get('$0xb7440b46') or {}):
                ref = _ref(x)
                if not ref or ref[0] != _CC or ref[1] not in new or TRACKER_KINDS.get(_type(x)) != 'count': continue
                if ref[2] not in (0, 0x5B5EEFFE): continue        # Story000 (total) scope only
                # v0.38: the game keeps these trackers equal to the counter when it saves, even a stale one whose
                # counter did not change (a second playthrough had one at 4 that the game set to 10).
                if x.get('$0x7f35e4f5') != new[ref[1]]: x['$0x7f35e4f5'] = new[ref[1]]; n += 1
    return n


def _groups(obj):
    return obj['$0x7a47cb05']['$0x3000010d']['$0x0d01aa6b']


def rows(save):
    """[(challenge id, group text, title, description, done?, known?)] in the save's order."""
    out = []
    for g in _groups(save.block(BLOCK)):
        gid = int(g['$0xe3232852']['$data'], 16)
        for e in g['$0x272d68ad']:
            h = int(e['$0xb96168ee']['$data'], 16); c = CHALLENGES.get(h)
            if c: out.append((h, GROUP_TEXT.get(c[1], c[1]), c[2], c[3], bool(e['$0x5b6d61b8']), True))
            else: out.append((h, GROUP_NAMES.get(gid, f'Other ({gid:08X})'), f'{GROUP_NAMES.get(gid, "Entry")} {h:08X}', '', bool(e['$0x5b6d61b8']), False))
    return out


def _stat_rows(save):
    """(per-group count rows {group name: row}, total count row, progress row) from the statistics tables."""
    per, total, prog = {}, None, None
    for r in stats.all_rows(save):
        if r['scope'].lower() != 'story000': continue
        if r['stat'] == 'ChallengesCompleted' and r['item'] in GROUP_TEXT: per[r['item']] = r
        elif r['stat'] == 'ChallengesCompleted' and not r['item']: total = r
        elif r['stat'] == 'TotalProgressMade' and r['item'] == 'ChallengesCompleted': prog = r
    return per, total, prog


# v0.61: when the game completes a challenge it replaces its progress tracker (B7440B46) with this empty one. Every
# completed challenge in the owner's game-written saves has it (66/66, 18/18, 12/12; never a live tracker). Bulk edits
# that set only the flag left a live tracker (e.g. 'score 273' of $1,000 for Well Groomed), which testers saw as the
# challenge not being completed.
TRACKER = '$0xb7440b46'
EMPTY_TRACKER = {'$type': '0x209f39e2'}


def complete(save, ids):
    """Mark named challenges done and update the challenge counters like the game. Returns the number completed."""
    want = {i & 0xffffffff for i in ids}
    if not want: return 0
    if any(i not in CHALLENGES for i in want): raise ValueError('Only named story challenges can be completed')
    obj = save.block(BLOCK); n = repaired = 0
    for g in _groups(obj):
        for e in g['$0x272d68ad']:
            if int(e['$0xb96168ee']['$data'], 16) not in want:
                continue
            if not e['$0x5b6d61b8']:
                e['$0x5b6d61b8'] = True
                n += 1
            if TRACKER in e and e[TRACKER] != EMPTY_TRACKER:   # also repairs challenges completed by older edits
                e[TRACKER] = dict(EMPTY_TRACKER)
                repaired += 1
    done = {}
    for g in _groups(obj):
        for e in g['$0x272d68ad']:
            c = CHALLENGES.get(int(e['$0xb96168ee']['$data'], 16))
            if c and e['$0x5b6d61b8']: done[c[1]] = done.get(c[1], 0) + 1
    new = {joaat(k.lower()): v for k, v in done.items()}
    for gname in GROUP_TEXT:
        new.setdefault(joaat(gname.lower()), 0)
    new[0] = sum(new.values())
    updated_trackers = _sync_trackers(obj, new)
    before = dict(save.edits)
    try:
        if n or updated_trackers or repaired:
            save.stage(BLOCK, obj)
        per, total, prog = _stat_rows(save); count = sum(done.values())
        for grp, r in per.items():
            v = done.get(grp, 0)
            if r['value'] != v: stats.set_any(save, r['table'], r['index'], type(r['value'])(v) if not isinstance(r['value'], bool) else v)
        if total and total['value'] != count: stats.set_any(save, total['table'], total['index'], count)
        if prog:
            # The game rounds the ratio and the multiplication separately to float32.
            ratio, = unpack('<f', pack('<f', min(count, PROGRESS_BASE) / PROGRESS_BASE))
            pct, = unpack('<f', pack('<f', ratio * 100))
            if abs(prog['value'] - pct) > 1e-4: stats.set_any(save, prog['table'], prog['index'], pct)
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return n
