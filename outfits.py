"""v0.40, experimental: saved outfits (block 9653B39D).

Layout (RESEARCH.md v0.36/v0.40): 7A47CB05 > 9653B39D > 32FE6867 = one entry per story character (player_jason /
player_lucia), each with 05D6CE7C = 31 outfits keyed by outfit id. An outfit lists clothing pieces in FB5BB20D:
65121749 = clothing record id (every one seen is a record in character_kits_streamed), 3EADDCD7 = the record's first
layer type (base 44E21C90 when the record has no layers). 6A7E136D / 8272BC03 hold the outfit the character wears.
The game rewrote five outfit piece lists between the owner's two snapshots (lengths 7->4, 4->3, 3->4...), so lists of
any length and order are normal. Clothing has no known names; pieces are shown by id.
"""
import collections, csv, json, re
from jsav import decode, joaat
import clothing_data

BLOCK = 0x9653B39D
_PATH = ('$0x7a47cb05', '$0x9653b39d', '$0x32fe6867')
OUTFITS, PIECES, ITEM, TYPE, WORN, CURRENT = '$0x05d6ce7c', '$0xfb5bb20d', '$0x65121749', '$0x3eaddcd7', '$0xcabbe057', '$0x6a7e136d'
CHARACTERS = {0x072B3FF4: 'Jason', 0xD058819F: 'Lucia'}
NAMES = {joaat(n): n for n in ('playeroutfit_swimwear', 'playeroutfit_default', 'playeroutfit_casual')}
MAX_PIECES = 64
_WARDROBE = '$0x9098d12e'
_INVENTORY_OWNERS = {0xD058819F: 0xC0000002, 0x072B3FF4: 0xC0000003}


def _h(v): return int(v['$data'], 16) & 0xffffffff
def _hx(v): return {'$data': f'0x{v & 0xffffffff:08x}'}


def _chars(obj):
    for k in _PATH: obj = obj[k]
    return obj


def _find(obj, char, outfit):
    for ch in _chars(obj):
        if int(ch['$key'], 16) == char:
            for o in ch[OUTFITS]:
                if int(o['$key'], 16) == outfit: return ch, o
    raise ValueError('Outfit not found; refresh the list')


def read_labels(path):
    """Read an explicit save-record ID to display-name crosswalk."""
    labels = {}
    with open(path, encoding='utf-8-sig', newline='') as file:
        rows = csv.DictReader(file, delimiter='\t')
        if rows.fieldnames != ['record_id', 'name']:
            raise ValueError('Expected TSV columns record_id and name')
        for row in rows:
            key, name = row['record_id'], row['name']
            if None in row or not key or not re.fullmatch(r'(?:0x)?[0-9a-f]{8}', key.strip(), re.I):
                raise ValueError(f'Invalid hex record ID on line {rows.line_num}')
            item = int(key, 16)
            if item not in clothing_data.IDS:
                raise ValueError(f'{item:08X} is outside Vice’s clothing record catalog')
            if not name or not name.strip() or item in labels:
                raise ValueError(f'Empty name or repeated ID on line {rows.line_num}')
            labels[item] = name.strip()
    if not labels:
        raise ValueError('The label file has no records')
    return labels


def label(cid, labels=None):
    cid &= 0xffffffff
    t = (labels or {}).get(cid) or clothing_data.TEXT.get(cid)
    return f'{t} ({cid:08X})' if t else f'Clothing {cid:08X}'


def display_label(cid, labels=None):
    """Show a readable garment family while retaining the exact ID for lookup."""
    text = (labels or {}).get(cid) or clothing_data.TEXT.get(cid)
    match = re.fullmatch(r'garment_s\d+_([a-z]+)_([mf]r\d)_([\d_]+)', text or '')
    if not match:
        return label(cid, labels)
    family, body, variant = match.groups()
    families = {
        'hatcapcasual': 'Casual cap', 'hoodiepullover': 'Pullover hoodie',
        'bootstactical': 'Tactical boots', 'shoesflipflops': 'Flip-flops',
        'shoessneakers': 'Sneakers', 'tshirtcrewneck': 'Crew-neck T-shirt',
        'tanktopcasual': 'Casual tank top', 'tanktopcropped': 'Cropped tank top',
        'pantscargo': 'Cargo pants', 'shortscargo': 'Cargo shorts',
        'shadesround': 'Round sunglasses', 'shadessquare': 'Square sunglasses',
        'pantsjeans': 'Jeans', 'pantsdress': 'Dress pants', 'shirtcasual': 'Casual shirt',
        'shortsswim': 'Swim shorts', 'brabikini': 'Bikini top', 'pantstrack': 'Track pants',
        'undiesswimming': 'Swim bottoms', 'shadeswrap': 'Wraparound sunglasses',
        'sweatshirtcrewneck': 'Crew-neck sweatshirt', 'shoescourts': 'Court shoes',
        'undiesboxers': 'Boxers', 'shoescanvas': 'Canvas shoes', 'sockssports': 'Sports socks',
        'basebottomssports': 'Sports base-layer bottoms', 'pantsleggings': 'Leggings',
        'watchcrowex': 'Crowex watch', 'jacketdenim': 'Denim jacket', 'dressmini': 'Mini dress',
        'brasports': 'Sports bra', 'specsrectangle': 'Rectangular glasses',
        'masksdiving': 'Diving mask', 'armortorsomilitary': 'Military body armor',
        'shortssports': 'Sports shorts', 'tanktopsports': 'Sports tank top',
        'shadesaviators': 'Aviator sunglasses', 'swimsuitsport': 'Sports swimsuit',
        'basetopssports': 'Sports base-layer top', 'shirtcrop': 'Cropped shirt',
        'shirtdress': 'Dress shirt', 'pantstactical': 'Tactical pants', 'pantschinos': 'Chinos',
        'tshirtcrop': 'Cropped T-shirt', 'hoodiezip': 'Zip-up hoodie', 'shoessandals': 'Sandals',
        'shortsjeans': 'Denim shorts', 'shortstrack': 'Track shorts', 'jacketbiker': 'Biker jacket',
    }
    family = families.get(family, family.capitalize())
    return f'{family} · {"Female" if body.startswith("f") else "Male"} · {variant.replace("_", "/")} ({cid:08X})'


def equipped_records(save, char, *, original=False):
    """Return full worn-record bytes for a character, including empty positions."""
    from character_condition import _list_end
    if original:
        _, offset, size = save.entries[BLOCK]
        raw = save.raw[offset:offset + size]
    else:
        raw = save.block_bytes(BLOCK)
    marker = b'{"$key":"0x%08x","$0x05d6ce7c":[' % char
    start = raw.find(marker)
    if start < 0 or raw.count(marker) != 1:
        raise ValueError('Could not identify the character’s equipped clothing.')
    outfits_end = _list_end(raw, start + len(marker) - 1)
    key = b'"$0xcabbe057":['
    match = raw.find(key, outfits_end)
    next_char = raw.find(b',"$0x05d6ce7c":[', outfits_end)
    if match < 0 or 0 <= next_char < match:
        raise ValueError('The character has no equipped clothing list.')
    start = match + len(key) - 1
    stop = _list_end(raw, start)
    character_rows = [ch[WORN] for ch in _chars(json.loads(raw)) if int(ch['$key'], 16) == char]
    if len(character_rows) != 1 or json.loads(raw[start:stop]) != character_rows[0]:
        raise ValueError('Unexpected equipped clothing layout.')
    records = []
    cursor = start + 1
    while cursor < stop - 1:
        if raw[cursor:cursor + 1] != b'{':
            raise ValueError('Unexpected equipped clothing record.')
        end = _list_end(raw, cursor)
        records.append((cursor, end, raw[cursor:end]))
        cursor = end + 1
    return records


def equipped_item(record):
    return _h(json.loads(record)[ITEM])


def replace_equipped(save, donor, char, index):
    """Copy a complete game-written record from the same character and position."""
    current = equipped_records(save, char)
    candidates = equipped_records(donor, char, original=True)
    if len(current) != len(candidates) or not 0 <= index < len(current):
        raise ValueError('The equipped lists use different layouts.')
    start, end, before = current[index]
    replacement = candidates[index][2]
    old_item = equipped_item(before)
    new_item = equipped_item(replacement)
    if old_item not in clothing_data.IDS or new_item not in clothing_data.IDS or old_item == new_item:
        raise ValueError('Choose a different recorded garment for this position.')
    if new_item in {equipped_item(record) for _, _, record in current}:
        raise ValueError('That garment is already equipped.')
    raw = save.block_bytes(BLOCK)
    save.stage_raw(BLOCK, raw[:start] + replacement + raw[end:])


def import_wardrobe(save, donor, char):
    """Import missing clothing leaves from a matching game-written wardrobe."""
    from inventory import BLOCK as inventory_block, groups, records
    from inventory_tree import check_walk, insert_group, walk
    from money import COL_FLAG, PARENTS, _all_guids, _data

    def wardrobe(snapshot):
        obj = snapshot.block(inventory_block)
        matches = [(i, group) for i, group in enumerate(groups(obj))
                   if group['$0x3e226822'] & 0xffffffff == _INVENTORY_OWNERS[char]]
        if len(matches) != 1:
            raise ValueError('This character has no unique inventory.')
        index, group = matches[0]
        if not check_walk(group):
            raise ValueError('The wardrobe inventory is out of order.')
        rows = [row for row in records(obj) if row.group == index]
        parents = [row.uid for row in rows if row.item & 0xffffffff == joaat('wardrobe')]
        if len(parents) != 1:
            raise ValueError('This character has no unique wardrobe container.')
        return obj, group, rows, parents[0]

    target, group, current, parent = wardrobe(save)
    _, donor_group, donor_rows, donor_parent = wardrobe(donor.unstaged_copy())
    if donor_parent != parent:
        raise ValueError('The saves have different wardrobe containers.')
    used = _all_guids(target)
    owned = {row.item & 0xffffffff for row in current if row.section == _WARDROBE}
    parent_ids = _data(donor_group[PARENTS])
    table = donor_group[_WARDROBE]
    nodes = []
    for row in donor_rows:
        item = row.item & 0xffffffff
        if (row.section != _WARDROBE or item in owned or item not in clothing_data.IDS
                or row.quantity != 1 or row.uid in used or row.uid in parent_ids
                or not 0 <= row.container < len(parent_ids) or parent_ids[row.container] != donor_parent):
            continue
        nodes.append({'table': _WARDROBE, 'item': row.item, 'slot': row.secondary, 'guid': row.uid,
                      'flag': table[COL_FLAG][row.index],
                      'extra': {'$0x9dac6294': _data(table['$0x9dac6294'])[row.index]}})
        owned.add(item)
    if not nodes:
        return 0
    if len(walk(group)) + len(nodes) > 4095:
        raise ValueError('Import would exceed the character’s inventory capacity.')
    insert_group(group, parent, nodes, used)
    if not check_walk(group):
        raise ValueError('Imported wardrobe did not pass the inventory order check.')
    save.stage(inventory_block, target)
    return len(nodes)


CAPACITY = 4095        # most inventory rows the editor lets one character hold (import_wardrobe uses the same cap)


def _wardrobe_parts(snapshot, char):
    """(inventory obj, group, rows, wardrobe container guid) for one character; raises ValueError when unclear."""
    from inventory import BLOCK as inventory_block, groups, records
    from inventory_tree import check_walk
    obj = snapshot.block(inventory_block)
    matches = [(i, group) for i, group in enumerate(groups(obj))
               if group['$0x3e226822'] & 0xffffffff == _INVENTORY_OWNERS[char]]
    if len(matches) != 1:
        raise ValueError('This character has no unique inventory.')
    index, group = matches[0]
    if not check_walk(group):
        raise ValueError('The wardrobe inventory is out of order.')
    rows = [row for row in records(obj) if row.group == index]
    parents = [row.uid for row in rows if row.item & 0xffffffff == joaat('wardrobe')]
    if len(parents) != 1:
        raise ValueError('This character has no unique wardrobe container.')
    return obj, group, rows, parents[0]


def clothing_unlock_status(save, char):
    """(owned, total) of the unlockable garments (garment_unlock_data) for one character id."""
    from garment_unlock_data import GARMENTS
    _, _, rows, _ = _wardrobe_parts(save, char)
    owned = {row.item & 0xffffffff for row in rows}
    from story_garments_data import STORY   # v0.86: story garments count only once the story has given them
    want = [(i, s) for i, s in GARMENTS[CHARACTERS[char]] if i not in STORY or i in owned]
    return sum(1 for i, _ in want if i in owned), len(want)


def unlock_all_clothing(save, char):
    """v0.67, EXPERIMENTAL: give one character every garment the game is known to write for them.

    Owning a garment is one wardrobe-list row (table 9098D12E) under the character's wardrobe container. Every new row
    has the shape the game writes (83,923 rows in 107 owner snapshots: quantity 1; 71,213 with 9DAC6294 = 0, the
    others are worn-state hashes): quantity 1, flag False, 9DAC6294 0, the garment's own slot (each garment's slot is
    the same in every save, 0 disagreements with Save Garage's catalogue). Garments the character holds anywhere in
    the inventory are skipped, so applying again adds nothing. Stops at CAPACITY rows. Returns (added, not_fitted)."""
    from garment_unlock_data import GARMENTS
    from inventory import BLOCK as inventory_block
    from inventory_tree import check_walk, insert_group, walk
    from money import _all_guids
    target, group, current, parent = _wardrobe_parts(save, char)
    owned = {row.item & 0xffffffff for row in current}
    from story_garments_data import STORY   # v0.86: the story gives these; early they can softlock Bird in the Hand
    missing = [(i, slot) for i, slot in GARMENTS[CHARACTERS[char]] if i not in owned and i not in STORY]
    room = max(0, CAPACITY - len(walk(group)))
    fit = missing[:room]
    if not fit:
        return 0, len(missing)
    nodes = [{'table': _WARDROBE, 'item': i, 'slot': slot, 'qty': 1, 'flag': False, 'extra': {'$0x9dac6294': 0}} for i, slot in fit]
    insert_group(group, parent, nodes, _all_guids(target))
    if not check_walk(group):
        raise ValueError('Unlocked wardrobe did not pass the inventory order check.')
    save.stage(inventory_block, target)
    return len(fit), len(missing) - len(fit)


def outfit_name(oid, current=None):
    n = NAMES.get(oid & 0xffffffff)
    base = n.replace('playeroutfit_', '').title() if n else f'Outfit {oid & 0xffffffff:08X}'
    return base + (' (selected in save)' if current is not None and oid == current else '')


def outfits(save):
    """[{char, character, outfit, name, worn, pieces: [(id, type)]}] in save order."""
    out = []
    for ch in _chars(save.block(BLOCK)):
        c = int(ch['$key'], 16); cur = _h(ch[CURRENT]) if CURRENT in ch else None
        for o in ch[OUTFITS]:
            oid = int(o['$key'], 16)
            out.append({'char': c, 'character': CHARACTERS.get(c, f'{c:08X}'), 'outfit': oid, 'name': outfit_name(oid, cur),
                        'worn': oid == cur, 'pieces': [(_h(p[ITEM]), _h(p[TYPE])) for p in o[PIECES]]})
    return out


def _seen_types(save, char=None, obj=None):
    """Most frequent saved outfit type for each clothing ID."""
    seen = collections.defaultdict(collections.Counter)
    for ch in _chars(save.block(BLOCK) if obj is None else obj):
        if char is not None and int(ch['$key'], 16) != char:
            continue
        for o in ch[OUTFITS]:
            for p in o[PIECES]: seen[_h(p[ITEM])][_h(p[TYPE])] += 1
    return {k: c.most_common(1)[0][0] for k, c in seen.items()}


def piece_type(save, cid, char=None):
    cid &= 0xffffffff
    observed = _seen_types(save, char).get(cid)
    if observed is not None:
        return observed
    return clothing_data.TYPES.get(cid, clothing_data.BASE)


def known_pieces(save, char):
    """Clothing ids this character already uses (its outfits and what it wears), most used first."""
    return _known_pieces(save.block(BLOCK), char)


def _known_pieces(obj, char):
    c = collections.Counter()
    for ch in _chars(obj):
        if int(ch['$key'], 16) != char: continue
        for o in ch[OUTFITS]:
            for p in o[PIECES]: c[_h(p[ITEM])] += 1
        for p in ch.get(WORN, []):
            if ITEM in p and _h(p[ITEM]) in clothing_data.IDS: c[_h(p[ITEM])] += 1
    return [k for k, _ in c.most_common() if k in clothing_data.IDS]


def observed_pieces(saves, char):
    """Catalogued pieces seen on this character in the original loaded snapshots."""
    observed = {}
    for save in saves:
        if BLOCK not in save.entries:
            continue
        _, offset, size = save.entries[BLOCK]
        obj = json.loads(save.raw[offset:offset+size])
        types = _seen_types(save, char, obj)
        for piece in _known_pieces(obj, char):
            observed.setdefault(piece, types.get(piece))
            if observed[piece] is None and piece in types:
                observed[piece] = types[piece]
    return observed


def catalogue():
    """Every clothing record id in the game's kit data (21,253; shared by all peds, so many will not fit)."""
    return sorted(clothing_data.IDS)


def save_preset(path, row, name):
    """Write a portable preset from the selected outfit, including staged edits."""
    from validation import write_new_file
    preset = {'version': 1, 'name': name, 'character': row['char'], 'pieces': row['pieces']}
    data = json.dumps(preset, ensure_ascii=False, indent=2).encode('utf-8')
    _parse_preset(data)
    write_new_file(path, data)


def read_preset(path):
    with open(path, 'rb') as file:
        data = file.read(65537)
    return _parse_preset(data)


def _parse_preset(data):
    if len(data) > 65536:
        raise ValueError('Outfit preset exceeds 64 KiB')
    preset = decode(data)
    if (not isinstance(preset, dict) or type(preset.get('version')) is not int
            or preset['version'] != 1):
        raise ValueError('Expected a version 1 Vice outfit preset')
    name, char, pieces = (preset.get(key) for key in ('name', 'character', 'pieces'))
    if not isinstance(name, str) or not name.strip() or len(name) > 120 or not name.isprintable():
        raise ValueError('Enter a printable outfit name of up to 120 characters')
    if type(char) is not int or char not in CHARACTERS:
        raise ValueError('Preset must belong to Jason or Lucia')
    if not isinstance(pieces, list) or len(pieces) > MAX_PIECES:
        raise ValueError(f'A preset can contain at most {MAX_PIECES} pieces')
    seen = set()
    for piece in pieces:
        if (not isinstance(piece, list) or len(piece) != 2
                or any(type(value) is not int or not 0 <= value <= 0xffffffff for value in piece)):
            raise ValueError('Each preset piece must contain a clothing ID and a type ID')
        if piece[0] in seen:
            raise ValueError('A preset cannot contain the same piece twice')
        seen.add(piece[0])
    return preset


def apply_preset(save, char, outfit, preset):
    if preset['character'] != char:
        raise ValueError(f"Select an outfit for {CHARACTERS[preset['character']]} to load this preset")
    pieces = preset['pieces']
    return set_pieces(save, char, outfit, [item for item, _ in pieces], dict(pieces))


def set_pieces(save, char, outfit, ids, types=None):
    """Replace an outfit's piece list (order kept). Ids must be clothing records from the game's kit data."""
    ids = [i & 0xffffffff for i in ids]
    if len(ids) > MAX_PIECES: raise ValueError(f'At most {MAX_PIECES} pieces')
    if len(set(ids)) != len(ids): raise ValueError('A piece is listed twice')
    obj = save.block(BLOCK); _, o = _find(obj, char, outfit)
    existing = {_h(p[ITEM]): p for p in o[PIECES]}
    bad = [i for i in ids if i not in clothing_data.IDS and i not in existing]
    if bad: raise ValueError(f'Not a clothing record from the game data: {bad[0]:08X}')
    seen = _seen_types(save, char); types = types or {}
    pieces = []
    for item in ids:
        if item in existing:
            record = dict(existing[item])
            if item in types and _h(record[TYPE]) != types[item]:
                record[TYPE] = _hx(types[item])
        else:
            type_id = types.get(item, seen.get(item, clothing_data.TYPES.get(item, clothing_data.BASE)))
            record = {ITEM: _hx(item), TYPE: _hx(type_id)}
        pieces.append(record)
    if o[PIECES] == pieces: return False
    # The block has repeated keys inside worn-clothing component maps (12F85293), so it cannot be re-encoded; patch
    # only this outfit's piece array in the game's compact JSON and keep every other byte.
    raw = bytes(save.block_bytes(BLOCK))
    c = raw.find(b'{"$key":"0x%08x","$0x05d6ce7c":[' % char)
    if c < 0: raise ValueError('Character entry not found in the raw block')
    nxt = raw.find(b',"$0x05d6ce7c":[', c + 30)
    start = raw.find(b'{"$key":"0x%08x","$0xfb5bb20d":[' % outfit, c)
    if start < 0 or (0 <= nxt < start): raise ValueError('Outfit not found in the raw block')
    a = start + len(b'{"$key":"0x%08x","$0xfb5bb20d":' % outfit); b = raw.index(b']', a) + 1
    if decode(raw[a:b]) != o[PIECES]: raise ValueError('Unexpected outfit layout; refusing to edit')
    data = raw[:a] + json.dumps(pieces, separators=(',', ':')).encode() + raw[b:]
    _, o2 = _find(json.loads(data), char, outfit)
    if o2[PIECES] != pieces: raise ValueError('Outfit edit failed read-back')
    save.stage_raw(BLOCK, data)
    return True


def add_piece(save, char, outfit, cid, observed_type=None):
    _, o = _find(save.block(BLOCK), char, outfit)
    ids = [_h(p[ITEM]) for p in o[PIECES]]
    if cid & 0xffffffff in ids: raise ValueError('That piece is already in the outfit')
    types = {cid & 0xffffffff: observed_type} if observed_type is not None else None
    return set_pieces(save, char, outfit, ids + [cid], types)


VEST_SLOT = joaat('slotid_wardrobe_armor_torso')
VEST_TYPE = 0x44E21C90          # base layer type of every worn-vest outfit entry


def vest_state(save, char):
    """('worn' | 'off' | 'none', vest item or None) for one character id."""
    from money import COL_FLAG, _data
    _, group, rows, _ = _wardrobe_parts(save, char)
    vests = [r for r in rows if r.section == _WARDROBE and r.secondary & 0xffffffff == VEST_SLOT]
    if len(vests) != 1:
        return ('none', None)
    v = vests[0]
    worn_outfit = next((o for o in outfits(save) if o['char'] == char and o['worn']), None)
    flag = _data(group[_WARDROBE][COL_FLAG])[v.index]
    listed = worn_outfit is not None and any(i == v.item & 0xffffffff for i, _ in worn_outfit['pieces'])
    return ('worn' if flag and listed else 'off', v.item & 0xffffffff)


def wear_vest(save, char):
    """v0.67, EXPERIMENTAL: put on the vest the character owns, so its armour shows without a wardrobe visit.

    A worn vest in game-written saves (research/features/vest_scan.py, 87 snapshots): EquippedFlags True on the vest's
    wardrobe row (slotid_wardrobe_armor_torso) AND the vest in the pieces of the outfit the character wears, as
    {item, type 44E21C90}; 34 of 35 flagged states have both, and every worn vest keeps 150 armour. Refused when the
    character has no single wardrobe vest or no worn outfit. A vest with no armour gets the game's 150 (capacity kept).
    Returns True when something changed."""
    from inventory import BLOCK as inventory_block
    from money import COL_FLAG, _data
    state, item = vest_state(save, char)
    if state == 'none':
        raise ValueError(f'{CHARACTERS[char]} has no vest in the wardrobe (buy one in the game first).')
    if state == 'worn':
        return False
    worn_outfit = next((o for o in outfits(save) if o['char'] == char and o['worn']), None)
    if worn_outfit is None:
        raise ValueError(f'{CHARACTERS[char]} is not wearing a saved outfit.')
    before = dict(save.edits)
    try:
        obj, group, rows, _ = _wardrobe_parts(save, char)
        v = next(r for r in rows if r.section == _WARDROBE and r.secondary & 0xffffffff == VEST_SLOT)
        flags = _data(group[_WARDROBE][COL_FLAG])
        if not flags[v.index]:
            flags[v.index] = True
            save.stage(inventory_block, obj)
        if not any(i == item for i, _ in worn_outfit['pieces']):
            add_piece(save, char, worn_outfit['outfit'], item, VEST_TYPE)
        import character_condition
        row = next((r for r in character_condition.rows(save) if r.character == CHARACTERS[char] and r.key == 'armor'), None)
        if row is not None and row.value == 0 and row.maximum:
            character_condition.apply(save, CHARACTERS[char], armor=min(row.maximum, 150.0))
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return True


def remove_piece(save, char, outfit, cid):
    _, o = _find(save.block(BLOCK), char, outfit)
    ids = [_h(p[ITEM]) for p in o[PIECES]]
    if cid & 0xffffffff not in ids: raise ValueError('That piece is not in the outfit')
    return set_pieces(save, char, outfit, [i for i in ids if i != cid & 0xffffffff])


def replace_piece(save, char, outfit, old, new, observed_type=None):
    _, o = _find(save.block(BLOCK), char, outfit)
    ids = [_h(p[ITEM]) for p in o[PIECES]]
    if old & 0xffffffff not in ids: raise ValueError('That piece is not in the outfit')
    new &= 0xffffffff
    if new == old & 0xffffffff:
        return False
    types = {new: observed_type} if observed_type is not None else None
    return set_pieces(save, char, outfit, [new if i == old & 0xffffffff else i for i in ids], types)


def copy_outfit(save, char, src, dst):
    """Copy one outfit's pieces over another outfit of the same character."""
    if src == dst: raise ValueError('Pick two different outfits')
    _, o = _find(save.block(BLOCK), char, src)
    pieces = [(_h(p[ITEM]), _h(p[TYPE])) for p in o[PIECES]]
    return set_pieces(save, char, dst, [item for item, _ in pieces], dict(pieces))


def kits():
    """{kit id: [(clothing id, type)]}: the game's own outfit kits (1,423 records in character_kits_streamed)."""
    return clothing_data.PRESETS


def load_kit(save, char, outfit, kit):
    """Replace an outfit's pieces with one of the game's outfit kits, using the kit's own piece types."""
    ps = clothing_data.PRESETS.get(kit & 0xffffffff)
    if not ps: raise ValueError('Not an outfit kit from the game data')
    return set_pieces(save, char, outfit, [i for i, _ in ps], dict(ps))


def copy_outfits_from(save, donor, chars=None):
    """v0.66 (experimental): copy the donor slot's saved outfits into this slot's EMPTY outfit slots, per character,
    skipping outfits this slot already has (same pieces). Each copy goes through set_pieces (game clothing ids only,
    raw patch with read-back). Returns [(character name, donor outfit, target outfit)]."""
    have = outfits(save); give = outfits(donor)
    done = []
    for c in sorted({r['char'] for r in have}):
        if chars is not None and c not in chars: continue
        mine = [r for r in have if r['char'] == c]
        empty = [r['outfit'] for r in mine if not r['pieces'] and not r['worn']]
        present = {tuple(sorted(r['pieces'])) for r in mine if r['pieces']}
        for r in (r for r in give if r['char'] == c and r['pieces']):
            key = tuple(sorted(r['pieces']))
            if key in present or not empty: continue
            if not all(i in clothing_data.IDS for i, _ in r['pieces']): continue
            dst = empty.pop(0)
            if set_pieces(save, c, dst, [i for i, _ in r['pieces']], dict(r['pieces'])):
                present.add(key); done.append((CHARACTERS.get(c, f'{c:08X}'), r['outfit'], dst))
    return done


OUTFIT_CODE = 'VICEOUTFIT1:'


def outfit_code(row, name=None):
    """v0.66: the selected outfit as shareable text (same content as a preset file, validated the same way)."""
    import base64, zlib
    preset = {'version': 1, 'name': (name or row.get('name') or 'Shared outfit')[:120], 'character': row['char'],
              'pieces': [list(p) for p in row['pieces']]}
    data = json.dumps(preset, separators=(',', ':')).encode('utf-8')
    _parse_preset(data)
    return OUTFIT_CODE + base64.urlsafe_b64encode(zlib.compress(data, 9)).decode().rstrip('=')


def read_outfit_code(code):
    import base64, zlib
    code = ''.join(str(code).split())
    if not code.startswith(OUTFIT_CODE): raise ValueError('Not a Vice outfit code (it should start with VICEOUTFIT1:)')
    body = code[len(OUTFIT_CODE):]
    try: data = zlib.decompress(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)), bufsize=65537)
    except Exception: raise ValueError('This outfit code is damaged or incomplete')
    return _parse_preset(data)


def add_outfit_code(save, code):
    """Put a shared outfit into the first empty, not-worn outfit slot of its character. Returns the slot used."""
    preset = read_outfit_code(code)
    empty = [r['outfit'] for r in outfits(save) if r['char'] == preset['character'] and not r['pieces'] and not r['worn']]
    if not empty: raise ValueError(f"{CHARACTERS[preset['character']]} has no empty outfit slot")
    apply_preset(save, preset['character'], empty[0], preset)
    return empty[0]
