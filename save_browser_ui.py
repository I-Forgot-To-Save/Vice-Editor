"""v0.65: the Saves panel - a drop-down of every decrypted save in the library folder, each opening to its slots."""
import datetime, os, queue, threading
from PyQt6.QtCore import Qt, QEvent, QTimer
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
                             QVBoxLayout, QLineEdit)
from language_packs import tr
import save_browser

ROLE = Qt.ItemDataRole.UserRole


class SaveBrowser(QFrame):
    """Floating panel under the toolbar. on_pick(path, member) opens a save (member None = whole save)."""

    def __init__(self, parent, on_pick, on_choose_folder, on_import=None, on_copy=None):
        super().__init__(parent); self.setObjectName('palette'); self.on_pick = on_pick; self.root = ''
        self.on_import, self.on_copy = on_import, on_copy
        l = QVBoxLayout(self); l.setContentsMargins(12, 12, 12, 12); l.setSpacing(8)
        top = QHBoxLayout(); l.addLayout(top)
        self.where = QLabel(); self.where.setObjectName('hint'); self.where.setWordWrap(True); top.addWidget(self.where, 1)
        b = QPushButton(tr('Choose folder…')); b.clicked.connect(on_choose_folder); top.addWidget(b)
        r = QPushButton(tr('Refresh')); r.clicked.connect(self.refresh); top.addWidget(r)
        self.filter = QLineEdit(); self.filter.setPlaceholderText(tr('Filter saves…')); self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.apply_filter); l.addWidget(self.filter)
        self.tree = QTreeWidget(); self.tree.setHeaderHidden(True); self.tree.setUniformRowHeights(True); self.tree.setColumnCount(2)
        self.tree.setColumnWidth(0, 330)
        # v0.65: slot summaries are read in a background thread and shown as they arrive (never blocks the panel)
        self._results = queue.Queue(); self._items = {}; self._timer = QTimer(self); self._timer.setInterval(20)
        self._timer.timeout.connect(self._drain)
        self.tree.itemExpanded.connect(self.fill_slots); self.tree.itemActivated.connect(self.activate)
        l.addWidget(self.tree, 1)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.tree.customContextMenuRequested.connect(self.menu)
        acts = QHBoxLayout(); l.addLayout(acts)
        self.b_open = QPushButton(tr('Open')); self.b_open.setObjectName('primary'); self.b_open.clicked.connect(lambda: self.act('open'))
        self.b_import = QPushButton(tr('Import into current slot')); self.b_import.clicked.connect(lambda: self.act('import'))
        self.b_copy = QPushButton(tr('Copy current slot here…')); self.b_copy.clicked.connect(lambda: self.act('copy'))
        for b in (self.b_open, self.b_import, self.b_copy): acts.addWidget(b)
        acts.addStretch(1)
        # v0.66: name a slot right here, without opening it: pick a slot, type, press Enter
        self.name_edit = QLineEdit(); self.name_edit.setPlaceholderText(tr('Name the selected slot…')); self.name_edit.setMaxLength(60)
        self.name_edit.setClearButtonEnabled(True); self.name_edit.setMinimumWidth(220); self.name_edit.setEnabled(False)
        self.name_edit.setToolTip(tr('Click a slot above, type a name and press Enter. Clear it to remove the name. Search finds these names.'))
        self.name_edit.editingFinished.connect(lambda: self.name_selected(self.name_edit.text()) if self.name_edit.isEnabled() else None)
        acts.addWidget(self.name_edit)
        self.b_import.setToolTip(tr('Copy the selected slot from this save into the slot you have open (staged, undoable).'))
        self.b_copy.setToolTip(tr('Write a new copy of this save with the selected slot replaced by the slot you have open. The original is not changed.'))
        self.tree.currentItemChanged.connect(lambda *_: self.update_buttons())
        self.count = QLabel(); self.count.setObjectName('hint'); l.addWidget(self.count)
        self.hide()

    def open(self, root):
        p = self.parentWidget(); w = min(940, p.width() - 60); self.setGeometry(max(20, (p.width() - w) // 2 + 120), 64, w, min(600, p.height() - 90))
        if root != self.root or not self.tree.topLevelItemCount():
            self.root = root; self.refresh()
        self.show(); self.raise_(); self.filter.setFocus()
        app = QApplication.instance()
        if app is not None: app.installEventFilter(self)

    def refresh(self):
        self.tree.clear(); self._items = {}; self._names = None
        if not self.root or not os.path.isdir(self.root):
            self.where.setText(tr('Choose the folder that holds your decrypted saves.')); self.count.setText(''); return
        self.where.setText(self.root)
        found = save_browser.candidates(self.root)
        for path, kind, members in found:
            try: when = datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime('%d %b %Y %H:%M')
            except OSError: when = ''
            rel = os.path.relpath(path, self.root)
            name = os.path.basename(path) + ('   ·   loose slot folders' if path == self.root else '')
            badge = 'ZIP' if kind == 'zip' else 'Folder'
            it = QTreeWidgetItem([f"[{badge}]  {name}   ·   {len(members)} slot{'s' if len(members) != 1 else ''}   ·   {when}"])
            it.setToolTip(0, rel); it.setData(0, ROLE, (path, None, tuple(members)))
            it.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)
            self.tree.addTopLevelItem(it); it.setFirstColumnSpanned(True)
        self.count.setText(tr('No decrypted saves found here (encrypted saves are skipped).') if not found else
                           f"{len(found)} decrypted save{'s' if len(found) != 1 else ''} · expand one for its slots · double-click to open")
        self.apply_filter(); self.update_buttons()

    names_path = None   # v0.66: set by the window; a callable returning the save names file

    def _located(self):
        if getattr(self, '_loc', None) is None:
            import save_names
            try: self._loc = save_names.locations(self.names_path()) if self.names_path else {}
            except (OSError, ValueError): self._loc = {}
        return self._loc

    def names(self):
        if getattr(self, '_names', None) is None:
            import save_names
            try: self._names = save_names.read(self.names_path()) if self.names_path else {}
            except (OSError, ValueError): self._names = {}
        return self._names

    def fill_slots(self, item):
        """Lazy: the slot list of a save is built only when it is expanded."""
        if item.childCount(): return
        path, _, members = item.data(0, ROLE)
        todo = []
        for m in members:
            sub = save_browser.subtitle(path, m)
            c = QTreeWidgetItem([save_browser.slot_label(m) + (f'  —  {sub}' if sub else ''), tr('reading…')])
            c.setData(0, ROLE, (path, m, ())); c.setToolTip(0, m)
            item.addChild(c); self._items[(path, m)] = c; todo.append(m)
        def work():
            for m in todo:
                self._results.put((path, m, save_browser.details(path, m)))
        threading.Thread(target=work, daemon=True).start()
        if not self._timer.isActive(): self._timer.start()

    def _drain(self):
        got = False
        try:
            while True:
                path, m, info = self._results.get_nowait()
                c = self._items.get((path, m))
                if c is None: continue
                got = True
                c.setText(1, save_browser.summary_text(info))
                name = self.names().get(info.get('name_key')) if info.get('name_key') else None
                if name and info.get('name_key') not in self._located():
                    import save_names
                    try: save_names.write(self.names_path(), save_names.read(self.names_path()), {info['name_key']: (path, m)}); self._loc = None
                    except (OSError, ValueError): pass
                if name:   # v0.66: your own slot name first
                    c.setText(0, f'{name}  —  ' + c.text(0)); f = c.font(0); f.setBold(True); c.setFont(0, f)
                if info.get('saved'): c.setToolTip(1, f"Saved {info['saved']} (real time)")
        except queue.Empty:
            if got and self.filter.text().strip(): self.apply_filter()   # v0.66: summaries/names can match now
            if got: self.sync_name_edit()
        except RuntimeError:   # item deleted by a refresh while its summary was being read
            pass

    def apply_filter(self, *_):
        """v0.66: match file rows, slot rows (incl. their summaries) and your slot names; a save matched through a
        slot opens and shows only the matching slots."""
        q = self.filter.text().strip().lower()
        import save_names
        try: named = save_names.matches(self.names_path(), q) if (q and self.names_path) else {}
        except (OSError, ValueError): named = {}
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i); path, _, members = it.data(0, ROLE)
            if not q:
                it.setHidden(False)
                for j in range(it.childCount()): it.child(j).setHidden(False)
                continue
            by_name = named.get(os.path.normcase(os.path.abspath(path)), set())
            if by_name and not it.childCount(): self.fill_slots(it)
            kids = [it.child(j) for j in range(it.childCount())]
            hit_kids = [c for c in kids if q in (c.text(0) + ' ' + c.text(1)).lower() or c.data(0, ROLE)[1] in by_name]
            self_hit = q in it.text(0).lower()
            it.setHidden(not (self_hit or hit_kids))
            for c in kids: c.setHidden(not self_hit and c not in hit_kids)
            if hit_kids and not self_hit: it.setExpanded(True)

    def sync_name_edit(self):
        """Show the selected slot's name in the name box (enabled only for a slot row)."""
        data = self.selected_slot(); box = self.name_edit
        if box.hasFocus() and box.isEnabled(): return   # don't overwrite what is being typed
        box.blockSignals(True)
        if data and self.names_path:
            info = save_browser.details(data[0], data[1]); k = info.get('name_key')
            box.setEnabled(bool(k)); box.setText(self.names().get(k, '') if k else '')
        else:
            box.setEnabled(False); box.setText('')
        box.blockSignals(False)

    def selected_slot(self):
        it = self.tree.currentItem()
        data = it.data(0, ROLE) if it is not None else None
        return data if data and data[1] else None

    def update_buttons(self):
        slot = self.selected_slot() is not None; it = self.tree.currentItem()
        self.sync_name_edit()
        self.b_open.setEnabled(it is not None)
        self.b_import.setEnabled(slot and self.on_import is not None)
        self.b_copy.setEnabled(slot and self.on_copy is not None)

    def act(self, what):
        it = self.tree.currentItem()
        if it is None: return
        if what == 'open': self.activate(it); return
        data = self.selected_slot()
        if not data: return
        path, member, _ = data
        self.hide()
        (self.on_import if what == 'import' else self.on_copy)(path, member)

    def menu(self, pos):
        from PyQt6.QtWidgets import QMenu
        it = self.tree.itemAt(pos)
        if it is None: return
        self.tree.setCurrentItem(it); m = QMenu(self)
        entries = [('Open', 'open')]
        if self.selected_slot():
            if self.on_import: entries.append(('Import into current slot', 'import'))
            if self.on_copy: entries.append(('Copy current slot here…', 'copy'))
            if self.names_path: entries.append(('Name this slot…', 'name'))
        for text, what in entries:
            m.addAction(tr(text)).triggered.connect(lambda _=False, w=what: self.name_selected() if w == 'name' else self.act(w))
        m.exec(self.tree.viewport().mapToGlobal(pos))

    def name_selected(self, name=None):
        """v0.66: name the selected slot from the panel (same names file as the slot dropdown)."""
        import save_names
        it = self.tree.currentItem(); data = it.data(0, ROLE) if it is not None else None
        if not data or not data[1]: return
        path, member, _ = data
        info = save_browser.details(path, member); k = info.get('name_key')
        if not k: return
        names = self.names()
        if name is None:
            from PyQt6.QtWidgets import QInputDialog
            name, ok = QInputDialog.getText(self, tr('Name this save'), tr('Your name for this slot (leave empty to remove it)'), text=names.get(k, ''))
            if not ok: return
        save_names.write(self.names_path(), save_names.rename(names, k, name), {k: (path, member)}); self._names = None; self._loc = None
        base = save_browser.slot_label(member); sub = save_browser.subtitle(path, member)
        base += f'  —  {sub}' if sub else ''
        new = self.names().get(k)
        it.setText(0, f'{new}  —  {base}' if new else base); f = it.font(0); f.setBold(bool(new)); it.setFont(0, f)
        if self.on_renamed: self.on_renamed()

    on_renamed = None   # v0.66: the window refreshes its slot dropdown

    def activate(self, item):
        data = item.data(0, ROLE)
        if not data: return
        path, member, _ = data
        self.hide(); self.on_pick(path, member)

    def hideEvent(self, ev):
        app = QApplication.instance()
        if app is not None: app.removeEventFilter(self)
        super().hideEvent(ev)

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonPress and self.isVisible():
            try: inside = self.rect().contains(self.mapFromGlobal(ev.globalPosition().toPoint()))
            except Exception: inside = True
            if not inside and QApplication.activeModalWidget() is None: self.hide()   # click-away closes; the click goes on
            return False
        if t == QEvent.Type.KeyPress and self.isVisible() and ev.key() == Qt.Key.Key_Escape:
            self.hide(); return True
        return False
