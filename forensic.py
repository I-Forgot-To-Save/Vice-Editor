"""Read-only ASAV/SLAYER1 and cross-block inventory reference research."""
import argparse, json, struct, zipfile, re
from collections import Counter
from jsav import load, walk, decode
from deep_mapping import index


def asav(data):
    if len(data)<368 or data[:4]!=b'ASAV': raise ValueError('Invalid ASAV')
    words=struct.unpack_from('<9I',data,4)
    if words[0]!=1 or words[4]!=368: raise ValueError('Unsupported ASAV layout')
    return {'version':words[0], 'type_candidate':words[1], 'flags_candidate':words[2],
            'field_10':words[3], 'header_length':words[4], 'field_18':words[5],
            'field_1c':words[6], 'timestamp_candidate':words[7],
            'title':data[40:296].decode('utf-16le',errors='replace').split('\0')[0],
            'slot':data[296:328].split(b'\0')[0].decode('ascii',errors='replace'),
            'field_168':struct.unpack_from('<Q',data,360)[0], 'available_bytes':len(data)}


def slayer(data):
    if len(data)<24 or data[:8]!=b'SLAYER1\0': raise ValueError('Invalid SLAYER1')
    version,n=struct.unpack_from('<II',data,8)
    if version!=1 or not 0<n<=1024 or 24+n>len(data): raise ValueError('Invalid SLAYER1 header')
    name=data[16:16+n].decode('utf8'); size=struct.unpack_from('<Q',data,16+n)[0]
    payload=data[24+n:]
    if size!=len(payload): raise ValueError('SLAYER1 length mismatch')
    return name,payload


def package_report(path):
    result={}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.endswith('/chives.dat'):
                name,payload=slayer(z.read(n)); info=asav(payload)
                raw=z.read(n.rsplit('/',1)[0]+'/'+name)
                info.update({'embedded_filename':name,'jsav_length':len(raw),'size_delta':info['field_1c']-len(raw),'opaque_data_preserved':True})
                result[n]=info
            elif n.endswith('/Player') or n.endswith('/SettingsProfileSettings'):
                raw=z.read(n); info=asav(raw)
                if n.endswith('/SettingsProfileSettings'):
                    obj=decode(raw[info['header_length']:]); info['json_leaf_types']=dict(Counter(type(v).__name__ for _,v in walk(obj))); info['json_root_keys']=list(obj)
                result[n]=info
    return result


def normalized_hash(value):
    if type(value)==int and -(1<<31)<=value<1<<32: return value&0xffffffff
    if isinstance(value,str) and re.fullmatch(r'0x[0-9a-fA-F]{8}',value): return int(value,16)
    return None


def cross_refs(save):
    records,_=index(save)
    items={r['fields']['$0xbe8e255c']&0xffffffff for r in records.values()}-{0}
    ids={u for _,u in records if u>0xffffffff}
    hits={}
    for h in save.entries:
        if h==0xd3f59a5e:continue
        ih=Counter(); uid=0; examples=[]
        for p,v in walk(save.block(h)):
            k=normalized_hash(v)
            if k in items:
                ih[k]+=1
                if len(examples)<8:examples.append({'path':list(p),'hash':f'{k:08X}'})
            if (type(v)==int and v in ids) or (isinstance(v,str) and re.fullmatch(r'0x[0-9a-fA-F]{9,16}',v) and int(v,16) in ids):uid+=1
        if ih or uid:hits[f'{h:08X}']={'distinct_item_hashes':len(ih),'occurrences':sum(ih.values()),'exact_large_record_ids':uid,'examples':examples}
    return hits


def duplicate_report(save):
    result={}
    for h in save.readonly:
        counts=Counter()
        def pairs(p):
            counts.update({k:v-1 for k,v in Counter(k for k,_ in p).items() if v>1});return dict(p)
        json.loads(save.block_bytes(h),object_pairs_hook=pairs)
        result[f'{h:08X}']=dict(counts)
    return result


def catalog_states(save):
    result={}
    for h in (0x6df5d2cf,0x7f587594):
        b=save.block(h)['$0x7a47cb05'][f'$0x{h:08x}']
        keys=b['$0xc17a88eb']['$data']; values=b['$0xd681b464']['$data']
        if len(keys)!=len(values) or len(set(keys))!=len(keys):raise ValueError('Invalid state table')
        result[f'{h:08X}']=dict(zip(keys,values))
    return result


def compare_states(first,second):
    a,b=catalog_states(first),catalog_states(second); result={}
    for h,x in a.items():
        y=b[h]
        result[h]={'first_count':len(x),'second_count':len(y),
                   'added':{f'{k:08X}':y[k] for k in sorted(y.keys()-x.keys())},
                   'removed':{f'{k:08X}':x[k] for k in sorted(x.keys()-y.keys())},
                   'changed':{f'{k:08X}':[x[k],y[k]] for k in sorted(x.keys()&y.keys()) if x[k]!=y[k]}}
    return result


def report(path):
    saves=load(path)
    return {'package':package_report(path),'saves':{n:{'cross_block_references':cross_refs(s),'duplicate_keys':duplicate_report(s)} for n,s in saves.items()},'catalog_comparisons':{f'{n} -> {m}':compare_states(a,b) for i,(n,a) in enumerate(saves.items()) for m,b in list(saves.items())[i+1:]}}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('--output',default='forensic_report.json');a=p.parse_args()
    with open(a.output,'w',encoding='utf8') as f:json.dump(report(a.archive),f,indent=2)
