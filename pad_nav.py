"""v1.02 what each controller button does in the editor (gamepad.py reads the pad).

LB / RB  section tab         LT / RT  page in the list        D-pad / left stick  move between controls
A        press / open / pick B        back (close popup or dialog) X  undo                Y  search
Start    Export menu         Select / Share  open a save      right stick  scroll the page
Directions move to the nearest control that way on screen; A opens a dropdown's list, A again picks.
"""
from PyQt6.QtCore import Qt, QEvent, QPoint
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import (QApplication, QAbstractButton, QComboBox, QAbstractItemView, QLineEdit, QAbstractSpinBox,
                             QAbstractSlider, QPlainTextEdit, QTextEdit, QScrollArea, QDialog, QMenu, QWidget, QTabBar,
                             QTabWidget)

SYNTH = 0x5A5A   # marks key events we made, so the keyboard detector ignores them


def key(target, k, mods=Qt.KeyboardModifier.NoModifier):
    for t in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        e = QKeyEvent(t, k, mods); e.setAccepted(False)
        QApplication.sendEvent(target, e)


def _focusable(w):
    return (w.isVisible() and w.isEnabled() and w.focusPolicy() & Qt.FocusPolicy.TabFocus
            and not isinstance(w, QScrollArea) and w.window() is not None)


def move_focus(start, forward=True):
    """Next / previous control in tab order inside the same window (wraps)."""
    win = (start.window() if start else QApplication.activeWindow())
    if win is None: return
    w = start or win
    for _ in range(4000):
        w = w.nextInFocusChain() if forward else w.previousInFocusChain()
        if w is None or w is start: break
        if w.window() is win and _focusable(w) and not (start and start.isAncestorOf(w)):
            w.setFocus(Qt.FocusReason.TabFocusReason); reveal(w); return w
    return None


def _candidates(top):
    """Controls a direction can land on in window `top`: visible, enabled, focusable, not the inner editor of a
    dropdown or number box (the box itself is the stop), not inside a closed page."""
    out = []
    for w in top.findChildren(QWidget):
        if not _focusable(w) or w.window() is not top or isinstance(w, QTabWidget): continue   # its tab strip is the stop
        p = w.parentWidget()
        if isinstance(p, (QComboBox, QAbstractSpinBox)): continue
        if p is not None and isinstance(p.parentWidget(), QAbstractItemView) and not isinstance(w, QAbstractItemView): continue   # cell editors
        out.append(w)
    return out


def _rect(w):
    from PyQt6.QtCore import QRect
    g = w.mapToGlobal(QPoint(0, 0)); return QRect(g.x(), g.y(), w.width(), w.height())


def move_dir(start, direction, top=None, within=None):
    """v1.02.1: game-style move: the nearest control in `direction` on screen (not the Tab order).
    Score = distance along the direction + 3 x sideways offset, with overlap on the cross axis preferred."""
    top = top or start.window(); r = _rect(start); best = None
    for w in _candidates(top):
        if w is start or start.isAncestorOf(w) or w.isAncestorOf(start): continue
        if within is not None and (w is within or not within.isAncestorOf(w)): continue      # v1.39: stay inside an overlay
        c = _rect(w)
        if direction == 'down':  gap = c.top() - r.bottom(); side = _offset(r.left(), r.right(), c.left(), c.right())
        elif direction == 'up':  gap = r.top() - c.bottom(); side = _offset(r.left(), r.right(), c.left(), c.right())
        elif direction == 'right': gap = c.left() - r.right(); side = _offset(r.top(), r.bottom(), c.top(), c.bottom())
        else:                    gap = r.left() - c.right(); side = _offset(r.top(), r.bottom(), c.top(), c.bottom())
        if gap < -4: continue                                   # not in that direction
        score = max(gap, 0) + 3 * side
        if best is None or score < best[0]: best = (score, w)
    if best is None: return None
    best[1].setFocus(Qt.FocusReason.TabFocusReason); reveal(best[1]); return best[1]


def _offset(a0, a1, b0, b1):
    """Sideways distance between two spans; 0 when they overlap."""
    return 0 if b1 >= a0 and b0 <= a1 else min(abs(b0 - a1), abs(a0 - b1))


def reveal(w):
    p = w.parentWidget()
    while p is not None:
        if isinstance(p, QScrollArea) and not isinstance(p, QAbstractItemView):
            p.ensureWidgetVisible(w, 40, 60); return
        p = p.parentWidget()


def handle(win, b):
    popup = QApplication.activePopupWidget()
    fw = QApplication.focusWidget()
    active = QApplication.activeWindow()
    dialog = active is not None and active is not win
    if popup is not None:                                    # open dropdown list or menu
        target = popup.focusWidget() or popup
        k = {'up': Qt.Key.Key_Up, 'down': Qt.Key.Key_Down, 'left': Qt.Key.Key_Left, 'right': Qt.Key.Key_Right,
             'a': Qt.Key.Key_Return, 'b': Qt.Key.Key_Escape}.get(b)
        if k is not None: key(target, k)
        return
    tour = getattr(win, 'tour', None)                         # v1.29 tour; v1.39 every overlay (review, checklist)
    if tour is not None and not dialog:
        inside = fw is not None and fw is not tour and tour.isAncestorOf(fw)
        if b in ('up', 'down', 'left', 'right'):                 # D-pad moves between the overlay's buttons only
            if not inside: _first(tour)
            else: move_dir(fw, b, within=tour)
        elif b == 'a':
            if inside and isinstance(fw, QAbstractButton): fw.animateClick()
            else: tour.advance()
        elif b == 'b': tour.finish()
        return
    if b in ('lb', 'rb') and not dialog:
        if hasattr(win, 'menu_tabs') and win.menu_tabs.isVisible(): win.menu_tab(win.menu_tabs.step(-1 if b == 'lb' else 1))
        else: win.pad_page(-1 if b == 'lb' else 1, across=True)
        return
    if b in ('lt', 'rt') and not dialog: win.pad_page(-1 if b == 'lt' else 1); return
    if b == 'x' and dialog and isinstance(fw, QAbstractItemView):   # v1.07: pick one more / drop one (like Ctrl+click)
        i, sm = fw.currentIndex(), fw.selectionModel()
        if not i.isValid(): return
        if not getattr(fw, '_pad_multi', False):                    # first press: keep this one and start a multi-pick
            fw._pad_multi = True
            if not sm.isSelected(i): sm.select(i, sm.SelectionFlag.Select | sm.SelectionFlag.Rows)
        else: sm.select(i, sm.SelectionFlag.Toggle | sm.SelectionFlag.Rows)
        return
    if b == 'x' and not dialog: win.undo(); return
    if b == 'y' and not dialog: win.open_palette(); return
    if b == 'start' and not dialog: win.export_button.showMenu(); return
    if b == 'back' and not dialog: win.set_focus_mode(not win.focus_mode); return   # v1.09: View / Share = focus mode
    if b == 'b':
        if dialog: key(fw or active, Qt.Key.Key_Escape)
        elif fw is not None and fw.window() is win: fw.clearFocus()
        return
    if fw is None or (active is not None and fw.window() is not active):
        if b in ('up', 'down', 'left', 'right', 'a'): _first(win.stack.currentWidget() if (active or win) is win else active)
        return
    if b == 'a':
        if isinstance(fw, QAbstractButton): fw.animateClick()
        elif isinstance(fw, QComboBox): fw.showPopup()
        else: key(fw, Qt.Key.Key_Return)
        return
    vertical = b in ('up', 'down'); fwd = b in ('down', 'right')
    if isinstance(fw, QAbstractItemView) and vertical:          # v1.07: let the list move its cursor (trees skip
        before = fw.currentIndex()                                 # folders and files that cannot be picked)
        multi = Qt.KeyboardModifier.ControlModifier if getattr(fw, '_pad_multi', False) else Qt.KeyboardModifier.NoModifier
        key(fw, Qt.Key.Key_Down if fwd else Qt.Key.Key_Up, multi)  # while multi-picking, moving keeps the picks
        if fw.currentIndex() != before and fw.currentIndex().isValid(): return
    if isinstance(fw, QTabBar) and not vertical:                # v1.04: sub-tabs switch with left / right
        j = fw.currentIndex() + (1 if fwd else -1)
        while 0 <= j < fw.count() and not fw.isTabEnabled(j): j += 1 if fwd else -1
        if 0 <= j < fw.count(): fw.setCurrentIndex(j); return
    if isinstance(fw, (QAbstractSpinBox, QAbstractSlider)) and not vertical:   # sliders / number boxes: left-right change the value
        key(fw, Qt.Key.Key_Right if fwd else Qt.Key.Key_Left); return
    if isinstance(fw, (QPlainTextEdit, QTextEdit)) and vertical:
        key(fw, Qt.Key.Key_Down if fwd else Qt.Key.Key_Up); return
    move_dir(fw, b, active if active is not None else win) or None


def _first(container):
    """Focus the top-left control inside `container` (the current page, or a dialog)."""
    top = container.window()
    inside = [w for w in _candidates(top) if w is not container and (container is top or container.isAncestorOf(w))]
    if not inside: return None
    w = min(inside, key=lambda x: (_rect(x).top() // 12, _rect(x).left()))
    w.setFocus(Qt.FocusReason.TabFocusReason); reveal(w); return w


def scroll_page(win, dy):
    page = win.stack.currentWidget() if hasattr(win, 'stack') else None
    if getattr(win, 'tour', None) is not None: page = win.tour       # v1.39: the right stick scrolls an open overlay
    area = page if isinstance(page, QScrollArea) else (page.findChild(QScrollArea) if page else None)
    if area is not None:
        bar = area.verticalScrollBar(); bar.setValue(bar.value() + int(dy * 28))
