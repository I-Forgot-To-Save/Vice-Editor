"""Build a native Vice Save Editor executable with PyInstaller."""

from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import venv


APP_NAME = 'ViceSaveEditor'
ROOT = Path(__file__).resolve().parent


def build():
    if sys.version_info < (3, 10):
        raise ValueError('Vice Save Editor requires Python 3.10 or newer.')

    system = platform.system()
    modes = {
        'Windows': (['--onefile', '--windowed'], APP_NAME + '.exe'),
        'Darwin': (['--onedir', '--windowed'], APP_NAME + '.app'),
        'Linux': (['--onefile'], APP_NAME),
    }
    if system not in modes:
        raise ValueError(f'Unsupported build platform: {system}')
    mode, artifact_name = modes[system]

    source = ROOT
    make_release = ROOT / 'devtools' / 'make_release.py'
    if make_release.is_file():
        subprocess.run([sys.executable, str(make_release)], cwd=ROOT, check=True)
        source = ROOT.parent / 'Vice_Save_Editor_Release'
    entry = source / 'app.py'
    requirements = source / 'requirements.txt'
    if not entry.is_file() or not requirements.is_file():
        raise ValueError(f'Missing app.py or requirements.txt in {source}')

    assets = source / 'assets'
    packaging = [argument for path in sorted([*assets.glob('*.png'), *assets.glob('*.bin')])
                 for argument in ('--add-data', f'{path}:assets')]
    if system in ('Windows', 'Darwin'):
        suffix = 'ico' if system == 'Windows' else 'icns'
        packaging += ['--icon', str(assets / f'vice.{suffix}')]

    with tempfile.TemporaryDirectory(prefix='vice-build-') as directory:
        work = Path(directory)
        environment = work / 'venv'
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / ('Scripts/python.exe' if system == 'Windows' else 'bin/python')
        subprocess.run(
            [str(python), '-m', 'pip', 'install', '-r', str(requirements), 'PyInstaller>=6,<7'],
            cwd=source,
            check=True,
        )
        dist = work / 'dist'
        subprocess.run(
            [str(python), '-m', 'PyInstaller', '--noconfirm', '--name', APP_NAME,
             '--distpath', str(dist), '--workpath', str(work / 'work'),
             '--specpath', str(work), *mode, *packaging, str(entry)],
            cwd=source,
            check=True,
        )
        artifact = dist / artifact_name
        if not artifact.exists():
            raise ValueError(f'PyInstaller did not produce {artifact_name}')

        output = ROOT / 'build-output'
        output.mkdir(exist_ok=True)
        target_system = 'macos' if system == 'Darwin' else system.lower()
        destination = Path(tempfile.mkdtemp(prefix=f'{target_system}-{platform.machine()}-', dir=output))
        try:
            return Path(shutil.move(str(artifact), str(destination / artifact_name)))
        except OSError:
            shutil.rmtree(destination)
            raise


if __name__ == '__main__':
    try:
        result = build()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Build failed: {exc}')
    print(f'Built {result}')
