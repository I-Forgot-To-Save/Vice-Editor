"""Map places (v0.89): mark whole categories of shops and places discovered, the way the game ends a category.

Discovery block 940E954D: 78807D00 = Discovered (names of finished categories), 713B0597 = records of categories in
progress ({ACEC22BE name, 9525E813 hash, 78807D00 bits}). Our sample's two game snapshots: the 10 records that went
away were all added to Discovered (10/10), and across our saves no place category ever has both a record and a
Discovered entry (553 records) or a full record. So finishing a category = remove its record, add its name.
The 28 'place' categories (names joaat-verified; sizes = the records' $bits in all 553): Save Garage 1.50 notes.
FlagState (per location), stats and the fog are not touched. Stunt, gang and collectible categories are left alone.
"""
BLOCK = 0x940E954D
_ROOT, _B = '$0x7a47cb05', '$0x940e954d'
DISCOVERED, RECORDS, NAME = '$0x78807d00', '$0x713b0597', '$0xacec22be'
# id: (internal name, locations, label)
PLACES = {
    0x359A0E32: ('deli', 79, 'Delis'),
    0xFCC7049B: ('kiosk', 78, 'Kiosks'),
    0x0A1D2E2D: ('convenience', 70, 'Convenience stores'),
    0x6A0BF12F: ('gasstation', 57, 'Gas stations'),
    0xAA91F7C1: ('foodtruck', 45, 'Food trucks'),
    0x19B39FBD: ('counter', 37, 'Food counters'),
    0x80409109: ('bar', 37, 'Bars'),
    0x3A15DB98: ('bank', 22, 'Banks'),
    0xD85C6E4D: ('jewelry', 20, 'Jewelry stores'),
    0x3DA6786C: ('payandspray', 19, "Pay 'n' Spray"),
    0xB68E74BD: ('shoe', 17, 'Shoe stores'),
    0xC2286F01: ('clothing', 17, 'Clothing stores'),
    0x8C1A765C: ('drivethru', 16, 'Drive-thrus'),
    0xE69EFB52: ('fastfooddrivethru', 16, 'Fast food drive-thrus'),
    0x049177FE: ('electronics', 14, 'Electronics stores'),
    0xF2D189B2: ('liquor', 14, 'Liquor stores'),
    0x6DDC7642: ('souvenir', 13, 'Souvenir shops'),
    0xAE8A0040: ('pawn', 13, 'Pawn shops'),
    0x43D760CB: ('tattoo', 11, 'Tattoo parlors'),
    0x047430EA: ('gym', 9, 'Gyms'),
    0xB8650D01: ('loan', 7, 'Loan stores'),
    0x51029D88: ('pawnweapon', 6, 'Pawn shops (weapons)'),
    0x9978380B: ('carwash', 6, 'Car washes'),
    0x973F529A: ('barber', 5, 'Barbers'),
    0xA3855B81: ('fastfood', 5, 'Fast food restaurants'),
    0x8515596A: ('nightclub', 2, 'Nightclubs'),
    0xCE2C423E: ('bargainstore', 2, 'Bargain stores'),
    0xFF992F08: ('shootingrange', 2, 'Shooting ranges'),
}


def _block(save):
    obj = save.block(BLOCK); d = obj[_ROOT][_B]
    if not isinstance(d.get(DISCOVERED), list) or not isinstance(d.get(RECORDS), list):
        raise ValueError('Unexpected discovery layout; nothing changed.')
    return obj, d


def status(save):
    """[(label, 'discovered' | 'in progress n/N' | 'not started')] for every place category."""
    _, d = _block(save)
    done = {int(e['$data'], 16) & 0xffffffff for e in d[DISCOVERED]}
    recs = {int(r[NAME]['$data'], 16) & 0xffffffff: r for r in d[RECORDS] if NAME in r}
    out = []
    for h, (_, n, label) in PLACES.items():
        if h in done: out.append((label, 'discovered'))
        elif h in recs:
            bits = sum(bin(int(w, 16) if isinstance(w, str) else w).count('1') for w in recs[h]['$0x78807d00']['$data'])
            out.append((label, f'in progress {bits}/{n}'))
        else: out.append((label, 'not started'))
    return out


def discover(save, ids=None):
    """Finish the chosen place categories (default all). Returns the number of categories changed."""
    obj, d = _block(save)
    ids = list(PLACES) if ids is None else [h for h in ids if h in PLACES]
    done = {int(e['$data'], 16) & 0xffffffff for e in d[DISCOVERED]}
    changed = 0
    for h in ids:
        if h in done: continue
        d[RECORDS][:] = [r for r in d[RECORDS] if not (NAME in r and int(r[NAME]['$data'], 16) & 0xffffffff == h)]
        d[DISCOVERED].append({'$data': '0x%08x' % h}); changed += 1
    if changed: save.stage(BLOCK, obj)
    return changed
