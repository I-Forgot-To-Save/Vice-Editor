"""v0.65: readable clothing names from garment codes (garment_s01_<family>_<fr1|mr1>_<style>_<colour>).

The code is the game's internal name; the English wording here is derived from it (family words), not game text.
"""
import re

try:
    from garment_names_data import GARMENTS
except ImportError:  # data not generated yet
    GARMENTS = {}
try:
    from game_item_names_data import GARMENTS as _GAME
except ImportError:
    _GAME = {}

# family prefix -> noun; the rest of the family word becomes the describing word ("pantscargo" -> "Cargo pants")
_NOUNS = (
    ('armortorso', 'body armor'), ('basebottoms', 'base-layer bottoms'), ('basetops', 'base-layer top'),
    ('fullbody', ''), ('sweatshirt', 'sweatshirt'), ('tanktop', 'tank top'), ('tshirt', 'T-shirt'),
    ('hoodie', 'hoodie'), ('jacket', 'jacket'), ('shirt', 'shirt'), ('pants', 'pants'), ('shorts', 'shorts'),
    ('skirt', 'skirt'), ('dress', 'dress'), ('bodice', ''), ('gilet', 'gilet'), ('boots', 'boots'),
    ('shoes', 'shoes'), ('socks', 'socks'), ('bracelet', 'bracelet'), ('bra', 'bra'), ('undies', 'underwear'), ('hat', 'hat'),
    ('helmet', 'helmet'), ('bandana', 'bandana'), ('wrap', ''), ('masks', 'mask'), ('shades', 'sunglasses'),
    ('specs', 'glasses'), ('goggles', 'goggles'), ('headphones', 'headphones'), ('gloves', 'gloves'),
    ('watch', 'watch'), ('necklace', 'necklace'), ('rings', 'ring'),
    ('piercing', 'piercing'), ('swimsuit', 'swimsuit'),
)
_WORDS = {  # describing words that read better spelt out
    'capcasual': 'casual cap', 'caparmy': 'army cap', 'crewneck': 'crew-neck', 'vneck': 'V-neck',
    'zipneck': 'zip-neck', 'zip': 'zip-up', 'jeans': 'denim', 'flipflops': 'flip-flops', 'hotpants': 'hot pants',
    'kneehigh': 'knee-high', 'cateye': 'cat-eye', 'neckgaiter': 'neck gaiter', 'gstring': 'G-string',
    'blancgiroux': 'Blanc Giroux', 'crowex': 'Crowex', 'novak': 'Novak', 'bodysuit': 'bodysuit',
    'boilersuit': 'boiler suit', 'romper': 'romper', 'bustier': 'bustier', 'corset': 'corset',
    'invearlobeshoop': 'earlobe hoop', 'invearlobesmulti': 'earlobe multi', 'sdrop': 'drop', 'shoop': 'hoop',
    'assort': 'assorted', 'balaclava': 'balaclava', 'swimming': 'swim', 'aviators': 'aviator',
}
# describing words that already name the item: no noun after them ("Sneakers", not "Sneakers shoes")
_SELF = {'sneakers', 'sandals', 'flip-flops', 'clogs', 'loafers', 'slippers', 'brogues', 'moccasin', 'jumpsuit',
         'casual cap', 'army cap', 'beanie', 'visor', 'fedora', 'romper', 'bodysuit', 'boiler suit', 'bustier',
         'corset', 'balaclava', 'neck gaiter', 'cardigan', 'blazer', 'shacket', 'gilet', 'hot pants', 'leggings',
         'thong', 'G-string'}
_WORDS.update({'courts': 'court', 'moccasin': 'moccasins', 'leggings': 'leggings', 'thong': 'thong', 'gstring': 'G-string', 'sun': 'sun', 'swimming': 'swim'})
_CODE = re.compile(r'([a-z]+)_([fm])r\d_(\d+)_(\d+)')


def family_text(family):
    for prefix, noun in _NOUNS:
        if family.startswith(prefix):
            rest = family[len(prefix):]
            word = _WORDS.get(rest, rest)
            if word in _SELF or word.rstrip('s') in _SELF: noun = ''
            text = f'{word} {noun}'.strip() if rest else (noun or prefix)
            return text[:1].upper() + text[1:]
    return family.capitalize()


def pretty(cid):
    """'Cargo pants · Lucia · style 1, colour 3' for a known garment, else None."""
    row = GARMENTS.get(cid & 0xffffffff)
    m = _CODE.fullmatch(row[0]) if row else None
    if not m:
        return None
    family, body, style, colour = m.groups()
    who = 'Lucia' if body == 'f' else 'Jason'
    game = _GAME.get(cid & 0xffffffff)   # v0.81: the game's own name wins over the derived wording
    if game:
        return f'{game} · {who}'
    return f'{family_text(family)} · {who} · style {int(style)}, colour {int(colour)}'


def code(cid):
    row = GARMENTS.get(cid & 0xffffffff)
    return row[0] if row else None
