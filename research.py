"""Evidence-based inventory tools; no new records or platform encryption."""
import csv, io, zipfile, copy, shutil
from pathlib import Path, PurePosixPath, PureWindowsPath
from collections import defaultdict
from jsav import joaat
from inventory import BLOCK, groups, records
# Observed full quantities (not proven game caps). v0.19 adds ammo_revolver (100 observed full) and
# ammo_mg (name resolved; no observed cap, so edits are limited to the current quantity).
AMMO={joaat('ammo_'+n):('ammo_'+n,cap) for n,cap in [('pistol',100),('rifle',300),('smg',300),('shotgun',100),('sniper',80),('revolver',100),('mg',0)]}
# v0.33: the game's item definitions give the cap of every ammunition type in slotid_ammo. They confirm all six
# observed caps above, give ammo_mg 200, and add 17 types (grenades, Molotov, RPG, launchers, flares, non-lethal...).
try:
    from item_data import AMMO as _GAME_AMMO
    for _h,_n,_cap in _GAME_AMMO: AMMO[_h]=(AMMO[_h][0] if _h in AMMO else _n,_cap)
except ImportError: pass
def ammo_key(name):
    """CLI key of an ammunition name: 'ammo_pistol' -> 'pistol', 'Frag Grenade' -> 'frag_grenade'."""
    return name.lower().removeprefix('ammo_').replace(' ','_').replace('-','_')
BOXES={0x26457c8e:15000,0x33894998:44793,0xcfefdcf1:5000,0xb84a2da6:95000,0xa61b8949:20000,0xed7f9a66:20000}
def ammo_rows(save):
    return [r for r in records(save.block(BLOCK)) if r.item&0xffffffff in AMMO and r.section=='$0xfc8f2620' and r.secondary&0xffffffff==0xb0117842]
def set_ammo(save, selected, amount, *, extended=False):
    obj=save.block(BLOCK); cap=AMMO.get(selected.item&0xffffffff,(None,0))[1]
    limit=2**31-1 if extended else max(cap,selected.quantity)
    if type(amount)!=int or not 1<=amount<=limit:raise ValueError(f'Amount must be between 1 and {limit:,}')
    if ammo_rows(save).count(selected)!=1:raise ValueError('Unknown or stale ammunition record')
    groups(obj)[selected.group][selected.section]['$0xe3fead7a']['$data'][selected.index]=amount
    save.stage(BLOCK,obj)
def set_all_ammo(save, amount):
    """Set existing compatible ammo records in one inventory write."""
    if type(amount) is not int or not 1 <= amount <= 2**31 - 1:
        raise ValueError('Ammo must fit a positive signed 32-bit integer')
    rows = [row for row in ammo_rows(save) if row.quantity != amount]
    if not rows:
        return
    obj = save.block(BLOCK)
    inventory = groups(obj)
    for row in rows:
        inventory[row.group][row.section]['$0xe3fead7a']['$data'][row.index] = amount
    save.stage(BLOCK, obj)


def refill(save):
    old=save.edits.copy()
    try:
        for r in ammo_rows(save):set_ammo(save,r,max(r.quantity,AMMO[r.item&0xffffffff][1]))
    except Exception:save.edits=old;raise

def parent(save,r):
    obj=save.block(BLOCK); ids=groups(obj)[r.group]['$0xd558e4da']['$data']
    if not 0<=r.container<len(ids):return None
    found=[x for x in records(obj) if x.group==r.group and x.uid==ids[r.container]]
    return found[0] if len(found)==1 else None

def catalog(save, names):
    lookup=defaultdict(set)
    for name in names:
        name=name.strip()
        if name:lookup[joaat(name)].add(name)
    out=io.StringIO();w=csv.writer(out);w.writerow(['owner','section','record_id','item_hash','quantity','candidate_names'])
    for r in records(save.block(BLOCK)):
        w.writerow([f'{r.owner&0xffffffff:08X}',r.section,r.uid,f'{r.item&0xffffffff:08X}',r.quantity,' | '.join(sorted(lookup[r.item&0xffffffff]))])
    return out.getvalue()

def _package_replacements(archive, saves, *, native_asav=False):
    from validation import validate_export
    names = archive.namelist()
    if len(names) != len(set(names)): raise ValueError('Duplicate ZIP member names')
    if not set(saves) <= set(names): raise ValueError('Source mismatch')
    from workspace import story_replacements
    replacements = {}
    for name, save in saves.items():
        from jsav import source_bytes
        if archive.read(name) != source_bytes(save): raise ValueError('Source changed since opening')
        if save.edits or native_asav:
            updated = story_replacements(archive, name, save, validate_export(save), native_asav=native_asav)
            if replacements.keys() & updated.keys():
                raise ValueError('Multiple edited snapshots share the same output member.')
            replacements.update(updated)
    return replacements


def export_package(source,dest,saves, *, native_asav=False):
    """Copy all members and update edited story files and their ASAV companions."""
    from storage import zip_source
    src=zip_source(source,dest);dest=Path(dest)
    with zipfile.ZipFile(src()) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        replacements=_package_replacements(z,saves,native_asav=native_asav)
        from storage import atomic_output
        with atomic_output(dest) as tmp:
            with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as out:
                out.comment=z.comment
                for i in infos:
                    info=copy.copy(i)
                    out.writestr(info,replacements.get(i.filename,z.read(i)))
                    info.external_attr=i.external_attr
            with zipfile.ZipFile(tmp) as check:
                if check.namelist()!=names or check.testzip():raise ValueError('Package validation failed')
                for n in names:
                    if check.read(n)!=replacements.get(n,z.read(n)):raise ValueError('Member mismatch')


def export_folder(source, dest, saves, *, native_asav=False):
    """Write a new extracted save tree with validated edits and all companion files."""
    from storage import zip_source, file_digest, digest
    dest = Path(dest)
    with zipfile.ZipFile(zip_source(source, dest)()) as archive:
        replacements = _package_replacements(archive, saves, native_asav=native_asav)
        members = {}
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if path.is_absolute() or not path.parts or '..' in path.parts or chr(92) in info.filename or ':' in info.filename:
                raise ValueError(f'Unsafe archive member: {info.filename}')
            if any(PureWindowsPath(part).is_reserved() or part.endswith((' ', '.')) for part in path.parts):
                raise ValueError(f'Unsupported folder path: {info.filename}')
            key = path.as_posix().casefold()
            if key in members:
                raise ValueError(f'Duplicate output path: {info.filename}')
            members[key] = (path, info)
        dest.mkdir()
        try:
            for path, info in members.values():
                target = dest.joinpath(*path.parts)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                data = replacements[info.filename] if info.filename in replacements else archive.read(info)
                with target.open('xb') as out:
                    out.write(data)
                if file_digest(target) != digest(data):
                    raise OSError(f'Folder export verification failed: {path}')
        except BaseException:
            shutil.rmtree(dest)
            raise
