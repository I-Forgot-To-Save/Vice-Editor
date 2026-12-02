"""Money v2: account totals bounded by money-box capacities, with mirror synchronisation.

Model (observed in the supplied saves and corroborated by public PS5-tested research):
  account item (bank_checking / bank_savings / wallet) -> box item (slot slotid_currency_cash_container)
  -> currency_cash row whose *slot* name encodes the box capacity (slotid_currency_cash_<N>).
The game clamps a money row to its box capacity on load, so totals above the summed capacity are lost.

Mirrors kept consistent with the inventory total (otherwise in-game numbers disagree):
  statistics block 0x0635CBD9: stat 262 checking, 265 cash, 274 cash+checking, 275 savings (per character)
  ledger block 0x6296C122: newest checking / savings transaction balance.
The checking account is shared: ledger rows from both characters form one balance chain, so only the
newest entry is adjusted, and only per-character stats whose value equals the old balance are updated.

Implementation is original to Vice Save Editor; research credit: github.com/CoreyLyu76/gta6-save-editor.
"""
from dataclasses import dataclass, field
from jsav import joaat
from inventory import BLOCK, groups

MAIN = '$0xfc8f2620'
COL_GUID, COL_PARENT, COL_ITEM, COL_SLOT, COL_QTY, COL_FLAG = (
    '$0xb4bfeab1', '$0xc5730137', '$0xbe8e255c', '$0x12ae4287', '$0xe3fead7a', '$0x63b44f39')
ORDER, PARENTS, OWNER = '$0xabb1e011', '$0xd558e4da', '$0x3e226822'
SUBTABLES = ('$0x6ebbccb1', '$0xc500ddf4', '$0x9098d12e', '$0x1085013f')
MAIN_CODE = 1

CASH = joaat('currency_cash')
CHECKING, SAVINGS = joaat('bank_checking'), joaat('bank_savings')
WALLET_BOX = 0xED7F9A66
BOX_SLOT = joaat('slotid_currency_cash_container')

def _slot(n): return joaat(f'slotid_currency_cash_{n}')

# money-row slot hash -> (capacity, evidence)
SLOT_CAPACITY = {_slot(n): (n, 'slot name') for n in (5000, 20000, 95000, 400000, 500000, 1000000)}
SLOT_CAPACITY[0x81CC2559] = (85000, 'public PS5 test')
SLOT_CAPACITY[0x006854CF] = (15000, 'inferred: full at 15,000 in sample')
# v0.37: every cash slot's stack limit from the game data (item_data.LIMITS via money_data); confirms the two above.
import money_data
for _s, _c in money_data.CASH_SLOTS.items():
    if _c > 0: SLOT_CAPACITY.setdefault(_s, (_c, 'game data'))

# Capacity boxes that may be added under bank accounts: (box item, money slot, capacity).
# 0xA61B8949 is game-created in the supplied autosave (savings, 400,000 slot); the 500k/1M pair
# follows the same naming and was PS5-tested by public research (checking 1,985,000 / savings 2,000,000).
CAPACITY_BOXES = ((0xA61B8949, _slot(400000), 400000),
                  (0x6AB81283, _slot(500000), 500000),
                  (0x88E64EDF, _slot(1000000), 1000000))

# v0.37 big bank (experimental): the owner's 2026-11-26 save (garlicsaves edit, then loaded, played and saved by the
# game on PS5) holds checking as 666 currency_cash rows (slot 33AFF5CF = 1,500,000, the cash slot of the game's money
# box DB44180C) under one DB44180C box; the game kept the rows, counted them and wrote ledger entries on top.
BIG_BOX, BIG_SLOT, BIG_ROW = 0xDB44180C, 0x33AFF5CF, 1500000
BIG_LIMIT = 999000000
WALLET_SLOT = (money_data.BOXES[WALLET_BOX][0][0], money_data.BOXES[WALLET_BOX][0][1])   # (F8248DC6, 20000) game data

STATS_BLOCK, LEDGER_BLOCK = 0x0635CBD9, 0x6296C122
STAT_CHECKING, STAT_CASH, STAT_CASH_PLUS_CHECKING, STAT_SAVINGS = 262, 265, 274, 275
LEDGER = {'checking': '$0x1e1e8a08', 'savings': '$0xf4a14422'}
L_ENTRY, L_OWNER, L_DELTA, L_BALANCE = '$0x9d8e7980', '$0x6d0bd92f', '$0xa662d8be', '$0x818f6f6d'
INT32_MAX = 2**31 - 1

# Owner C0000002 (character 1) / C0000003 (character 2). Evidence, both snapshots: ledger rows owned by
# C0000002 carry Lucia's model hash 0xD058819F and rows owned by C0000003 carry Jason's 0x072B3FF4
# (one exception, a savings row), and the newest checking transaction belongs to the active character.
# Correlation only (registry confidence 2); not a controlled test.
LIKELY_CHARACTER = {1: 'Lucia', 2: 'Jason'}


@dataclass
class Box:
    item: int
    row: int            # main-table row of the box
    money_row: object   # main-table row of the currency_cash child, or None
    quantity: int
    capacity: object    # int or None when unknown
    evidence: str = ''


@dataclass
class Account:
    group: int
    owner: int
    kind: str           # checking | savings | wallet
    root_row: int
    boxes: list = field(default_factory=list)
    nonstandard: str = ''   # set when the layout is not one the game writes; read-only unless `stacked`
    stacked: bool = False   # several cash rows in one box, every row's slot known (editable since v0.37)

    @property
    def total(self): return sum(b.quantity for b in self.boxes)
    @property
    def capacity(self):
        """Sum of known capacities of boxes holding money; unknown boxes count at their current quantity."""
        return sum(b.capacity if b.capacity is not None else b.quantity for b in self.boxes if b.money_row is not None or self.kind == 'wallet')
    @property
    def character(self):
        """Statistics character number (owner 0xC0000002 -> 1)."""
        return (self.owner & 0xffffffff) - 0xC0000001
    def addable_boxes(self):
        """Capacity boxes that are absent, or present but empty, under a bank account."""
        if self.kind not in ('checking', 'savings'): return ()
        filled = {b.item for b in self.boxes if b.money_row is not None}
        return tuple(b for b in CAPACITY_BOXES if b[0] not in filled)
    def maximum(self, allow_new_boxes=False, big=False, *, extended=False):
        if extended and (self.kind=='wallet' or big or any(b.money_row is not None and b.capacity is not None for b in self.boxes)):
            return INT32_MAX
        if big and self.kind == 'checking': return INT32_MAX   # v0.76: 1,432 rows of 1,500,000 reach the 32-bit max
        recovering = self.kind == 'checking' and not self.total and any(
            b.money_row is not None and b.capacity is None for b in self.boxes)
        extra = sum(cap for _, _, cap in self.addable_boxes()) if allow_new_boxes or recovering else 0
        return min(INT32_MAX, self.capacity + extra)
    def minimum(self):
        return sum(1 for b in self.boxes if b.money_row is not None and b.quantity > 0)
    @property
    def label(self):
        names = {'checking': 'Bank checking', 'savings': 'Family savings', 'wallet': 'Cash wallet'}
        if self.kind == "wallet":
            who = LIKELY_CHARACTER.get(self.character)
            return f"{names[self.kind]} ({who}, likely; character {self.character})" if who else f"{names[self.kind]} (character {self.character})"
        return f"{names[self.kind]} (shared account)"


def _data(col):
    """Read a column without adding keys (empty columns omit '$data' in game output)."""
    return col if isinstance(col, list) else col.get('$data', [])


def _mutable(col):
    if isinstance(col, list): return col
    if '$data' not in col: raise ValueError('Refusing to insert into an empty table')
    return col['$data']


def _table(group, mutable=False):
    t = group[MAIN]
    get = _mutable if mutable else _data
    return {k: get(t[k]) for k in (COL_GUID, COL_PARENT, COL_ITEM, COL_SLOT, COL_QTY, COL_FLAG)}


def _children(group, cols, row):
    parents = _data(group[PARENTS])
    guid = cols[COL_GUID][row]
    if guid not in parents: return []
    idx = parents.index(guid)
    return [r for r, p in enumerate(cols[COL_PARENT]) if p == idx and r != row]


def scan(obj):
    """Return Account objects for every money account in the inventory block object."""
    result = []
    for gi, g in enumerate(groups(obj)):
        cols = _table(g)
        items = [x & 0xffffffff for x in cols[COL_ITEM]]
        roots = []
        for r, it in enumerate(items):
            if it == CHECKING: roots.append(('checking', r))
            elif it == SAVINGS: roots.append(('savings', r))
        for kind, root in roots:
            acct = Account(gi, g[OWNER], kind, root)
            for box in _children(g, cols, root):
                if cols[COL_SLOT][box] & 0xffffffff != BOX_SLOT: continue
                money = [c for c in _children(g, cols, box) if items[c] == CASH]
                if len(money) > 1:
                    # The game writes one cash row per box; several rows come from other editing tools. The game
                    # loads and keeps such boxes (v0.37), so they are editable row by row when every slot is known.
                    caps = [SLOT_CAPACITY.get(cols[COL_SLOT][c] & 0xffffffff) for c in money]
                    acct.nonstandard = f'{len(money)} cash rows in one money box (stacked; the game writes one per box)'
                    if all(info or cols[COL_QTY][c] == 0 for c, info in zip(money, caps)):
                        acct.stacked = True
                        for c, cap_info in zip(money, caps):
                            cap, ev = cap_info or (None, 'unknown slot')
                            acct.boxes.append(Box(items[box], box, c, cols[COL_QTY][c], cap, ev + '; stacked row'))
                    else:
                        acct.boxes.append(Box(items[box], box, money[0], sum(cols[COL_QTY][c] for c in money), None, 'several cash rows'))
                    continue
                m = money[0] if money else None
                slot = cols[COL_SLOT][m] & 0xffffffff if m is not None else None
                cap, ev = SLOT_CAPACITY.get(slot, (None, 'unknown slot')) if m is not None else (None, 'empty box')
                if m is None:
                    known = next((c for b, _, c in CAPACITY_BOXES if b == items[box]), None)
                    cap, ev = (known, 'capacity box') if known else (None, 'empty box')
                    gd = money_data.BOXES.get(items[box])
                    if cap is None and gd and len(gd) == 1 and gd[0][1] > 0: cap, ev = gd[0][1], 'empty box (game data)'
                acct.boxes.append(Box(items[box], box, m, cols[COL_QTY][m] if m is not None else 0, cap, ev))
            result.append(acct)
        for box, it in enumerate(items):
            if it != WALLET_BOX: continue
            found = False
            for m in _children(g, cols, box):
                if items[m] != CASH: continue
                slot = cols[COL_SLOT][m] & 0xffffffff
                cap, ev = SLOT_CAPACITY.get(slot, (None, 'unknown slot'))
                acct = Account(gi, g[OWNER], 'wallet', box, [Box(it, box, m, cols[COL_QTY][m], cap, ev)])
                result.append(acct); found = True
            if not found:
                # v0.38: the game deletes a wallet's cash row when it reaches $0 (owner's (3).zip: Jason's wallet box is
                # empty in SARC0000 and the game re-created the row in the later autosave). Listed as $0, refillable.
                cap = WALLET_SLOT[1]
                result.append(Account(gi, g[OWNER], 'wallet', box, [Box(it, box, None, 0, cap, 'empty wallet (game deletes the row at $0)')]))
    return result


def find(obj, group, kind):
    found = [a for a in scan(obj) if a.group == group and a.kind == kind]
    if len(found) != 1: raise ValueError(f'Expected one {kind} account in group {group}, found {len(found)}')
    return found[0]


def _used_guids(group):
    used = set(_data(group[PARENTS]))
    for name in (MAIN,) + SUBTABLES:
        if name in group: used.update(_data(group[name][COL_GUID]))
    return used


def _all_guids(obj):
    """Identifiers in use by every inventory group (they must be unique save-wide, not per group)."""
    used = set()
    for g in groups(obj): used |= _used_guids(g)
    return used


def _add_row(group, parent_guid, item, slot, quantity, used=None, flag=False):
    """Insert one main-table row under `parent_guid` (v0.32: at the end of the parent's subtree in the row order,
    with every table kept in walk order, as the game lays groups out; see inventory_tree.py).
    New identifiers follow the save-wide maximum (+1, +2, ...), as game-created rows do; pass `used` =
    _all_guids(obj) and reuse it across calls so several insertions stay unique. Returns (row, guid)."""
    from inventory_tree import insert_group
    if used is None: used = _used_guids(group)
    guid, = insert_group(group, parent_guid, [{'table': MAIN, 'item': item, 'slot': slot, 'qty': quantity, 'flag': flag}], used)
    return _data(group[MAIN][COL_GUID]).index(guid), guid


def plan(account, target, allow_new_boxes=False, big=False, *, extended=False):
    """Distribute target over boxes: fill existing boxes in order, then add capacity boxes, then (big bank)
    1,500,000 rows in a DB44180C box. Returns list of (action, box_item, amount, slot)."""
    if type(target) is not int: raise ValueError('Whole-dollar amount required')
    if big and account.kind != 'checking': raise ValueError('Big bank applies to the checking account only')
    if big: allow_new_boxes = True
    lo, hi = account.minimum(), account.maximum(allow_new_boxes, big, extended=extended)
    if not lo <= target <= hi:
        why = f' (each of its {lo:,} cash rows keeps at least $1; set $0 to empty it)' if target < lo and lo > 1 else ''
        raise ValueError(f'{account.label}: allowed range {lo:,} to {hi:,}{why}')
    steps, left = [], target
    filled = [b for b in account.boxes if b.money_row is not None]
    reserve = sum(b.quantity > 0 for b in filled)
    for b in filled:
        minimum = int(b.quantity > 0)
        reserve -= minimum
        limit = b.capacity if b.capacity is not None else b.quantity
        if extended and not big and b.capacity is not None:
            limit = INT32_MAX
        amount = max(minimum, min(limit, left - reserve))
        steps.append(('set', b, amount, None)); left -= amount
    empty_wallet = account.kind == 'wallet' and not filled and account.boxes and account.boxes[0].money_row is None
    if left > 0 and empty_wallet:     # v0.38: re-create the cash row the game deleted at $0 (same slot as the game's)
        if not extended and left > WALLET_SLOT[1]: raise ValueError(f'{account.label}: allowed range 0 to {WALLET_SLOT[1]:,}')
        steps.append(('fill_empty', account.boxes[0], left, WALLET_SLOT[0])); left = 0
    if left > 0:
        if not allow_new_boxes: raise ValueError('Target exceeds existing box capacity')
        for item, slot, cap in account.addable_boxes():
            if left <= 0: break
            amount = min(cap, left)
            existing = next((x for x in account.boxes if x.item == item), None)
            steps.append(('fill_empty' if existing else 'add_box', existing or item, amount, slot)); left -= amount
    while left > 0 and big:
        amount = min(BIG_ROW, left); steps.append(('stack', BIG_BOX, amount, BIG_SLOT)); left -= amount
    if left != 0: raise ValueError('Distribution failed')
    return steps


def _apply_inventory(obj, account, steps):
    g = groups(obj)[account.group]
    cols = _table(g, mutable=True)
    used = _all_guids(obj)
    stack = [a for act, _, a, _ in steps if act == 'stack']
    for action, box, amount, slot in steps:
        if action == 'stack': continue
        if action == 'set':
            if cols[COL_QTY][box.money_row] != box.quantity: raise ValueError('Inventory changed; refresh first')
            cols[COL_QTY][box.money_row] = amount
        else:
            if action == 'add_box':
                root_guid = cols[COL_GUID][account.root_row]
                _, box_guid = _add_row(g, root_guid, box, BOX_SLOT, 1, used)
            else:
                box_guid = cols[COL_GUID][box.row]
            _add_row(g, box_guid, CASH, slot, amount, used)
            cols = _table(g, mutable=True)
    if stack:
        from inventory_tree import insert_group
        rows = [{'table': MAIN, 'item': CASH, 'slot': BIG_SLOT, 'qty': a, 'flag': False} for a in stack]
        cols = _table(g)
        mine = [r for r in _children(g, cols, account.root_row) if cols[COL_ITEM][r] & 0xffffffff == BIG_BOX
                and cols[COL_SLOT][r] & 0xffffffff == BOX_SLOT]
        if mine: insert_group(g, cols[COL_GUID][mine[0]], rows, used)
        else:
            insert_group(g, cols[COL_GUID][account.root_row],
                         [{'table': MAIN, 'item': BIG_BOX, 'slot': BOX_SLOT, 'qty': 1, 'flag': False, 'children': rows}], used)


def _stats(save):
    obj = save.block(STATS_BLOCK)
    st = obj['$0x7a47cb05']['$0x0635cbd9']['$0x97232209']
    return obj, _mutable(st['$0x92f37a48']), _mutable(st['$0x46be9d78']), _mutable(st['$0x450ce2f0'])


def _ledger_sync(save, kind, old, new, log):
    obj = save.block(LEDGER_BLOCK)
    try: entries = obj['$0x24d043f2']['$0x6296c122']['$0x45a134ec'][LEDGER[kind]]
    except (KeyError, TypeError): log.append(f'{kind} ledger not present; skipped'); return None
    if not entries: log.append(f'{kind} ledger empty; skipped'); return None
    last = max(entries, key=lambda e: e[L_ENTRY])
    if last[L_BALANCE] != old:
        log.append(f'{kind} ledger newest balance {last[L_BALANCE]:,} differs from old total {old:,}; left unchanged')
        return None
    last[L_DELTA] += new - old; last[L_BALANCE] = new
    if not -INT32_MAX - 1 <= last[L_DELTA] <= INT32_MAX: raise ValueError('Ledger delta out of range')
    log.append(f'{kind} ledger entry #{last[L_ENTRY]} balance {old:,} -> {new:,}')
    return obj


def _stats_sync(save, account, old, new, log):
    obj, ids, chars, vals = _stats(save)
    delta = new - old; changed = False
    if account.kind == 'wallet':
        pairs = [(STAT_CASH, account.character)]
    elif account.kind == 'checking':
        pairs = [(STAT_CHECKING, c) for c in sorted(set(chars))]
    else:
        pairs = [(STAT_SAVINGS, c) for c in sorted(set(chars))]
    for stat, char in pairs:
        for i, (sid, c) in enumerate(zip(ids, chars)):
            if sid != stat or c != char or vals[i] != old: continue
            vals[i] = new; changed = True
            log.append(f'stat {stat} character {char}: {old:,} -> {new:,}')
            if stat in (STAT_CHECKING, STAT_CASH):
                for j, (sid2, c2) in enumerate(zip(ids, chars)):
                    if sid2 == STAT_CASH_PLUS_CHECKING and c2 == char:
                        if not -INT32_MAX - 1 <= vals[j] + delta <= INT32_MAX:
                            # 274 = cash + checking; both can be up to int32 max in extended mode (v0.66 audit)
                            raise ValueError(f'Cash and checking together would pass {INT32_MAX:,} for this '
                                             'character (statistic 274 overflows). Lower one of them first.')
                        vals[j] += delta
                        log.append(f'stat 274 character {char}: {vals[j]-delta:,} -> {vals[j]:,}')
    if not changed: log.append(f'no statistics mirror matched {old:,}; statistics unchanged')
    return obj if changed else None


def checking_max(save):
    """v0.76: highest checking balance: 2,147,483,647 (the game's 32-bit money values) less the largest wallet, because
    statistic 274 holds cash + checking per character in the same 32-bit range."""
    wallets = [a.total for a in scan(save.block(BLOCK)) if a.kind == 'wallet']
    return INT32_MAX - max(wallets, default=0)


def limits(save, account, extended=False):
    """v0.76: (lowest, highest, why highest) this account can be set to, worked out from the rest of the save:
    checking grows in 1,500,000 rows to 2,147,483,647 less the largest wallet; a wallet (extended) stops at
    2,147,483,647 less checking, because statistic 274 holds cash + checking per character as one 32-bit value."""
    accounts = scan(save.block(BLOCK))
    checking = next((a.total for a in accounts if a.kind == 'checking'), 0)
    if account.kind == 'checking':
        wallet = max((a.total for a in accounts if a.kind == 'wallet'), default=0)
        hi = INT32_MAX - wallet
        why = f"the game's 32-bit limit less your largest wallet (${wallet:,})" if wallet else "the game's 32-bit limit"
    elif account.kind == 'wallet':
        hi = account.maximum(False, extended=extended); why = 'the wallet limit'
        if hi > INT32_MAX - checking: hi, why = INT32_MAX - checking, f"the game's 32-bit limit less checking (${checking:,})"
    else:
        hi, why = account.maximum(False, extended=extended), 'the account limit'
    return min(account.minimum(), hi), hi, why


def fit(save, account, target, extended=False):
    """v0.76: target kept inside limits(); returns (amount, note) where note says what was adjusted ('' if none)."""
    lo, hi, why = limits(save, account, extended)
    if target > hi: return hi, f'capped at ${hi:,} ({why})'
    if target < 0: return 0, 'set to $0 (balances cannot go below $0)'
    if 0 < target < lo: return lo, f'raised to ${lo:,} (each of the {lo:,} cash rows keeps at least $1; type 0 to empty it)'
    return target, ''


def set_balance(save, group, kind, target, allow_new_boxes=False, sync=True, big=False, *, extended=False):
    """Stage a money change atomically (inventory + mirrors). Returns a human-readable log.
    big=True (checking only, experimental): amounts above the capacity boxes go into 1,500,000 rows in a
    DB44180C box, the layout the game kept in the owner's 2026-11-26 save (up to BIG_LIMIT)."""
    obj = save.block(BLOCK)
    account = find(obj, group, kind)
    old = account.total
    if type(target) is not int:
        raise ValueError('Whole-dollar amount required')
    if target == old:
        return ['No change']
    if kind == 'checking' and target == 0:
        bank = groups(obj)[group]
        cols = _table(bank, mutable=True)
        cash_rows = {row for box in account.boxes
                     for row in _children(bank, cols, box.row)
                     if cols[COL_ITEM][row] & 0xffffffff == CASH}
        if not cash_rows or sum(cols[COL_QTY][row] for row in cash_rows) != old:
            raise ValueError('Could not identify every checking cash row')
        for row in cash_rows:
            cols[COL_QTY][row] = 0
        steps = []
    else:
        if account.nonstandard and not account.stacked:
            raise ValueError(f'{account.label}: {account.nonstandard}. Reset checking to zero before editing.')
        # A foreign editor may have used only unrecognized cash slots. After
        # recovery, a supported capacity box can hold the replacement balance.
        recovered = kind == 'checking' and not old and any(
            b.money_row is not None and b.capacity is None for b in account.boxes)
        steps = plan(account, target, allow_new_boxes or recovered, big, extended=extended)
        _apply_inventory(obj, account, steps)
    after = find(obj, group, kind)
    if after.total != target: raise ValueError('Total mismatch after distribution')
    log = [f'{account.label}: {old:,} -> {target:,}']
    log += [f'  added {s[2]:,} in new capacity box 0x{s[1]:08X}' for s in steps if s[0] == 'add_box']
    nb = sum(1 for s in steps if s[0] == 'stack')
    if nb: log.append(f'  big bank: added {nb} row(s) of up to {BIG_ROW:,} in box 0x{BIG_BOX:08X} (experimental)')
    staged = {BLOCK: obj}
    if sync:
        try:
            st = _stats_sync(save, account, old, target, log)
            if st is not None: staged[STATS_BLOCK] = st
            if kind in LEDGER:
                led = _ledger_sync(save, kind, old, target, log)
                if led is not None: staged[LEDGER_BLOCK] = led
        except (KeyError, TypeError, IndexError) as exc:
            log.append(f'mirror sync skipped: layout differs ({exc!r})')
    before = dict(save.edits)
    try:
        for h, o in staged.items(): save.stage(h, o)
    except Exception:
        save.edits = before; raise
    return log


def summary(save):
    rows = []
    for a in scan(save.block(BLOCK)):
        rows.append({'group': a.group, 'character': a.character, 'kind': a.kind, 'total': a.total,
                     'capacity': a.capacity, 'max_with_boxes': a.maximum(True), 'note': a.nonstandard, 'stacked': a.stacked,
                     'boxes': [{'item': f'0x{b.item:08X}', 'quantity': b.quantity, 'capacity': b.capacity,
                                'evidence': b.evidence} for b in a.boxes]})
    return rows
