"""Review changes as before/after cards (v1.31), over the window like the tour (not a pop-up).

cards(lines) turns review.changes() lines such as 'Money: Bank checking 159,643 → 5,000,000' into
(kind, what, before, after) cards; lines without an arrow become plain cards. Esc, Close or the pad's back button
closes the view.
"""
import re
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout,
                             QWidget)

_NUM = re.compile(r'^(?P<what>.*\D)\s+(?P<a>-?[\d,.]+)$')


def card(line):
    """'Kind: what before → after' -> (kind, what, before, after); after is None for a line without an arrow."""
    if ' → ' not in line:
        kind, _, rest = line.partition(': ')
        return (kind, rest, None, None) if rest else ('', line, None, None)
    left, after = line.split(' → ', 1)
    kind, sep, rest = left.partition(': ')
    if not sep: kind, rest = '', left
    m = _NUM.match(rest)
    if m: what, before = m.group('what').strip(), m.group('a')
    elif rest.endswith((' none', ' removed')): what, before = rest.rsplit(' ', 1)        # v1.42: 'none → 200'
    else: what, before = '', rest
    return kind, what, before.strip().strip('"'), after.strip().strip('"')


def sections(saves, review, labels, histories):
    """[(slot name, [what you did], [cards])] for every snapshot with staged changes."""
    out = []
    for name, s in saves.items():
        if not s.edits: continue
        h = histories.get(name); done = [c.label for c in h.past] if h else []
        try: lines = [x for x in review(s, labels) if not x.startswith(('Blocks staged', 'Output size'))]
        except Exception as exc: lines = [f'Summary unavailable: {exc}']
        out.append((name, done, [card(x) for x in lines]))
    return out


class Review(QWidget):
    def __init__(self, host, data, on_close, title='YOUR CHANGES', note='Nothing is written until you Save or Export. Undo takes any of it back.'):
        super().__init__(host)
        self.host, self.on_close = host, on_close
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)   # v1.39: not a D-pad stop itself
        outer = QVBoxLayout(self); outer.setContentsMargins(60, 40, 60, 40)
        top = QHBoxLayout(); outer.addLayout(top)
        t = QLabel(title); t.setObjectName('detailtitle'); top.addWidget(t); top.addStretch(1)
        self.close_btn = QPushButton('Close (Esc)'); self.close_btn.setObjectName('primary'); self.close_btn.clicked.connect(self.finish)
        top.addWidget(self.close_btn)
        note = QLabel(note); note.setObjectName('detailvalue'); note.setWordWrap(True)
        outer.addWidget(note)
        area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame); outer.addWidget(area, 1)
        body = QWidget(); area.setWidget(body); v = QVBoxLayout(body); v.setSpacing(14)
        self.cards = []
        if not data:
            e = QLabel('Nothing to show: no differences found.' if title != 'YOUR CHANGES' else 'No changes yet. Edits you make show up here as before → after cards.'); e.setObjectName('detailvalue'); v.addWidget(e)
        for name, done, cards in data:
            h = QLabel(name.upper()); h.setObjectName('fieldlabel'); v.addWidget(h)
            if done:
                d = QLabel('You did: ' + ' · '.join(done[-12:])); d.setObjectName('detailvalue'); d.setWordWrap(True); v.addWidget(d)
            grid = QGridLayout(); grid.setSpacing(12); grid.setColumnStretch(0, 1); grid.setColumnStretch(1, 1); v.addLayout(grid)
            for i, (kind, what, before, after) in enumerate(cards):
                f = QFrame(); f.setObjectName('detailpanel'); c = QVBoxLayout(f); c.setContentsMargins(16, 12, 16, 12); c.setSpacing(4)
                k = QLabel((kind or 'Change').upper()); k.setObjectName('fieldlabel'); c.addWidget(k)
                if what: w = QLabel(what); w.setObjectName('detailvalue'); w.setWordWrap(True); c.addWidget(w)
                if after is not None:
                    row = QHBoxLayout(); c.addLayout(row)
                    b = QLabel(before or '—'); b.setObjectName('muted'); row.addWidget(b)
                    arrow = QLabel('→'); arrow.setObjectName('muted'); row.addWidget(arrow)
                    a = QLabel(after); a.setObjectName('bignumber'); a.setWordWrap(True); row.addWidget(a, 1)
                grid.addWidget(f, i // 2, i % 2); self.cards.append((kind, what, before, after))
        v.addStretch(1)
        host.installEventFilter(self)

    def advance(self): self.finish()      # pad confirm / back both close (pad_nav treats this like the tour)

    def finish(self):
        self.host.removeEventFilter(self); self.hide(); self.deleteLater(); self.on_close()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape: self.finish()
        else: super().keyPressEvent(e)

    def eventFilter(self, obj, e):
        if obj is self.host and e.type() == QEvent.Type.Resize: self.setGeometry(self.host.rect())
        return False

    def paintEvent(self, _):
        p = QPainter(self); pal = self.host.palette(); p.fillRect(self.rect(), pal.color(pal.ColorRole.Window)); p.fillRect(self.rect(), QColor(0, 0, 0, 60))


def show(window, data, **kw):
    host = window.centralWidget() or window
    def done(): window.tour = None
    r = Review(host, data, done, **kw); r.setGeometry(host.rect()); r.show(); r.raise_(); r.setFocus(); window.tour = r
    return r
