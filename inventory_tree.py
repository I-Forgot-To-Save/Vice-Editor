"""Insert records into an inventory group the way the game lays them out (v0.32).

Observed in every game-written group of both sample snapshots (RESEARCH.md v0.32):
  * the row-order list ($0xabb1e011, entries (row << 4) | table code) is a preorder walk of the record tree:
    every record follows its parent, and a parent's whole subtree is contiguous;
  * each table's rows are stored in that same walk order (0 rows out of order in 813);
  * the parent list ($0xd558e4da) is an index table in no particular order (the game reshuffles it).
New records therefore go at the end of their parent's subtree, and every table is re-laid out in walk order.
Record identifiers continue from the save-wide maximum, in creation (preorder) order, as game-created runs do.
"""
from inventory import groups
from money import ORDER, PARENTS, COL_GUID, COL_PARENT, COL_ITEM, COL_SLOT, COL_QTY, COL_FLAG, _data, _all_guids

TABLE_CODES = {'$0xfc8f2620': 1, '$0x6ebbccb1': 2, '$0xc500ddf4': 3, '$0x9098d12e': 4, '$0x1085013f': 5}
CODE_TABLES = {c: t for t, c in TABLE_CODES.items()}
INT32_MAX = 2**31 - 1


def _col(table, key, create=False):
    c = table[key]
    if isinstance(c, list): return c
    if '$data' not in c:
        if not create: return []
        c['$data'] = []
    return c['$data']


def _store(existing, value):
    """A 32-bit value in the representation the column already uses (signed or unsigned)."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xffffffff: return value
    signed = any(isinstance(x, int) and not isinstance(x, bool) and x < 0 for x in existing)
    unsigned = any(isinstance(x, int) and not isinstance(x, bool) and x > INT32_MAX for x in existing)
    if signed and unsigned: raise ValueError('Mixed signed and unsigned values in a column (the save was probably changed by another tool); refusing to insert')
    return value - 2**32 if signed and value > INT32_MAX else value


def walk(group):
    """[(table key, row)] in the game's row-order list."""
    return [(CODE_TABLES[x & 15], x >> 4) for x in _data(group[ORDER])]


def _guid(group, table, row): return _data(group[table][COL_GUID])[row]


def _parent_guid(group, table, row):
    p = _data(group[table][COL_PARENT])[row]; ps = _data(group[PARENTS])
    return ps[p] if 0 <= p < len(ps) else None


def subtree_end(group, seq, guid):
    """Index in `seq` just after the last record of `guid`'s subtree."""
    guids = [_guid(group, t, r) for t, r in seq]
    if guid not in guids: raise ValueError('Parent record not found in the row order')
    i = guids.index(guid); inside = {guid}; j = i + 1
    while j < len(seq):
        if _parent_guid(group, *seq[j]) not in inside: break
        inside.add(guids[j]); j += 1
    return j


def check_walk(group):
    """True when the row order is a preorder walk with contiguous subtrees and tables in walk order."""
    seq = walk(group)
    pos = {_guid(group, t, r): i for i, (t, r) in enumerate(seq)}
    if len(pos) != len(seq): return False
    stack = []
    for t, r in seq:
        par = _parent_guid(group, t, r)
        if par == _guid(group, t, r): par = None   # the group root is its own parent
        while stack and stack[-1] != par: stack.pop()
        if par in pos and not stack: return False
        stack.append(_guid(group, t, r))
    return all([r for tt, r in seq if tt == t] == sorted(r for tt, r in seq if tt == t) for t in TABLE_CODES if t in group)


def _relayout(group, seq):
    """Reorder every column of every table to follow `seq`, then rewrite the row-order list."""
    newrow = {}
    for t in TABLE_CODES:
        if t not in group: continue
        rows = [r for tt, r in seq if tt == t]
        n = len(_col(group[t], COL_GUID))
        if sorted(rows) != list(range(n)): raise ValueError(f'Row order does not cover table {t}')
        if rows != list(range(n)):
            for key, c in group[t].items():
                col = _col(group[t], key)
                if len(col) == n: col[:] = [col[r] for r in rows]
        newrow.update({(t, r): i for i, r in enumerate(rows)})
    order = _col(group, ORDER, create=True)
    order[:] = [(newrow[(t, r)] << 4) | TABLE_CODES[t] for t, r in seq]


def insert(obj, group_index, parent_guid, nodes, used=None):
    """Insert a tree of new records under `parent_guid` in group `group_index` of the inventory block object.

    nodes: [{'table': key, 'item': hash, 'slot': hash, 'qty': int, 'flag': bool, 'extra': {column key: value},
             'children': [...]}]. Returns the new identifiers in creation (preorder) order."""
    return insert_group(groups(obj)[group_index], parent_guid, nodes, _all_guids(obj) if used is None else used)


def move_subtree(group, guid, parent_guid):
    """Move an existing inventory subtree to the end of a different parent's subtree."""
    if guid == parent_guid or not check_walk(group):
        raise ValueError('Inventory row order does not support this move')
    seq = walk(group)
    end = subtree_end(group, seq, guid)
    start = next(i for i, entry in enumerate(seq) if _guid(group, *entry) == guid)
    moving = seq[start:end]
    table, row = moving[0]
    if _parent_guid(group, table, row) == parent_guid:
        return
    rest = seq[:start] + seq[end:]
    at = subtree_end(group, rest, parent_guid)
    parents = _col(group, PARENTS, create=True)
    old_index = _col(group[table], COL_PARENT)[row]
    if parent_guid not in parents:
        parents.append(parent_guid)
    _col(group[table], COL_PARENT)[row] = parents.index(parent_guid)
    parent_columns = [_col(group[key], COL_PARENT) for key in TABLE_CODES if key in group]
    if 0 <= old_index < len(parents) and all(old_index not in col for col in parent_columns):
        parents.pop(old_index)
        for col in parent_columns:
            col[:] = [index - 1 if index > old_index else index for index in col]
    _relayout(group, rest[:at] + moving + rest[at:])
    if not check_walk(group):
        raise ValueError('Inventory row order did not validate after moving the vehicle')


def insert_group(g, parent_guid, nodes, used):
    """insert() on one group dict; `used` = every identifier in the save (money._all_guids), updated in place."""
    seq = walk(g); at = subtree_end(g, seq, parent_guid)
    added, new_entries = [], []

    def place(node, parent):
        t = g[node['table']]
        guid = node.get('guid')
        if guid is None:
            guid = max(used) + 1
            if guid >= 2**63: raise ValueError('Identifier space exhausted')
        elif type(guid) is not int or not -(2**63) <= guid < 2**63 or guid in used:
            raise ValueError('Donor inventory identifier is invalid or already in use')
        used.add(guid)
        ps = _col(g, PARENTS, create=True)
        if parent not in ps: ps.append(parent)
        values = {COL_GUID: guid, COL_PARENT: ps.index(parent), COL_ITEM: node['item'], COL_SLOT: node['slot'],
                  COL_QTY: node.get('qty', 1), COL_FLAG: bool(node.get('flag', False))}
        values.update(node.get('extra', {}))
        cols = [k for k in t if isinstance(t[k], (dict, list))]
        missing = set(cols) - set(values)
        if missing: raise ValueError(f'No value for columns {sorted(missing)} of {node["table"]}')
        n = len(_col(t, COL_GUID))
        for k in cols:
            col = _col(t, k, create=True)
            if len(col) != n: raise ValueError(f'Unequal column {k}')
            col.append(_store(col, values[k]) if k not in (COL_GUID, COL_PARENT, COL_QTY) else values[k])
        new_entries.append((node['table'], n)); added.append(guid)
        for c in node.get('children', []): place(c, guid)

    for node in nodes: place(node, parent_guid)
    seq[at:at] = new_entries
    _relayout(g, seq)
    return added
