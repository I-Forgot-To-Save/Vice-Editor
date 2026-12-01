"""Read-only orientation and catalog analysis. Created by iforgottosave."""
import json, argparse
from collections import Counter
from jsav import load, typed_equal
from typed_research import payload, composite

A=('$0xfca27961','$0x0eb31d82','$0x9567aaed')
B=('$0x02f4d220','$0x4e02682e','$0x20418cad')

def inspect(save):
    rows=payload(save,0x56e4cf96)['$0xcb9a5ac1']
    errors=[]
    for r in rows:
        a,b=([r[k] for k in keys] for keys in (A,B))
        errors.append((abs(sum(v*v for v in a)-1),abs(sum(v*v for v in b)-1),abs(sum(x*y for x,y in zip(a,b)))))
    cat=payload(save,0x557e6aef)['$0x45a134ec']
    main=cat['$0x480afae2']; refs=cat['$0x86d3b6b4']; ids={r['$0x08a36043']['$data'] for r in main}
    indices=[r['$0x0cf15989'] for r in cat['$0x58dbe7f0']]
    fixed=payload(save,0xd78473bf)['$0x45a134ec']['$0x2c453141']
    return {'orientation':{'records':len(rows),'max_squared_norm_error_a':max((x[0] for x in errors),default=0),'max_squared_norm_error_b':max((x[1] for x in errors),default=0),'max_absolute_dot':max((x[2] for x in errors),default=0),'within_1e_4':sum(max(x)<1e-4 for x in errors)},'catalog':{'main_records':len(main),'unique_main_hashes':len(ids),'group_counts':dict(Counter(r['$0x42766640']['$data'] for r in refs)),'resolved_references':sum(r['$0x08a36043']['$data'] in ids for r in refs),'total_references':len(refs),'index_count':len(indices),'unique_indices':len(set(indices)),'in_range_indices':sum(type(i)is int and 0<=i<len(main) for i in indices)},'fixed_table':{'records':len(fixed),'nonzero_first':sum(r['$0x9525e813']!=0 for r in fixed),'second_value_counts':dict(Counter(r['$0x943db143'] for r in fixed))}}

def resolved_composite(save):
    obj=payload(save,0x0635cbd9)
    dictionaries=[obj['$0x'+k]['$data'] for k in ('50983a95','592f1d24','e93457ea')]
    out={}
    for table,rows in composite(save).items():
        mapped={}
        for key,value in rows.items():
            if any(type(i)is not int or not 0<=i<len(d) for i,d in zip(key,dictionaries)):raise ValueError('Composite index out of range')
            resolved=tuple(d[i] for i,d in zip(key,dictionaries))
            if resolved in mapped:raise ValueError('Duplicate resolved key')
            mapped[resolved]=value
        out[table]=mapped
    return out

def report(a,b):
    x,y=resolved_composite(a),resolved_composite(b)
    tables={}
    for t,rows in x.items():
        other=y[t]; common=rows.keys()&other.keys()
        tables[t]={'before':len(rows),'after':len(other),'added':len(other.keys()-rows.keys()),'removed':len(rows.keys()-other.keys()),'changed':[{'hash_key':k,'before':rows[k],'after':other[k]} for k in sorted(common) if not typed_equal(rows[k],other[k])]}
    fixed=lambda s:payload(s,0xd78473bf)['$0x45a134ec']['$0x2c453141']
    f,g=fixed(a),fixed(b)
    return {'scope':'Structural research; gameplay semantics unverified. Positional comparisons do not establish stable identity.', 'before':inspect(a),'after':inspect(b),'resolved_composite':tables,'fixed_positional_changes':[{'index':i,'before':v,'after':w} for i,(v,w) in enumerate(zip(f,g)) if not typed_equal(v,w)],'fixed_lengths_equal':len(f)==len(g)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('output');args=p.parse_args();s=load(args.archive)
    a=next(v for k,v in s.items() if k.endswith('/SARC0000'));b=next(v for k,v in s.items() if k.endswith('/memory.dat'))
    with open(args.output,'x',encoding='utf-8') as f:json.dump(report(a,b),f,indent=2,allow_nan=False)
