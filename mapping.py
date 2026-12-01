"""Read-only structural inventory audit and stable-ID differential research."""
import argparse,json
from jsav import load,joaat
from inventory import BLOCK,groups,records
SECTIONS=('$0xfc8f2620','$0x6ebbccb1','$0xc500ddf4','$0x9098d12e','$0x1085013f')
CHARACTERS={joaat('player_jason'):'Jason',joaat('player_lucia'):'Lucia'}
def active_character(save):
    a=save.block(0xe528fe31)['$0x7a47cb05']['$0xe528fe31']['$0x4e97df33']&0xffffffff
    b=save.block(0xec2a7ce9)['$0x24d043f2']['$0xec2a7ce9']['$0x45a134ec']['$0xdee94c27']['$0x72f469e2']&0xffffffff
    if a!=b: raise ValueError('Character copies disagree')
    return CHARACTERS.get(a,f'Unknown 0x{a:08X}')
def audit(save):
    obj=save.block(BLOCK); gs=groups(obj); rs=list(records(obj)); lookup={(r.owner,r.uid):r for r in rs}
    if len(lookup)!=len(rs):raise ValueError('Duplicate owner/record identifier')
    report=[]
    for i,g in enumerate(gs):
        owner=g['$0x3e226822']; expected=set(); tables={}
        for code,section in enumerate(SECTIONS,1):
            t=g[section]; n=len(t['$0xb4bfeab1'].get('$data',[])); columns={}
            for k,v in t.items():
                data=v if isinstance(v,list) else v.get('$data',[])
                if len(data)!=n:raise ValueError(f'Column mismatch {i}/{section}/{k}')
                columns[k]=v.get('$content','array') if isinstance(v,dict) else 'list'
            expected.update((j<<4)|code for j in range(n));tables[section]={'rows':n,'columns':columns}
        order=g['$0xabb1e011'].get('$data',[])
        if len(order)!=len(expected) or set(order)!=expected:raise ValueError(f'Encoded row index mismatch: {i}')
        ids=g['$0xd558e4da'].get('$data',[]); parents={}
        for r in rs:
            if r.group!=i:continue
            if not 0<=r.container<len(ids) or (owner,ids[r.container]) not in lookup:raise ValueError('Unresolved parent reference')
            parents[r.uid]=ids[r.container]
        cycles=0
        for uid in parents:
            seen=set();p=uid
            while parents[p]!=p:
                if p in seen:cycles+=1;break
                seen.add(p);p=parents[p]
        report.append({'group':i,'owner':owner,'rows':len(expected),'tables':tables,'parent_lookup_size':len(ids),'self_parent_roots':sum(k==v for k,v in parents.items()),'non_root_cycle_paths':cycles})
    return {'active_character':active_character(save),'records':len(rs),'groups':report}
def compare(a,b):
    def index(s):
        obj=s.block(BLOCK); gs=groups(obj)
        return {(r.owner,r.uid):{'owner':r.owner,'uid':str(r.uid),'item':f'0x{r.item&0xffffffff:08X}','section':r.section,'quantity':r.quantity,'secondary':r.secondary,'parent_uid':str(gs[r.group]['$0xd558e4da']['$data'][r.container])} for r in records(obj)}
    x,y=index(a),index(b); common=x.keys()&y.keys()
    changed=[{'before':x[k],'after':y[k]} for k in sorted(common) if x[k]!=y[k]]
    return {'matched':len(common),'only_first':[x[k] for k in sorted(x.keys()-y.keys())],'only_second':[y[k] for k in sorted(y.keys()-x.keys())],'changed':changed}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('save');p.add_argument('--other');p.add_argument('--output',default='mapping_report.json');args=p.parse_args();s=load(args.save); result={'audits':{n:audit(v) for n,v in s.items()}}
    if args.other:
        t=load(args.other); result['comparisons']={f'{n} -> {m}':compare(a,b) for n,a in s.items() for m,b in t.items()}
    elif len(s)==2:
        a,b=s.values();result['comparison']=compare(a,b)
    with open(args.output,'w',encoding='utf8') as f:json.dump(result,f,indent=2)
    print('Wrote',args.output)
if __name__=='__main__':main()
