"""Build a ready-to-run Vice Save Editor app for the computer this runs on (PyInstaller).

    python build.py            # -> dist-builds/ : Windows .zip (exe), macOS .dmg (.app), Linux .tar.gz (binary)

PyInstaller only builds for the OS it runs on, so run this once on each OS (the GitHub workflow in .github does all
three). Run from the end-user release folder; in the development folder it builds the release first (v1.20).
"""
from pathlib import Path
import platform, re, shutil, subprocess, sys, tarfile, tempfile, zipfile

APP_NAME = 'ViceSaveEditor'
ROOT = Path(__file__).resolve().parent
DOCS = ('README.md', 'CHANGELOG.md', 'KNOWN_ISSUES.md', 'FEATURES.txt', 'CREDITS.md')


def version(source):
    m = re.search(r"^VERSION='([^']+)'", (source / 'app.py').read_text(encoding='utf-8'), re.M)
    return m.group(1) if m else '0'


def source_folder():
    make_release = ROOT / 'devtools' / 'make_release.py'
    if not make_release.is_file(): return ROOT
    out = Path(tempfile.mkdtemp(prefix='vice-release-'))
    subprocess.run([sys.executable, str(make_release), '--out', str(out)], cwd=ROOT, check=True)
    return out / 'Vice_Save_Editor_Release'


def build():
    if sys.version_info < (3, 10): raise ValueError('Vice Save Editor requires Python 3.10 or newer.')
    system = platform.system()
    if system not in ('Windows', 'Darwin', 'Linux'): raise ValueError(f'Unsupported build platform: {system}')
    source = source_folder(); ver = version(source)
    osname = {'Windows': 'Windows', 'Darwin': 'macOS', 'Linux': 'Linux'}[system]
    machine = platform.machine().lower().replace('amd64', 'x64').replace('x86_64', 'x64').replace('aarch64', 'arm64')
    args = ['--onedir', '--windowed'] if system == 'Darwin' else ['--onefile', '--windowed'] if system == 'Windows' else ['--onefile']
    if system != 'Linux': args += ['--icon', str(source / 'assets' / ('vice.ico' if system == 'Windows' else 'vice.icns'))]
    if system == 'Darwin': args += ['--osx-bundle-identifier', 'com.iforgottosave.vicesaveeditor']
    args += ['--add-data', f'{source / "assets"}{";" if system == "Windows" else ":"}assets']
    for py in sorted(source.glob('*.py')):   # modules some pages import inside functions
        if py.stem not in ('app', 'build'): args += ['--hidden-import', py.stem]
    out = ROOT / 'dist-builds'; out.mkdir(exist_ok=True)
    base = f'Vice_Save_Editor_v{ver}'
    with tempfile.TemporaryDirectory(prefix='vice-build-', ignore_cleanup_errors=True) as work:
        work = Path(work)
        subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--log-level', 'WARN',
                        '--name', APP_NAME, '--distpath', str(work / 'dist'), '--workpath', str(work / 'build'),
                        '--specpath', str(work), '--paths', str(source), *args, str(source / 'app.py')],
                       cwd=source, check=True)
        dist = work / 'dist'
        if system == 'Windows':
            target = out / f'{base}_{osname}_{machine}.zip'
            with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
                z.write(dist / f'{APP_NAME}.exe', f'{base}/Vice Save Editor.exe')
                for d in DOCS: z.write(source / d, f'{base}/{d}')
        elif system == 'Darwin':
            stage = work / 'dmg'; stage.mkdir()
            shutil.copytree(dist / f'{APP_NAME}.app', stage / 'Vice Save Editor.app', symlinks=True)
            (stage / 'Applications').symlink_to('/Applications')
            for d in DOCS: shutil.copy2(source / d, stage / d)
            (stage / 'FIRST START.txt').write_text(
                'Drag Vice Save Editor into Applications. The app is not signed by Apple: the first time, right-click it\n'
                'and choose Open (or System Settings > Privacy & Security > Open Anyway).\n', encoding='utf-8')
            target = out / f'{base}_{osname}_{machine}.dmg'
            if target.exists(): target.unlink()
            subprocess.run(['hdiutil', 'create', '-volname', f'Vice Save Editor {ver}', '-srcfolder', str(stage),
                            '-ov', '-format', 'UDZO', str(target)], check=True)
        else:
            target = out / f'{base}_{osname}_{machine}.tar.gz'
            with tarfile.open(target, 'w:gz') as t:
                t.add(dist / APP_NAME, f'{base}/vice-save-editor')
                t.add(source / 'assets' / 'vice.png', f'{base}/vice.png')
                for d in DOCS: t.add(source / d, f'{base}/{d}')
    return target


if __name__ == '__main__':
    try:
        result = build()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Build failed: {exc}')
    print(f'Built {result}')
