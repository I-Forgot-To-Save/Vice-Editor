"""Save slots and save library (v0.38).

Slots can copy or swap the staged story blocks of existing snapshots, or
export a new decrypted ZIP with an added manual slot. Comparison of the five
manual snapshots in sample (5) found two to four changing JSAV blocks per pair
and no literal slot name in the payload. The slot identifiers appear in the
archive paths, chives.json, the SLAYER1 and embedded ASAV headers, and the
structured SFO save-directory field. Copying into an existing slot preserves
its companion files. New-slot export retargets the observed identifiers while
preserving opaque metadata and still needs a console round trip.

Library: store a snapshot (with its staged edits) as a .jsav file plus a one-line description, list stored ones, and
put one into any slot of the save you have open. Storing is the only action that writes immediately, and only to the
library folder you choose.
"""
import copy
import datetime
import json
import os
import re
import struct
import zipfile
from pathlib import PurePosixPath
from jsav import Save
from validation import validate_export


def _same_layout(a, b):
    return list(a.entries) == list(b.entries)


def copy_into(src, dst):
    """Make snapshot `dst` hold `src`'s current content (staged). Returns the number of blocks that changed."""
    if not _same_layout(src, dst):
        raise ValueError('These two snapshots have different block lists (different game versions?); copying is refused')
    blocks = {h: src.block_bytes(h) for h in src.entries}
    before = dict(dst.edits)
    try:
        for h, data in blocks.items(): dst.stage_raw(h, data)
    except Exception:
        dst.edits.clear(); dst.edits.update(before); raise
    return sum(1 for h in dst.entries if dst.block_bytes(h) != dst.raw[dst.entries[h][1]:dst.entries[h][1] + dst.entries[h][2]])


def copy_many(source, destinations):
    """Stage the source snapshot in every destination, or roll them all back."""
    before = [(save, dict(save.edits)) for save in destinations]
    try:
        for save, _ in before:
            copy_into(source, save)
    except Exception:
        for save, edits in before:
            save.edits.clear()
            save.edits.update(edits)
        raise


def manual_destinations(source_member, snapshots):
    """Find game-created manual destination slots with a different slot number."""
    source_name = PurePosixPath(source_member).name.casefold()
    result = []
    for member in snapshots:
        path = PurePosixPath(member)
        if (re.fullmatch(r'SARC[0-9]{4}', path.name, re.IGNORECASE)
                and path.name.casefold() != source_name
                and path.parent.name.casefold() == ('sdimg_savedata' + path.name).casefold()):
            result.append(member)
    return result


def duplicate_to_workspace(src, source_member, archive, destination_member, destination, output):
    """Export an independent copy using the destination archive's own slot files."""
    from workspace import export_workspace
    if not manual_destinations(source_member, (destination_member,)):
        raise ValueError('Choose a different game-created manual destination slot')
    working = destination.unstaged_copy()
    copy_into(src, working)
    return export_workspace(archive, output, destination_member, working)


_MANUAL_NAME = re.compile(r'SARC[0-9]{4}', re.IGNORECASE)
_OUTER_MANUAL_NAME = re.compile(r'sdimg_SAVEDATA(SARC[0-9]{4})', re.IGNORECASE)
# Manual exports include SARC0000 through SARC0004 and SARC0013. Keep
# experimental destinations within the range covered by those samples.
_MANUAL_SLOT_COUNT = 14


def manual_slot_folder(member):
    from workspace import _slot_path

    path = PurePosixPath(member)
    slot = _slot_path(member)
    if not (_MANUAL_NAME.fullmatch(path.name)
            and path.parent == slot
            and slot.name.casefold() == ('sdimg_SAVEDATA' + path.name).casefold()):
        raise ValueError('Select a manual save in a decrypted slot folder.')
    return slot


def empty_manual_slots(members):
    """Find manual slot indices absent from the ZIP, including wrapped slots."""
    used = set()
    for name in members:
        for part in PurePosixPath(name).parts:
            outer = _OUTER_MANUAL_NAME.fullmatch(part)
            inner = _MANUAL_NAME.fullmatch(part)
            if outer or inner:
                used.add(int(part[-4:]))
    return [number for number in range(_MANUAL_SLOT_COUNT) if number not in used]


def _retarget_sfo(data, source_name, target_name):
    """Replace only the structured SAVEDATA_DIRECTORY value."""
    if len(data) < 20 or data[:4] != b'\0PSF':
        raise ValueError('Missing or unsupported param.sfo header.')
    keys, values, count = struct.unpack_from('<III', data, 8)
    if not 20 + count * 16 <= keys <= values <= len(data):
        raise ValueError('Invalid param.sfo table boundaries.')
    old = ('SAVEDATA' + source_name).encode('ascii') + b'\0'
    new = ('SAVEDATA' + target_name).encode('ascii') + b'\0'
    fields = []
    for index in range(count):
        key, form, length, capacity, value = struct.unpack_from('<HHIII', data, 20 + index * 16)
        end = data.find(b'\0', keys + key, values)
        if end < 0:
            raise ValueError('Invalid param.sfo key.')
        if data[keys + key:end] == b'SAVEDATA_DIRECTORY':
            start = values + value
            if (form != 0x204 or length != len(old) or not length <= capacity
                    or start + capacity > len(data) or data[start:start + length] != old):
                raise ValueError('Unexpected param.sfo save directory.')
            fields.append(start)
    if len(fields) != 1:
        raise ValueError('param.sfo must contain exactly one save directory.')
    start = fields[0]
    return data[:start] + new + data[start + len(old):]


def _retarget_chives(data, source_name, target_name, payload):
    """Rebuild and sign the target slot before updating the wrapper name and size."""
    from asav import encode
    from jsav import unpack_story_wrapper

    old, new = source_name.encode('ascii'), target_name.encode('ascii')
    if (len(data) < 337 or data[:16] != b'SLAYER1\0\x01\0\0\0\x08\0\0\0'
            or struct.unpack_from('<Q', data, 24)[0] != len(data) - 32
            or data[32:36] != b'ASAV' or data[16:24] != old
            or data[328:337] != old + b'\0'):
        raise ValueError('Unsupported chives.dat layout. Use a game-created placeholder slot instead.')
    rebuilt = encode(payload, data[32:], autosave=False, new_slot=new)
    result = data[:16] + new + struct.pack('<Q', len(rebuilt)) + rebuilt
    if unpack_story_wrapper(result) != (target_name, rebuilt):
        raise ValueError('New slot chives.dat failed verification.')
    return result


def export_new_slot(src, source_member, archive, slot_number, output):
    """Create an experimental full ZIP copy with a new manual slot.

    The source and other archived entries remain identical. The new folder
    uses the source icon, keystone and opaque metadata, retargeting only
    known slot identifiers and substituting the validated staged JSAV.
    """
    from storage import atomic_output, zip_source
    from workspace import _plan, _safe_date

    if type(slot_number) is not int or not 0 <= slot_number < _MANUAL_SLOT_COUNT:
        raise ValueError('Choose a manual slot from SARC0000 through SARC0013.')
    target_name = f'SARC{slot_number:04d}'
    target_dir = 'SAVEDATA' + target_name
    folder = manual_slot_folder(source_member)
    source_name = PurePosixPath(source_member).name
    target_folder = folder.with_name('sdimg_' + target_dir)
    target_member = (target_folder / target_name).as_posix()
    with zipfile.ZipFile(zip_source(archive, output)()) as original:
        names = original.namelist()
        if slot_number not in empty_manual_slots(names):
            raise ValueError(f'{target_name} already exists in the archive.')
        _, members = _plan(original, source_member)
        expected = {source_name, 'chives.json', 'chives.dat', 'sce_sys/param.sfo',
                    'sce_sys/keystone', 'sce_sys/icon0.png'}
        entries = {PurePosixPath(n).relative_to(folder).as_posix(): n for n in members}
        if set(entries) != expected:
            raise ValueError('Unsupported slot folder contents. Use a game-created placeholder slot instead.')
        from jsav import source_bytes
        if original.read(source_member) != source_bytes(src):
            raise ValueError('Source changed since opening.')
        info = json.loads(original.read(entries['chives.json']))
        if (not isinstance(info, dict) or info.get('schema_version') != 1
                or info.get('platform') != 'PS5' or info.get('save_format') != 'ppr'
                or info.get('save_directory') != 'SAVEDATA' + source_name
                or info.get('encrypted_name') != folder.name):
            raise ValueError('Unsupported chives.json slot metadata.')
        info['save_directory'] = target_dir
        info['encrypted_name'] = target_folder.name
        data = validate_export(src)
        additions = {
            target_name: data,
            'chives.json': (json.dumps(info, indent=2) + '\n').encode('utf-8'),
            'chives.dat': _retarget_chives(original.read(entries['chives.dat']), source_name, target_name, data),
            'sce_sys/param.sfo': _retarget_sfo(original.read(entries['sce_sys/param.sfo']), source_name, target_name),
            'sce_sys/icon0.png': original.read(entries['sce_sys/icon0.png']),
            'sce_sys/keystone': original.read(entries['sce_sys/keystone']),
        }
        output_names = [(target_folder / n).as_posix() for n in additions]
        with atomic_output(output) as temp:
            with zipfile.ZipFile(temp, 'w', compression=zipfile.ZIP_DEFLATED) as new_zip:
                new_zip.comment = original.comment
                for entry in original.infolist():
                    original_info = copy.copy(entry)
                    original_info.date_time = _safe_date(entry.date_time)
                    new_zip.writestr(original_info, original.read(entry))
                for relative, output_name in zip(additions, output_names):
                    new_zip.writestr(output_name, additions[relative])
            with zipfile.ZipFile(temp) as check:
                if check.namelist() != names + output_names or check.testzip():
                    raise ValueError('New slot package failed ZIP validation.')
                for name in names:
                    if check.read(name) != original.read(name):
                        raise ValueError(f'Existing ZIP entry changed: {name}')
                for relative, output_name in zip(additions, output_names):
                    if check.read(output_name) != additions[relative]:
                        raise ValueError(f'New ZIP entry changed: {output_name}')
                Save(check.read(target_member))
    return target_member


def swap(a, b):
    """Exchange the contents of two snapshots (both staged)."""
    if not _same_layout(a, b): raise ValueError('These two snapshots have different block lists; swapping is refused')
    ca, cb = {h: a.block_bytes(h) for h in a.entries}, {h: b.block_bytes(h) for h in b.entries}
    ea, eb = dict(a.edits), dict(b.edits)
    try:
        for h in a.entries: a.stage_raw(h, cb[h]); b.stage_raw(h, ca[h])
    except Exception:
        a.edits.clear(); a.edits.update(ea); b.edits.clear(); b.edits.update(eb); raise


def describe(save):
    """Short text for a snapshot: character, in-game date, money, real save time."""
    import character, world, money
    def safe(fn, default='?'):
        try: return fn()
        except Exception: return default
    who = safe(lambda: character.active(save))
    when = safe(lambda: world.clock(save).strftime('%d %b %Y %H:%M'))
    saved = safe(lambda: world.saved_at(save).astimezone().strftime('%Y-%m-%d %H:%M'))
    accts = safe(lambda: money.scan(save.block(money.BLOCK)), [])
    bank = sum(a.total for a in accts if a.kind in ('checking', 'savings'))
    cash = sum(a.total for a in accts if a.kind == 'wallet')
    return {'character': who, 'in_game': when, 'saved': saved, 'bank': bank, 'cash': cash}


def store(save, folder, label):
    """Write the snapshot (with staged edits, validated) to <folder>/<label>_<time>.jsav plus a .json description."""
    os.makedirs(folder, exist_ok=True)
    data = validate_export(save) if save.edits else save.raw
    safe = ''.join(c if c.isalnum() or c in ' -_' else '_' for c in label).strip() or 'save'
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    path = os.path.join(folder, f'{safe}_{stamp}.jsav')
    if os.path.exists(path): raise ValueError(f'Already exists: {path}')
    with open(path, 'xb') as f: f.write(data)
    info = dict(describe(Save(data)), label=label, stored=stamp, bytes=len(data))
    with open(path[:-5] + '.json', 'x', encoding='utf-8') as f: json.dump(info, f, indent=1)
    return path


def library(folder):
    """[(path, info)] for every stored .jsav in the folder, newest first."""
    if not folder or not os.path.isdir(folder): return []
    out = []
    for f in os.listdir(folder):
        if not f.endswith('.jsav'): continue
        p = os.path.join(folder, f); info = {}
        try: info = json.load(open(p[:-5] + '.json', encoding='utf-8'))
        except Exception: info = {'label': f[:-5]}
        out.append((p, info))
    return sorted(out, key=lambda x: os.path.getmtime(x[0]), reverse=True)


def put_into(path, dst):
    """Stage a stored library save into snapshot `dst`."""
    with open(path, 'rb') as f: src = Save(f.read())
    return copy_into(src, dst)
