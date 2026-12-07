"""Goal presets (v1.30): one pick runs several of the editor's existing edits, after a preview of what each will do.

Every step reuses an edit the editor already offers on its own page (Fill up, Unlock all cheats, Complete
collections, Find all collectibles, Remove map fog, Mark all complete). preview() runs the steps on a copy of the
snapshot and reports what each one would change; apply() stages them on the real snapshot (one Undo step).
"""
import completion
import collectibles
import discoveries
import map_reveal
import quick
import unlocks


def _fill(save):
    n = len(quick.plan(save))
    if n: quick.apply(save)
    return f'{n} balance, ammo and consumable top-ups' if n else 'money, ammo and consumables are already full'


def _cheats(save):
    names = [n for n, _, st in unlocks.cheat_rows(save) if st != 'unlocked']
    if names: unlocks.set_unlocked(save, names)
    return f'{len(names)} cheats unlocked' if names else 'every cheat is already unlocked'


def _collections(save):
    names = [x[0] for _, _, rows in discoveries.catalogue(save) for x in rows if not x[2]]
    if names: discoveries.mark(save, names)
    return f'{len(names)} collection entries found' if names else 'every collection is already complete'


def _collectibles(save):
    changed, _skipped = collectibles.mark_found(save, None)
    return f'{changed} collectibles marked found' if changed else 'every supported collectible is already found'


def _map(save):
    n = map_reveal.reveal(save, True, True)
    return f'{n} map areas and regions uncovered' if n else 'the whole map is already uncovered'


def _checklist(save):
    before = completion.report(save)['projected_percent']
    after = completion.complete_checklist(save)['projected_percent']
    if before is None or after is None: return 'checklist rows the editor can set are filled in'
    return f'checklist {before:.2f}% → {after:.2f}% (projected)'


STEPS = {'fill': ('Fill up money, ammo and consumables', _fill), 'cheats': ('Unlock all cheats', _cheats),
         'collections': ('Complete all collections', _collections), 'collectibles': ('Find all collectibles', _collectibles),
         'map': ('Remove the map fog', _map), 'checklist': ('Mark the completion checklist complete', _checklist)}

GOALS = (
    ('ready', 'READY TO PLAY', 'Full wallets and bank, a full ammo load and every cheat.', ('fill', 'cheats')),
    ('found', 'EVERYTHING FOUND', 'Every collection entry, every collectible and the whole map.', ('collections', 'collectibles', 'map')),
    ('hundred', '100% PUSH', 'Everything found plus the completion checklist rows the editor can set.',
     ('collections', 'collectibles', 'map', 'checklist')),
)


def goal(key):
    return next(g for g in GOALS if g[0] == key)


def run(save, key):
    """Stage every step of a goal on save. Returns [(step title, what it did)]. Restores the edits on failure."""
    before = dict(save.edits); out = []
    try:
        for step in goal(key)[3]:
            title, fn = STEPS[step]; out.append((title, fn(save)))
    except Exception:
        save.edits.clear(); save.edits.update(before); raise
    return out


def preview(save, key):
    """What run() would do, worked out on a copy: the real snapshot is not touched."""
    from jsav import Save
    copy = Save(save.build()); copy.edits.clear()
    return run(copy, key)
