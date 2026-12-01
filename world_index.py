"""Read-only research into indexed world records and typed script state."""
from jsav import load
import json, argparse
WORLD=0x5399d3f4
SCRIPT=0xc5c89169

def root(save,h):
    return next(iter(save.block(h).values()))[f'$0x{h:08x}']

def world_records(save):
    r=root(save,WORLD); ids=r['$0xf4d28191']; states=r['$0xba974a88']; coords=r['$0x1abb83d2']
    if len(states)!=len(coords): raise ValueError('World arrays differ in length')
    ix=[v['$0xfdc448ec'] for v in ids]
    if sorted(i for i in ix if i!=65535)!=list(range(len(coords))): raise ValueError('Invalid world index permutation')
    if len({v['$0xd8cbe729'] for v in ids})!=len(ids): raise ValueError('Duplicate world ID')
    return {str(v['$0xd8cbe729']):{'index_record':v,'state':states[i] if i!=65535 else None,'coordinate':coords[i] if i!=65535 else None} for v,i in zip(ids,ix)}

def script_records(save):
    r=root(save,SCRIPT)['$0x45a134ec']; out={}
    for k,rows in r.items():
        if not isinstance(rows,list): continue
        d={}
        for v in rows:
            key=v['$0x6098a50e']['$data']
            if key in d: raise ValueError('Duplicate script key in '+k)
            d[key]=v['$0xf4e53011']
        out[k]=d
    return out

def compare(a,b):
    return {'shared':len(a.keys()&b.keys()),'added':{k:b[k] for k in b.keys()-a.keys()},'removed':{k:a[k] for k in a.keys()-b.keys()},'changed':{k:[a[k],b[k]] for k in a.keys()&b.keys() if a[k]!=b[k]}}

def report(a,b):
    x,y=world_records(a),world_records(b); sx,sy=script_records(a),script_records(b)
    return {'world_counts':[len(x),len(y)],'world_diff':compare(x,y),'world_payload_diff':compare({k:(v['state'],v['coordinate']) for k,v in x.items()},{k:(v['state'],v['coordinate']) for k,v in y.items()}),'script_counts':{k:[len(sx[k]),len(sy[k])] for k in sx},'script_diff':{k:compare(sx[k],sy[k]) for k in sx}}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('--output',required=True);args=p.parse_args();a,b=list(load(args.archive).values())[:2]
    with open(args.output,'w') as f:json.dump(report(a,b),f,indent=2,sort_keys=True)
