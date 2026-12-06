"""v1.08 page re-layout pass: turns the old row-of-controls layouts into game-menu blocks on every page at once.

Runs once after the pages are built. It only moves existing widgets into new containers (no widget is recreated, so
every handler and reference keeps working):
- an action row (a row holding only buttons) becomes a wrapping group of big action tiles;
- a field row (a caption, then inputs, then buttons) becomes a full-width setting bar: caption on the left in small
  capitals, the inputs stretched, the buttons on the right, like the game's '< value >' rows.
Rows inside dialogs and rows built later (refreshes) are left alone.
"""
from PyQt6.QtWidgets import (QHBoxLayout, QVBoxLayout, QGridLayout, QLayout, QWidget, QFrame, QPushButton, QLabel, QLineEdit,
                             QComboBox, QAbstractSpinBox, QCheckBox, QSizePolicy, QToolButton)
from PyQt6.QtCore import Qt
from theme import FlowLayout

INPUTS = (QLineEdit, QComboBox, QAbstractSpinBox)


def _items(lay):
    return [lay.itemAt(i) for i in range(lay.count())]


def _kind(lay):
    """'actions', 'field' or None for one QHBoxLayout."""
    ws = [it.widget() for it in _items(lay) if it.widget() is not None]
    if any(it.layout() is not None for it in _items(lay)): return None
    ws = [w for w in ws if not (isinstance(w, QLabel) and not w.text())]
    if not ws: return None
    buttons = [w for w in ws if isinstance(w, (QPushButton, QToolButton))]
    if len(buttons) >= 2 and all(isinstance(w, (QPushButton, QToolButton, QCheckBox)) for w in ws): return 'actions'
    if isinstance(ws[0], QLabel) and any(isinstance(w, INPUTS) for w in ws[1:]) and all(
            isinstance(w, INPUTS + (QPushButton, QToolButton, QCheckBox, QLabel)) for w in ws[1:]): return 'field'
    return None


def _empty(lay):
    """Take every item out of `lay`; returns the widgets in order (stretches and spacers dropped)."""
    out = []
    while lay.count():
        it = lay.takeAt(0)
        if it.widget() is not None: out.append(it.widget())
    return out


def _actions(lay):
    box = QWidget(); box.setObjectName('actiontiles')
    flow = FlowLayout(box, spacing=10)
    for w in _empty(lay):
        if isinstance(w, QPushButton) and w.objectName() not in ('primary', 'iconbtn', 'glyphbtn'): w.setObjectName('tile')
        if isinstance(w, QPushButton): w.setMinimumHeight(44)
        flow.addWidget(w)
    lay.addWidget(box, 1)


def _field(lay):
    bar = QFrame(); bar.setObjectName('fieldrow'); h = QHBoxLayout(bar); h.setContentsMargins(16, 8, 10, 8); h.setSpacing(10)
    ws = _empty(lay); cap = ws[0]
    cap.setObjectName('fieldlabel'); cap.setMinimumWidth(150); cap.setText(cap.text().upper()) if cap.text().isascii() and len(cap.text()) < 40 else None
    h.addWidget(cap)
    for w in ws[1:]:
        h.addWidget(w, 1 if isinstance(w, INPUTS) else 0)
    lay.addWidget(bar, 1)


def polish(root):
    """Apply the pass to every row layout under widget `root`. Returns (action rows, field rows) changed."""
    counts = [0, 0]
    seen = set()

    def walk(lay):
        if lay is None or id(lay) in seen: return
        seen.add(id(lay))
        for it in _items(lay):
            if it.layout() is not None: walk(it.layout())
            elif it.widget() is not None and it.widget().layout() is not None and not it.widget().isWindow():
                walk(it.widget().layout())
        if isinstance(lay, FlowLayout):                                 # already wrapping: just make its buttons tiles
            for it in _items(lay):
                w = it.widget()
                if isinstance(w, QPushButton) and w.objectName() == '': w.setObjectName('tile'); w.setMinimumHeight(44)
                elif isinstance(w, QLabel) and w.objectName() == 'muted' and w.text(): w.setObjectName('fieldlabel')
            counts[0] += 1
        elif isinstance(lay, QVBoxLayout):                              # a lone button on its own line
            for it in _items(lay):
                w = it.widget()
                if isinstance(w, QPushButton) and w.objectName() == '': w.setObjectName('tile'); w.setMinimumHeight(44)
        if isinstance(lay, QHBoxLayout) and not isinstance(lay, FlowLayout):
            k = _kind(lay)
            if k == 'actions': _actions(lay); counts[0] += 1
            elif k == 'field': _field(lay); counts[1] += 1

    walk(root.layout() if root.layout() is not None else None)
    for w in root.findChildren(QWidget):                               # pages wrapped in scroll areas etc.
        if w.layout() is not None and not w.isWindow(): walk(w.layout())
    return tuple(counts)
