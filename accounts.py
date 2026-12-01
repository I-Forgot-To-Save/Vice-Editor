"""Resolve inventory parent references; edit existing records within conservative bounds."""
from collections import defaultdict
from inventory import BLOCK, groups, records, set_currency
from dataclasses import dataclass

# Wallet limit documented publicly; other box bounds are observed quantities,
# not proven capacities. Never insert boxes or assume character names.
WALLET_BOX=0xed7f9a66
@dataclass(frozen=True)
class Account:
    group:int
    kind:str
    rows:tuple
    @property
    def total(self): return sum(r.quantity for r in self.rows)

def accounts(obj):
    rs=list(records(obj)); lookup=defaultdict(list)
    for r in rs: lookup[(r.group,r.uid)].append(r)
    result=defaultdict(list)
    for r in rs:
        if r.label!='currency_cash': continue
        ids=groups(obj)[r.group]['$0xd558e4da']['$data']; p=r; seen=set(); kind='unresolved'
        while 0<=p.container<len(ids) and p.container not in seen:
            seen.add(p.container); matches=lookup[(r.group,ids[p.container])]
            if len(matches)!=1: break
            p=matches[0]
            if p.label in ('bank_checking','bank_savings'): kind=p.label;break
            if p.item & 0xffffffff==WALLET_BOX and len(seen)==1: kind='wallet';break
        result[(r.group,kind)].append(r)
    return [Account(g,k,tuple(rows)) for (g,k),rows in sorted(result.items())]

def set_total(save, account, target):
    """Redistribute without increasing any bank box above its current quantity.
    Wallet increases up to documented cap; zero records are not created."""
    if type(target)!=int: raise ValueError('Integer amount required')
    current=next((a for a in accounts(save.block(BLOCK)) if (a.group,a.kind)==(account.group,account.kind)),None)
    if current!=account: raise ValueError('Account changed; refresh first')
    if account.kind=='unresolved': raise ValueError('Unresolved account')
    maximum=20000 if account.kind=='wallet' and len(account.rows)==1 else account.total
    if not len(account.rows)<=target<=maximum: raise ValueError(f'Allowed range: {len(account.rows)} to {maximum}')
    if target==account.total:return
    old=save.edits.copy()
    try:
        remaining=target
        for i,r in enumerate(account.rows):
            limit=maximum if len(account.rows)==1 else r.quantity
            amount=min(limit,remaining-(len(account.rows)-i-1)); remaining-=amount
            if amount!=r.quantity:set_currency(save,r,amount)
        if remaining:raise ValueError('Distribution failed')
        actual=next(a for a in accounts(save.block(BLOCK)) if (a.group,a.kind)==(account.group,account.kind))
        if actual.total!=target:raise ValueError('Total mismatch')
    except Exception:
        save.edits=old;raise
