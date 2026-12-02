"""Missed events (v0.67, experimental): re-offer a missed, time-limited social-media activity.

The 1010 x Grotti Collab (Chapter 3: photograph five murals, enter 1010 at the keypad garage behind Slator Towing, win
a '95 Grotti Cheetah) starts from the post 0x5F5EEB7E. SocialMediaPostSaveData (block 557E6AEF, path
24D043F2/557E6AEF/45A134EC/480AFAE2) is a fixed table of 2,176 {PostId 08A36043, PostStateFlags 56350FAF} slots.
In the owner's game-written saves (research/features/posts_scan.py, 87 snapshots) the post sits in slot 89 with flags 0
in all 83 that hold it. Re-offering sets that slot's flags to 1 (Lucia's "seen" bit, a value the game writes 165
times in those saves); nothing else changes. Method reported by a GTA forum post and Save Garage issue #29 (credit:
eversi1ver). Not console-verified: whether a Chapter 4+ save re-opens the activity is unknown.
"""
BLOCK = 0x557E6AEF
_PATH = ('$0x24d043f2', '$0x557e6aef', '$0x45a134ec', '$0x480afae2')
POST_ID, FLAGS = '$0x08a36043', '$0x56350faf'
READ = 1
EVENTS = {'grotti': (0x5F5EEB7E, '1010 x Grotti Collab (Chapter 3 murals → ’95 Grotti Cheetah)')}


def _table(obj):
    for k in _PATH:
        obj = obj[k]
    return obj


def _pid(e):
    v = e.get(POST_ID)
    return (int(v['$data'], 16) if isinstance(v, dict) else v or 0) & 0xffffffff


def status(save, key='grotti'):
    """'not yet' (post not registered: before Chapter 3), 'missed' (flags 0, can be re-offered) or 'offered'."""
    post, _ = EVENTS[key]
    try:
        tab = _table(save.block(BLOCK))
    except (KeyError, TypeError):
        return 'not yet'
    hits = [e for e in tab if _pid(e) == post]
    if len(hits) != 1:
        return 'not yet'
    return 'missed' if hits[0].get(FLAGS) == 0 else 'offered'


def reoffer(save, key='grotti'):
    """Mark the event's announcement post read so the game offers it again. Returns True when changed."""
    post, label = EVENTS[key]
    if BLOCK in save.readonly:
        raise ValueError('This snapshot cannot be edited.')
    obj = save.block(BLOCK)
    tab = _table(obj)
    hits = [e for e in tab if _pid(e) == post]
    if len(hits) != 1:
        raise ValueError(f'{label}: the post is not in this save yet (it appears in Chapter 3).')
    e = hits[0]
    if type(e.get(FLAGS)) is not int:
        raise ValueError('Unexpected post layout; nothing changed.')
    if e[FLAGS] != 0:
        return False
    e[FLAGS] = READ
    save.stage(BLOCK, obj)
    return True
