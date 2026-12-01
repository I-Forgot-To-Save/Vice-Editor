"""Experimental synchronized location and clock candidates."""
import math,datetime
LOC=(0xe528fe31,0xec2a7ce9)
CLOCK=0x765fb4e3
KEYS=('$0xc8893d05','$0xfb8c5018','$0xae65d6cb','$0xdbcb068b','$0xbb64a995','$0x9ebbbabf')
COORD_TOLERANCE=25.0  # metres. v0.37: the game writes the two copies about a second apart; an autosave taken while
                      # moving (owner's 2026-11-26 save) has them 0.93 m apart. The first copy (E528FE31) is read.
CLOCK_TOLERANCE=120   # seconds. Same autosave: the timestamp copy is 1 s behind the calendar fields. The v0.18-0.20
                      # month bug leaves a gap of about a month, which is still reported.
def coords(save):
    a=save.block(LOC[0])['$0x7a47cb05']['$0xe528fe31']['$0x0c928991']
    b=save.block(LOC[1])['$0x24d043f2']['$0xec2a7ce9']['$0x45a134ec']['$0xdee94c27']['$0x2118c848']
    if set(a)!=set(b) or any(abs(a[k]-b[k])>COORD_TOLERANCE for k in a):raise ValueError('Coordinate copies disagree')
    values=tuple(a['$'+k] for k in 'xyz')
    if not all(type(v) in (int,float) and math.isfinite(v) for v in values):raise ValueError('Invalid coordinate types')
    return values
def set_coords(save, xyz):
    coords(save)
    if len(xyz)!=3 or not all(type(v) in (int,float) and math.isfinite(v) for v in xyz):raise ValueError('Three finite coordinates required')
    a,b=[save.block(h) for h in LOC]; value=dict(zip(('$x','$y','$z'),(float(v) for v in xyz)));a['$0x7a47cb05']['$0xe528fe31']['$0x0c928991']=value;b['$0x24d043f2']['$0xec2a7ce9']['$0x45a134ec']['$0xdee94c27']['$0x2118c848']=value
    old=save.edits.copy()
    try:
        save.stage(LOC[0],a);save.stage(LOC[1],b)
    except Exception:save.edits=old;raise

CLOCK_COPY=0x5399d3f4
CLOCK_BLOCKS=(CLOCK,CLOCK_COPY)
# v0.21: the game's month field is 0-based (GTA convention: 0 = January). Proof: block EC2A7CE9 holds
# the same in-game moment as a Unix timestamp (key 98775F68) that matches year/day/h/m/s exactly with
# month = field + 1 in both snapshots. Earlier versions displayed and wrote the month one too low.
STAMP_BLOCK=0xec2a7ce9
STAMP_PATH=('$0x24d043f2','$0xec2a7ce9','$0x45a134ec','$0xdee94c27','$0x98775f68')
SAVED_AT_KEY='$0xebeb1c7f'   # real-world save time (Unix seconds), read only

def _stamp_parent(obj):
    for k in STAMP_PATH[:-1]:obj=obj[k]
    return obj

def _fields(save):
    copies=[tuple(save.block(h)['$0x7a47cb05'][f'$0x{h:08x}'][k] for k in KEYS) for h in CLOCK_BLOCKS]
    if any(type(v) is not int for c in copies for v in c):raise ValueError('Invalid clock field types')
    if copies[0]!=copies[1]: raise ValueError('Clock copies disagree')
    return copies[0]

def clock(save):
    h,m,s,d,mo,y=_fields(save)
    value=datetime.datetime(y,mo+1,d,h,m,s)
    stamp=game_timestamp(save)
    if stamp is not None and abs(stamp-_unix(value))>CLOCK_TOLERANCE:raise ValueError('Clock timestamp copy disagrees with calendar fields')
    return value

def timestamp_field(block,default=None):
    try:return _stamp_parent(block)[STAMP_PATH[-1]]
    except (KeyError,TypeError):return default

def game_timestamp(save):
    v=timestamp_field(save.block(STAMP_BLOCK)) if STAMP_BLOCK in save.entries else None
    return v if type(v) is int else None

def saved_at(save):
    try:v=_stamp_parent(save.block(STAMP_BLOCK))[SAVED_AT_KEY]
    except (KeyError,TypeError):return None
    return datetime.datetime.fromtimestamp(v,datetime.timezone.utc) if type(v) is int and v>0 else None

def _unix(value):
    import calendar
    return calendar.timegm(value.timetuple())

def set_clock(save,value):
    _fields(save)  # calendar copies must agree; a stale timestamp copy is repaired by this edit
    if not 1970<=value.year<=2037:raise ValueError('Year must be between 1970 and 2037')
    old=save.edits.copy()
    try:
        for h in CLOCK_BLOCKS:
            o=save.block(h);p=o['$0x7a47cb05'][f'$0x{h:08x}'];p.update(zip(KEYS,(value.hour,value.minute,value.second,value.day,value.month-1,value.year)));save.stage(h,o)
        if game_timestamp(save) is not None:
            o=save.block(STAMP_BLOCK);_stamp_parent(o)[STAMP_PATH[-1]]=_unix(value);save.stage(STAMP_BLOCK,o)
        if clock(save)!=value.replace(microsecond=0,tzinfo=None):raise ValueError('Clock read-back mismatch')
    except Exception:
        save.edits=old;raise
