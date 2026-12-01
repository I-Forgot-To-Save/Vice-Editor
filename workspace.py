"""Per-slot "workspace" ZIP export.

Decrypt/encrypt services for PS5 saves (for example GarlicSaves) return a decrypted folder per save
(sdimg_<dir>/<inner file>, chives.json, chives.dat, sce_sys/...) and accept the same folder layout,
zipped, for re-encryption. This exporter writes exactly one slot folder with the edited JSAV
substituted and the ASAV companion synchronized when present. It never re-encrypts or signs anything itself.
"""
import zipfile
from pathlib import Path, PurePosixPath
from storage import atomic_output, zip_source


def _slot_path(member):
    path = PurePosixPath(member)
    parts = path.parts
    if path.is_absolute() or '..' in parts or chr(92) in member or ':' in member:
        raise ValueError(f'Unsafe archive member: {member}')
    if len(parts) < 2: raise ValueError('Snapshot is not inside a save folder; workspace export needs the decrypted folder layout')
    for index in range(len(parts)-2, -1, -1):
        if parts[index].lower().startswith('sdimg_'):
            return PurePosixPath(*parts[:index+1])
    return PurePosixPath(parts[0])


def slot_folder(member):
    return _slot_path(member).name


def workspace_targets(folder, members):
    targets = {n: Path(folder) / (slot_folder(n) + '_edited.zip') for n in members}
    if len({p.name.casefold() for p in targets.values()}) != len(targets):
        raise ValueError('Edited slots would produce the same ZIP filename. Export them individually.')
    clashes = [str(p) for p in targets.values() if p.exists()]
    if clashes:
        raise ValueError('Already exists (nothing written): ' + ', '.join(clashes))
    return targets


def plan(source, member):
    """Members that belong in the workspace for this snapshot."""
    with zipfile.ZipFile(zip_source(source)()) as z:
        slot, members = _plan(z, member)
    return slot.name, members


def _plan(archive, member):
    slot = _slot_path(member)
    names = archive.namelist()
    if len(set(names)) != len(names): raise ValueError('Duplicate ZIP member names')
    members = [n for n in names if not n.endswith('/') and slot in PurePosixPath(n).parents]
    if member not in members: raise ValueError('Snapshot not found in source archive')
    for n in members:
        p = PurePosixPath(n)
        if p.is_absolute() or '..' in p.parts or chr(92) in n or ':' in n: raise ValueError(f'Unsafe archive member: {n}')
    return slot, members


def story_companion(archive, path, filename):
    """Find a same-folder companion, allowing filename case variants."""
    matches = [name for name in archive.namelist()
               if PurePosixPath(name).parent == path.parent
               and PurePosixPath(name).name.casefold() == filename]
    if len(matches) > 1:
        raise ValueError(f'{path.name}: {filename} is misconfigured (multiple companions).')
    return matches[0] if matches else None


def check_chives_json(archive, path):
    """Check identity fields in the observed PS5 story metadata format."""
    import json
    from jsav import wrapped_story

    if not wrapped_story(path.name):
        return
    member = story_companion(archive, path, 'chives.json')
    if member is None:
        return
    prefix = f'{path.name}: chives.json is misconfigured'
    try:
        metadata = json.loads(archive.read(member))
    except (ValueError, UnicodeError) as exc:
        raise ValueError(f'{prefix} (invalid JSON: {exc}).') from exc
    if not isinstance(metadata, dict):
        raise ValueError(f'{prefix} (expected a JSON object).')
    if type(metadata.get('schema_version')) is not int or metadata['schema_version'] != 1:
        raise ValueError(f'{prefix} (expected schema_version 1).')
    directory = 'sce_sdmemory' if path.name.casefold() == 'memory.dat' else 'SAVEDATA' + path.name.upper()
    for key, expected in (('platform', 'PS5'), ('save_format', 'ppr'),
                          ('save_directory', directory), ('encrypted_name', 'sdimg_' + directory)):
        actual = metadata.get(key)
        if not isinstance(actual, str) or actual.casefold() != expected.casefold():
            raise ValueError(f'{prefix} ({key} should be {expected!r}, found {actual!r}).')


def companion_preflight(source, saves):
    """Check companion identities and ASAV headers without decrypting on the UI thread."""
    import io
    import asav
    from jsav import unpack_story_wrapper, wrapped_story

    statuses = {}
    with zipfile.ZipFile(io.BytesIO(source)) as archive:
        for name, save in saves.items():
            path = PurePosixPath(name)
            if not wrapped_story(path.name):
                continue
            notes = []
            for filename in ('chives.json', 'chives.dat'):
                try:
                    member = story_companion(archive, path, filename)
                    if member is None:
                        note = filename + ' absent'
                        if filename == 'chives.dat' and save.source_format == 'jsav':
                            note += ' (needed for ASAV rebuild)'
                    elif filename == 'chives.json':
                        check_chives_json(archive, path)
                        note = 'chives.json identity checked'
                    else:
                        inner, payload = unpack_story_wrapper(archive.read(member))
                        if inner.casefold() != path.name.casefold():
                            raise ValueError(f'belongs to {inner}')
                        header = asav.header(payload)
                        if not header['checksum_ok'] or not asav.HEADER < header['end'] <= len(payload):
                            raise ValueError('invalid ASAV header checksum or length')
                        if header['flags'] != asav.ENCRYPTED | asav.INTEGRITY:
                            raise ValueError('unsupported ASAV template flags')
                        header_slot = payload[0x128:0x148].split(b'\0', 1)[0]
                        if path.name.casefold() != 'memory.dat' and header_slot.upper() != path.name.upper().encode('ascii'):
                            raise ValueError('embedded ASAV header identifies another slot')
                        if asav.size_mismatch(payload, path.name):
                            raise ValueError('manual ASAV file length differs from its header')
                        if save.source_format == 'asav' and payload != save.container:
                            raise ValueError('differs from the source ASAV')
                        note = 'chives.dat header checked'
                except (ValueError, zipfile.BadZipFile) as exc:
                    note = str(exc)
                    if 'is misconfigured' not in note:
                        note = f'{filename} is misconfigured ({note})'
                notes.append(note)
            statuses[name] = ' · '.join(notes)
    return statuses


def story_replacements(archive, member, save, data, *, native_asav=False):
    """Keep the story and any SLAYER1 companion consistent for every archive writer."""
    import asav
    from jsav import replace_story_wrapper, source_bytes, unpack_story_wrapper, wrapped_story

    if archive.read(member) != source_bytes(save):
        raise ValueError('Source changed since opening')
    path = PurePosixPath(member)
    if not wrapped_story(path.name):
        if native_asav:
            raise ValueError(f'{path.name} is not a PS5 story slot.')
        return {member: data}

    check_chives_json(archive, path)
    companion = story_companion(archive, path, 'chives.dat')
    wrapper = archive.read(companion) if companion is not None else None
    is_native = save.source_format == 'asav'
    if wrapper is not None:
        try:
            inner, template = unpack_story_wrapper(wrapper)
        except ValueError as exc:
            raise ValueError(f'{path.name}: chives.dat is misconfigured ({exc})') from exc
        if inner.casefold() != path.name.casefold():
            raise ValueError(f'{path.name}: chives.dat is misconfigured (belongs to {inner}).')
        if is_native and template != save.container:
            raise ValueError(f'{path.name}: chives.dat is misconfigured (differs from the source ASAV).')
    elif is_native:
        template = save.container
    elif native_asav:
        raise ValueError(f'{path.name}: no original chives.dat ASAV template.')
    else:
        return {member: data}

    rebuilt = asav.encode_story(data, template, path.name)
    result = {member: rebuilt if is_native or native_asav else data}
    if wrapper is not None:
        result[companion] = replace_story_wrapper(wrapper, rebuilt)
    return result


def export_workspace(source, dest, member, save, data=None, *, native_asav=False):
    """Write one slot with updated story data and companion files."""
    src = zip_source(source, dest)
    dest = Path(dest)
    if data is None:
        from validation import validate_export
        data = validate_export(save)
    with zipfile.ZipFile(src()) as z:
        slot, members = _plan(z, member)
        replacements = story_replacements(z, member, save, data, native_asav=native_asav)
        infos = {i.filename: i for i in z.infolist()}
        prefix = slot.parent
        contents = {}
        output_infos = {}
        for n in members:
            output_name = PurePosixPath(n).relative_to(prefix).as_posix()
            if output_name in contents: raise ValueError(f'Duplicate workspace path: {output_name}')
            contents[output_name] = replacements[n] if n in replacements else z.read(n)
            output_infos[output_name] = infos[n]
    with atomic_output(dest) as tmp:
        with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as out:
            for n in sorted(contents):
                info = zipfile.ZipInfo(n, date_time=_safe_date(output_infos[n].date_time))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = output_infos[n].external_attr
                out.writestr(info, contents[n])
        with zipfile.ZipFile(tmp) as check:
            if check.testzip(): raise ValueError('Workspace validation failed')
            if sorted(check.namelist()) != sorted(contents): raise ValueError('Workspace member list mismatch')
            for n in contents:
                if check.read(n) != contents[n]: raise ValueError(f'Workspace member mismatch: {n}')
    return {'folder': slot.name, 'members': len(members), 'jsav_bytes': len(data), 'changed': data != save.raw}


def export_workspaces(source, targets, saves, *, native_asav=False):
    """Validate all edits before publishing the first workspace and yield successes as they finish."""
    from validation import validate_export
    builds = {name: validate_export(saves[name]) for name in targets}
    for name, target in targets.items():
        yield name, export_workspace(source, target, name, saves[name], builds[name], native_asav=native_asav)


def _safe_date(dt):
    """Some decrypt tools write 1980-00-00, which zipfile cannot encode; clamp to 1980-01-01."""
    y, mo, d, h, mi, s = dt
    return (max(1980, y), min(max(mo, 1), 12), min(max(d, 1), 31), h, mi, s)


def _slot_identity(data):
    """Read the ownership and save directory fields from PS5 param.sfo."""
    import struct

    if len(data) < 20 or data[:4] != b'\0PSF':
        raise ValueError('Invalid param.sfo header.')
    keys, values, count = struct.unpack_from('<III', data, 8)
    if not 20 + 16 * count <= keys <= values <= len(data):
        raise ValueError('Invalid param.sfo table boundaries.')
    fields = {}
    for index in range(count):
        key, _, size, capacity, offset = struct.unpack_from('<HHIII', data, 20 + 16 * index)
        end = data.find(b'\0', keys + key, values)
        start = values + offset
        if end == -1 or size > capacity or start + size > len(data):
            raise ValueError('Invalid param.sfo entry.')
        name = data[keys + key:end]
        if name in fields:
            raise ValueError('Duplicate param.sfo field.')
        fields[name] = data[start:start + size]
    account = fields.get(b'ACCOUNT_ID', b'')
    directory = fields.get(b'SAVEDATA_DIRECTORY', b'').split(b'\0', 1)[0]
    if len(account) != 8 or not directory:
        raise ValueError('param.sfo is missing the PS5 account or save directory.')
    return account, directory


def _verification_slots(path):
    """Index PS5 story snapshots by their inner filename and slot metadata."""
    from jsav import load, wrapped_story

    data = Path(path).read_bytes()
    source = zip_source(data)
    if not zipfile.is_zipfile(source()):
        raise ValueError(f'{Path(path).name}: select a decrypted ZIP.')
    with zipfile.ZipFile(source()) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f'{Path(path).name}: ZIP integrity check failed for {bad_member}.')
        snapshots = load(path, data)
        names = set(archive.namelist())
        slots = {}
        for member, save in snapshots.items():
            inner = PurePosixPath(member).name
            if not wrapped_story(inner):
                continue
            folder = _slot_path(member)
            metadata = (folder / 'sce_sys/param.sfo').as_posix()
            if metadata not in names:
                raise ValueError(f'{inner}: missing sce_sys/param.sfo.')
            if inner.casefold() in slots:
                raise ValueError(f'More than one {inner} in {Path(path).name}.')
            slots[inner.casefold()] = (inner, save.raw, _slot_identity(archive.read(metadata)))
    if not slots:
        raise ValueError(f'No PS5 story slots found in {Path(path).name}.')
    return slots


def verify_reencryption(original, returned):
    """Compare the exact outgoing JSAV and account/slot identity after decrypting the return."""
    if Path(original).resolve() == Path(returned).resolve():
        raise ValueError('Select the separately downloaded decoded return ZIP.')
    expected = _verification_slots(original)
    actual = _verification_slots(returned)
    problems = []
    for key, (name, story, (account, directory)) in expected.items():
        if key not in actual:
            problems.append(f'{name}: missing from the returned ZIP.')
            continue
        _, other_story, (other_account, other_directory) = actual[key]
        if story != other_story:
            problems.append(f'{name}: story data differs from the export.')
        if directory != other_directory:
            problems.append(f'{name}: PS5 save directory changed.')
        if account != other_account:
            detail = ' (byte order reversed)' if account == other_account[::-1] else ''
            problems.append(f'{name}: PS5 account ID changed{detail}.')
    problems += reencryption_size_problems(original, returned)
    if problems:
        raise ValueError('\n'.join(problems))
    return [entry[0] for entry in expected.values()]


def reencryption_size_problems(original, returned):
    """v0.64: lines for every returned slot rebuilt at the wrong size (the cause of "corrupt" manual slots, v0.61),
    and every non-story file (settings, Player, sce_sys) whose bytes changed in the round trip."""
    import asav
    from jsav import unpack_story_wrapper, wrapped_story
    out = []
    with zipfile.ZipFile(original) as a, zipfile.ZipFile(returned) as b:
        mine = set(a.namelist())
        returned_paths = {}
        for name in b.namelist():
            returned_paths.setdefault(name.casefold(), []).append(name)
        for name in b.namelist():
            base = PurePosixPath(name).name
            if base.casefold() == 'chives.dat':
                folder = PurePosixPath(name).parent
                try:
                    inner, payload = unpack_story_wrapper(b.read(name))
                    stories = returned_paths.get((folder / inner).as_posix().casefold(), ())
                    if len(stories) != 1:
                        raise ValueError('expected one corresponding story file')
                    story = b.read(stories[0])
                    bad = asav.size_mismatch(payload, inner)
                    if bad:
                        out.append(f'{name}: rebuilt at the wrong size ({bad[0]:,} bytes, header says {bad[1]:,}).')
                    errors = asav.verify(payload)
                    if errors:
                        out.append(f'{name}: ' + ', '.join(errors) + '.')
                    elif not story.startswith((b'ASAV', b'JSAV')):
                        out.append(f'{name}: corresponding story file has an unsupported format.')
                    elif (story != payload if story.startswith(b'ASAV') else asav.decode(payload) != story):
                        out.append(f'{name}: wrapped payload differs from its story file.')
                except (ValueError, KeyError) as exc:
                    out.append(f'{name}: cannot verify wrapper ({exc}).')
            elif wrapped_story(base):
                try:
                    check_chives_json(b, PurePosixPath(name))
                except ValueError as exc:
                    out.append(str(exc))
                raw = b.read(name)
                if raw.startswith(b'ASAV'):
                    try:
                        bad = asav.size_mismatch(raw, base)
                        if bad:
                            out.append(f'{name}: manual ASAV has {bad[0]:,} bytes but declares {bad[1]:,}.')
                        out.extend(f'{name}: {problem}.' for problem in asav.verify(raw))
                    except ValueError as exc:
                        out.append(f'{name}: cannot verify ASAV ({exc}).')
            elif (name in mine and '/sce_sys/' not in name and not base.startswith('chives') and not base.upper().startswith(('SARC', 'MEMORY'))
                  and a.read(name) != b.read(name)):
                out.append(f'{name}: changed by the round trip (the editor never edits it).')
    return out


# v0.61: the safe console route. Re-encryption services rebuild manual slots (SARC) at the wrong size, so the game
# reports them corrupt; the autosave (memory.dat) is padded by the game itself and survives. This builds a temporary
# autosave holding any slot's current content, to export as the only folder of a workspace ZIP. The opened
# snapshots are never changed.
AUTOSAVE = 'memory.dat'


def autosave_member(members):
    found = [m for m in members if PurePosixPath(m).name.lower() == AUTOSAVE]
    if len(found) != 1:
        raise ValueError('This save has no autosave (memory.dat). Open the whole decrypted ZIP or save folder.')
    return found[0]


def autosave_copy(saves, source_member):
    """(autosave member, temporary autosave snapshot holding source_member's content with its staged edits)."""
    target = autosave_member(saves)
    if source_member == target:
        return target, saves[target]
    import slots
    temp = saves[target].unstaged_copy()
    slots.copy_into(saves[source_member], temp)
    return target, temp
