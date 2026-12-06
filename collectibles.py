"""Collectibles tracker (v0.36): photo ops, shipwreck and dive-spot treasure, trading cards and other discoveries.

Block E4FCC5FA (RESEARCH.md v0.36) lists EVERY collectible in two tables keyed by `2C99B768`:
  BC515B02 (722 world discoveries) and A474D047 (886, mostly trading cards), with columns
  CAB27D5F state (0 not found, 5 found), A7CC5745 when (Unix seconds of the pick-up; 1 on some story-granted entries),
  and on A474D047 also 69E24CFE (1 on cards, 3 on a few others) and 9607F9AF (always 0).
The location display comes from the coordinate catalogue. Bulk marking updates save tracker state and timestamps.
The game may award other records separately.
"""
import datetime
from collectible_data import COLLECTIBLES
from collectible_families_data import FAMILIES

# v0.85: label the numbered families (gold doubloons, meteorites, Ahol street art, scan targets, magazines, watches...)
# that collectible_data leaves unnamed (devtools/build_collectible_families.py; every id is in our saves' tables).
for _h, (_label, _cat) in FAMILIES.items():
    if _h in COLLECTIBLES:
        _old = COLLECTIBLES[_h]
        COLLECTIBLES[_h] = (_label, _cat, _old[2], _old[3])
# A gold doubloon or meteorite picked up in game: entry (time, 5, kind 1) and numcollected/collectibles + 1 each
# (a player's game-written before/after pair, Save Garage 1.50 notes: 627 -> 629 for one of each).
PIECE_COUNTER = ('numcollected', 'collectibles', 'Story000')
COUNTED_PIECES = ('Gold doubloons', 'Meteorites')
from jsav import joaat
from world import saved_at

BLOCK = 0xE4FCC5FA
TABLES = {'world': '$0xbc515b02', 'cards': '$0xa474d047'}
KEY, STATE, WHEN = '$0x2c99b768', '$0xcab27d5f', '$0xa7cc5745'
FOUND = 5
HOOPS = {joaat(f'basketballhoop{n}'): n for n in range(100)}
CARD_KIND = '$0x69e24cfe'
# SARC0000 and SARC0004 in sample (2) show the bulk-found representation
# (kind 1) for the catalogue's unnamed secondary records, except these IDs.
# 398596A0 has also been observed as kind 1, but a naturally found entry uses
# kind 3. BB37D528 occurs twice and has never been observed as found.
_SPECIAL_SECONDARY_KINDS = {0x398596A0: 3, 0x4753323B: 3, 0x62D8E946: 3}
UNRESOLVED_SECONDARY = {0xBB37D528}


def _secondary_kind(identifier):
    entry = COLLECTIBLES.get(identifier)
    if entry is None or entry[2] != 'cards' or identifier in UNRESOLVED_SECONDARY:
        return None
    return _SPECIAL_SECONDARY_KINDS.get(identifier, 1)


def _found_timestamp(save):
    # A timestamp of 1 is present on game-granted records with no date.
    try:
        recorded = saved_at(save)
    except (ValueError, OverflowError, OSError):
        recorded = None
    return int(recorded.timestamp()) if recorded is not None else 1


def rows(save):
    """[(id, label, category, found?, when text, position or None)] for every entry in the save's two tables."""
    b = save.block(BLOCK)['$0x7a47cb05']['$0xe4fcc5fa']; out = []
    for table, key in TABLES.items():
        t = b[key]; ids = t[KEY]['$data']; st = t[STATE]['$data']; wh = t[WHEN]['$data']
        for i, h in enumerate(ids):
            h &= 0xffffffff; label, cat, _, pos = COLLECTIBLES.get(h, (f'Collectible {h:08X}', 'Unnamed collectibles', table, None))
            found = st[i] == FOUND; w = wh[i]
            when = datetime.datetime.fromtimestamp(w, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M') if w > 10**8 else ('yes (no date)' if found else '')
            out.append((h, label, cat, found, when, pos))
    return out


def summary(save):
    """{category: (found, total)}."""
    s = {}
    for _, _, cat, found, _, _ in rows(save):
        f, n = s.get(cat, (0, 0)); s[cat] = (f + found, n + 1)
    return s


def mark_found(save, row=None):
    """Mark supported tracker records found. A row selects one entry in rows(save) order."""
    obj = save.block(BLOCK)
    block = obj['$0x7a47cb05']['$0xe4fcc5fa']
    changed = skipped = offset = pieces = 0
    stamp = None
    for table, key in TABLES.items():
        record = block[key]
        entries, states, dates = (record[k]['$data'] for k in (KEY, STATE, WHEN))
        kinds = record[CARD_KIND]['$data'] if table == 'cards' else None
        if len(entries) != len(states) or len(entries) != len(dates) or (
            kinds is not None and len(entries) != len(kinds)
        ):
            raise ValueError('Collectible columns differ in length')
        for index, entry in enumerate(entries):
            if (row is not None and row != offset + index) or states[index] == FOUND:
                continue
            if table == 'world' and entry & 0xffffffff in HOOPS:
                skipped += 1
                continue
            if states[index] != 0:
                skipped += 1
                continue
            if kinds is not None and kinds[index] == 0:
                kind = _secondary_kind(entry & 0xffffffff)
                if kind is None:
                    skipped += 1
                    continue
                kinds[index] = kind
            if not dates[index]:
                if stamp is None:
                    stamp = _found_timestamp(save)
                dates[index] = stamp
            states[index] = FOUND
            changed += 1
            pieces += COLLECTIBLES.get(entry & 0xffffffff, ('', ''))[1] in COUNTED_PIECES
        offset += len(entries)
    if row is not None and not 0 <= row < offset:
        raise ValueError('Collectible row no longer exists')
    if changed:
        save.stage(BLOCK, obj)
        sync_card_counter(save)
        if pieces:
            import stats
            r = [r for r in stats.all_rows(save) if (r['stat'], r['item'], r['scope']) == PIECE_COUNTER]
            if len(r) == 1 and type(r[0]['value']) is int:
                stats.set_any(save, r[0]['table'], r[0]['index'], r[0]['value'] + pieces, r[0]['value'])
    return changed, skipped


# v0.61: the game counts every trading card picked up in the Story000 stat numcollected/collectiblecards. In all 9
# play-made save states the counter equals the number of found 'Trading cards' records exactly; bulk-marked saves
# kept the old count (testers: collectibles "KO"). Syncing it gives the value the game would have after picking them
# up. The broader numcollected/collectibles counter also counts pickups outside this table, so it is not touched.
CARD_COUNTER = ('numcollected', 'collectiblecards', 'Story000')


def found_trading_cards(save):
    record = save.block(BLOCK)['$0x7a47cb05']['$0xe4fcc5fa'][TABLES['cards']]
    return sum(1 for e, st in zip(record[KEY]['$data'], record[STATE]['$data'])
               if st == FOUND and COLLECTIBLES.get(e & 0xffffffff, (None, None))[1] == 'Trading cards')


def sync_card_counter(save):
    """Set the trading-card counter to the number of found cards. Returns 1 when it changed."""
    import stats
    rows = [r for r in stats.all_rows(save) if (r['stat'], r['item'], r['scope']) == CARD_COUNTER]
    if len(rows) != 1 or type(rows[0]['value']) is not int:
        return 0
    want = found_trading_cards(save)
    if rows[0]['value'] == want:
        return 0
    stats.set_any(save, rows[0]['table'], rows[0]['index'], want, rows[0]['value'])
    return 1
