"""Live 100% checklist (v1.35): every completion requirement, what is left and what it is worth, updated as you edit.

summary(save) gives the header button text; rows(save) the checklist (worth most first among the unfinished ones);
GO tells which editor page fixes a requirement. The overlay works like the review cards: Esc / back closes.
"""
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget

import completion

# page numbers in the editor's page list: Missions 24, Challenges 17, Collections 11, Completion 22
GO = {'story': 24, 'tasks': 24, 'challenges': 17, 'kenton_sets': 11, 'card_sets': 11, 'books': 11, 'underwater': 11,
      'waink_locations': 11, 'flamingos': 11}
PAGE_NAMES = {24: 'Missions', 17: 'Challenges', 11: 'Collections', 22: 'Completion'}


def _fmt(row, v):
    if row.unit == 'money': return f'${v:,.0f}'
    if row.unit == 'percent': return f'{v:.1f}%'
    return f'{v:,.0f}'


def rows(save):
    """[(row, done, left_text, worth, page)] with unfinished first, biggest share of 100% first."""
    r = completion.report(save)
    total = sum(x.weight for x in r['rows']) or 1
    out = []
    for x in r['rows']:
        done = x.percent >= 100
        left = '' if done else f'{_fmt(x, x.value)} of {_fmt(x, x.target)}'
        worth = x.weight * 100 / total * (1 - min(x.percent, 100) / 100)   # how much of 100% is still missing here
        out.append((x, done, left, worth, GO.get(x.key, 22)))
    out.sort(key=lambda t: (t[1], -t[3]))
    return r, out


def summary(save):
    r, rs = rows(save)
    pct = r['projected_percent'] if r['projected_percent'] is not None else r['recorded_percent']
    left = sum(1 for t in rs if not t[1])
    return pct, left, f'100%  ·  {pct:.1f}%  ·  {left} LEFT' if left else f'100%  ·  {pct:.1f}%  ·  ALL DONE'


class Checklist(QWidget):
    def __init__(self, host, save, go, on_close):
        super().__init__(host)
        self.host, self.on_close, self.go = host, on_close, go
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)   # v1.39: not a D-pad stop itself
        r, rs = rows(save); pct, left, _ = summary(save)
        outer = QVBoxLayout(self); outer.setContentsMargins(60, 36, 60, 36); outer.setSpacing(10)
        top = QHBoxLayout(); outer.addLayout(top)
        t = QLabel(f'100% CHECKLIST  ·  {pct:.1f}%'); t.setObjectName('detailtitle'); top.addWidget(t); top.addStretch(1)
        c = QPushButton('Close (Esc)'); c.setObjectName('primary'); c.clicked.connect(self.finish); top.addWidget(c)
        bar = QProgressBar(); bar.setObjectName('bigbar'); bar.setRange(0, 1000); bar.setValue(int(pct * 10)); bar.setTextVisible(False)
        outer.addWidget(bar)
        n = QLabel(f'{left} requirement(s) left, biggest share first. Recorded {r["recorded_percent"]:.2f}%; the number above '
                   'counts your staged edits too. The game works out its own figure when it loads the save.')
        n.setObjectName('detailvalue'); n.setWordWrap(True); outer.addWidget(n)
        area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame); outer.addWidget(area, 1)
        body = QWidget(); area.setWidget(body); g = QGridLayout(body); g.setHorizontalSpacing(16); g.setVerticalSpacing(6)
        g.setColumnStretch(1, 1); self.rows = rs; self.go_buttons = {}
        for i, (x, done, left_t, worth, page) in enumerate(rs):
            tick = QLabel('✓' if done else '○'); tick.setObjectName('statechip'); tick.setProperty('found', done); g.addWidget(tick, i, 0)
            lab = QLabel(x.label + ('' if done else f'  —  {left_t}')); lab.setObjectName('detailvalue' if not done else 'muted'); g.addWidget(lab, i, 1)
            w = QLabel('' if done else f'{worth:.1f}% left'); w.setObjectName('muted'); g.addWidget(w, i, 2)
            if not done:
                b = QPushButton(f'Go to {PAGE_NAMES[page]}'); b.clicked.connect(lambda _=False, p=page: self.jump(p)); g.addWidget(b, i, 3)
                self.go_buttons[x.key] = b
        g.setRowStretch(len(rs), 1)
        host.installEventFilter(self)

    def jump(self, page):
        self.finish(); self.go(page)

    def advance(self): self.finish()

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


def show(window, save):
    host = window.centralWidget() or window
    def done(): window.tour = None
    c = Checklist(host, save, lambda p: window.nav_pick(p, None), done)
    c.setGeometry(host.rect()); c.show(); c.raise_(); c.setFocus(); window.tour = c
    return c
