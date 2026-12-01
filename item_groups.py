"""v0.65: on-screen categories for Pocket & tools. Display only: grouping by the item's English name (and its
internal name where known). Nothing here changes what is written to the save."""
import names

# (category, words in the lower-cased display name); first match wins, per list kind
_POCKET = (
    ('Health & boosts', ('adrenaline', 'first aid', 'trauma kit', 'energy bar', 'pills', 'manifestick', 'pet snacks', 'zombix')),
    ('Drugs & smokes', ('baggie', 'joint', 'cigar', 'cigarette', 'vape')),
    ('Valuables', ('necklace', 'chain', 'ring', 'watch', 'bracelet', 'gems', 'gold', 'diamond', 'collar', 'crystal',
                   'champagne')),
    ('Data & cards', ('data', 'card', 'pass', 'phone')),
    ('Keepsakes', ('note', 'photo', 'dossier', 'scrapbook', 'drawing', 'logbook', 't-shirt')),
)
_TOOL = (
    ('Fishing lures', ('lure',)),
    ('Electronics', ('jammer', 'relay', 'scanner', 'flash drive', 'plate changer', 'key cloner')),
    ('Break-in', ('bolt cutters', 'cut-off', 'lockpick', 'prybar', 'screwdriver', 'slim jim', 'snap gun', 'cable tie')),
    ('Gear', ('parachute',)),
)
ORDER = {'pocket': [c for c, _ in _POCKET] + ['Other'], 'tool': [c for c, _ in _TOOL] + ['Other'],
         'storage': ['Food', 'Drinks', 'Health & boosts', 'Other']}


def category(kind, item_id, label):
    text = (label or '').lower()
    ident = names.NAMES.get(item_id & 0xffffffff, '') or ''
    if kind == 'storage':
        if ident.startswith('consumable_food'): return 'Food'
        if ident.startswith('consumable_drink'): return 'Drinks'
        if ident.startswith('consumable_pocket') or any(w in text for w in _POCKET[0][1]): return 'Health & boosts'
        return 'Other'
    for cat, words in (_POCKET if kind == 'pocket' else _TOOL):
        if any(w in text for w in words):
            return cat
    return 'Other'


def sort_key(kind, item_id, label):
    order = ORDER.get(kind, ['Other'])
    cat = category(kind, item_id, label)
    return (order.index(cat) if cat in order else len(order), (label or '').lower())
