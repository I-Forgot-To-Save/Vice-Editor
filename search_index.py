"""v0.66: everything editable in the open slot, for the top search (Ctrl+K), grouped into folders.

entries(save, names=None) -> [(label, page, key, folder)]. folder is a path like 'Collectibles › Trading cards';
key tells the window where to go: ('filter', line-edit attr, text) types text into that page's filter box,
('select', table attr, text, column) selects that row, ('item', kind, name) / ('outfit', char, id) / ('text', name)
reuse the sidebar's "in this save" jumps, ('call', method) runs a window action. Each source is read independently:
one that fails is skipped, never breaking the search."""
import money

# page numbers (app.py sidebar)
MONEY, AMMO, VEHICLES, UNLOCKS, COLLECTIONS, WEAPONS, POCKET, COLLECTIBLES, STATS, CHALLENGES = 1, 2, 9, 10, 11, 12, 13, 15, 16, 17
WARDROBE, COMPLETION, CONDITION = 21, 22, 23
SEP = ' › '


def _safe(fn, out):
    try: out.extend(fn())
    except Exception:
        pass


def entries(save, outfit_names=None):
    out = []
    _safe(lambda: _money(save), out)
    _safe(lambda: _items(save), out)
    _safe(lambda: _ammo(save), out)
    _safe(lambda: _weapons(save), out)
    _safe(lambda: _vehicles(save), out)
    _safe(lambda: _outfits(save, outfit_names), out)
    _safe(lambda: _clothes(), out)
    _safe(lambda: _unlocks(save), out)
    _safe(lambda: _collections(save), out)
    _safe(lambda: _collectibles(save), out)
    _safe(lambda: _challenges(save), out)
    _safe(lambda: _completion(save), out)
    _safe(lambda: _condition(save), out)
    _safe(lambda: _stats(save), out)
    return out


def _money(save):
    names = {'checking': 'Bank checking', 'savings': 'Family savings', 'wallet': 'Cash'}
    def who(a):
        if a['kind'] in ('checking', 'savings'): return 'Shared'
        c = a['character']; return money.LIKELY_CHARACTER.get(c, c) if isinstance(c, int) else (c or 'Shared')
    out = [(f"{who(a)} · {names.get(a['kind'], a['kind'])}: ${a['total']:,}", MONEY, None, 'Money')
           for a in money.summary(save)]
    import stash
    out += [(f"{r['character']} · Safehouse stash: ${r['amount']:,}", MONEY, ('call', 'edit_stash'), 'Money') for r in stash.stashes(save)]
    return out


def _items(save):
    import item_add
    out = []
    for kind, label in (('pocket', 'Pocket'), ('tool', 'Tools'), ('storage', 'Safehouse storage')):
        for _, n, _, own in item_add.catalogue(save, kind):
            total = sum(v for v in own.values() if isinstance(v, int))
            out.append((f'{n}' + (f'  ×{total:,}' if total else ''), POCKET, ('item', kind, n), 'Items' + SEP + label))
    return out


def _ammo(save):
    from research import ammo_rows, AMMO
    from names import text as game_text
    out = []
    for r in ammo_rows(save):
        name = game_text(r.item) or AMMO[r.item & 0xffffffff][0].replace('ammo_', '').title()
        who = money.LIKELY_CHARACTER.get(r.group + 1, r.group)
        out.append((f'{name} ({who}) ×{r.quantity:,}', AMMO_PAGE, ('select', 'ammo_table', name, 1, (0, str(who))), 'Ammunition'))
    return out


AMMO_PAGE = AMMO


def _weapons(save):
    import weapons
    return [(f"{w['weapon_name']} ({w['character']})", WEAPONS, ('text', w['weapon_name']), 'Weapons')
            for w in weapons.loadouts(save)]


def _vehicles(save):
    import vehicles
    return [(f"{v['model_name'] or v['model']} · {(v['plate'] or '').strip() or 'no plate'}", VEHICLES,
             ('text', v['model_name'] or v['model']), 'Vehicles') for v in vehicles.vehicles(save)]


def _outfits(save, names):
    import wardrobe
    out = []
    for c, d in wardrobe.overview(save, names).items():
        for r in d['outfits']:
            if r['pieces']:
                out.append((f"{r['slot']}. {r['title']}", WARDROBE, ('outfit', c, r['outfit']), 'Wardrobe' + SEP + 'Outfits' + SEP + d['character']))
    return out


def _clothes():
    import wardrobe, outfits
    out = []
    for c, who in outfits.CHARACTERS.items():
        for _, name in wardrobe.search(c, '', False, 3000):
            short = name.split(' · ')[0] if ' · ' in name else name
            out.append((name, WARDROBE, ('filter', 'wd_search', short), 'Wardrobe' + SEP + 'Clothes' + SEP + who))
    return out


def _unlocks(save):
    import unlocks
    words = {'unlocked': '✓', 'known': 'locked', 'absent': 'locked'}
    return [(f'{lab}  ({words.get(st, st)})', UNLOCKS, ('filter', 'unlock_filter', lab), 'Unlocks & cheats' + SEP + cat)
            for cat, rows in unlocks.catalogue(save) for _, lab, st in rows]


def _collections(save):
    import discoveries
    return [(f"{t}  {'✓' if f else ''}".rstrip(), COLLECTIONS, ('filter', 'coll_filter', t), 'Collections' + SEP + lab.replace(' · ', SEP))
            for _, lab, rows in discoveries.catalogue(save) for _, t, f in rows]


def _collectibles(save):
    import collectibles
    return [(f"{lab}  {'✓' if found else ''}".rstrip(), COLLECTIBLES, ('filter', 'coll2_filter', lab), 'Collectibles' + SEP + cat)
            for _, lab, cat, found, _, _ in collectibles.rows(save)]


def _challenges(save):
    import challenges
    return [(f"{t}  {'✓' if done else ''}".rstrip(), CHALLENGES, ('select', 'chal_table', t, 0), 'Challenges' + SEP + g)
            for _, g, t, _, done, shown in challenges.rows(save) if shown]


def _completion(save):
    import completion, shooting_range
    out = [(r.label, COMPLETION, ('select', 'completion_table', r.label, 1), 'Completion') for r in completion.report(save)['rows']]
    out += [(f"{c['label']} · {c['medal_text']}", COMPLETION, ('call', 'shooting_range_dialog'), 'Completion' + SEP + 'Shooting ranges')
            for c in shooting_range.courses(save)]
    return out


def _condition(save):
    import character_condition
    return [(f'{r.label} ({r.character})', CONDITION, None, 'Character condition') for r in character_condition.rows(save)]


def _stats(save):
    import stats
    return [(f"{r['label']} · {r['scope_text']}", STATS, ('filter', 'stat2_filter', r['label']), 'Stats' + SEP + r['card'])
            for r in stats.all_rows(save) if r['on_screen']]
