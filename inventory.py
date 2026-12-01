"""Experimental inventory mapping. No insertion or capacity bypass; stable record IDs."""
from dataclasses import dataclass
from jsav import joaat
BLOCK=0xd3f59a5e
from names import NAMES  # v0.19: shared built-in dictionary
FIELDS=('b4bfeab1','c5730137','be8e255c','12ae4287','e3fead7a')
@dataclass(frozen=True)
class Record:
    group:int
    owner:int
    section:str
    index:int
    uid:int
    container:int
    item:int
    secondary:int
    quantity:int
    @property
    def label(self):return NAMES.get(self.item & 0xffffffff,'Unknown')

def groups(obj):return obj['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
def records(obj):
    for gi,g in enumerate(groups(obj)):
        for section,table in g.items():
            if not isinstance(table,dict) or '$0xb4bfeab1' not in table:continue
            cols=[table['$0x'+k].get('$data',[]) for k in FIELDS]
            if len({len(c) for c in cols})!=1:raise ValueError(f'Unequal inventory columns: {gi}/{section}')
            for i,vals in enumerate(zip(*cols)):
                if any(type(v)!=int for v in vals):raise ValueError('Noninteger inventory record')
                yield Record(gi,g['$0x3e226822'],section,i,*vals)

def set_currency(save,record,quantity):
    if record.item & 0xffffffff != joaat('currency_cash'):raise ValueError('Only existing cash records are supported')
    if type(quantity)!=int or not 1<=quantity<=2**31-1:raise ValueError('Quantity must be a positive 32-bit integer')
    obj=save.block(BLOCK)
    matches=[r for r in records(obj) if (r.owner,r.section,r.uid)==(record.owner,record.section,record.uid)]
    if len(matches)!=1 or matches[0]!=record:raise ValueError('Record changed; refresh inventory first')
    groups(obj)[record.group][record.section]['$0xe3fead7a']['$data'][record.index]=quantity
    save.stage(BLOCK,obj)


MAIN_TABLE = '$0xfc8f2620'
DACITY_COIN = 0x0662F5F3
_CURRENCY_SLOT = 0xCE548CF5


def dacity_coin(save):
    """Resolve an existing coin stack without guessing which record to edit."""
    obj = save.block(BLOCK)
    stacks = [row for row in records(obj)
              if row.section == MAIN_TABLE and row.item & 0xffffffff == DACITY_COIN
              and row.secondary & 0xffffffff == _CURRENCY_SLOT]
    if len(stacks) != 1:
        return None, 'No coin stack in this slot' if not stacks else 'Multiple coin stacks in this slot'
    row = stacks[0]
    if (row.group, row.uid) in parent_uids(obj):
        return None, 'Coin record holds other items'
    return row, ''


def set_dacity_coin(save, quantity):
    row, reason = dacity_coin(save)
    if row is None:
        raise ValueError(reason)
    set_quantity(save, row, quantity, extended=True)
QUANTITY_LIMIT = 99   # fallback when the game data has no stack limit for the item (v0.33: see max_quantity)


def parent_uids(obj):
    """{(group, uid)} of records that contain other records (containers, boxes, characters)."""
    from money import PARENTS, _data
    out = set(); gs = groups(obj)
    for r in records(obj):
        parents = _data(gs[r.group][PARENTS])
        if 0 <= r.container < len(parents): out.add((r.group, parents[r.container]))
    return out


def max_quantity(record):
    """v0.33: the game's stack limit for this item in its slot (item definitions; -1 = unlimited -> 999), else 99;
    never below the amount the save already holds."""
    from item_add import max_amount
    return max(max_amount(record.item, record.secondary), record.quantity)


def quantity_editable(record, containers, *, extended=False):
    """Return whether an existing record has an editable item quantity."""
    from names import GAME_TEXT
    from research import AMMO
    item = record.item & 0xffffffff
    if record.section != MAIN_TABLE: return False, 'Only items in the main inventory can be changed here'
    if item == joaat('currency_cash'): return False, 'Change money on the Money page'
    if item in AMMO: return False, 'Change ammunition on the Ammunition page'
    if (record.group, record.uid) in containers: return False, 'This record holds other items'
    if extended:
        from item_add import SLOTS, limit
        if item == DACITY_COIN and record.secondary & 0xffffffff == _CURRENCY_SLOT:
            return True, ''
        if record.secondary & 0xffffffff in SLOTS.values():
            if record.quantity < 1 or limit(item, record.secondary) == 0:
                return False, 'This record does not have a normal positive stack amount'
            return True, ''
    if item not in GAME_TEXT: return False, 'Unnamed items are not edited'
    if max_quantity(record) <= 1: return False, 'This item does not stack (the game allows only 1)'
    return True, ''


def set_quantity(save, record, quantity, *, extended=False):
    """Set the amount of one existing inventory record (experimental). Never adds or removes records."""
    obj = save.block(BLOCK)
    ok, why = quantity_editable(record, parent_uids(obj), extended=extended)
    if not ok: raise ValueError(why)
    cap = 2**31-1 if extended else max_quantity(record)
    if type(quantity) is not int or not 1 <= quantity <= cap:
        raise ValueError(f'Amount must be between 1 and {cap}')
    matches = [r for r in records(obj) if (r.owner, r.section, r.uid) == (record.owner, record.section, record.uid)]
    if len(matches) != 1 or matches[0] != record: raise ValueError('Record changed; refresh the inventory first')
    groups(obj)[record.group][record.section]['$0xe3fead7a']['$data'][record.index] = quantity
    save.stage(BLOCK, obj)
