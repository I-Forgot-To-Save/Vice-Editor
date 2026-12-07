"""In-window questions (v1.36): yes/no questions, notices and choices as a game-style card over the editor window.

CardBox is a drop-in for QMessageBox in app.py: question() / information() / warning() keep the same arguments and
return the same StandardButton values, so the call sites stay as they are. choose() covers the few boxes with their
own buttons. Enter = the first (yes) button, Esc = No / Close; the pad's confirm and back buttons do the same because
the card is a dialog. In offscreen runs (tests) it defers to QMessageBox, so the tests' stubs keep working.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (QApplication, QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

SB = QMessageBox.StandardButton


class Card(QDialog):
    def __init__(self, parent, title, text, buttons, danger=False):
        win = parent.window() if parent is not None else None
        super().__init__(win)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(title); self.result_value = None; self.host = win
        if win is not None: self.setGeometry(win.frameGeometry())
        outer = QVBoxLayout(self); outer.addStretch(1); row = QHBoxLayout(); outer.addLayout(row); outer.addStretch(1)
        card = QFrame(); card.setObjectName('detailpanel'); card.setFixedWidth(min(720, max(480, (win.width() - 120) if win else 640)))
        row.addStretch(1); row.addWidget(card); row.addStretch(1); self.card = card
        v = QVBoxLayout(card); v.setContentsMargins(30, 24, 30, 24); v.setSpacing(12)
        sub = QLabel('CHECK' if danger else 'VICE SAVE EDITOR'); sub.setObjectName('fieldlabel'); v.addWidget(sub)
        t = QLabel(str(title).upper()); t.setObjectName('detailtitle'); t.setProperty('size', 'm'); t.setWordWrap(True); v.addWidget(t)
        body = QLabel(str(text)); body.setObjectName('detailvalue'); body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        if str(text).count('\n') > 14 or len(str(text)) > 900:      # long reports scroll inside the card
            area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame)
            holder = QWidget(); hv = QVBoxLayout(holder); hv.setContentsMargins(0, 0, 8, 0); hv.addWidget(body)
            area.setWidget(holder); area.setMinimumHeight(min(460, int((win.height() if win else 700) * 0.55))); v.addWidget(area)
        else: v.addWidget(body)
        brow = QHBoxLayout(); v.addLayout(brow); brow.addStretch(1); self.buttons = []
        for i, (label, value) in enumerate(buttons):
            b = QPushButton(label); b.setMinimumHeight(44); b.setMinimumWidth(130)
            if i == 0: b.setObjectName('primary'); b.setDefault(True)
            b.clicked.connect(lambda _=False, x=value: self.done_with(x)); brow.addWidget(b); self.buttons.append(b)
        self.escape_value = buttons[-1][1]
        if self.buttons: self.buttons[0].setFocus()

    def done_with(self, value):
        self.result_value = value; self.accept()

    def reject(self):
        if self.result_value is None: self.result_value = self.escape_value
        super().reject()

    def paintEvent(self, _):
        p = QPainter(self); p.fillRect(self.rect(), QColor(0, 0, 0, 190))
        pal = QWidget.palette(self.host if self.host is not None else self)   # the main window's own .palette is the search palette widget
        p.fillRect(self.card.geometry(), pal.color(pal.ColorRole.Window))


def _offscreen(parent):
    return QApplication.platformName() == 'offscreen' or parent is None


def choose(parent, title, text, options, cancel='Cancel'):
    """Pick one of options (labels). Returns the label, or None for Cancel / Esc."""
    if _offscreen(parent): return None
    d = Card(parent, title, text, [(o, o) for o in options] + [(cancel, None)]); d.exec(); return d.result_value


class CardBox(QMessageBox):
    """QMessageBox with question / information / warning shown as cards in the window."""

    @staticmethod
    def question(parent, title, text, buttons=SB.Yes | SB.No, defaultButton=SB.NoButton):
        if _offscreen(parent): return QMessageBox.question(parent, title, text, buttons, defaultButton)
        opts = [(lbl, b) for lbl, b in (('Yes', SB.Yes), ('OK', SB.Ok), ('Save', SB.Save), ('No', SB.No),
                                         ('Discard', SB.Discard), ('Cancel', SB.Cancel)) if buttons & b]
        d = Card(parent, title, text, opts or [('Yes', SB.Yes), ('No', SB.No)]); d.exec(); return d.result_value

    @staticmethod
    def information(parent, title, text, buttons=SB.Ok, defaultButton=SB.NoButton):
        if _offscreen(parent): return QMessageBox.information(parent, title, text, buttons, defaultButton)
        d = Card(parent, title, text, [('OK', SB.Ok)]); d.exec(); return SB.Ok

    @staticmethod
    def warning(parent, title, text, buttons=SB.Ok, defaultButton=SB.NoButton):
        if _offscreen(parent): return QMessageBox.warning(parent, title, text, buttons, defaultButton)
        d = Card(parent, title, text, [('OK', SB.Ok)], danger=True); d.exec(); return SB.Ok
