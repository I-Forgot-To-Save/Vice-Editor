"""Publish complete files without replacing existing paths."""
from contextlib import contextmanager
from pathlib import Path
import os, tempfile, hashlib, shutil, io, zipfile

@contextmanager
def atomic_output(path):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    fd,name=tempfile.mkstemp(prefix='.vice-',suffix='.tmp',dir=path.parent)
    os.close(fd)
    tmp=Path(name)
    try:
        yield tmp
        with tmp.open('r+b') as f:os.fsync(f.fileno())
        # A same-directory hard link publishes the completed file exclusively.
        # Fail closed on filesystems which do not support hard links.
        if os.name=='nt':
            os.rename(tmp,path)  # Windows rename fails if destination exists.
        else:
            os.link(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def digest(data):return hashlib.sha256(data).hexdigest()

def file_digest(path):
    with Path(path).open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
        return h.hexdigest()

def backup_original(source, folder, expected):
    source=Path(source);folder=Path(folder)
    if file_digest(source)!=expected:raise ValueError('Original source changed since opening; reopen before export')
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(expected+source.suffix.lower())
    if dest.exists():
        if file_digest(dest)!=expected:raise ValueError('Existing backup failed integrity check')
        return dest
    with atomic_output(dest) as tmp:
        with source.open('rb') as src,tmp.open('wb') as out:shutil.copyfileobj(src,out,1024*1024)
        if file_digest(tmp)!=expected:raise OSError('Backup verification failed')
    _write_sidecar(dest,source)
    return dest


def backup_snapshot(data, source_name, folder):
    """Preserve the exact source bytes captured when the editor opened the save."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    expected = digest(data)
    suffix = Path(source_name).suffix.lower()
    if not re.fullmatch(r'\.[a-z0-9]{1,12}', suffix):
        suffix = '.jsav'
    dest = folder / (expected + suffix)
    try:
        with atomic_output(dest) as temp:
            temp.write_bytes(data)
            if file_digest(temp) != expected:
                raise OSError('Backup verification failed')
    except FileExistsError:
        if file_digest(dest) != expected:
            raise ValueError('Existing backup failed integrity check')
    _write_sidecar(dest, source_name)
    return dest


def save_in_place(path, original, saves, only=None):
    """Replace one opened file after validating the replacement and backing up the original."""
    from jsav import load, source_bytes
    from research import export_package
    from validation import rebuild_loose_save, write_new_file

    path = Path(path)
    expected = digest(original)

    def check_source():
        if path.is_symlink() or not path.is_file() or file_digest(path) != expected:
            raise ValueError('The original file changed or is unavailable. Reopen it before saving.')

    check_source()
    with tempfile.TemporaryDirectory(prefix='.vice-save-', dir=path.parent) as directory:
        output = Path(directory) / path.name
        is_archive = zipfile.is_zipfile(io.BytesIO(original))
        if is_archive:
            export_package(original, output, saves)
        else:
            if len(saves) != 1:
                raise ValueError('A loose save must contain exactly one snapshot.')
            save = next(iter(saves.values()))
            if source_bytes(save) != original:
                raise ValueError('The staged snapshot does not match the original file.')
            data = rebuild_loose_save(save, path.name)
            write_new_file(output, data)
        data = output.read_bytes()
        members = []
        reloaded = load(path, data, members=members, only=only)
        backup = backup_snapshot(original, path.name, path.parent / 'Vice Backups')
        shutil.copymode(path, output)
        check_source()
        os.replace(output, path)
    return data, reloaded, members, backup

# --- v0.19: backup browser support -----------------------------------------------------------------
import json, re, datetime
_BACKUP=re.compile(r'^[0-9a-f]{64}(\.[A-Za-z0-9]{1,12})?$')

def _write_sidecar(dest,source):
    meta=dest.with_name(dest.name+'.meta.json')
    if meta.exists():return
    try:
        with atomic_output(meta) as tmp:
            tmp.write_text(json.dumps({'original_name':Path(source).name,'created':datetime.datetime.now().isoformat(timespec='seconds')}),encoding='utf-8')
    except OSError:pass  # metadata is optional; the content-addressed backup is what matters

def list_backups(folder, verify=False):
    folder=Path(folder)
    if not folder.is_dir():return []
    out=[]
    for f in sorted(folder.iterdir()):
        if not f.is_file() or not _BACKUP.match(f.name):continue
        expected=f.name[:64];entry={'path':str(f),'sha256':expected,'bytes':f.stat().st_size,'modified':datetime.datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec='seconds'),'original_name':None}
        meta=f.with_name(f.name+'.meta.json')
        try:entry['original_name']=json.loads(meta.read_text(encoding='utf-8')).get('original_name')
        except (OSError,ValueError,AttributeError):pass
        if verify:entry['verified']=file_digest(f)==expected
        out.append(entry)
    return sorted(out,key=lambda e:e['modified'],reverse=True)

def restore_backup(backup, dest):
    """Copy a verified backup to a NEW path (never overwrites)."""
    backup=Path(backup);expected=backup.name[:64]
    if not _BACKUP.match(backup.name):raise ValueError('Not a Vice Save Editor backup')
    if file_digest(backup)!=expected:raise ValueError('Backup failed integrity check; not restored')
    with atomic_output(dest) as tmp:
        with backup.open('rb') as src,tmp.open('wb') as out:shutil.copyfileobj(src,out,1024*1024)
        if file_digest(tmp)!=expected:raise OSError('Restored copy failed verification')
    return Path(dest)


def folder_zip(path):
    """Snapshot a decrypted save folder in the service's ZIP layout."""
    root = Path(path)
    base = root.parent if root.name.lower().startswith('sdimg_') else root
    remaining = 256 * 1024 * 1024
    buffer = io.BytesIO()
    # v0.65: a folder that holds sdimg_* slot folders next to other things (e.g. a Downloads folder) is captured as
    # just those slot folders; everything else in it is not part of the save.
    slot_dirs = [] if root.name.lower().startswith('sdimg_') else sorted(
        c for c in root.iterdir() if c.is_dir() and c.name.lower().startswith('sdimg_'))
    files = (f for d in slot_dirs for f in [d, *d.rglob('*')]) if slot_dirs else root.rglob('*')
    with zipfile.ZipFile(buffer, 'w', strict_timestamps=False) as out:
        for child in sorted(files):
            if child.is_symlink():
                raise ValueError(f'Save folder contains a symbolic link: {child.relative_to(root)}')
            if child.is_dir():
                continue
            if not child.is_file():
                raise ValueError(f'Unsupported file in save folder: {child.relative_to(root)}')
            if child.stat().st_size > remaining:
                raise ValueError('Save folder exceeds 256 MiB')
            out.write(child, child.relative_to(base).as_posix())
            remaining -= out.filelist[-1].file_size
            if remaining < 0:
                raise ValueError('Save folder exceeds 256 MiB')
    return buffer.getvalue()


def zip_source(source, dest=None):
    """Return a fresh readable ZIP source from archive bytes, a ZIP path, or a save folder."""
    if isinstance(source, (bytes, bytearray, memoryview)):
        data = bytes(source)
        return lambda: io.BytesIO(data)
    source = Path(source)
    if dest is not None and source.resolve() == Path(dest).resolve(): raise ValueError('Original protected')
    if source.is_dir():
        data = folder_zip(source)
        return lambda: io.BytesIO(data)
    return lambda: source
