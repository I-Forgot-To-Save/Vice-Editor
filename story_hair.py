"""Lucia's story hairstyles (v0.97): give her a hairstyle the story uses and no barber sells.

Where (Save Garage 1.50 storyhair.py notes; checked on our saves): block 9653B39D, Lucia's entry (0xD058819F) of
32FE6867; each of her look records (not the 11 saved-outfit slots) lists one hair-style kit and one hair-colour kit
in FB5BB20D ({65121749 kit, 3EADDCD7 state}); our samples: 2-3 look records, the same pair in each. Style / colour kits
are told apart with the game's hair kit lists (hair_kits_data.py). The edit swaps the style kit's id (and with
colour='story' the colour kit's id to the story colour B9691420) in every look record; the state stays, nothing is
added or removed. Only the styles tested on a PS5 (Save Garage, 4 Dec 2026) are offered.
"""
import outfits
from hair_kits_data import STYLES as HAIR_STYLES, COLOURS as HAIR_COLOURS

LUCIA = 0xD058819F
STORY_COLOUR = 0xB9691420
OUTFIT_SLOTS = {0x563E915A, 0x6D89BEDC, 0x880274E1, 0x9C0B9D3B, 0x9DC7A0B3, 0xA1205245, 0xB8A05664, 0xCA6379EA,
                0xE251A9C6, 0xFD375F91, 0xFEFD631D}
STYLES = {0xA187DEC1: 'Chapter 2 waves', 0x6680F06E: 'Long braid', 0x15A16CB0: 'Curly side ponytail',
          0x45CBD48B: 'Sleek high ponytail'}


def _records(obj):
    for ch in outfits._chars(obj):
        if int(ch['$key'], 16) == LUCIA:
            return [o for o in ch[outfits.OUTFITS] if int(o['$key'], 16) not in OUTFIT_SLOTS]
    raise ValueError("Lucia's looks are not in this save; nothing changed.")


def _kits(rec, pool):
    return [k for k in rec[outfits.PIECES] if outfits._h(k[outfits.ITEM]) in pool]


def current(save):
    """(style id, colour id) of her look, or (None, None)."""
    for r in _records(save.block(outfits.BLOCK)):
        st, co = _kits(r, HAIR_STYLES | set(STYLES)), _kits(r, HAIR_COLOURS | {STORY_COLOUR})
        if st: return outfits._h(st[0][outfits.ITEM]), (outfits._h(co[0][outfits.ITEM]) if co else None)
    return None, None


def set_style(save, style, colour='keep'):
    """Give Lucia `style` (an id from STYLES) in every look record; colour 'story' also sets the story colour.
    The block can hold duplicate keys, so (as outfits.set_pieces does) only the kit tokens are patched in the raw text."""
    from jsav import decode
    if style not in STYLES: raise ValueError('Pick one of the story hairstyles.')
    recs = _records(save.block(outfits.BLOCK))
    raw = bytes(save.block_bytes(outfits.BLOCK)); out = raw; changed = 0
    c = raw.find(b'{"$key":"0x%08x","$0x05d6ce7c":[' % LUCIA)
    if c < 0: raise ValueError("Lucia's looks are not in this save; nothing changed.")
    nxt = raw.find(b',"$0x05d6ce7c":[', c + 30)
    found = False
    for r in recs:
        st = _kits(r, HAIR_STYLES | set(STYLES))
        if not st: continue
        if len(st) != 1: raise ValueError('A look record of Lucia has two hairstyles; nothing changed.')
        found = True
        oid = int(r['$key'], 16); head = b'{"$key":"0x%08x","$0xfb5bb20d":' % oid
        start = out.find(head, c)
        if start < 0 or (0 <= nxt < start): raise ValueError('Look record not found in the raw block; nothing changed.')
        a = start + len(head); b = out.index(b']', a) + 1
        span = out[a:b]
        if decode(span) != r[outfits.PIECES]: raise ValueError('Unexpected look layout; nothing changed.')
        swaps = [(outfits._h(st[0][outfits.ITEM]), style)]
        co = _kits(r, HAIR_COLOURS | {STORY_COLOUR})
        if colour == 'story' and len(co) == 1: swaps.append((outfits._h(co[0][outfits.ITEM]), STORY_COLOUR))
        new = span
        for old, want in swaps:
            if old == want: continue
            tok = b'"$0x65121749":{"$data":"0x%08x"}'
            if new.count(tok % old) != 1: raise ValueError('Unexpected look layout; nothing changed.')
            new = new.replace(tok % old, tok % want); changed += 1
        out = out[:a] + new + out[b:]
    if not found: raise ValueError("Lucia's hair is not in her looks in this save; nothing changed.")
    if changed: save.stage_raw(outfits.BLOCK, out)
    return changed
