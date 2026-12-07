"""Human-readable summaries.

changes(save)        original snapshot vs. its staged build (Review changes dialog, CLI output)
compare(a, b)        any two snapshots, e.g. a controlled before/after pair (CLI `diff`)
purchases(a, b)      records added between two saves, in creation order, grouped into events (CLI `purchases`)
Both use the semantic readers (money, ammunition, vehicles, world, statistics, inventory).
"""
from collections import Counter
from jsav import Save
from inventory import BLOCK, records
from names import label as hash_label, section as section_label
import challenges, character_condition, money, outfits, research, vehicles, world, stats


def outfit_changes(before, after):
    """Describe changes to saved outfit pieces, including their order and type IDs."""
    if outfits.BLOCK not in before.entries or outfits.BLOCK not in after.entries:
        return []
    if before.block_bytes(outfits.BLOCK) == after.block_bytes(outfits.BLOCK):
        return []

    def by_outfit(save):
        return {(row['char'], row['outfit']): row for row in outfits.outfits(save)}

    try:
        old, new = by_outfit(before), by_outfit(after)
    except (KeyError, TypeError, ValueError) as exc:
        return [f'Saved outfit comparison unavailable ({exc})']

    def describe(row):
        if row is None:
            return 'outfit absent'
        return ', '.join(f'{outfits.label(item)} [type {kind:08X}]'
                         for item, kind in row['pieces']) or 'empty'

    lines = []
    for key in sorted(old.keys() | new.keys()):
        left, right = old.get(key), new.get(key)
        if left and right and left['pieces'] == right['pieces']:
            continue
        row = right or left
        lines.extend((f"Saved outfit · {row['character']} · {outfits.outfit_name(row['outfit'])}",
                      f'  Before  {describe(left)}', f'  After   {describe(right)}'))
    return lines


def _safe(fn, default=None):
    try: return fn()
    except Exception: return default


def changes(save, labels=None):
    labels = labels or {}
    if not save.edits: return ['No staged changes.']
    before, after = Save(save.raw), Save(save.build())
    out = [x for x in compare(before, after, inventory=False) if x != 'No differences found.']
    out.append('Blocks staged: ' + ', '.join(f'{h:08X} {labels.get(h, "")}'.strip() for h in save.edits))
    size = len(after.raw) - len(before.raw)
    out.append(f'Output size: {len(after.raw):,} bytes ({size:+,})')
    return out


def compare(before, after, inventory=True):
    out = []
    a = {(x.group, x.kind): x for x in _safe(lambda: money.scan(before.block(BLOCK)), [])}
    b = {(x.group, x.kind): x for x in _safe(lambda: money.scan(after.block(BLOCK)), [])}
    for k in sorted(a.keys() | b.keys()):
        x, y = a.get(k), b.get(k)
        if x and y and x.total != y.total:
            extra = len([q for q in y.boxes if q.money_row is not None]) - len([q for q in x.boxes if q.money_row is not None])
            out.append(f'Money: {y.label} {x.total:,} → {y.total:,}' + (f' (+{extra} capacity box{"es" if extra > 1 else ""})' if extra > 0 else ''))
        elif x and not y: out.append(f'Money: {x.label} removed')
        elif y and not x: out.append(f'Money: {y.label} added with {y.total:,}')
    ra = {(r.group, r.label): r.quantity for r in _safe(lambda: research.ammo_rows(before), [])}
    rb = {(r.group, r.label): r.quantity for r in _safe(lambda: research.ammo_rows(after), [])}
    for k in sorted(ra.keys() | rb.keys()):
        if ra.get(k) != rb.get(k):
            import friendly
            out.append(f"Ammo: {friendly.who(k[0])} · {friendly.ammo(k[1])} {ra.get(k, 'none')} → {rb.get(k, 'removed')}")
    pa = {v['payload']: v['plate'] for v in _safe(lambda: vehicles.vehicles(before), []) if v['payload']}
    pb = {v['payload']: v['plate'] for v in _safe(lambda: vehicles.vehicles(after), []) if v['payload']}
    for k in sorted(pa.keys() | pb.keys()):
        if pa.get(k) != pb.get(k):
            out.append(f'Plate {k}: "{(pa.get(k) or "—").rstrip()}" → "{(pb.get(k) or "—").rstrip()}"')
    ca, cb = _safe(lambda: world.coords(before)), _safe(lambda: world.coords(after))
    if ca != cb: out.append(f'Position: {ca} → {cb}')
    ta, tb = _safe(lambda: world.clock(before)), _safe(lambda: world.clock(after))
    if ta != tb: out.append(f'Clock: {ta} → {tb}')
    old_condition = {(r.character, r.key): r.value for r in character_condition.rows(before)}
    for row in character_condition.rows(after):
        key = (row.character, row.key)
        if key in old_condition and old_condition[key] != row.value:
            out.append(f'{row.character} · {row.label}: {old_condition[key]:g} → {row.value:g}')
    out.extend(outfit_changes(before, after))
    if (challenges.BLOCK in before.entries and challenges.BLOCK in after.entries
            and before.block_bytes(challenges.BLOCK) != after.block_bytes(challenges.BLOCK)):
        old_flags = {key: done for group,key,done,_ in _safe(lambda: challenges.trackers(before), [])
                     if group == 'Achievements'}
        for group,key,done,_ in _safe(lambda: challenges.trackers(after), []):
            if group == 'Achievements' and key in old_flags and old_flags[key] != done:
                out.append(f"Story achievement {key:08X}: {'complete' if done else 'incomplete'}")
    sa, sb = _safe(lambda: stats.rows(before), []), _safe(lambda: stats.rows(after), [])
    if sa and sb and len(sa) == len(sb):
        diff = [(x, y) for x, y in zip(sa, sb) if x['value'] != y['value']]
        known = [f"stat {y['id']}/char {y['character']} {x['value']:,} → {y['value']:,}" for x, y in diff if y['label']]
        if diff: out.append(f'Statistics: {len(diff)} value(s) changed' + (': ' + '; '.join(known[:12]) if known else '') + (' …' if len(known) > 12 else ''))
    if inventory:
        ia = {(r.owner, r.uid): r for r in _safe(lambda: list(records(before.block(BLOCK))), [])}
        ib = {(r.owner, r.uid): r for r in _safe(lambda: list(records(after.block(BLOCK))), [])}
        added = [ib[k] for k in ib.keys() - ia.keys()]; removed = [ia[k] for k in ia.keys() - ib.keys()]
        changed = [(ia[k], ib[k]) for k in ia.keys() & ib.keys()
                   if (ia[k].item, ia[k].secondary, ia[k].quantity) != (ib[k].item, ib[k].secondary, ib[k].quantity)]
        for title, rows in (('added', added), ('removed', removed)):
            if rows:
                c = Counter((section_label(r.section), hash_label(r.item)) for r in rows)
                out.append(f'Inventory {title} ({len(rows)}): ' + '; '.join(f'{sec} {item} x{n}' for (sec, item), n in sorted(c.items())))
        for x, y in changed[:40]:
            out.append(f'Inventory changed: {section_label(x.section)} {hash_label(x.item)} qty {x.quantity:,} → {y.quantity:,}'
                       + ('' if x.secondary == y.secondary else f' slot {hash_label(x.secondary)} → {hash_label(y.secondary)}'))
        if len(changed) > 40: out.append(f'… {len(changed) - 40} more changed inventory records')
        differing = [h for h in before.entries if h in after.entries and before.block(h) != after.block(h)]
        out.append(f'Blocks that differ: {len(differing)} of {len(before.entries)}')
    return out or ['No differences found.']


def purchases(before, after):
    """Inventory records present in `after` but not `before`, oldest first, grouped into events.

    Record identifiers grow as the game creates records (observed on the samples: every record added between two
    saves has a higher identifier than any older record), and one action such as buying a weapon creates a run of
    consecutive identifiers (weapon, kit, attachments). Each event is one such run. Returns a list of events; each
    event is a list of dicts with id, group, section, item, name, text, slot, parent and quantity."""
    from names import name as id_name, text as game_text
    old = {(r.owner, r.uid) for r in records(before.block(BLOCK))}
    rows = list(records(after.block(BLOCK)))
    obj = after.block(BLOCK); groups = obj['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
    by_uid = {(r.group, r.uid): r for r in rows}
    added = sorted((r for r in rows if (r.owner, r.uid) not in old), key=lambda r: r.uid & 0xffffffff)
    events, last = [], None
    for r in added:
        parents = money._data(groups[r.group][money.PARENTS])
        p = by_uid.get((r.group, parents[r.container])) if 0 <= r.container < len(parents) else None
        row = {'id': r.uid & 0xffffffff, 'group': r.group, 'section': section_label(r.section), 'item': f'{r.item & 0xffffffff:08X}',
               'name': id_name(r.item) or '', 'text': game_text(r.item, ''), 'slot': hash_label(r.secondary),
               'parent': (game_text(p.item) or hash_label(p.item)) if p else '', 'quantity': r.quantity}
        if last is None or row['id'] != last + 1: events.append([])
        events[-1].append(row); last = row['id']
    return events


def purchases_text(events):
    """Readable lines for purchases(): one heading per event, one line per record."""
    if not events: return ['No new inventory records.']
    out = [f'{sum(map(len, events))} new records in {len(events)} events, oldest first. One event is usually one action (a purchase, a pickup).']
    for i, ev in enumerate(events, 1):
        out.append(f'Event {i}')
        for r in ev:
            shown = r['text'] or r['name'] or '(unnamed)'
            out.append(f"  {r['item']}  {shown}  [{r['section']}, slot {r['slot']}, in {r['parent'] or '-'}] x{r['quantity']}")
    return out


def chives_lines(source, name, save):
    """v0.56: compare the console copy kept in the slot's chives.dat with this snapshot's original data."""
    import io, zipfile
    from pathlib import PurePosixPath
    from workspace import check_chives_json, story_companion
    import asav
    lines = []
    if save.source_format == 'slayer1':
        from jsav import unpack_story_wrapper
        slot, _ = unpack_story_wrapper(save.container)
        return [f'Verified SLAYER1 story wrapper for {slot}. Saving rebuilds the ASAV payload and wrapper length.']
    if save.source_format == 'asav':
        size = asav.size_mismatch(save.container, name)
        if size:
            lines.append(f'Manual ASAV has {size[0]:,} bytes but declares {size[1]:,}. Rebuilding trims it to the declared end.')
        if not source or not zipfile.is_zipfile(io.BytesIO(source)):
            return lines + ['Verified game-level ASAV. Saving rebuilds the wrapper and verifies its integrity tag.']
    if not source or not zipfile.is_zipfile(io.BytesIO(source)):
        return []
    path = PurePosixPath(name)
    with zipfile.ZipFile(io.BytesIO(source)) as archive:
        try:
            check_chives_json(archive, path)
        except ValueError as exc:
            lines.append(str(exc))
        try:
            member = story_companion(archive, path, 'chives.dat')
            if member is None:
                return lines
        except ValueError as exc:
            return lines + [str(exc)]
        wrapper = archive.read(member)
        try:
            from jsav import unpack_story_wrapper
            slot_name, console = unpack_story_wrapper(wrapper)
            if slot_name.casefold() != path.name.casefold():
                return lines + [f'{path.name}: chives.dat is misconfigured (belongs to {slot_name}).']
            if save.source_format == 'asav' and console != save.container:
                return lines + [f'{path.name}: chives.dat is misconfigured (differs from the source ASAV).']
            bad = asav.size_mismatch(console, slot_name)
        except ValueError as exc:
            return lines + [f'{path.name}: chives.dat is misconfigured ({exc}).']
        result = asav.chives_check(wrapper, save.raw)
    if bad:
        lines.append(f'{path.name}: chives.dat is misconfigured (manual ASAV is {bad[0]:,} bytes but declares {bad[1]:,}).')
    if result == 'match':
        return lines + ['chives.dat: the console copy matches this snapshot as opened (unchanged since it was dumped).']
    if result == 'differs':
        return lines + ['chives.dat: the console copy differs from this snapshot as opened. The JSAV was edited after the '
                'dump; chives.dat still holds the earlier save.']
    return lines + [f'{path.name}: chives.dat is misconfigured ({result}).']


def validation_report(saves, labels=None, source=None):
    """Report on each staged build without writing to the source."""
    from mapping import audit, compare as compare_inventory
    from validation import validate_export

    labels = labels or {}
    lines = []
    for name, save in saves.items():
        lines.extend((name, '-' * len(name)))
        try:
            lines.extend(chives_lines(source, name, save))
        except Exception as exc:
            lines.append(f'chives.dat check unavailable: {exc}')
        try:
            rebuilt = Save(validate_export(save))
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            lines.extend((f'Export validation failed: {exc}', ''))
            continue
        lines.append('JSAV rebuilt and reopened successfully.')
        lines.extend(changes(save, labels))
        if BLOCK in rebuilt.entries:
            try:
                report = audit(rebuilt)
                for group in report['groups']:
                    owner = money.LIKELY_CHARACTER.get(group['group'] + 1)
                    if owner:
                        free = 4095 - group['rows']
                        lines.append(f'{owner}: {group["rows"]:,} inventory records, {free:,} below the reported 4,095 limit.')
                if BLOCK in save.edits:
                    diff = compare_inventory(Save(save.raw), rebuilt)
                    lines.append(f'Inventory records: {len(diff["only_second"])} added, '
                                 f'{len(diff["only_first"])} removed, {len(diff["changed"])} changed.')
                    for record in diff['only_second']:
                        lines.append(f'  Added {record["item"]}, record {record["uid"]}, quantity {record["quantity"]}.')
                    for record in diff['only_first']:
                        lines.append(f'  Removed {record["item"]}, record {record["uid"]}.')
                    for pair in diff['changed']:
                        old, new = pair['before'], pair['after']
                        fields = ', '.join(f'{key}: {old[key]} → {new[key]}'
                                           for key in new if old[key] != new[key])
                        lines.append(f'  Record {new["uid"]}: {fields}')
            except (ValueError, TypeError, KeyError, IndexError) as exc:
                lines.append(f'Inventory audit unavailable: {exc}')
        try:
            capacities = character_condition._capacity_entries(rebuilt, stats.all_rows(rebuilt))
            disagreed = [f'{owner} {key.replace("_", " ")}'
                         for (owner, key), (copies, _) in capacities.items() if len(set(copies)) != 1]
            if disagreed:
                lines.append('Capacity copies disagree: ' + ', '.join(disagreed))
            elif capacities:
                lines.append('All recognized capacity copies agree.')
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            lines.append(f'Capacity comparison unavailable: {exc}')
        lines.append('')
    return '\n'.join(lines)
