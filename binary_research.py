"""Read-only embedded binary section analysis. Created by iforgottosave."""
import argparse, hashlib, json, struct, zlib
from jsav import load
from typed_research import payload

def parse(raw, checksum):
    if len(raw)<54 or struct.unpack_from('<4I',raw)!=(len(raw),0,10,1):
        raise ValueError('Invalid embedded header')
    if zlib.crc32(raw)!=checksum: raise ValueError('Embedded CRC-32 mismatch')
    size,unknown,count=struct.unpack_from('<III',raw,30)
    if size!=4+4*count or 38+size>len(raw)-12: raise ValueError('Invalid hash table size')
    struct.unpack_from(f'<{count}I',raw,42)   # hash table: read to check it fits (contents unused)
    p=38+size; sections={}
    while p+12<=len(raw):
        tag,n,flag=struct.unpack_from('<III',raw,p)
        if tag==0xffffffff:
            if p+12!=len(raw): raise ValueError('Unexpected trailing data')
            return {'length':len(raw),'crc32':f'{checksum:08X}','hash_count':count,'hash_table_sha256':hashlib.sha256(raw[42:38+size]).hexdigest(),'prefix_unknown':unknown,'header_ids':list(struct.unpack_from('<2I',raw,16)), 'sections':sections,'trailer_hex':raw[p+4:].hex()}
        if tag in sections or n>len(raw)-p-12: raise ValueError('Invalid section range or duplicate tag')
        data=raw[p+12:p+12+n]; item={'offset':p+12,'length':n,'flag':flag,'sha256':hashlib.sha256(data).hexdigest()}
        if tag==7 and n==8 and all(32<=c<=126 for c in data):item['ascii']=data.decode('ascii')
        if tag in (8,9) and n<4:raise ValueError('Truncated counted section')
        if tag in (8,9) and n>=4:
            c=struct.unpack_from('<I',data)[0]; width=8 if tag==8 else 34
            item.update(count=c, expected_record_width=width, size_matches=n==4+c*width)
        sections[tag]=item;p+=12+n
    raise ValueError('Missing section terminator')

def inspect(save):
    out={}
    for row in payload(save,0x7e56d644)['$0x74b31be3']:
        key=f"{row['$0x1b60404d']:08X}"
        if key in out:raise ValueError('Duplicate embedded identifier')
        out[key]=parse(bytes(row['$0x08ccb621']['$data']),row['$0x5405a4f4'])
    return out

def report(a,b):
    x,y=inspect(a),inspect(b); common=x.keys()&y.keys()
    changes={}
    for k in sorted(common):
        m,n=x[k],y[k]; tags=m['sections'].keys()|n['sections'].keys()
        changes[k]={'hash_table_unchanged':m['hash_table_sha256']==n['hash_table_sha256'],'changed_sections':[t for t in sorted(tags) if m['sections'].get(t,{}).get('sha256')!=n['sections'].get(t,{}).get('sha256')],'trailer_changed':m['trailer_hex']!=n['trailer_hex']}
    return {'before':x,'after':y,'added':sorted(y.keys()-x.keys()),'removed':sorted(x.keys()-y.keys()),'matching':changes,'scope':'Read-only; section semantics and possible vehicle association unverified.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('output');args=p.parse_args();s=load(args.archive)
    a=next(v for k,v in s.items() if k.endswith('/SARC0000'));b=next(v for k,v in s.items() if k.endswith('/memory.dat'))
    with open(args.output,'w',encoding='utf-8') as f:json.dump(report(a,b),f,indent=2)
