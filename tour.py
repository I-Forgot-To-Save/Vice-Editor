"""First-run tour (v1.29): three game-style cards over the window: open, change, save/export.

Shown once on the first start (setting 'tour_done'), and any time from Themes > Show the tour. Enter / Space / the
pad's confirm button go to the next card, Esc / back skips. It is part of the window, not a pop-up.
"""
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

STEPS = (
    ('OPEN YOUR SAVE', 'STEP 1 OF 3',
     'Click Open save… (Ctrl+O) or drop a decrypted save ZIP on the window. Vice works on saves already decrypted by a '
     'service such as GarlicSaves. Your last five saves are listed on the start screen.'),
    ('CHANGE ANYTHING', 'STEP 2 OF 3',
     'Pick a section along the top (Q / E, or L1 / R1 on a controller) and a page on the left. Pick something in a '
     'list and its panel shows what you can do with it. Nothing is written yet, and Undo (Ctrl+Z) takes any change back. '
     'F11 or the View button hides everything but the page.'),
    ('SAVE OR EXPORT', 'STEP 3 OF 3',
     'Review changes on the Overview lists what you changed. Export writes a new file for re-encryption; Save replaces '
     'the opened file after making a checked backup. Test one change at a time on a save you can lose.'),
)


class Tour(QWidget):
    """A full-window scrim with one card in the middle."""

    def __init__(self, host, on_done):
        super().__init__(host)
        self.host, self.on_done, self.step = host, on_done, 0
        self.setObjectName('tour'); self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)   # v1.39: not a D-pad stop itself
        card = QFrame(self); card.setObjectName('detailpanel'); card.setFixedWidth(640); self.card = card
        v = QVBoxLayout(card); v.setContentsMargins(32, 26, 32, 26); v.setSpacing(14)
        self.sub = QLabel(); self.sub.setObjectName('fieldlabel'); v.addWidget(self.sub)
        self.title = QLabel(); self.title.setObjectName('detailtitle'); v.addWidget(self.title)
        self.text = QLabel(); self.text.setObjectName('detailvalue'); self.text.setWordWrap(True); v.addWidget(self.text)
        row = QHBoxLayout(); v.addLayout(row)
        self.skip = QPushButton('Skip the tour'); self.skip.clicked.connect(self.finish); row.addWidget(self.skip)
        row.addStretch(1)
        self.next = QPushButton('Next'); self.next.setObjectName('primary'); self.next.setMinimumHeight(44)
        self.next.clicked.connect(self.advance); row.addWidget(self.next)
        outer = QVBoxLayout(self); outer.addStretch(1); h = QHBoxLayout(); h.addStretch(1); h.addWidget(card); h.addStretch(1)
        outer.addLayout(h); outer.addStretch(1)
        host.installEventFilter(self)
        self.show_step()

    def show_step(self):
        title, sub, text = STEPS[self.step]
        self.title.setText(title); self.sub.setText(sub); self.text.setText(text)
        self.next.setText('Start editing' if self.step == len(STEPS) - 1 else 'Next')

    def advance(self):
        if self.step >= len(STEPS) - 1: self.finish(); return
        self.step += 1; self.show_step()

    def finish(self):
        self.host.removeEventFilter(self); self.hide(); self.deleteLater(); self.on_done()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space): self.advance()
        elif e.key() == Qt.Key.Key_Escape: self.finish()
        else: super().keyPressEvent(e)

    def eventFilter(self, obj, e):
        if obj is self.host and e.type() == QEvent.Type.Resize: self.setGeometry(self.host.rect())
        return False

    def paintEvent(self, _):
        p = QPainter(self); p.fillRect(self.rect(), QColor(0, 0, 0, 205))   # flat scrim, no blur
        pal = self.host.palette(); p.fillRect(self.card.geometry(), pal.color(pal.ColorRole.Window))   # keep the palette alive       # solid card even in see-through styles


def show(window, force=False):
    """Show the tour on window (once, unless force). Returns the Tour or None."""
    s = window.settings
    if not force and s.value('tour_done', False) in (True, 'true', '1', 1): return None
    def done():
        s.setValue('tour_done', True); window.tour = None
    host = window.centralWidget() or window
    t = Tour(host, done); t.setGeometry(host.rect()); t.show(); t.raise_(); t.setFocus(); window.tour = t
    return t
