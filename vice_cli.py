"""Vice Save Editor command line. Offline; never modifies the input; outputs are new files only.

Examples
  python vice_cli.py info save.zip
  python vice_cli.py money save.zip --slot sdimg_SAVEDATASARC0000/SARC0000 --checking 85000 --wallet 1=20000 --out edited.zip
  python vice_cli.py money save.zip --savings 2000000 --allow-boxes --workspace SARC0000_edited.zip
  python vice_cli.py ammo save.zip --refill --out edited.jsav
  python vice_cli.py ammo save.zip --slot SARC0000 --add 0:sniper=max --out edited.jsav
  python vice_cli.py fillup save.zip --slot SARC0000 --workspace SARC0000_edited.zip
  python vice_cli.py fillup save.zip --slot all --workspace edited_slots/     (one workspace per slot)
  python vice_cli.py stats save.zip --id 262 --id 274
  python vice_cli.py diff before.zip after.zip --slot SARC0000
  python vice_cli.py vehicles save.zip --slot SARC0000 --plate BE7F0412="VICE 26" --out edited.jsav
  python vice_cli.py vehicles save.zip --slot SARC0000 --mods        (then --mod G:V:R=PART --out edited.jsav)
  python vice_cli.py items save.zip --slot SARC0000 --kind tool --give Lockpick --give "Bolt Cutters" --out edited.jsav
  python vice_cli.py weapons save.zip --slot SARC0000 --add "Kozlov Hind" --out edited.jsav   (experimental)
  python vice_cli.py weapons save.zip --slot SARC0000 --choices 1:-3304902713632090169   (then --set 1:...=PART --out edited.jsav)

Output by extension: .zip with --out writes the full decrypted archive (ZIP or folder input);
--workspace writes the single-slot re-encryption folder ZIP; anything else writes a loose JSAV.
"""
import argparse, json, sys, zipfile
from pathlib import Path
from jsav import load
from inventory import BLOCK
from validation import validate_export, write_new_file
from storage import folder_zip
import money, research, workspace, world
from mapping import active_character


def pick_slot(saves, slot):
    if slot:
        if slot in saves:
            return slot
        matches = [n for n in saves if Path(n).name == slot or Path(n).parent.name == slot or n.split('/')[0] == slot]
        if len(matches) != 1: raise SystemExit(f'Slot {slot!r} not found. Available: {", ".join(saves)}')
        return matches[0]
    if len(saves) == 1: return next(iter(saves))
    raise SystemExit('Archive has several snapshots; choose one with --slot: ' + ', '.join(saves))


def cmd_info(args):
    saves = load(args.save)
    out = {}
    for name, s in saves.items():
        entry = {'bytes': len(s.raw), 'blocks': len(s.entries), 'read_only_blocks': [f'{h:08X}' for h in s.readonly]}
        for key, fn in (('active_character', lambda: active_character(s)), ('position', lambda: world.coords(s)),
                        ('clock', lambda: str(world.clock(s))), ('saved_at', lambda: str(world.saved_at(s))), ('time_played_ms', lambda: __import__('stats').time_played(s)), ('money', lambda: money.summary(s)),
                        ('ammo', lambda: [{'group': r.group, 'type': research.AMMO[r.item & 0xffffffff][0], 'quantity': r.quantity} for r in research.ammo_rows(s)])):
            try: entry[key] = fn()
            except Exception as exc: entry[key] = f'unavailable: {exc}'
        out[name] = entry
    if args.json: print(json.dumps(out, indent=2)); return
    for name, e in out.items():
        print(f'== {name}  ({e["bytes"]:,} bytes, {e["blocks"]} blocks)')
        print(f'   saved: {e["saved_at"]}   character: {e["active_character"]}   in-game clock: {e["clock"]}   position: {e["position"]}')
        if isinstance(e['money'], list):
            for a in e['money']:
                who = (money.LIKELY_CHARACTER.get(a['character'], f'character {a["character"]}') + '?') if a['kind'] == 'wallet' else 'shared'
                print(f'   {a["kind"]:<9} {who:<12} {a["total"]:>12,}  capacity {a["capacity"]:>12,}  max with boxes {a["max_with_boxes"]:>12,}' + (f'   {"note" if a.get("stacked") else "READ-ONLY"}: {a["note"]}' if a.get('note') else ''))
        if isinstance(e['ammo'], list):
            print('   ammo: ' + ', '.join(f'g{a["group"]} {a["type"][5:]} {a["quantity"]}' for a in e['ammo']))


def write_outputs(args, saves, name):
    s = saves[name]
    if not s.edits: raise SystemExit('Nothing changed; no output written.')
    from review import changes
    print('Summary:'); [print('  ' + line) for line in changes(s)]
    data = validate_export(s)
    source = folder_zip(args.save) if Path(args.save).is_dir() else args.save
    written = []
    if args.workspace:
        if isinstance(source, str) and not zipfile.is_zipfile(source): raise SystemExit('--workspace needs a decrypted ZIP or save folder')
        info = workspace.export_workspace(source, args.workspace, name, s, data)
        written.append(f'{args.workspace} (slot folder {info["folder"]}, {info["members"]} files)')
    if args.out:
        if args.out.lower().endswith('.zip'):
            if isinstance(source, str) and not zipfile.is_zipfile(source): raise SystemExit('ZIP output needs a ZIP or save folder input')
            research.export_package(source, args.out, saves)
        else:
            write_new_file(args.out, data)
        written.append(args.out)
    if args.out_folder:
        if isinstance(source, str) and not zipfile.is_zipfile(source): raise SystemExit('--out-folder needs a decrypted ZIP or save folder')
        research.export_folder(source, args.out_folder, saves)
        written.append(args.out_folder)
    if not written: raise SystemExit('Choose --out, --out-folder and/or --workspace.')
    for w in written: print('wrote', w)


def write_all(args, saves):
    """--slot all: every edited snapshot -> full ZIP (--out x.zip) and/or one workspace per slot (--workspace DIR)."""
    edited = {n: v for n, v in saves.items() if v.edits}
    if not edited: raise SystemExit('Nothing changed; no output written.')
    from review import changes
    for n, v in edited.items():
        print(f'Summary for {n}:'); [print('  ' + line) for line in changes(v)]
    if args.dry_run: print('dry run: nothing written'); return
    source = folder_zip(args.save) if Path(args.save).is_dir() else args.save
    if isinstance(source, str) and not zipfile.is_zipfile(source): raise SystemExit('--slot all needs a decrypted ZIP or save folder')
    if not (args.out or args.out_folder or args.workspace):
        raise SystemExit('Choose --out FILE.zip, --out-folder FOLDER and/or --workspace FOLDER')
    if args.out and not args.out.lower().endswith('.zip'):
        raise SystemExit('With --slot all, --out must be a .zip')
    if args.workspace:
        folder = Path(args.workspace)
        if folder.suffix.lower() == '.zip': raise SystemExit('With --slot all, --workspace is a folder (one ZIP per edited slot)')
        folder.mkdir(parents=True, exist_ok=True)
        targets = workspace.workspace_targets(folder, edited)
        for name, _ in workspace.export_workspaces(source, targets, edited):
            print('wrote', targets[name])
    if args.out:
        research.export_package(source, args.out, saves)
        print('wrote', args.out)
    if args.out_folder:
        research.export_folder(source, args.out_folder, saves)
        print('wrote', args.out_folder)


def for_each_slot(args, fn):
    """Run fn(save) on the chosen snapshot, or on every snapshot with --slot all."""
    saves = load(args.save)
    if (args.slot or '').lower() == 'all':
        for n, v in saves.items():
            try:
                for line in fn(v) or []: print(f'[{Path(n).name}] {line}')
            except (ValueError, SystemExit) as exc:
                v.edits.clear(); print(f'[{Path(n).name}] skipped: {exc}')
        return write_all(args, saves)
    name = pick_slot(saves, args.slot)
    for line in fn(saves[name]) or []: print(line)
    if args.dry_run: print('dry run: nothing written'); return
    write_outputs(args, saves, name)


def cmd_money(args):
    for_each_slot(args, lambda s: money_edits(args, s))


def money_edits(args, s):
    accounts = money.scan(s.block(BLOCK))
    wallets = {a.character: a for a in accounts if a.kind == 'wallet'}
    jobs = []
    bank = {a.kind: a for a in accounts if a.kind != 'wallet'}
    for kind in ('checking', 'savings'):
        value = getattr(args, kind)
        if value is None: continue
        if kind not in bank: raise SystemExit(f'No {kind} account with money in this snapshot')
        jobs.append((bank[kind], value))
    for spec in args.wallet or []:
        try: char, value = spec.split('=', 1); char, value = int(char), value
        except ValueError: raise SystemExit('--wallet expects CHARACTER=AMOUNT, e.g. 1=20000')
        if char not in wallets: raise SystemExit(f'No wallet for character {char}; available: {sorted(wallets)}')
        jobs.append((wallets[char], value))
    if not jobs: raise SystemExit('Nothing to change: use --checking, --savings and/or --wallet')
    log = []
    for account, value in jobs:
        big = args.big_bank and account.kind == 'checking'
        target = account.maximum(args.allow_boxes or big, big) if str(value).lower() == 'max' else int(str(value).replace(',', '').replace('_', ''))
        log += money.set_balance(s, account.group, account.kind, target, args.allow_boxes, not args.no_sync, big)
    return log


def cmd_ammo(args):
    saves = load(args.save); name = pick_slot(saves, args.slot); s = saves[name]
    if args.refill: research.refill(s); print('refilled existing ammunition to observed full quantities')
    for spec in args.set or []:
        try: key, value = spec.split('=', 1); group, kind = key.split(':', 1); group, value = int(group), int(value)
        except ValueError: raise SystemExit('--set expects GROUP:TYPE=AMOUNT, e.g. 0:pistol=100')
        rows = [r for r in research.ammo_rows(s) if r.group == group and research.ammo_key(research.AMMO[r.item & 0xffffffff][0]) == research.ammo_key(kind)]
        if len(rows) != 1: raise SystemExit(f'No single {kind} ammunition record in group {group}')
        research.set_ammo(s, rows[0], value); print(f'group {group} {kind}: {rows[0].quantity} -> {value}')
    if getattr(args, 'add_all', False):
        import ammo as ammo_tools; print(f'added {ammo_tools.add_all(s)} ammunition types')
    for spec in args.add or []:
        import ammo as ammo_tools
        try: key, value = spec.split('=', 1); group, kind = key.split(':', 1); group = int(group)
        except ValueError: raise SystemExit('--add expects GROUP:TYPE=AMOUNT, e.g. 0:sniper=80 (AMOUNT may be max)')
        match = [c for c in ammo_tools.candidates(s) if c[0] == group and research.ammo_key(c[2]) == research.ammo_key(kind)]
        if not match: raise SystemExit(f'Cannot add {kind} to group {group} (already present or no known cap)')
        qty = match[0][3] if value.lower() == 'max' else int(value)
        print(ammo_tools.add(s, group, match[0][1], qty))
    if args.dry_run: print('dry run: nothing written'); return
    write_outputs(args, saves, name)


def cmd_fillup(args):
    import quick
    def fill(s):
        log = quick.apply(s)
        if not log: raise ValueError('already at known limits')
        return log
    for_each_slot(args, fill)


def cmd_diff(args):
    from review import compare
    a, b = load(args.before), load(args.after)
    na, nb = pick_slot(a, args.slot), pick_slot(b, args.slot)
    print(f'{args.before} [{na}]  →  {args.after} [{nb}]')
    for line in compare(a[na], b[nb]): print('  ' + line)


def cmd_purchases(args):
    """Records added between two saves, in creation order; one numbered event per run of consecutive identifiers."""
    from review import purchases
    a, b = load(args.before), load(args.after)
    na, nb = pick_slot(a, args.slot), pick_slot(b, args.slot)
    events = purchases(a[na], b[nb])
    labels = [l.strip() for l in Path(args.labels).read_text(encoding='utf-8').splitlines() if l.strip()] if args.labels else []
    print(f'{args.before} [{na}]  ->  {args.after} [{nb}]: {sum(map(len, events))} new records in {len(events)} events (oldest first)')
    for i, ev in enumerate(events, 1):
        note = f'   <- your list: {labels[i - 1]}' if i <= len(labels) else ''
        print(f'Event {i}{note}')
        for r in ev:
            shown = r['text'] or r['name'] or '(unnamed)'
            print(f"   {r['id']:>10}  g{r['group']} {r['section']:<16} {r['item']}  {shown:<32} slot {r['slot']:<36} in {r['parent'] or '-'}  x{r['quantity']}")
    if labels and len(labels) != len(events):
        print(f'Note: your list has {len(labels)} entries but there are {len(events)} events; check the pairing by hand.')
    if args.csv:
        import csv
        from storage import atomic_output
        with atomic_output(args.csv) as tmp, open(tmp, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['event', 'your_label', 'id', 'group', 'section', 'item', 'name', 'in_game_name', 'slot', 'parent', 'quantity'])
            for i, ev in enumerate(events, 1):
                for r in ev: w.writerow([i, labels[i - 1] if i <= len(labels) else '', r['id'], r['group'], r['section'], r['item'], r['name'], r['text'], r['slot'], r['parent'], r['quantity']])
        print('Wrote', args.csv)


def cmd_stats(args):
    saves = load(args.save); name = pick_slot(saves, args.slot); s = saves[name]
    _, ids, chars, vals = money._stats(s)
    import stats
    for r in stats.rows(s):
        if args.id and r['id'] not in args.id: continue
        print(f"{r['index']:5d}  id {r['id']:6d}  key {r['key']:6d}  character {r['character']}  {r['value']!r:>16}  {r['readable']:<22} {r['label']}")


def cmd_vehicles(args):
    import vehicles
    saves = load(args.save); name = pick_slot(saves, args.slot); s = saves[name]
    for spec in args.plate or []:
        try: rec, text = spec.split('=', 1); rec = int(rec, 16)
        except ValueError: raise SystemExit('--plate expects RECORD=TEXT, e.g. BE7F0412="VICE 26"')
        print(vehicles.set_plate(s, rec, text))
    import vehicle_mods
    for spec in args.mod or []:
        try: key, part = spec.split('=', 1); g, vu, pu = (int(x) for x in key.split(':')); part = int(part, 16)
        except ValueError: raise SystemExit('--mod expects GROUP:VEHICLE:RECORD=PART, as printed by --mods')
        print(f'{spec}: ' + ('changed' if vehicle_mods.set_mod(s, g, vu, pu, part) else 'already fitted'))
    if not args.plate and not args.mod:
        for v in vehicles.vehicles(s):
            print(f"{v['storage']:<36} {v['slot']:<20} model {v['model']} {v.get('model_name') or '':<20} record {v['payload'] or '—':<8}  plate {v['plate'] or '—'}")
            if args.mods:
                for m in vehicle_mods.mods(s, v['group'], v['uid']):
                    print(f"    {m['type']:<18} {m['name']:<26} record {v['group']}:{v['uid']}:{m['uid']}  choices: " + (m['note'] or ', '.join(f'{p:08X} {n}' for p, n in m['options']) or 'none'))
        return
    if args.dry_run: print('dry run: nothing written'); return
    write_outputs(args, saves, name)


def cmd_weapons(args):
    import weapons
    saves = load(args.save); name = pick_slot(saves, args.slot); s = saves[name]
    def part_key(spec):
        try: g, u = spec.split(':', 1); return int(g), int(u)
        except ValueError: raise SystemExit('expected GROUP:RECORD as printed by the list, e.g. 1:-3304902713632090169')
    if args.choices:
        g, u = part_key(args.choices)
        p = next((p for w in weapons.loadouts(s) if w['group'] == g for p in w['parts'] if p['uid'] == u), None)
        if p is None: raise SystemExit('No weapon part with that record; list the weapons first')
        print(f"{p['label']}: {p['name']} (fitted)" + (f" - {p['note']}" if p['note'] else ''))
        for k, n in p['options']: print(f'  {k:08X}  {n}')
        return
    if args.variants or args.unlock_variants:
        import weapon_add
        if args.unlock_variants:
            print(f'unlocked {weapon_add.unlock_variants(s)} variant(s) (experimental)')
            if args.dry_run: print('dry run: nothing written'); return
            write_outputs(args, saves, name); return
        for g, c, uid, w, wn, ks in weapon_add.variants(s):
            print(f"{c:<6} {wn:<28} " + ', '.join(n + (' (unlocked)' if h else '') for _, n, h in ks))
        return
    if args.addable:
        import weapon_add
        for w, n, k, own in weapon_add.catalogue(s):
            print(f"{w:08X}  {n:<30} {k:<7} " + ', '.join(f"{c}: {'owned' if v else '-'}" for c, v in own.items()))
        return
    if args.add or args.add_all:
        import weapon_add
        chars = {n.lower(): g for g, n in weapon_add.characters(s)}
        groups_ = None if args.character in (None, 'both') else [chars[args.character]]
        cat = weapon_add.catalogue(s); by_name = {n.lower(): w for w, n, _, _ in cat}
        ids = [w for w, _, _, own in cat if not all(own.values())] if args.add_all else []
        for a in args.add or []:
            w = by_name.get(a.lower())
            if w is None:
                try: w = int(a, 16)
                except ValueError: raise SystemExit(f'Unknown weapon {a!r}; see --addable')
            ids.append(w)
        print(f'added {weapon_add.add(s, ids, groups_)} weapon(s) (experimental)')
        if args.dry_run: print('dry run: nothing written'); return
        write_outputs(args, saves, name); return
    for spec in args.set or []:
        try: key, part = spec.split('=', 1); part = int(part, 16)
        except ValueError: raise SystemExit('--set expects GROUP:RECORD=PART, e.g. 1:-3304902713632090169=76C78D85')
        g, u = part_key(key)
        print(f'{spec}: ' + ('changed' if weapons.set_part(s, g, u, part) else 'already fitted'))
    if not args.set:
        for w in weapons.loadouts(s):
            print(f"{w['character']:<6} {w['weapon_name']}")
            for p in w['parts']:
                print(f"    {p['label']:<12} {p['name']:<28} record {w['group']}:{p['uid']:<22} choices {len(p['options']) or p['note'] or 'none'}")
        return
    if args.dry_run: print('dry run: nothing written'); return
    write_outputs(args, saves, name)


def cmd_items(args):
    import item_add
    saves = load(args.save); name = pick_slot(saves, args.slot); s = saves[name]
    kind = args.kind
    if not args.give:
        for it, n, lim, own in item_add.catalogue(s, kind):
            if args.carried and not any(own.values()): continue
            print(f'{it:08X}  {n:<36} limit {lim:<4} ' + ', '.join(f'{c}: {q}' for c, q in own.items()))
        return
    chars = {n.lower(): g for g, n in item_add.characters(s)}
    groups_ = None if kind == 'storage' or args.character in (None, 'both') else [chars[args.character]]
    by_name = {n.lower(): (i, lim) for i, n, lim, _ in item_add.catalogue(s, kind)}
    for spec in args.give:
        what, _, amount = spec.rpartition('=') if '=' in spec else (spec, '', '')
        hit = by_name.get(what.lower())
        if hit is None:
            try: hit = next((i, lim) for i, _, lim, _ in item_add.catalogue(s, kind) if i == int(what, 16))
            except (ValueError, StopIteration): raise SystemExit(f'Unknown {kind} item {what!r}; list them without --give')
        q = int(amount) if amount else hit[1]
        a, b = item_add.add(s, kind, hit[0], q, groups_)
        print(f'{what}: {a} added, {b} updated (amount {q}, experimental)')
    if args.dry_run: print('dry run: nothing written'); return
    write_outputs(args, saves, name)


def cmd_map(args):
    import map_reveal
    saves = load(args.save); name = pick_slot(saves, args.slot); s = saves[name]
    a, at, r, rt, regs = map_reveal.status(s)
    print(f'areas {a}/{at}, regions {r}/{rt}; hidden regions: ' + (', '.join(n for n, f in regs if not f) or 'none'))
    if not (args.reveal or args.regions): return
    print(f'uncovered {map_reveal.reveal(s, not args.regions, True)} map entries (experimental)')
    if args.dry_run: print('dry run: nothing written'); return
    write_outputs(args, saves, name)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try: stream.reconfigure(errors='replace')  # Windows code pages cannot print every symbol
        except (AttributeError, ValueError): pass
    p = argparse.ArgumentParser(prog='vice_cli', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    i = sub.add_parser('info', help='summarise every snapshot'); i.add_argument('save'); i.add_argument('--json', action='store_true'); i.set_defaults(fn=cmd_info)
    def outputs(q):
        q.add_argument('save'); q.add_argument('--slot', help='snapshot member, file name, save folder, or "all" (money/fillup)')
        q.add_argument('--out', help='new .jsav or full .zip output'); q.add_argument('--workspace', help='single-slot re-encryption ZIP')
        q.add_argument('--out-folder', help='new decrypted folder with all save data and metadata')
        q.add_argument('--dry-run', action='store_true')
    m = sub.add_parser('money', help='set bank, savings or wallet balances'); outputs(m)
    m.add_argument('--checking'); m.add_argument('--savings'); m.add_argument('--wallet', action='append', metavar='CHARACTER=AMOUNT')
    m.add_argument('--allow-boxes', action='store_true', help='experimental: add 400k/500k/1M capacity boxes')
    m.add_argument('--big-bank', action='store_true', help='experimental: checking up to 999,000,000 in 1,500,000 rows of a DB44180C box')
    m.add_argument('--no-sync', action='store_true', help='do not update statistics and ledger mirrors')
    m.set_defaults(fn=cmd_money)
    a = sub.add_parser('ammo', help='refill or set existing ammunition'); outputs(a)
    a.add_argument('--refill', action='store_true'); a.add_argument('--set', action='append', metavar='GROUP:TYPE=AMOUNT'); a.add_argument('--add', action='append', metavar='GROUP:TYPE=AMOUNT', help='experimental: add a missing ammunition type'); a.add_argument('--add-all', action='store_true', help='experimental: add every missing ammunition type at its cap'); a.set_defaults(fn=cmd_ammo)
    v = sub.add_parser('vehicles', help='list vehicles or change licence plates'); outputs(v)
    v.add_argument('--plate', action='append', metavar='RECORD=TEXT'); v.add_argument('--mods', action='store_true', help='also list modifications and their choices')
    v.add_argument('--mod', action='append', metavar='GROUP:VEHICLE:RECORD=PART', help='experimental: swap a modification'); v.set_defaults(fn=cmd_vehicles)
    wp = sub.add_parser('weapons', help='list weapon parts or swap one (experimental)'); outputs(wp)
    wp.add_argument('--choices', metavar='GROUP:RECORD', help='list the parts that may replace this one')
    wp.add_argument('--set', action='append', metavar='GROUP:RECORD=PART')
    wp.add_argument('--variants', action='store_true', help='list named variants (kits) of owned weapons')
    wp.add_argument('--unlock-variants', action='store_true', help='experimental: unlock every named variant of owned weapons')
    wp.add_argument('--addable', action='store_true', help='list weapons that can be added and who owns them')
    wp.add_argument('--add', action='append', metavar='NAME|ID', help='experimental: add a weapon the way the game does')
    wp.add_argument('--add-all', action='store_true', help='experimental: add every missing weapon')
    wp.add_argument('--character', choices=['both', 'lucia', 'jason'], help='who gets added weapons (default both)'); wp.set_defaults(fn=cmd_weapons)
    it = sub.add_parser('items', help='pocket items and tools: list, or give (experimental)'); outputs(it)
    it.add_argument('--kind', choices=['pocket', 'tool', 'storage'], default='pocket'); it.add_argument('--carried', action='store_true', help='only items someone carries')
    it.add_argument('--give', action='append', metavar='NAME[=AMOUNT]', help='amount defaults to the stack limit')
    it.add_argument('--character', choices=['both', 'lucia', 'jason']); it.set_defaults(fn=cmd_items)
    mp = sub.add_parser('map', help='map exploration: show, or uncover the whole map (experimental)'); outputs(mp)
    mp.add_argument('--reveal', action='store_true', help='uncover every area and region'); mp.add_argument('--regions', action='store_true', help='uncover the regions only')
    mp.set_defaults(fn=cmd_map)
    f = sub.add_parser('fillup', help='wallets, bank (current capacity) and existing ammo to their known limits'); outputs(f); f.set_defaults(fn=cmd_fillup)
    df = sub.add_parser('diff', help='semantic differences between two saves (controlled before/after pairs)')
    df.add_argument('before'); df.add_argument('after'); df.add_argument('--slot'); df.set_defaults(fn=cmd_diff)
    pu = sub.add_parser('purchases', help='records added between two saves, oldest first, grouped per purchase (name clothing etc.)')
    pu.add_argument('before'); pu.add_argument('after'); pu.add_argument('--slot')
    pu.add_argument('--labels', help='text file: what you bought, one per line, in order'); pu.add_argument('--csv', help='also write a CSV (new file)')
    pu.set_defaults(fn=cmd_purchases)
    st = sub.add_parser('stats', help='list statistics table rows'); st.add_argument('save'); st.add_argument('--slot'); st.add_argument('--id', type=int, action='append'); st.set_defaults(fn=cmd_stats)
    args = p.parse_args(argv)
    try: args.fn(args)
    except (ValueError, OSError, zipfile.BadZipFile) as exc: raise SystemExit(f'error: {exc}')


if __name__ == '__main__': main()
