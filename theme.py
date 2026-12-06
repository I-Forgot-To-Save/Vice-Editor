"""v0.34 "Leonida dusk" look: style sheet, painted brand mark, collapsible navigation tree with sub-menus, filter chips.

Presentation only. The window keeps its logical page numbers (the hidden `nav` list); the tree just calls
`on_select(page, sub)` and the window decides what a sub-menu entry means (a category filter, a tab, ...).
"""
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRectF, QPointF, QSize, QRect, QPoint, QTimer
from PyQt6.QtGui import QPainter, QLinearGradient, QColor, QFont, QPainterPath, QPen, QBrush
from PyQt6.QtWidgets import QStyledItemDelegate, QFrame, QPushButton, QSizePolicy, QVBoxLayout, QWidget, QButtonGroup, QLayout, QGraphicsDropShadowEffect, QScrollArea

import themes
from language_packs import tr, mnemonic
# v0.35: colours come from the active theme (themes.CURRENT); STYLE is the default theme's sheet.
class _Tokens(dict):
    """Old colour names mapped onto the current theme's tokens (read at paint time)."""
    MAP = {'night': 'bg0', 'panel': 'rail', 'card': 'card2', 'line': 'line', 'line2': 'line2', 'text': 'text', 'muted': 'muted',
           'dim': 'dim', 'pink': 'a1', 'orange': 'a2', 'gold': 'a3', 'teal': 'focus'}
    def __getitem__(self, k): return themes.CURRENT[self.MAP.get(k, k)]
C = _Tokens()
STYLE = themes.build_style('Leonida Dusk')


def glow(widget, color=None, radius=26):
    """A coloured neon glow (drop shadow with no offset)."""
    e = QGraphicsDropShadowEffect(widget); e.setBlurRadius(radius); e.setOffset(0, 0); e.setColor(QColor(color or C['pink'])); widget.setGraphicsEffect(e)
    return e


class BrandMark(QWidget):
    """Painted logo: a striped retro sun setting behind 'VICE' in sunset gradient, 'SAVE EDITOR' in teal below."""
    def __init__(self, subtitle=''):
        super().__init__(); self.subtitle = subtitle; self.setFixedHeight(74); self.setMinimumWidth(180)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # sun: circle with horizontal gaps, clipped to its lower half fading into the rail
        cx, cy, r = 34, 34, 22
        sun = QLinearGradient(QPointF(cx, cy - r), QPointF(cx, cy + r))
        sun.setColorAt(0, QColor(C['gold'])); sun.setColorAt(0.5, QColor(C['orange'])); sun.setColorAt(1, QColor(C['pink']))
        path = QPainterPath(); path.addEllipse(QPointF(cx, cy), r, r)
        for i, y in enumerate(range(cy + 2, cy + r, 5)):
            cut = QPainterPath(); cut.addRect(QRectF(cx - r, y, 2 * r, 1.2 + i * 0.5)); path = path.subtracted(cut)
        p.fillPath(path, QBrush(sun))
        # VICE
        f = QFont('Bahnschrift', 26); f.setWeight(QFont.Weight.Black); f.setItalic(True); f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        text = QPainterPath(); text.addText(QPointF(64, 40), f, 'VICE')
        g = QLinearGradient(QPointF(64, 10), QPointF(150, 40)); g.setColorAt(0, QColor(C['pink'])); g.setColorAt(0.6, QColor(C['orange'])); g.setColorAt(1, QColor(C['gold']))
        p.setPen(QPen(QColor(255, 79, 163, 70), 5)); p.drawPath(text)          # soft outer glow
        p.setPen(Qt.PenStyle.NoPen); p.fillPath(text, QBrush(g))
        f2 = QFont('Bahnschrift', 8); f2.setWeight(QFont.Weight.Bold); f2.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3.2)
        p.setFont(f2); p.setPen(QColor(C['teal'])); p.drawText(QPointF(66, 56), 'SAVE EDITOR')
        if self.subtitle:
            f3 = QFont('Segoe UI', 8); p.setFont(f3); p.setPen(QColor(C['dim'])); p.drawText(QPointF(66, 70), self.subtitle)
        p.end()


class FlowLayout(QLayout):
    """Wrap child widgets as the available width changes."""
    def __init__(self, parent=None, spacing=6):
        super().__init__(parent); self._items = []; self._sp = spacing; self.setContentsMargins(0, 0, 0, 0)
    def addItem(self, item): self._items.append(item)
    def count(self): return len(self._items)
    def itemAt(self, i): return self._items[i] if 0 <= i < len(self._items) else None
    def takeAt(self, i): return self._items.pop(i) if 0 <= i < len(self._items) else None
    def expandingDirections(self): return Qt.Orientation(0)
    def hasHeightForWidth(self): return True
    def heightForWidth(self, w): return self._do(QRect(0, 0, w, 0), True)
    def setGeometry(self, rect): super().setGeometry(rect); self._do(rect, False)
    def sizeHint(self): return self.minimumSize()
    def minimumSize(self):
        s = QSize()
        for it in self._items:
            if not it.isEmpty():
                s = s.expandedTo(it.minimumSize())
        return s
    def _do(self, rect, test):
        x, y, line = rect.x(), rect.y(), 0
        parent = self.parentWidget()
        rtl = parent is not None and parent.layoutDirection() == Qt.LayoutDirection.RightToLeft
        for it in self._items:
            if it.isEmpty():
                continue
            hint = it.sizeHint()
            width = min(hint.width(), max(rect.width(), it.minimumSize().width()))
            if x + width > rect.x() + rect.width() and line:
                x = rect.x()
                y += line + self._sp
                line = 0
            height = it.heightForWidth(width) if it.hasHeightForWidth() else hint.height()
            if not test:
                left = rect.right() - (x - rect.x()) - width + 1 if rtl else x
                it.setGeometry(QRect(QPoint(left, y), QSize(width, height)))
            x += width + self._sp
            line = max(line, height)
        return y + line - rect.y()


class ChipBar(QWidget):
    """Exclusive pill buttons: chips([(key, label)]) then on_change(key). key None = 'All'."""
    def __init__(self, on_change):
        super().__init__(); self.setObjectName('chipbar'); self.on_change = on_change
        self.lay = FlowLayout(self); self.group = QButtonGroup(self); self.group.setExclusive(True); self.buttons = {}

    def set_chips(self, chips, current=None):
        for b in list(self.buttons.values()): self.group.removeButton(b); b.deleteLater()
        self.buttons = {}
        while self.lay.count(): self.lay.takeAt(0)
        for key, label in [(None, 'All')] + list(chips):
            b = QPushButton(mnemonic(label)); b.setObjectName('chip'); b.setCheckable(True); b.setCursor(Qt.CursorShape.PointingHandCursor); b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.clicked.connect(lambda _=False, k=key: self.on_change(k)); self.group.addButton(b); self.lay.addWidget(b); self.buttons[key] = b
        self.select(current)

    def select(self, key):
        b = self.buttons.get(key) or self.buttons.get(None)
        if b: b.setChecked(True)

    def current(self):
        return next((k for k, b in self.buttons.items() if b.isChecked()), None)


from icons import icon as asset_icon


class NavItem(QWidget):
    """A page entry, optionally with sub-entries that open below it while the page is active."""
    def __init__(self, tree, page, icon, text, subs=(), contents=None):
        super().__init__(); self.setObjectName('navsec'); self.tree, self.page, self.subs = tree, page, list(subs)
        l = QVBoxLayout(self); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)
        self.button = QPushButton(mnemonic(text)); self.button.setIcon(asset_icon(icon)); self.button.setObjectName('navbtn')
        self.button.setCheckable(True); self.button.setCursor(Qt.CursorShape.PointingHandCursor); self.button.setFocusPolicy(Qt.FocusPolicy.TabFocus)   # v1.02.1: the pad can reach the page list
        self.button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.button.clicked.connect(lambda: tree.on_select(page, None))
        # v0.65: optional lazy "in this save" drop-down. `contents()` -> [(label, key)] runs only when it is opened.
        self.contents, self.loaded_gen, self.open_list = contents, None, False
        if contents is None:
            l.addWidget(self.button)
        else:
            from PyQt6.QtWidgets import QHBoxLayout, QListWidget
            row = QHBoxLayout(); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(0); row.addWidget(self.button, 1)
            self.toggle_btn = QPushButton(); self.toggle_btn.setObjectName('navtoggle'); self.toggle_btn.setIcon(asset_icon('right'))
            self.toggle_btn.setToolTip(tr('Show what is in this save')); self.toggle_btn.setFixedWidth(26)
            self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.toggle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.toggle_btn.clicked.connect(self.toggle_contents); row.addWidget(self.toggle_btn); l.addLayout(row)
            self.list = QListWidget(); self.list.setObjectName('navcontents'); self.list.setMaximumHeight(220)
            self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.list.itemClicked.connect(self.pick_content); self.list.hide(); l.addWidget(self.list)
        self.sub_box = QWidget(); self.sub_box.setObjectName('navsubs'); sl = QVBoxLayout(self.sub_box); sl.setContentsMargins(0, 0, 0, 4); sl.setSpacing(0)
        self.sub_buttons = {}
        for key, label in self.subs:
            b = QPushButton(mnemonic(label)); b.setObjectName('navsub'); b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: tree.on_select(page, k)); sl.addWidget(b); self.sub_buttons[key] = b
        l.addWidget(self.sub_box); self.sub_box.setVisible(False)

    def toggle_contents(self):
        self.open_list = not self.open_list
        self.toggle_btn.setIcon(asset_icon('down' if self.open_list else 'right'))
        if self.open_list and self.loaded_gen != self.tree.generation: self.load_contents()
        self.list.setVisible(self.open_list)

    def load_contents(self):
        from PyQt6.QtWidgets import QListWidgetItem
        self.list.clear(); self.loaded_gen = self.tree.generation
        try: rows = list(self.contents() or [])
        except Exception as e: rows = [(f'Could not read: {e}', None)]
        if not rows: rows = [(tr('Open a save to see its contents') if not self.tree.has_save() else tr('Nothing here in this save'), None)]
        for label, key in rows[:400]:
            it = QListWidgetItem(label); it.setData(Qt.ItemDataRole.UserRole, key); it.setToolTip(label)
            if key is None: it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list.addItem(it)
        if len(rows) > 400: self.list.addItem(tr(f'… {len(rows) - 400} more on the page'))
        n = self.list.count(); self.list.setFixedHeight(min(220, max(1, n) * 24 + 6))

    def reset_contents(self):
        if self.contents is not None and self.open_list: self.load_contents()

    def pick_content(self, item):
        key = item.data(Qt.ItemDataRole.UserRole)
        if key is not None: self.tree.on_contents(self.page, key)

    def set_active(self, active, sub=None):
        if self.subs: self.sub_box.setVisible(active)
        for k, b in self.sub_buttons.items():
            on = active and k == sub
            if b.property('active') != on: b.setProperty('active', on); b.style().unpolish(b); b.style().polish(b)


class NavSection(QWidget):
    """Collapsible group: a letter-spaced header with a chevron and an animated body of NavItems."""
    def __init__(self, tree, title, expanded=True):
        super().__init__(); self.setObjectName('navsec'); self.title = title
        l = QVBoxLayout(self); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)
        self.header = QPushButton(); self.header.setObjectName('navsection'); self.header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header.clicked.connect(self.toggle); l.addWidget(self.header)
        self.body = QWidget(); self.body.setObjectName('navbody'); self.bl = QVBoxLayout(self.body); self.bl.setContentsMargins(0, 0, 0, 0); self.bl.setSpacing(1)
        l.addWidget(self.body); self.items = []; self.expanded = expanded; self.anim = None; self._label()

    def _label(self):
        self.header.setIcon(asset_icon('down' if self.expanded else 'right'))
        self.header.setText(mnemonic(self.title).upper())

    def add(self, item): self.items.append(item); self.bl.addWidget(item); return item

    def toggle(self):
        self.set_expanded(not self.expanded, animate=True)

    def set_expanded(self, on, animate=False):
        self.expanded = on; self._label()
        if not animate:
            self.body.setMaximumHeight(16777215); self.body.setVisible(on); return
        self.body.setVisible(True); full = self.body.sizeHint().height()
        self.anim = QPropertyAnimation(self.body, b'maximumHeight', self); self.anim.setDuration(180)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.setStartValue(0 if on else full); self.anim.setEndValue(full if on else 0)
        self.anim.finished.connect(lambda: (self.body.setVisible(self.expanded), self.body.setMaximumHeight(16777215)))
        self.anim.start()


class NavTree(QScrollArea):
    """Sidebar: sections -> items -> sub-items. `on_select(page, sub)` is called for every click."""
    def __init__(self, on_select):
        super().__init__(); self.setObjectName('railscroll'); self.setWidgetResizable(True); self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.on_select = on_select; inner = QWidget(); inner.setObjectName('navtree'); self.lay = QVBoxLayout(inner)
        self.lay.setContentsMargins(0, 0, 0, 0); self.lay.setSpacing(0); self.lay.addStretch(); self.setWidget(inner)
        self.sections = {}; self.items = {}
        self.generation = 0; self.on_contents = lambda page, key: on_select(page, None); self.has_save = lambda: False

    def invalidate(self):
        '''v0.65: the save changed; open drop-downs re-read it, closed ones read it when next opened.'''
        self.generation += 1
        for it in self.items.values(): it.reset_contents()

    def section(self, title, expanded=True):
        s = NavSection(self, title, expanded); self.lay.insertWidget(len(self.sections), s); self.sections[title] = s   # before the stretch
        if not expanded: s.set_expanded(False)
        return s

    def item(self, section, page, icon, text, subs=(), contents=None):
        it = section.add(NavItem(self, page, icon, text, subs, contents)); self.items[page] = it; return it

    def show_page(self, page, sub=None):
        for p, it in self.items.items():
            it.button.setChecked(p == page); it.set_active(p == page, sub)
        for s in self.sections.values():
            if page in [i.page for i in s.items] and not s.expanded: s.set_expanded(True)


class CommandPalette(QFrame):
    """Ctrl+K quick jump: a floating search over every page and sub-menu entry. `entries` = [(label, page, sub)];
    choosing one calls on_pick(page, sub)."""
    def __init__(self, parent, on_pick):
        from PyQt6.QtWidgets import QLineEdit, QListWidget
        super().__init__(parent); self.setObjectName('palette'); self.on_pick = on_pick; self.entries = []; self.shown = []
        l = QVBoxLayout(self); l.setContentsMargins(12, 12, 12, 12); l.setSpacing(8)
        self.edit = QLineEdit(); self.edit.setPlaceholderText(tr('Search pages and everything in this save (ammo, clothes, collectibles, stats…)')); l.addWidget(self.edit)
        self.list = QListWidget(); l.addWidget(self.list, 1)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.edit.textChanged.connect(self.refilter); self.edit.returnPressed.connect(self.choose); self.list.itemActivated.connect(lambda _: self.choose())
        self.edit.installEventFilter(self); self.list.installEventFilter(self); self.glow = glow(self, None, 40); self.hide()

    PER_FOLDER, MAX_ROWS = 25, 600   # v0.66: content search shows folders of results

    def set_entries(self, entries):
        """entries: (label, page, sub) for pages, or (label, page, sub, folder) for things in the save."""
        self.entries = [tuple(e) + (None,) * (4 - len(e)) for e in entries]

    def open(self, opener=None):
        self.opener = opener
        p = self.parentWidget(); w = min(680, p.width() - 80); self.setGeometry((p.width() - w) // 2, 70, w, min(560, p.height() - 100))
        self.edit.clear(); self.refilter(); self.show(); self.raise_(); self.edit.setFocus()
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None and hasattr(app, 'installEventFilter'): app.installEventFilter(self)   # v0.65: click-away closes

    def hideEvent(self, ev):
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None and hasattr(app, 'removeEventFilter'): app.removeEventFilter(self)
        super().hideEvent(ev)

    def dismiss(self):
        self.hide()
        if self.opener is not None:
            self.opener.setFocus()

    def refilter(self, *_):
        """Pages first; then (once something is typed) matches inside the save, grouped under folder headers.
        A word can match the name or its folder, so 'collectibles card' lists the trading cards."""
        from PyQt6.QtWidgets import QListWidgetItem
        q = self.edit.text().strip().lower().split(); self.list.clear(); self.shown = []
        def add(text, target, header=False):
            it = QListWidgetItem(text)
            if header:
                it.setFlags(Qt.ItemFlag.ItemIsEnabled); f = it.font(); f.setBold(True); it.setFont(f)
            self.list.addItem(it); self.shown.append(target)
        folders = {}
        for label, page, sub, folder in self.entries:
            if folder is None:
                if all(w in label.lower() for w in q): add(label, (page, sub))
            elif q and all(w in (label + ' ' + folder).lower() for w in q):
                folders.setdefault(folder, []).append((label, page, sub))
        rows = len(self.shown)
        for folder, items in sorted(folders.items(), key=lambda kv: 'unnamed' in kv[0].lower()):   # unnamed folders last
            if rows >= self.MAX_ROWS:
                add(tr('… more folders match: type more to narrow the search'), None, True); break
            add(f'▸ {folder}   ({len(items)})', None, True); rows += 1
            for label, page, sub in items[:self.PER_FOLDER]:
                add('      ' + label, (page, sub)); rows += 1
            if len(items) > self.PER_FOLDER:
                add(f'      … {len(items) - self.PER_FOLDER} more in {folder}: type more to narrow', None); rows += 1
        self._select_from(0, 1)

    def _select_from(self, start, step):
        i = start
        while 0 <= i < len(self.shown):
            if self.shown[i] is not None: self.list.setCurrentRow(i); return True
            i += step
        return False

    def _hide_if_unfocused(self):
        from PyQt6.QtWidgets import QApplication
        w = QApplication.focusWidget()
        if self.isVisible() and (w is None or not self.isAncestorOf(w)): self.hide()

    def choose(self):
        i = self.list.currentRow()
        if 0 <= i < len(self.shown) and self.shown[i] is not None:
            page, sub = self.shown[i]; self.hide(); self.on_pick(page, sub)

    def eventFilter(self, obj, ev):
        from PyQt6.QtCore import QEvent, QTimer
        t = ev.type()
        if t == QEvent.Type.MouseButtonPress and self.isVisible():
            # v0.65: a click anywhere outside the palette dismisses it (the click still goes through)
            try: inside = self.rect().contains(self.mapFromGlobal(ev.globalPosition().toPoint()))
            except Exception: inside = True
            if not inside: self.hide()
            return False
        if t == QEvent.Type.FocusOut and obj in (self.edit, self.list):
            QTimer.singleShot(0, self._hide_if_unfocused); return False
        if t == QEvent.Type.KeyPress:
            k = ev.key()
            if k == Qt.Key.Key_Escape: self.dismiss(); return True
            if k in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self.list.count():
                step = 1 if k == Qt.Key.Key_Down else -1
                self._select_from(self.list.currentRow() + step, step); return True
        return False


# v0.38: model-backed table for very long lists (the Stats page holds up to 23,760 rows). QTableWidget creates one
# item per cell (118,800 for Stats); this view only paints the visible rows. It keeps the QTableWidget calls the app
# uses (selectRow, currentRow, rowCount, columnCount, currentCellChanged, setRowHidden, columnWidth).
from PyQt6.QtCore import QAbstractTableModel, pyqtSignal
from PyQt6.QtWidgets import QTableView


class RowsModel(QAbstractTableModel):
    def __init__(self, headers):
        super().__init__(); self.headers = list(headers); self.rows = []; self.right_headers = set()
        self.edit_column = None
        self.edit_callback = None

    def rowCount(self, parent=None): return 0 if parent is not None and parent.isValid() else len(self.rows)
    def columnCount(self, parent=None): return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role not in (
                Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.EditRole):
            return None
        return str(self.rows[index.row()][index.column()])

    def flags(self, index):
        flags = super().flags(index)
        if index.isValid() and index.column() == self.edit_column:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if (role != Qt.ItemDataRole.EditRole or not index.isValid()
                or index.column() != self.edit_column or self.edit_callback is None):
            return False
        row, column = index.row(), index.column()
        display = self.edit_callback(row, str(value))
        if display is None:
            return False
        old = self.rows[row]
        self.rows[row] = old[:column] + (display,) + old[column + 1:]
        self.dataChanged.emit(index, index)
        return True

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.TextAlignmentRole and orientation == Qt.Orientation.Horizontal:
            right = section in getattr(self, 'right_headers', ())
            return (Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole) and orientation == Qt.Orientation.Horizontal and 0 <= section < len(self.headers):
            return tr(self.headers[section])
        return None

    def set_rows(self, rows):
        self.beginResetModel(); self.rows = [tuple(r) for r in rows]; self.endResetModel()


# v0.62: tables. Raw identifiers are for advanced users; numbers line up on the right like a spreadsheet.
ID_COLUMNS = {'Record ID', 'Payload ID', 'Preset ID', 'Stat ID', 'Item hash', 'Container ref', 'Id', 'Bits'}   # v0.77 + Bits
NUMERIC_COLUMNS = {'Amount', 'Full amount', 'Quantity', 'Cash', 'Bank', 'Balance', 'Stack limit', 'Current limit',
                   'Current', 'Earned weight', 'Pieces', 'Value'}


class NumberDelegate(QStyledItemDelegate):
    """Right-aligns a cell whose text is a number or an amount ($1,000, -5, 12.5%); other text stays left."""
    import re as _re
    NUMBER = _re.compile(r'^[≈~]?[-+−]?\$?[-+]?[\d,]+(\.\d+)?%?$')   # v0.77: ≈ / − amounts too

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if self.NUMBER.match((option.text or '').strip()):
            option.displayAlignment = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


class FastTable(QTableView):
    currentCellChanged = pyqtSignal(int, int, int, int)

    def __init__(self, headers):
        super().__init__(); self.rows_model = RowsModel(headers); self.setModel(self.rows_model)
        self.selectionModel().currentChanged.connect(
            lambda cur, prev: self.currentCellChanged.emit(cur.row(), cur.column(), prev.row(), prev.column()))

    def set_rows(self, rows):
        self.rows_model.set_rows(rows)
        for i in range(len(self.rows_model.rows)):
            if self.isRowHidden(i): self.setRowHidden(i, False)

    def currentRow(self):
        i = self.currentIndex(); return i.row() if i.isValid() else -1

    def rowCount(self): return len(self.rows_model.rows)
    def columnCount(self): return len(self.rows_model.headers)
    def setCurrentCell(self, row, col): self.setCurrentIndex(self.rows_model.index(row, col)) if row >= 0 else self.clearSelection()


# v0.38: searchable dropdown. Type any part of a name ("ele" -> '90 Elegy, "coupe" -> every coupe); the popup lists
# only matches. Each entry carries its own data, so filtering never changes what is picked. Optional group filter
# (a companion combo, e.g. vehicle class) narrows the list.
from PyQt6.QtWidgets import QComboBox, QCompleter, QMenu


class SearchCombo(QComboBox):
    def __init__(self, placeholder='Type to search…', all_label='All', *, exact_parts=False):
        super().__init__(); self.entries = []; self.group = None; self.all_label = all_label
        self.exact_parts = exact_parts
        self.category_menu = None
        self.longest_label = ''
        self.setEditable(True); self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert); self.setMaxVisibleItems(18)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(16)
        self.setAccessibleDescription(tr('Type to search, or open the dropdown to browse categories.'))
        self._prepare_picker_view(self.view())
        self.currentTextChanged.connect(self.setToolTip)
        c = QCompleter(self.model(), self); c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains); c.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        c.activated.connect(lambda t: self.setCurrentIndex(self.findText(t)))
        self.setCompleter(c); self.lineEdit().setPlaceholderText(tr(placeholder))
        self._prepare_picker_view(c.popup())
        self.lineEdit().textEdited.connect(lambda _: self._size_picker_view(c.popup()))
        self.group_box = QComboBox(); self.group_box.currentIndexChanged.connect(self._group_changed); self.group_box.setVisible(False)
        self.group_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.group_box.setMinimumContentsLength(12)
        self.group_box.currentTextChanged.connect(self.group_box.setToolTip)
        self._prepare_picker_view(self.group_box.view())

    @staticmethod
    def _prepare_picker_view(view):
        view.setTextElideMode(Qt.TextElideMode.ElideRight)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def _size_picker_view(self, view):
        screen_width = self.screen().availableGeometry().width()
        width = min(screen_width - 40, max(self.width(), self.fontMetrics().horizontalAdvance(self.longest_label) + 48))
        view.setMinimumWidth(width)

    def wheelEvent(self, event):
        # Scrolling down a page should not silently change a picker choice.
        event.ignore()

    def _open_flat_list(self):
        self._size_picker_view(self.view())
        super().showPopup()

    def showPopup(self):
        groups = {}
        for index in range(self.count()):
            group = self.itemData(index, Qt.ItemDataRole.UserRole + 1)
            groups.setdefault(group, []).append(index)
        if self.group is not None or not any(groups):
            self._open_flat_list()
            return

        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        menu.setMinimumWidth(min(360, self.width()))
        option = menu.addAction(tr('Browse all entries'))
        option.triggered.connect(lambda: QTimer.singleShot(0, self._open_flat_list))
        menu.addSeparator()
        for group in sorted(groups, key=lambda value: (value is None, str(value).casefold())):
            subgroup = menu.addMenu(tr(group) if group is not None else tr('Other'))
            subgroup.setToolTipsVisible(True)
            indexes = groups[group]
            subgroup.aboutToShow.connect(
                lambda sub=subgroup, key=group, rows=indexes: self._populate_category(sub, key, rows))
        self.category_menu = menu
        menu.aboutToHide.connect(menu.deleteLater)
        position = QPoint(0, self.height())
        if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            position.setX(self.width())
        menu.popup(self.mapToGlobal(position))

    def _populate_category(self, menu, group, indexes):
        if menu.actions():
            return
        if len(indexes) > 45 and group is not None:
            action = menu.addAction(tr('Open searchable list') + f' ({len(indexes):,})')
            action.triggered.connect(lambda: self._open_category(group))
            return
        indexes = sorted(indexes, key=lambda index: self.itemText(index).casefold())
        for index in indexes:
            label = self.itemText(index)
            action = menu.addAction(label.replace('&', '&&'))
            action.setToolTip(label)
            action.triggered.connect(lambda _, row=index: self._choose_popup_row(row))

    def _open_category(self, group):
        self.group_box.setCurrentIndex(self.group_box.findData(group))
        QTimer.singleShot(0, self._open_flat_list)

    def _choose_popup_row(self, row):
        self.setCurrentIndex(row)
        self.activated.emit(row)

    def set_entries(self, entries, keep=True):
        """entries: [(text, data, group or None)]. Rebuilds the list (and the group filter when groups are given)."""
        old = self.current_data() if keep else None
        self.entries = list(entries)
        groups = sorted({g for _, _, g in self.entries if g})
        self.group_box.blockSignals(True); self.group_box.clear()
        if groups:
            self.group_box.addItem(tr(self.all_label), None)
            for index, group in enumerate(groups, start=1):
                label = tr(group)
                self.group_box.addItem(label, group)
                self.group_box.setItemData(index, label, Qt.ItemDataRole.ToolTipRole)
        if self.group in groups:
            self.group_box.setCurrentIndex(self.group_box.findData(self.group))
        else:
            self.group = None
        self.group_box.blockSignals(False); self.group_box.setVisible(bool(groups))
        self._rebuild(old)

    def _group_changed(self, _):
        self.group = self.group_box.currentData()
        self._rebuild(self.current_data())

    def _rebuild(self, keep_data=None):
        self.blockSignals(True); self.clear()
        labels = []
        for label, data, group in self.entries:
            if self.group is not None and group != self.group:
                continue
            self.addItem(label, data)
            index = self.count()
            if isinstance(index, int):
                self.setItemData(index - 1, label, Qt.ItemDataRole.ToolTipRole)
                self.setItemData(index - 1, group, Qt.ItemDataRole.UserRole + 1)
            labels.append(label)
        self.longest_label = max(labels, key=len, default='')
        k = self.findData(keep_data) if keep_data is not None else -1
        self.setCurrentIndex(k if k >= 0 else (0 if self.count() else -1))
        self.blockSignals(False)
        text = self.currentText()
        if isinstance(text, str):
            self.setToolTip(text)
        self.currentIndexChanged.emit(self.currentIndex())   # pages listening (e.g. Game data) follow the filter

    def current_data(self):
        k, n = self.currentIndex(), self.count()
        if not isinstance(k, int) or not isinstance(n, int): return None   # stub Qt (headless smoke) placeholders
        return self.itemData(k) if 0 <= k < n else None

    def picked(self, what='an entry'):
        """Data of the entry the text names: exact text, else the only listed entry containing it. Raises ValueError."""
        text = self.currentText(); k = self.currentIndex(); n = self.count()
        if not isinstance(text, str) or not isinstance(n, int):   # stub Qt (headless smoke): first entry
            return self.entries[0][1] if self.entries else None
        text = text.strip().lower()
        if 0 <= k < n and self.itemText(k).lower() == text: return self.itemData(k)
        listed = [(self.itemText(n), self.itemData(n)) for n in range(self.count())]
        def matches_exact(candidate):
            parts = candidate.lower().split('  ·  ')
            if self.exact_parts:
                return any(part == text or (part.startswith('0x') and part[2:] == text) for part in parts)
            return parts[0] == text
        exact = [d for t, d in listed if t.lower() == text or matches_exact(t)]
        if self.exact_parts and len(exact) > 1:
            raise ValueError(f'"{self.currentText()}" matches multiple entries; pick {what} from the list')
        if exact: return exact[0]
        part = [d for t, d in listed if text and text in t.lower()]
        if len(part) == 1: return part[0]
        if part: raise ValueError(f'"{self.currentText()}" matches {len(part)} entries; pick {what} from the list')
        raise ValueError(f'Nothing matches "{self.currentText()}"; pick {what} from the list' if text else f'Pick {what} from the list')
