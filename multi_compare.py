"""Read-only comparison across all JSAV snapshots, including duplicate-key blocks."""
from jsav import load,ordered_decode,typed_equal
from storage import digest
from mapping import active_character
from deep_mapping import report as inventory_compare

def block_bytes(s,h):
    _,o,n=s.entries[h];return s.edits.get(h,s.raw[o:o+n])

def compare(a,b):
    common=a.entries.keys() & b.entries.keys(); changed=[]; formatting=[]
    for h in sorted(common):
        x,y=block_bytes(a,h),block_bytes(b,h)
        if x==y:continue
        rec={'hash':f'{h:08X}','before_bytes':len(x),'after_bytes':len(y),'before_sha256':digest(x),'after_sha256':digest(y)}
        if typed_equal(ordered_decode(x),ordered_decode(y)):formatting.append(rec)
        else:changed.append(rec)
    out={'changed':changed,'formatting_or_order_only':formatting,'added':[f'{h:08X}' for h in sorted(b.entries.keys()-a.entries.keys())],'removed':[f'{h:08X}' for h in sorted(a.entries.keys()-b.entries.keys())],'identical':len(common)-len(changed)-len(formatting)}
    for label,s in [('before',a),('after',b)]:
        try:out[label+'_character']=active_character(s)
        except Exception as e:out[label+'_character_error']=str(e)
    try:out['inventory']=inventory_compare(a,b)
    except Exception as e:out['inventory_error']=str(e)
    return out

def compare_files(base,paths):
    return {str(p):{name:compare(base,s) for name,s in load(p).items()} for p in paths}
