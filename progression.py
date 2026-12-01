"""Read-only keyed record and packed bitfield research. No gameplay labels inferred."""
import argparse,json
from collections import Counter
from jsav import load
from world_index import root,compare
TABLES=[(0x6ac593ca,'$0x31bfd061','$0xbf2c8a79'),(0x8496351d,'$0x87fcfc4b','$0x964561c1'),(0xe576e2f2,'$0xb75e2e50','$key'),(0xb86613ff,'$0x09244cb9','$0x179de28f'),(0xdee848ca,'$0xb411fa7e','$0xe30a73b2'),(0xdee848ca,'$0x3ee0477d','$0xe30a73b2'),(0x940e954d,'$0xe7c7e525','$0xacec22be')]
def keyed(save,h,table,key):
    out={}
    for row in root(save,h)[table]:
        v=row[key]; k=str(v['$data'] if isinstance(v,dict) else v)
        if k in out: raise ValueError(f'Duplicate key {k} in {table}')
        out[k]=row
    return out

def unpack_bits(obj):
    n=obj['$bits']; raw=obj['$data']
    if type(n) is not int or n<0 or len(raw)!=(n+31)//32: raise ValueError('Invalid bitfield length')
    words=[int(x,16) if isinstance(x,str) else x for x in raw]
    if any(type(x) is not int or not 0<=x<=0xffffffff for x in words): raise ValueError('Invalid word')
    if words and words[-1]>>(n%32 or 32): raise ValueError('Nonzero padding')
    return [i for i in range(n) if words[i//32] & (1<<(i%32))]

def bitfields(save):
    rows=keyed(save,0x940e954d,'$0x713b0597','$0xacec22be'); out={}
    for k,v in rows.items():
        bits=v['$0x78807d00']; out[k]={'width':bits['$bits'],'secondary':v['$0x9525e813'],'set_bits':unpack_bits(bits)}
    return out

def report(a,b):
    x,y=bitfields(a),bitfields(b); delta={}
    for k in sorted(x.keys()&y.keys()):
        p,q=x[k],y[k]
        if p!=q:
            delta[k]={'before_width':p['width'],'after_width':q['width'],'before_secondary':p['secondary'],'after_secondary':q['secondary'],'comparable':p['width']==q['width'] and p['secondary']==q['secondary']}
            if delta[k]['comparable']:
                delta[k].update(set=sorted(set(q['set_bits'])-set(p['set_bits'])),cleared=sorted(set(p['set_bits'])-set(q['set_bits'])))
    tables={}
    for h,table,key in TABLES:
        p,q=keyed(a,h,table,key),keyed(b,h,table,key)
        tables[f'{h:08X}/{table}']={'counts':[len(p),len(q)],**compare(p,q)}
    return {'bitfields':{'counts':[len(x),len(y)],'widths':[sum(v['width'] for v in z.values()) for z in (x,y)],'shared':len(x.keys()&y.keys()),'added':{k:y[k] for k in y.keys()-x.keys()},'removed':{k:x[k] for k in x.keys()-y.keys()},'changed':delta},'keyed_tables':tables,'state_counts':[dict(Counter(v['$0x9e96c714'] for v in keyed(s,*TABLES[0]).values())) for s in (a,b)]}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('--output',required=True);args=p.parse_args();a,b=list(load(args.archive).values())[:2]
    with open(args.output,'w') as f:json.dump(report(a,b),f,indent=2,sort_keys=True)
