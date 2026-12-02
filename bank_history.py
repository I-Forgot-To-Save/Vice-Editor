"""Bank history (v0.70; amounts v0.74): view the checking / savings ledger, relabel, change amounts, trim.

Model (block 6296C122 ScriptBankLedger; lists 1E1E8A08 checking (game keeps <= 100), F4A14422 savings): each entry
{9D8E7980 EntryId, 6D0BD92F owner, F0E40798 counterparty, 37F7EBED memo, D876C338 business label, CFCDC72C,
706A1287 label value, A662D8BE amount, 818F6F6D running balance}. An empty ledger is one all-zero entry.
Safe edits only:
- relabel: memo / business label set to a label the game itself uses in ledgers (text_labels_data 'bank ledger');
  amounts and balances are untouched.
- trim: keep the newest N entries (by EntryId). The game drops the oldest entry itself at 100, so a history that
  starts mid-way is what game saves hold; balances stay consistent.
- amount (v0.74): the entry's amount changes; its balance, every later balance and the real account move by the
  same difference (money.set_balance, stats kept in step), so the statement still adds up to the account total.
"""
BLOCK = 0x6296C122
LISTS = {'checking': '$0x1e1e8a08', 'savings': '$0xf4a14422'}
K_ID, K_MEMO, K_BIZ, K_AMOUNT, K_BAL, K_FROM = '$0x9d8e7980', '$0x37f7ebed', '$0xd876c338', '$0xa662d8be', '$0x818f6f6d', '$0xf0e40798'


def _hex(h):
    return {'$data': f'0x{h & 0xffffffff:08x}'}


def _u(v):
    return int(v['$data'], 16) & 0xffffffff if isinstance(v, dict) else 0


def _entries(obj, kind):
    return obj['$0x24d043f2']['$0x6296c122']['$0x45a134ec'][LISTS[kind]]


def _real(e):
    return bool(e.get(K_ID))


def history(save, kind):
    """[{'id', 'label', 'label_id', 'field', 'amount', 'balance'}] newest first ('field' = 'memo' or 'business')."""
    from names import text
    out = []
    for e in _entries(save.block(BLOCK), kind):
        if not _real(e): continue
        memo, biz = _u(e.get(K_MEMO)), _u(e.get(K_BIZ))
        lid, field = (biz, 'business') if biz else (memo, 'memo') if memo else (0, None)
        who = _u(e.get(K_FROM))
        shown = text(lid, None) or (f'{lid:08X}' if lid else '') if lid else (text(who, None) or (f'Contact {who:08X}' if who else ''))
        out.append({'id': e[K_ID], 'label': shown, 'label_id': lid, 'field': field,
                    'amount': e.get(K_AMOUNT), 'balance': e.get(K_BAL)})
    return sorted(out, key=lambda r: -r['id'])


def labels():
    """{label id: text} the game uses in bank ledgers (from game saves)."""
    from names import text
    from text_labels_data import BANK_LEDGER
    return {h: t for h in BANK_LEDGER if (t := text(h, None))}


def relabel(save, kind, entry_id, label_id):
    """Set one entry's label (memo or business, whichever it uses) to a game ledger label."""
    if label_id not in labels(): raise ValueError('Pick a label the game uses in bank history')
    obj = save.block(BLOCK)
    hits = [e for e in _entries(obj, kind) if _real(e) and e[K_ID] == entry_id]
    if len(hits) != 1: raise ValueError('Entry not found; refresh the list')
    e = hits[0]
    key = K_BIZ if _u(e.get(K_BIZ)) else K_MEMO if _u(e.get(K_MEMO)) else None
    if key is None: raise ValueError('This entry names a contact, not a label; the game never labels those')
    if _u(e.get(key)) == label_id: return False
    e[key] = _hex(label_id)
    save.stage(BLOCK, obj)
    return True


def trim(save, kind, keep):
    """Keep only the newest `keep` (>= 1) entries. Returns how many were removed."""
    if type(keep) is not int or keep < 1: raise ValueError('Keep at least one entry')
    obj = save.block(BLOCK); L = _entries(obj, kind)
    real = [e for e in L if _real(e)]
    if len(real) <= keep: return 0
    newest = set(sorted(e[K_ID] for e in real)[-keep:])
    L[:] = [e for e in L if not _real(e) or e[K_ID] in newest]
    save.stage(BLOCK, obj)
    return len(real) - keep


def set_amount(save, kind, entry_id, amount):
    """Change one entry's amount. Its balance and every later balance move by the difference, and so does the real
    account (money.set_balance, which also keeps the stats in step), so the statement still adds up and ends at the
    account total. Returns the difference applied."""
    import money
    if type(amount) is not int or not -2**31 <= amount < 2**31: raise ValueError('Whole-dollar amount required')
    before = save.block(BLOCK)
    L = _entries(before, kind)
    hits = [e for e in L if _real(e) and e[K_ID] == entry_id]
    if len(hits) != 1: raise ValueError('Entry not found; refresh the list')
    old_amt = hits[0].get(K_AMOUNT)
    if type(old_amt) is not int: raise ValueError('This entry has no amount')
    diff = amount - old_amt
    if not diff: return 0
    accounts = [a for a in money.scan(save.block(money.BLOCK)) if a.kind == kind]
    if len(accounts) != 1: raise ValueError(f'Expected one {kind} account, found {len(accounts)}')
    acct = accounts[0]
    target = acct.total + diff
    if target < 0: raise ValueError(f'That would leave {kind} below $0 (now ${acct.total:,})')
    for e in L:
        if _real(e) and e[K_ID] >= entry_id and type(e.get(K_BAL)) is int and e[K_BAL] + diff < 0:
            raise ValueError('That would make an earlier balance negative')
    original = dict(save.edits)
    try:
        money.set_balance(save, acct.group, kind, target, big=kind == 'checking')       # account + stats (+ newest entry, replaced below)
        hits[0][K_AMOUNT] = amount
        for e in L:
            if _real(e) and e[K_ID] >= entry_id and type(e.get(K_BAL)) is int:
                e[K_BAL] += diff
                if not -2**31 <= e[K_BAL] < 2**31: raise ValueError('Balance out of range')
        save.stage(BLOCK, before)                                  # statement = original + this edit
    except Exception:
        save.edits.clear(); save.edits.update(original); raise
    return diff


MAX_ENTRIES = {'checking': 100}     # the game keeps 100 checking entries and drops the oldest itself


def add_entry(save, kind, label_id, amount):
    """v0.76: add a new newest entry (game ledger label, amount + = in / − = out). The account moves by the amount
    (money.set_balance, stats kept in step) and the entry's balance is the new account total, so the statement still
    adds up. Entry id = highest id in the list + 1, owner = the newest entry's owner. At the game's 100-entry cap the
    oldest entry is dropped, as the game does. Returns the new entry id."""
    import copy
    import money
    if label_id not in labels(): raise ValueError('Pick a label the game uses in bank history')
    if type(amount) is not int or not amount or not -2**31 <= amount < 2**31: raise ValueError('Type a non-zero whole-dollar amount')
    before = save.block(BLOCK)
    L = _entries(before, kind)
    real = [e for e in L if _real(e)]
    accounts = [a for a in money.scan(save.block(money.BLOCK)) if a.kind == kind]
    if len(accounts) != 1: raise ValueError(f'Expected one {kind} account, found {len(accounts)}')
    acct = accounts[0]
    target = acct.total + amount
    if target < 0: raise ValueError(f'That would leave {kind} below $0 (now ${acct.total:,})')
    if target >= 2**31: raise ValueError('That would push the balance past $2,147,483,647')
    if real:
        newest = max(real, key=lambda e: e[K_ID])
        entry = copy.deepcopy(newest); new_id = newest[K_ID] + 1
    else:
        entry = copy.deepcopy(L[0]) if L else {}; new_id = 1
        entry['$0x6d0bd92f'] = 0xC0000002
    for k in (K_FROM, K_BIZ): entry[k] = _hex(0)
    entry[K_MEMO] = _hex(label_id); entry['$0xcfcdc72c'] = 0; entry['$0x706a1287'] = 0
    entry[K_ID] = new_id; entry[K_AMOUNT] = amount; entry[K_BAL] = target
    original = dict(save.edits)
    try:
        money.set_balance(save, acct.group, kind, target, big=kind == 'checking')        # account + stats (ledger re-staged below)
        if not real: L[:] = []
        L.append(entry)
        cap = MAX_ENTRIES.get(kind)
        if cap and sum(map(_real, L)) > cap:
            oldest = min(e[K_ID] for e in L if _real(e))
            L[:] = [e for e in L if not (_real(e) and e[K_ID] == oldest)]
        save.stage(BLOCK, before)
    except Exception:
        save.edits.clear(); save.edits.update(original); raise
    return new_id


def fit_amount(save, kind, amount, entry_id=None):
    """v0.76: amount kept so the account stays inside money.limits() (worked out from the rest of the save).
    entry_id=None: a new entry's amount; else the new amount for that entry. Returns (amount, note)."""
    import money
    acct = next(a for a in money.scan(save.block(money.BLOCK)) if a.kind == kind)
    lo, hi, why = money.limits(save, acct)
    old = 0
    if entry_id is not None:
        old = next((e[K_AMOUNT] for e in _entries(save.block(BLOCK), kind) if _real(e) and e[K_ID] == entry_id), 0)
    top, bottom = old + hi - acct.total, old + min(lo, acct.total) - acct.total
    if amount > top: return top, f'capped at {top:+,} so {kind} stops at ${hi:,} ({why})'
    if amount < bottom: return bottom, f'limited to {bottom:+,} so {kind} keeps ${acct.total + bottom - old:,}'
    return amount, ''
