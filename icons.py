"""Bundled desktop icon artwork."""
from pathlib import Path

from PyQt6.QtGui import QIcon

ASSETS = Path(__file__).resolve().parent / 'assets'


def icon(name):
    return QIcon(str(ASSETS / f'{name}.png'))
