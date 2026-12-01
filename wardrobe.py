"""v0.65 Wardrobe page logic on top of outfits.py: names, wearing now, wear / swap outfits, quick-equip search.

- Outfits have no names in the save (31 hashed slots per character). auto_name() builds one from the main pieces;
  custom names live in a small JSON file the owner picks (written only on rename), keyed by character + outfit id.
- "Wearing now" = the active outfit (6A7E136D) plus the separately equipped records (CABBE057). In 214 game
  snapshots the equipped list never equals the active outfit, so both are shown, not merged.
- wear(): sets ActiveOutfitSlot (6A7E136D) and PreferredActiveOutfitSlot (8272BC03) to one outfit, the pairing the
  game wrote in 209/214 snapshots. EXPERIMENTAL (untested on console; Neon Tide marks it a trial too).
"""
import json, os, re
import clothing_data, garment_names, outfits
from outfits import BLOCK, CHARACTERS, CURRENT, PIECES, ITEM, WORN, _chars, _find, _h

PREFERRED = '$0x8272bc03'
BODY = {0xD058819F: 'f', 0x072B3FF4: 'm'}  # garment code body letter per character (fr1 Lucia, mr1 Jason)
# outer pieces first when naming an outfit
_RANK = ('dress', 'jumpsuit', 'romper', 'jacket', 'hoodie', 'sweatshirt', 'shirt', 't-shirt', 'tank top', 'top',
         'bra', 'pants', 'shorts', 'skirt', 'leggings', 'boots', 'shoes', 'sneakers', 'hat', 'cap')


def piece_name(cid, labels=None):
    """Readable clothing name; falls back to the editor's labels, then the raw id."""
    cid &= 0xffffffff
    text = (labels or {}).get(cid) or garment_names.pretty(cid) or clothing_data.TEXT.get(cid)
    return text or f'Unnamed piece {cid:08X}'


def short_name(cid):
    p = garment_names.pretty(cid)
    return p.split(' · ')[0] if p else None


def auto_name(pieces):
    """'Denim jacket + Cargo pants' from an outfit's (id, type) pieces; 'Empty slot' when it has none."""
    named = [n for n in (short_name(c) for c, _ in pieces) if n]
    if not pieces:
        return 'Empty slot'
    if not named:
        return f'Full set · {len(pieces)} pieces' if len(pieces) >= 8 else f"{len(pieces)} unnamed piece{'s' if len(pieces) != 1 else ''}"
    def rank(n):
        low = n.lower()
        return next((i for i, w in enumerate(_RANK) if low.endswith(w) or f' {w}' in low), len(_RANK))
    top = sorted(dict.fromkeys(named), key=rank)[:2]
    return ' + '.join(top) + (f' +{len(set(named)) - 2}' if len(set(named)) > 2 else '')


# ---- custom names -------------------------------------------------------------------------------------------
def _key(char, outfit): return f'{char & 0xffffffff:08x}:{outfit & 0xffffffff:08x}'


def read_names(path):
    """{(char, outfit): name} from a names file; empty when the file is missing."""
    if not path or not os.path.exists(path):
        return {}
    with open(path, 'rb') as f:
        data = f.read(262145)
    if len(data) > 262144: raise ValueError('Outfit names file exceeds 256 KiB')
    doc = json.loads(data.decode('utf-8'))
    if not isinstance(doc, dict) or doc.get('version') != 1 or not isinstance(doc.get('names'), dict):
        raise ValueError('Expected a version 1 Vice outfit names file')
    out = {}
    for k, v in doc['names'].items():
        m = re.fullmatch(r'([0-9a-f]{8}):([0-9a-f]{8})', k)
        if m and isinstance(v, str) and v.strip() and len(v) <= 80 and v.isprintable():
            out[(int(m.group(1), 16), int(m.group(2), 16))] = v.strip()
    return out


def write_names(path, names):
    """Write the names file (explicit user action only). Replaces the file atomically."""
    doc = {'version': 1, 'names': {_key(c, o): n for (c, o), n in sorted(names.items())}}
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def rename(names, char, outfit, name):
    """Return a new names dict with one outfit renamed (blank name = back to the automatic name)."""
    name = (name or '').strip()
    if len(name) > 80 or not name.isprintable(): raise ValueError('Use a printable name of up to 80 characters')
    out = dict(names)
    if name: out[(char, outfit)] = name
    else: out.pop((char, outfit), None)
    return out


# ---- reading --------------------------------------------------------------------------------------------------
def overview(save, names=None, labels=None):
    """{char: {'character', 'active', 'preferred', 'outfits': [row], 'equipped': [(id, name)]}}.

    row = outfits.outfits() row + 'title' (custom or automatic name), 'custom' (bool), 'slot' (1-based)."""
    names = names or {}
    rows = outfits.outfits(save)
    out = {}
    for ch in _chars(save.block(BLOCK)):
        c = int(ch['$key'], 16)
        equipped = [_h(p[ITEM]) for p in ch.get(WORN, []) if ITEM in p and _h(p[ITEM])]
        out[c] = {'character': CHARACTERS.get(c, f'{c:08X}'),
                  'active': _h(ch[CURRENT]) if CURRENT in ch else None,
                  'preferred': _h(ch[PREFERRED]) if PREFERRED in ch else None,
                  'outfits': [], 'equipped': [(i, piece_name(i, labels)) for i in equipped]}
    for r in rows:
        d = out.get(r['char'])
        if d is None: continue
        custom = names.get((r['char'], r['outfit']))
        d['outfits'].append(dict(r, title=custom or auto_name(r['pieces']), custom=bool(custom),
                                 slot=len(d['outfits']) + 1))
    return out


def search(char, text='', include_unnamed=False, limit=3000):
    """Quick-equip search: [(id, name)] of clothing for this character, best matches first.

    Named garments for the character's body come first (fr1 = Lucia, mr1 = Jason). Every word of the query must
    match the name or code; a hex id also matches. include_unnamed adds the game's other kit records."""
    body = BODY.get(char & 0xffffffff)
    words = [w for w in text.lower().split() if w]
    hits = []
    for cid, (code, _slot) in garment_names.GARMENTS.items():
        m = garment_names._CODE.fullmatch(code)
        if body and m and m.group(2) != body: continue
        if cid not in clothing_data.IDS: continue
        name = garment_names.pretty(cid) or code
        hay = f'{name} {code} {cid:08x}'.lower()
        if all(w in hay for w in words):
            hits.append((0 if words and name.lower().startswith(words[0]) else 1, name, cid))
    hits.sort()
    out = [(cid, name) for _, name, cid in hits[:limit]]
    if include_unnamed and len(out) < limit and words:
        q = words[0].removeprefix('0x')
        if re.fullmatch(r'[0-9a-f]{3,8}', q):
            for cid in sorted(clothing_data.IDS):
                if f'{cid:08x}'.startswith(q) and cid not in garment_names.GARMENTS:
                    out.append((cid, piece_name(cid)))
                    if len(out) >= limit: break
    return out


# ---- editing --------------------------------------------------------------------------------------------------
def equip(save, char, outfit, cid):
    """Put a piece into the outfit (no-op if it is already there)."""
    _, o = _find(save.block(BLOCK), char, outfit)
    if cid & 0xffffffff in {_h(p[ITEM]) for p in o[PIECES]}: return False
    return outfits.add_piece(save, char, outfit, cid)


def unequip(save, char, outfit, cid):
    return outfits.remove_piece(save, char, outfit, cid)


def swap(save, char, a, b):
    """Swap the pieces of two outfit slots of the same character."""
    if a == b: raise ValueError('Pick two different outfits')
    obj = save.block(BLOCK)
    pa = [(_h(p[ITEM]), _h(p[outfits.TYPE])) for p in _find(obj, char, a)[1][PIECES]]
    pb = [(_h(p[ITEM]), _h(p[outfits.TYPE])) for p in _find(obj, char, b)[1][PIECES]]
    before = dict(save.edits)
    try:
        outfits.set_pieces(save, char, a, [i for i, _ in pb], dict(pb))
        outfits.set_pieces(save, char, b, [i for i, _ in pa], dict(pa))
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return True


def wear(save, char, outfit):
    """EXPERIMENTAL: make this outfit the active one (both active-slot fields), patched in place."""
    _find(save.block(BLOCK), char, outfit)  # must exist
    raw = bytes(save.block_bytes(BLOCK))
    start = raw.find(b'{"$key":"0x%08x","$0x05d6ce7c":[' % char)
    if start < 0 or raw.count(b'{"$key":"0x%08x","$0x05d6ce7c":[' % char) != 1:
        raise ValueError('Character entry not found in the outfit block')
    end = raw.find(b',"$0x05d6ce7c":[', start + 30)  # the next character's outfit list
    end = len(raw) if end < 0 else end
    data = bytearray(raw); changed = False
    for key in (CURRENT, PREFERRED):
        marker = b'"%s":{"$data":"0x' % key.encode()
        i = raw.find(marker, start)
        if i < 0 or i > end: raise ValueError('Active outfit field not found for this character')
        j = i + len(marker)
        new = b'%08x' % (outfit & 0xffffffff)
        if data[j:j + 8] != new: data[j:j + 8] = new; changed = True
    if not changed: return False
    check = {int(ch['$key'], 16): ch for ch in _chars(json.loads(bytes(data)))}[char]
    if _h(check[CURRENT]) != outfit & 0xffffffff or _h(check[PREFERRED]) != outfit & 0xffffffff:
        raise ValueError('Wear outfit failed read-back')
    save.stage_raw(BLOCK, bytes(data))
    return True
