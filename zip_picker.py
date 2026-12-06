"""v1.04: show what is inside a ZIP (or save folder) and open only the saves you pick.

Every file is listed under its save folder with a plain description; the story saves are the rows you can pick.
Nothing is parsed but the picked saves (and a quick read of each story save for its in-game save time). Saving
later still writes the whole ZIP: files you did not open are copied over byte for byte.
"""
import io, zipfile
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTreeWidget, QTreeWidgetItem, QPushButton,
                             QAbstractItemView, QHeaderView)
from jsav import zip_contents, Save
from ui import slot_labels

ROLE = Qt.ItemDataRole.UserRole

DESCRIBE = {'chives.dat': 'Wrapped copy of the story save (kept in step when you save)', 'chives.json': 'Save image details',
            'param.sfo': 'PS5 save details', 'icon0.png': 'Save icon', 'keystone': 'PS5 key file',
            'memory.dat': 'Game memory data', 'Player': 'Player profile', 'SettingsProfileSettings': 'Game settings'}


def describe(name, kind):
    if kind == 'story': return 'Story save'
    return DESCRIBE.get(name.rsplit('/', 1)[-1], 'Other file')


def size_text(n):
    return f'{n / 1048576:.1f} MB' if n >= 1048576 else f'{max(1, n // 1024)} KB'


def saved_text(z, name):
    try:
        from world import saved_at
        when = saved_at(Save(z.read(name)))
        return when.astimezone().strftime('%Y-%m-%d %H:%M') if when else ''
    except Exception:
        return ''


class ZipPicker(QDialog):
    """exec() -> Accepted with .chosen = set of members (or None for every save)."""
    def __init__(self, parent, path, data=None, kind='keyboard'):
        super().__init__(parent); self.setObjectName('zippicker'); self.chosen = None
        path = Path(path); self.setWindowTitle(f'Inside {path.name}'); self.resize(980, 600)
        rows = zip_contents(path, data)
        stories = [n for n, k, _, _ in rows if k == 'story']
        labels = dict(zip(stories, slot_labels(stories)))
        l = QVBoxLayout(self); l.setContentsMargins(24, 20, 24, 18); l.setSpacing(12)
        h = QLabel(f'Inside {path.name}'); h.setObjectName('heading'); l.addWidget(h)
        hint = QLabel(f'{len(stories)} story save{"s" if len(stories) != 1 else ""} and {len(rows) - len(stories)} other files. '
                      'Pick the save to open (Ctrl or Shift for more; on a controller Square / X marks more). Only what you open is loaded; '
                      'saving still writes the whole ZIP and keeps every other file as it is.')
        hint.setObjectName('muted'); hint.setWordWrap(True); l.addWidget(hint)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(['File', 'What it is', 'Size', 'Saved in game'])
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection); self.tree.setRootIsDecorated(True)
        self.tree.setUniformRowHeights(True); l.addWidget(self.tree, 1)
        src = data if data is not None else (path.read_bytes() if path.is_file() else None)
        z = zipfile.ZipFile(io.BytesIO(src)) if src is not None and zipfile.is_zipfile(io.BytesIO(src)) else None
        if z is None and path.is_dir():
            from storage import folder_zip; z = zipfile.ZipFile(io.BytesIO(folder_zip(path)))
        import themes; from PyQt6.QtGui import QColor
        grey = QColor(themes.CURRENT.get('muted', '#9a9ab0'))
        by_folder = {}
        for row in rows:
            folder = row[0].rpartition('/')[0]
            by_folder.setdefault(folder.split('/')[0] if folder else '(top level)', []).append(row)
        first = None
        for top, members in by_folder.items():
            story = next((r for r in members if r[1] == 'story'), None)
            if story is not None:                                     # the save itself is the row you pick
                name, _, size, _ = story
                parent = QTreeWidgetItem([labels[name], 'Story save', size_text(size), saved_text(z, name) if z is not None else ''])
                parent.setData(0, ROLE, name); parent.setToolTip(0, name)
                f = parent.font(0); f.setBold(True); parent.setFont(0, f)
                if first is None or ('SARC0000' in name and 'SARC0000' not in (first.data(0, ROLE) or '')): first = parent
            else:                                                     # a folder with no story save: shown, not pickable
                parent = QTreeWidgetItem([top.replace('sdimg_', ''), 'No story save in this folder', '', ''])
                parent.setFlags(Qt.ItemFlag.NoItemFlags)
                for c in range(4): parent.setForeground(c, grey)
            self.tree.addTopLevelItem(parent)
            for name, kind, size, _ in members:
                if story is not None and name == story[0]: continue
                shown = name[len(top) + 1:] if '/' in name else name
                it = QTreeWidgetItem([shown, describe(name, kind), size_text(size), ''])
                it.setData(0, ROLE, None); it.setToolTip(0, name); it.setFlags(Qt.ItemFlag.NoItemFlags)   # the cursor skips files
                for c in range(4): it.setForeground(c, grey)
                parent.addChild(it)
        self.tree.expandAll()
        for c, w in ((0, 360), (1, 330), (2, 90)): self.tree.setColumnWidth(c, w)
        self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        if first is not None: first.setSelected(True); self.tree.setCurrentItem(first); self.tree.scrollToItem(first)
        self.tree.itemActivated.connect(lambda it, _c: self.open_selected() if it.data(0, ROLE) else None)
        bar = QHBoxLayout(); l.addLayout(bar)
        self.open_btn = QPushButton('Open selected'); self.open_btn.setObjectName('primary'); self.open_btn.setDefault(True)
        self.open_btn.clicked.connect(self.open_selected); bar.addWidget(self.open_btn)
        allb = QPushButton(f'Open all {len(stories)} saves'); allb.clicked.connect(self.open_all); bar.addWidget(allb)
        allb.setVisible(len(stories) > 1); bar.addStretch(1)
        import menu_shell                                            # v1.07: what each button does here
        for k, what in ((('a',), 'Open'), (('x',), 'Mark more'), (('b',), 'Cancel')) if kind != 'keyboard' else ((('Enter',), 'Open'), (('Ctrl',), 'Click to mark more'), (('Esc',), 'Cancel')):
            for g in k: bar.addWidget(menu_shell.Glyph(g, kind))
            t = QLabel(what.upper()); t.setObjectName('prompttext'); bar.addWidget(t); bar.addSpacing(10)
        cancel = QPushButton('Cancel'); cancel.clicked.connect(self.reject); bar.addWidget(cancel)
        self.tree.itemSelectionChanged.connect(self._count); self._count(); self.tree.setFocus()

    def selected(self):
        return {it.data(0, ROLE) for it in self.tree.selectedItems() if it.data(0, ROLE)}

    def _count(self):
        n = len(self.selected()); self.open_btn.setEnabled(n > 0)
        self.open_btn.setText('Open selected' if n <= 1 else f'Open {n} saves')

    def open_selected(self):
        if self.selected(): self.chosen = self.selected(); self.accept()

    def open_all(self):
        self.chosen = None; self.accept()
