"""Game data browser (v0.38): every generated data table the editor uses (vehicles, peds, weapons, items, unlocks,
collectibles, statistics names...), as plain rows, plus export to SQLite + CSV and a usage map (which editor module
reads which table). The tables are the same objects the features use, so the browser shows exactly what they use."""
import csv, importlib, os, re, sqlite3

MODULES = (('catalog_data', 'Catalog'), ('challenge_data', 'Challenges'), ('collectible_data', 'Collectibles'),
           ('item_data', 'Items'), ('map_data', 'Map'), ('money_data', 'Money'), ('ped_data', 'Peds'),
           ('stat_names_data', 'Statistics'), ('vehicle_parts_data', 'Vehicle parts'), ('weapon_add_data', 'Weapons'),
           ('weapon_parts_data', 'Weapon parts'), ('vehicle_models_data', 'Vehicle models'), ('vehicle_models_extra_data', 'More vehicle models'),
           ('clothing_data', 'Clothing'), ('names', 'Names'),
           ('hashdb_structure_data', 'Save hashes'))
HERE = os.path.dirname(os.path.abspath(__file__))


def cell(v):
    if isinstance(v, bool): return 'yes' if v else 'no'
    if isinstance(v, int): return f'{v & 0xffffffff:08X}' if v > 0xffff or v < 0 else str(v)
    if isinstance(v, (tuple, list, frozenset, set)): return '; '.join(cell(x) for x in v)
    return '' if v is None else str(v)


def _rows(obj):
    if isinstance(obj, dict):
        items = list(obj.items()); width = max((len(v) for _, v in items if isinstance(v, tuple)), default=0)
        if width and all(isinstance(v, tuple) for _, v in items):
            return ['Key'] + [f'Value {i + 1}' for i in range(width)], [[cell(k)] + [cell(x) for x in v] + [''] * (width - len(v)) for k, v in items]
        return ['Key', 'Value'], [[cell(k), cell(v)] for k, v in items]
    if isinstance(obj, (tuple, list, frozenset, set)):
        items = list(obj); width = max((len(v) for v in items if isinstance(v, tuple)), default=0)
        if width and all(isinstance(v, tuple) for v in items):
            return [f'Value {i + 1}' for i in range(width)], [[cell(x) for x in v] + [''] * (width - len(v)) for v in items]
        return ['Value'], [[cell(v)] for v in items]
    return None, None


def _limits(pairs):
    """((slot, limit), ...) -> 'slot = limit; ...' with limits as plain numbers (-1 = no limit)."""
    return '; '.join(f'{s & 0xffffffff:08X} = {"no limit" if c == -1 else f"{c:,}"}' for s, c in pairs)


# Column names for the main tables; tables with amounts get custom rows so numbers are not shown as hex ids.
SPEC = {
    ('catalog_data', 'MISSION_TITLES'): ['Id', 'Title'], ('catalog_data', 'COLLECTIONS'): ['Collection', 'Members'],
    ('catalog_data', 'UNLOCKS'): ['Unlock'], ('catalog_data', 'GARAGES'): ['Garage'],
    ('catalog_data', 'VEHICLE_MODELS'): ['Id', 'Name', 'Class'],
    ('vehicle_models_data', 'ALL_VEHICLE_MODELS'): ['Id', 'Name', 'Class', 'Collection id'],
    ('vehicle_models_extra_data', 'EXTRA_VEHICLE_MODELS'): ['Id', 'Name', 'Class', 'Internal name'],
    ('challenge_data', 'CHALLENGES'): ['Id', 'Internal name', 'Group', 'Title', 'Description'],
    ('challenge_data', 'GROUPS'): ['Id', 'Group'],
    ('collectible_data', 'COLLECTIBLES'): ['Id', 'Name', 'Category', 'Kind', 'Position'],
    ('ped_data', 'PEDS'): ['Id', 'Name', 'Group', 'Internal name'], ('ped_data', 'PERSONALITIES'): ['Id', 'Name', 'Group', 'Internal name'],
    ('weapon_add_data', 'WEAPONS'): ['Id', 'Name', 'Type', 'Container', 'Template', 'Parts'],
    ('weapon_parts_data', 'PARTS'): ['Part', 'Category', 'Name'], ('weapon_parts_data', 'CATEGORIES'): ['Id', 'Category'],
    ('vehicle_parts_data', 'KITS'): ['Mod type', 'Parts (game order)'], ('vehicle_parts_data', 'MOD_TYPES'): ['Id', 'Mod type'],
    ('map_data', 'REGIONS'): ['Id', 'Region'], ('map_data', 'AREAS'): ['Area'],
    ('stat_names_data', 'NAMES'): ['Id', 'Name'], ('stat_names_data', 'TEXT'): ['Internal name', 'English name'],
    ('hashdb_structure_data', 'SAVE_SECTIONS'): ['Hash', 'Section name'],
    ('hashdb_structure_data', 'SAVE_KEYS'): ['Hash', 'Field name'],
    ('hashdb_structure_data', 'SAVE_SLOTS'): ['Hash', 'Inventory slot name'],
    ('hashdb_structure_data', 'ROBBERY_LOCATIONS'): ['Hash', 'Location type', 'Location name'],
}
CUSTOM = {   # (module, NAME) -> (columns, row function over the raw table)
    **{('hashdb_structure_data', name): (['Hash', 'Name'],
        lambda table: [[f'{h:08X}', label] for h, label in table.items()])
        for name in ('SAVE_SECTIONS', 'SAVE_KEYS', 'SAVE_SLOTS')},
    ('item_data', 'LIMITS'): (['Item', 'Slots and stack limits'], lambda t: [[cell(k), _limits(v)] for k, v in t.items()]),
    ('item_data', 'POCKET'): (['Id', 'Name', 'Stack limit'], lambda t: [[cell(a), b, f'{c:,}'] for a, b, c in t]),
    ('item_data', 'TOOLS'): (['Id', 'Name', 'Stack limit'], lambda t: [[cell(a), b, f'{c:,}'] for a, b, c in t]),
    ('item_data', 'STORAGE'): (['Id', 'Name', 'Stack limit'], lambda t: [[cell(a), b, f'{c:,}'] for a, b, c in t]),
    ('money_data', 'BOXES'): (['Money box', 'Cash slot = limit'], lambda t: [[cell(k), _limits(v)] for k, v in t.items()]),
    ('money_data', 'CASH_SLOTS'): (['Cash slot', 'Limit'], lambda t: [[cell(k), 'no limit' if v == -1 else f'{v:,}'] for k, v in t.items()]),
}


def tables():
    """[(table id, label, module, name, columns, rows)] for every non-empty upper-case table."""
    out = []
    for m, label in MODULES:
        mod = importlib.import_module(m)
        for name in sorted(n for n in dir(mod) if n.isupper() and not n.startswith('_')):
            raw = getattr(mod, name)
            try: cols, rows = CUSTOM[(m, name)][0], CUSTOM[(m, name)][1](raw)
            except (KeyError, TypeError, ValueError): cols, rows = _rows(raw)
            if not cols or not rows: continue
            names = SPEC.get((m, name))
            if names and len(names) >= len(cols): cols = names[:len(cols)]
            elif names: cols = names + cols[len(names):]
            out.append((f'{m.replace("_data", "")}_{name}'.lower(), f'{label} · {name.replace("_", " ").title()}', m, name, cols, rows))
    return out


def usage():
    """{(module, NAME): [editor modules that read it]} from the editor's own source files.
    v0.65: each source is indexed once (module.NAME references, from-imports, import aliases) instead of running a
    regex per table per file (2.4 s -> about 0.1 s)."""
    refs, froms, aliases = {}, {}, {}
    for f in os.listdir(HERE):
        if not f.endswith('.py') or f.startswith('test_') or f == 'gamedb.py':
            continue
        with open(os.path.join(HERE, f), encoding='utf-8', errors='replace') as fh: text = fh.read()
        s = f[:-3]
        refs[s] = set(re.findall(r'\b(\w+)\.([A-Z][A-Z0-9_]*)\b', text))
        froms[s] = {}
        for mod, names_ in re.findall(r'from (\w+) import ([^\n]*)', text):
            froms[s].setdefault(mod, set()).update(re.findall(r'\w+', names_))
        aliases[s] = {}
        for mod, alias in re.findall(r'import (\w+) as (\w+)', text):
            aliases[s].setdefault(mod, set()).add(alias)
    out = {}
    for m, _ in MODULES:
        mod = importlib.import_module(m)
        for name in (n for n in dir(mod) if n.isupper() and not n.startswith('_')):
            users = sorted(s for s in refs if s != m and (
                (m, name) in refs[s] or name in froms[s].get(m, ())
                or any((alias, name) in refs[s] for alias in aliases[s].get(m, ()))))
            # names.py tables are read through names.* helper functions inside names.py itself
            if not users and m == 'names': users = ['name lookups (names.display / text / section, used on every page)']
            out[(m, name)] = users
    return out


def export(folder):
    """Write <folder>/vice_data.sqlite, <folder>/csv/<table>.csv and <folder>/README.txt. Returns (tables, rows)."""
    os.makedirs(os.path.join(folder, 'csv'), exist_ok=True)
    db_path = os.path.join(folder, 'vice_data.sqlite')
    if os.path.exists(db_path): os.remove(db_path)
    db = sqlite3.connect(db_path); total = 0; index = []
    try:
        for tid, label, m, name, cols, rows in tables():
            db.execute(f'CREATE TABLE "{tid}" ({", ".join(f"{c!r} TEXT" for c in cols)})')
            db.executemany(f'INSERT INTO "{tid}" VALUES ({",".join("?" * len(cols))})', rows)
            with open(os.path.join(folder, 'csv', tid + '.csv'), 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.writer(f); w.writerow(cols); w.writerows(rows)
            index.append((tid, label, len(rows))); total += len(rows)
        db.commit()
    finally: db.close()
    with open(os.path.join(folder, 'README.txt'), 'w', encoding='utf-8') as f:
        f.write('Vice Save Editor game data tables (ids are hex, as the editor shows them).\n'
                'vice_data.sqlite: open with "DB Browser for SQLite" (free). csv\\: one file per table, opens in Excel.\n\n')
        for tid, label, n in index: f.write(f'{tid:40s} {n:7,} rows   {label}\n')
    return len(index), total
