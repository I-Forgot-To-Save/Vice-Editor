"""Discover candidate stable-key arrays without assuming gameplay semantics."""
import argparse,json
from collections import Counter
from jsav import load
from world_index import root

def arrays(o,path=()):
    if isinstance(o,dict):
        for k,v in o.items(): yield from arrays(v,path+(k,))
    elif isinstance(o,list):
        if len(o)>=5 and all(isinstance(v,dict) for v in o): yield path,o
        # Avoid treating variable row positions as stable paths.

def get(o,path):
    for k in path:o=o[k]
    return o

def keys(rows):
    if not isinstance(rows,list) or not rows or not all(isinstance(r,dict) for r in rows):return set()
    return {k for k in set.intersection(*(set(r) for r in rows)) if all(type(r[k]) in (int,str) for r in rows) and len({r[k] for r in rows})==len(rows)}

def report(a,b):
    out=[]; skipped=[]
    for h in a.entries.keys() & b.entries.keys():
        if h in a.readonly or h in b.readonly: skipped.append(f'{h:08X}');continue
        x,y=root(a,h),root(b,h)
        for path,rows in arrays(x):
            try:other=get(y,path)
            except (KeyError,TypeError):continue
            for k in sorted(keys(rows)&keys(other)):
                p={r[k]:r for r in rows};q={r[k]:r for r in other};shared=p.keys()&q.keys()
                if not shared:continue
                out.append(dict(block=f'{h:08X}',path=list(path),key=k,counts=[len(p),len(q)],shared=len(shared),added=len(q.keys()-p.keys()),removed=len(p.keys()-q.keys()),modified=sum(p[z]!=q[z] for z in shared),changed_fields=dict(Counter(f for z in shared for f in p[z].keys()|q[z].keys() if f not in p[z] or f not in q[z] or p[z][f]!=q[z][f]))))
    return {'duplicate_values_before':duplicate_values(a),'duplicate_values_after':duplicate_values(b),'candidates':sorted(out,key=lambda r:(r['block'],r['path'],r['key'])),'skipped_duplicate_blocks':sorted(skipped),'note':'Unique and shared keys are structural candidates only; no semantic identity guaranteed.'}

class Pairs(list):
    """Distinguish ordered JSON object pairs from arrays."""

def duplicate_values(save):
    def convert(v):
        if isinstance(v,Pairs):return {'object_pairs':[[k,convert(x)] for k,x in v]}
        if isinstance(v,list):return [convert(x) for x in v]
        return v
    def visit(v,path=()):
        if isinstance(v,Pairs):
            counts=Counter(k for k,x in v)
            for k,n in counts.items():
                if n>1:yield {'path':list(path),'key':k,'values':[convert(x) for kk,x in v if kk==k]}
            seen=Counter()
            for k,x in v:
                seen[k]+=1
                yield from visit(x,path+((k,seen[k]),))
        elif isinstance(v,list):
            for i,x in enumerate(v):yield from visit(x,path+(i,))
    return {f'{h:08X}':list(visit(json.loads(save.block_bytes(h),object_pairs_hook=Pairs))) for h in sorted(save.readonly)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('--other');p.add_argument('--output',required=True);args=p.parse_args();a=load(args.archive);b=load(args.other) if args.other else a
    results={f'{n} -> {m}':report(x,y) for n,x in a.items() for m,y in b.items() if x is not y and (args.other or n<m)}
    with open(args.output,'w') as f:json.dump(results,f,indent=2)
