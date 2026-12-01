"""Read-only research of full inventory rows and serialization invariants."""
import argparse
import json
from collections import Counter
from jsav import load
from inventory import BLOCK, groups
from mapping import SECTIONS, audit


def index(save):
    result = {}
    summaries = []
    for g in groups(save.block(BLOCK)):
        owner = g['$0x3e226822']
        ids = g['$0xd558e4da'].get('$data', [])
        seen, used = set(), set()
        for encoded in g['$0xabb1e011'].get('$data', []):
            if type(encoded) is not int or encoded < 0 or not 1 <= (encoded & 15) <= len(SECTIONS):
                raise ValueError("Invalid encoded row reference")
            section = SECTIONS[(encoded & 15)-1]
            row = encoded >> 4
            fields = {k: (v if isinstance(v, list) else v['$data'])[row]
                      for k, v in g[section].items()}
            uid = fields['$0xb4bfeab1']
            parent_index = fields.pop('$0xc5730137')
            if type(parent_index) is not int or not 0 <= parent_index < len(ids):
                raise ValueError('Invalid parent index')
            parent = ids[parent_index]
            if parent != uid and parent not in seen:
                raise ValueError('Parent does not precede child')
            if (owner, uid) in result:
                raise ValueError('Duplicate record')
            seen.add(uid)
            used.add(parent)
            result[owner, uid] = {'section': section, 'parent_uid': str(parent), 'fields': fields}
        if len(ids) != len(set(ids)) or set(ids) != used:
            raise ValueError('Parent lookup differs from referenced IDs')
        aux = g['$0x767f4a33']
        keys = aux['$0x1234eb01'].get('$data', [])
        vals = aux['$0x1085b437'].get('$data', [])
        hashes = [int(x['$data'],16) for x in g['$0x62edb0ef']]
        items = {r['fields']['$0xbe8e255c'] & 0xffffffff for (o,u),r in result.items() if o == owner}
        summaries.append({'owner': owner, 'records': len(seen), 'parent_lookup': len(ids),
                          'auxiliary_pairs': len(keys), 'auxiliary_values': len(vals),
                          'auxiliary_unique_keys': len(set(keys)), 'auxiliary_sum': sum(vals),
                          'hash_list_count': len(hashes), 'hash_list_sorted': hashes == sorted(set(hashes)),
                          'hashes_missing_from_current_items': [f'{h:08X}' for h in hashes if h not in items]})
    return result, summaries


def report(a, b):
    audit(a); audit(b)
    x, sx = index(a); y, sy = index(b)
    changes = []
    counts = Counter()
    for key in sorted(x.keys() & y.keys()):
        before, after = x[key], y[key]
        fields = {k: [before['fields'].get(k), after['fields'].get(k)]
                  for k in before['fields'].keys() | after['fields'].keys()
                  if before['fields'].get(k) != after['fields'].get(k)}
        for k in ('section','parent_uid'):
            if before[k] != after[k]: fields[k] = [before[k], after[k]]
        if fields:
            counts.update(fields.keys())
            changes.append({'owner': key[0], 'uid': str(key[1]), 'item_hash': f"{before['fields']['$0xbe8e255c']&0xffffffff:08X}", 'changes': fields})
    return {'first_groups': sx, 'second_groups': sy, 'matched': len(x.keys() & y.keys()),
            'added': len(y.keys()-x.keys()), 'removed': len(x.keys()-y.keys()),
            'changed_records': len(changes), 'field_counts': dict(counts), 'changes': changes}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('save'); p.add_argument('--other'); p.add_argument('--output', default='deep_report.json')
    args = p.parse_args(); first = load(args.save)
    if args.other:
        second = load(args.other)
        data = {f'{n} -> {m}': report(a,b) for n,a in first.items() for m,b in second.items()}
    else:
        if len(first) != 2: p.error('Provide two JSAVs or --other')
        data = report(*first.values())
    with open(args.output,'w',encoding='utf8') as f: json.dump(data,f,indent=2)
