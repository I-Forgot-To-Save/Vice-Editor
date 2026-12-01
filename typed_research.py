"""Read-only composite table and embedded binary research, iforgottosave."""
import argparse, hashlib, json, struct
from jsav import load, typed_equal

KEYS = ('$0x92f37a48', '$0x4d20ff5b', '$0x46be9d78')
VALUE = '$0x450ce2f0'
TABLES = ('085ee24c','0d49085d','77096582','456ae73c','a17a2c2b','40ee3695','97232209')

def payload(save, h):
    root = '$0x7a47cb05' if save.entries[h][0] < save.code else '$0x24d043f2'
    return save.block(h)[root][f'$0x{h:08x}']

def composite(save):
    obj = payload(save, 0x0635cbd9)
    result = {}
    for table in TABLES:
        row = obj['$0x'+table]
        columns = [row[k]['$data'] for k in KEYS]
        value = row[VALUE]
        values = value['$data'] if isinstance(value, dict) else value
        if any(len(c) != len(values) for c in columns):
            raise ValueError(f'{table}: unequal columns')
        ids = list(zip(*columns))
        if len(set(ids)) != len(ids):
            raise ValueError(f'{table}: duplicate composite key')
        result[table] = dict(zip(ids, values))
    return result

def blobs(save):
    result = {}
    for row in payload(save,0x7e56d644)['$0x74b31be3']:
        key = row['$0x1b60404d']
        raw = bytes(row['$0x08ccb621']['$data'])
        if key in result or len(raw)<16 or struct.unpack_from('<I',raw)[0]!=len(raw):
            raise ValueError('Invalid embedded blob length or duplicate identifier')
        result[key] = {'length':len(raw),'header_words':list(struct.unpack_from('<4I',raw)), 'sha256':hashlib.sha256(raw).hexdigest()}
    return result

def compare(a,b):
    x,y=composite(a),composite(b)
    report={}
    for k,m in x.items():
        n=y[k]; common=m.keys()&n.keys()
        report[k]={'before':len(m),'after':len(n),'added':sorted(n.keys()-m.keys()),'removed':sorted(m.keys()-n.keys()),'changes':[{'key':i,'before':m[i],'after':n[i]} for i in sorted(common) if not typed_equal(m[i],n[i])]}
    return {'composite_tables':report,'embedded_blobs_before':blobs(a),'embedded_blobs_after':blobs(b),'scope':'Structural observations only; gameplay semantics unverified.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('output');args=p.parse_args()
    saves=load(args.archive)
    a=next(v for k,v in saves.items() if k.endswith('/SARC0000'))
    b=next(v for k,v in saves.items() if k.endswith('/memory.dat'))
    with open(args.output,'w',encoding='utf-8') as f:json.dump(compare(a,b),f,indent=2,allow_nan=False)
