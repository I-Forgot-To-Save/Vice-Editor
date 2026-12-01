"""v0.35 "Deck": a 3D ring of live page snapshots over frosted glass, and a 3D page turn between pages.

DeckView: open(cards, current, backdrop) with cards = [(page, title, subtitle, pixmap)]. The selected page sits in
front; the others recede around a ring, smaller, fainter and turned away (perspective via QTransform Y rotation),
so you see what is behind it. Wheel / arrow keys rotate, Enter or a click opens, Esc closes.
PageTurn: play(old_pixmap, new_pixmap) turns the old page away and the new one in, like a face of a rotating cube.
Both are pure paint widgets: they never touch the save.
"""
import math
from PyQt6.QtCore import Qt, QVariantAnimation, QEasingCurve, QRectF, QPointF
from PyQt6.QtGui import QPainter, QColor, QTransform, QFont, QPen, QPainterPath, QLinearGradient, QBrush
from PyQt6.QtWidgets import QWidget
import themes


def frosted(pix, factor=14):
    """Cheap glass blur: shrink hard, scale back up smoothly."""
    try:
        if pix is None or pix.isNull() is True: return pix
        w, h = int(pix.width()), int(pix.height())
    except (TypeError, ValueError): return None
    small = pix.scaled(max(1, w // factor), max(1, h // factor), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return small.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)


class DeckView(QWidget):
    def __init__(self, parent, on_pick):
        super().__init__(parent); self.on_pick = on_pick; self.cards = []; self.ring = 0.0; self.target = 0
        self.backdrop = None; self.anim = None; self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setMouseTracking(True); self.hide()

    # ---- control -------------------------------------------------------------------------------------------------
    def open(self, cards, current, backdrop):
        self.cards = list(cards); self.target = max(0, current); self.ring = float(self.target)
        self.backdrop = frosted(backdrop); self.setGeometry(self.parentWidget().rect()); self.show(); self.raise_(); self.setFocus(); self.update()

    def rotate_to(self, index):
        if not self.cards: return
        self.target = index
        self.anim = QVariantAnimation(self); self.anim.setStartValue(float(self.ring)); self.anim.setEndValue(float(index))
        self.anim.setDuration(320); self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._step); self.anim.start()

    def _step(self, v): self.ring = float(v); self.update()

    def step(self, delta): self.rotate_to(self.target + delta)

    def current(self):
        n = len(self.cards); return self.cards[round(self.target) % n] if n else None

    def choose(self):
        c = self.current(); self.hide()
        if c: self.on_pick(c[0])

    # ---- geometry --------------------------------------------------------------------------------------------------
    def _layout(self):
        """[(depth, index, transform, opacity, rect)] back to front."""
        n = len(self.cards)
        if not n: return []
        W, H = self.width(), self.height(); cw = min(560, W * 0.46); ch = cw * 0.62
        R = W * 0.36; step = 2 * math.pi / max(n, 7)
        out = []
        for i in range(n):
            d = (i - self.ring + n / 2) % n - n / 2              # signed distance around the ring
            th = d * step
            if abs(th) > math.pi * 0.62: continue                 # far side of the ring: hidden
            x = math.sin(th) * R; z = math.cos(th)
            scale = 0.55 + 0.45 * (z + 1) / 2
            t = QTransform(); t.translate(W / 2 + x, H * 0.46); t.rotate(-math.degrees(th) * 0.85, Qt.Axis.YAxis); t.scale(scale, scale)
            opacity = 0.18 + 0.82 * ((z + 1) / 2) ** 2.2
            out.append((z, i, t, opacity, QRectF(-cw / 2, -ch / 2, cw, ch)))
        return sorted(out)

    # ---- painting --------------------------------------------------------------------------------------------------
    def paintEvent(self, _):
        T = themes.CURRENT; p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.backdrop is not None and not self.backdrop.isNull(): p.drawPixmap(self.rect(), self.backdrop)
        tint = QColor(T['bg0']); tint.setAlpha(170 if T.get('dark', True) else 120); p.fillRect(self.rect(), tint)
        # floor glow
        g = QLinearGradient(QPointF(0, self.height() * 0.75), QPointF(0, self.height())); a = QColor(T['a1']); a.setAlpha(60); g.setColorAt(0, QColor(0, 0, 0, 0)); g.setColorAt(1, a)
        p.fillRect(self.rect(), QBrush(g))
        for z, i, t, op, r in self._layout():
            page, title, sub, pix = self.cards[i]
            p.save(); p.setTransform(t); p.setOpacity(op)
            path = QPainterPath(); rad = 0.0 if T['radius'] in ('0px', '2px') else 14.0; path.addRoundedRect(r, rad, rad)
            p.setClipPath(path)
            if pix is not None and not pix.isNull(): p.drawPixmap(r.toRect(), pix)
            else: p.fillRect(r, QColor(T['card']))
            p.setClipping(False)
            front = abs(i - (round(self.ring) % len(self.cards))) == 0
            pen = QPen(QColor(T['a1'] if front else T['line2']), 3 if front else 1); p.setPen(pen); p.drawPath(path)
            # mirrored reflection under the card
            p.setOpacity(op * 0.18); p.translate(0, r.height()); p.scale(1, -1)
            if pix is not None and not pix.isNull(): p.drawPixmap(QRectF(r.x(), -r.height() / 2 - 4, r.width(), r.height() * 0.35).toRect(), pix, pix.rect().adjusted(0, int(pix.height() * 0.65), 0, 0))
            p.restore()
        c = self.current()
        if c:
            f = QFont(T['head'], 22); f.setBold(True); p.setFont(f); p.setPen(QColor(T['text']))
            p.drawText(QRectF(0, self.height() * 0.80, self.width(), 40), Qt.AlignmentFlag.AlignHCenter, c[1].upper() if T.get('upper') == 'uppercase' else c[1])
            f2 = QFont(T['body'], 10); p.setFont(f2); p.setPen(QColor(T['muted']))
            p.drawText(QRectF(0, self.height() * 0.80 + 40, self.width(), 24), Qt.AlignmentFlag.AlignHCenter, f'{c[2]}   ·   wheel or ← → to turn · Enter to open · Esc to close')
        p.end()

    # ---- input -----------------------------------------------------------------------------------------------------
    def wheelEvent(self, e): self.step(-1 if e.angleDelta().y() > 0 else 1)

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key.Key_Left, Qt.Key.Key_Up): self.step(-1)
        elif k in (Qt.Key.Key_Right, Qt.Key.Key_Down, Qt.Key.Key_Tab): self.step(1)
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space): self.choose()
        elif k == Qt.Key.Key_Escape: self.hide()

    def mousePressEvent(self, e):
        pt = e.position()
        for z, i, t, op, r in reversed(self._layout()):            # front-most first
            inv, ok = t.inverted()
            if ok and r.contains(inv.map(pt)):
                if i == round(self.target) % len(self.cards): self.choose()
                else:
                    n = len(self.cards); d = (i - self.target + n / 2) % n - n / 2; self.rotate_to(self.target + round(d))
                return
        self.hide()


class PageTurn(QWidget):
    """A short 3D turn between two page snapshots (transparent for the mouse)."""
    def __init__(self, parent):
        super().__init__(parent); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.old = self.new = None; self.t = 1.0; self.anim = None; self.direction = 1; self.hide()

    def play(self, old, new, direction=1, duration=260):
        self.cancel()
        if old is None or new is None or old.isNull() or new.isNull(): return
        self.old, self.new, self.direction, self.t = old, new, direction, 0.0
        self.setGeometry(self.parentWidget().rect()); self.show(); self.raise_()
        self.anim = QVariantAnimation(self); self.anim.setStartValue(0.0); self.anim.setEndValue(1.0); self.anim.setDuration(duration)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic); self.anim.valueChanged.connect(self._step); self.anim.finished.connect(self.cancel); self.anim.start()

    def cancel(self):
        if self.anim is not None:
            self.anim.stop()
            self.anim.deleteLater()
            self.anim = None
        self.old = self.new = None
        self.hide()

    def _step(self, v): self.t = float(v); self.update()

    def paintEvent(self, _):
        if self.old is None: return
        T = themes.CURRENT; p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.drawPixmap(self.rect(), self.new); W, H = self.width(), self.height(); s = self.direction
        for pix, ang, op in ((self.old, -s * 70 * self.t, 1 - self.t), (self.new, s * 70 * (1 - self.t), self.t)):
            t = QTransform(); t.translate(W / 2 - s * W * 0.18 * (self.t if pix is self.old else self.t - 1), H / 2); t.rotate(ang, Qt.Axis.YAxis)
            sc = 0.92 + 0.08 * (op); t.scale(sc, sc)
            p.save(); p.setTransform(t); p.setOpacity(max(0.0, min(1.0, op)) ** 0.7)
            p.drawPixmap(QRectF(-W / 2, -H / 2, W, H).toRect(), pix); p.restore()
        p.end()
