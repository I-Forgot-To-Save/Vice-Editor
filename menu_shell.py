"""v1.01 "Vice Menu" layout: a game-pause-menu shell around the editor's pages (inspired by GTA VI's menus, no assets).

Painted title header with sunset bands and two diagonal stripes, a row of section tabs (Q / E move between them),
the current section's pages in the left list, and key prompts bottom right. Only shown while the 'Vice Menu' theme is
on; every page, handler and page number is unchanged, so the other themes keep the old sidebar.
"""
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QFont, QPolygon
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton, QFrame, QSizePolicy
import themes

MENU_THEME = 'Vice Menu'


def active():
    return bool(themes.CURRENT.get('menu'))


class MenuHeader(QWidget):
    """Big italic title on hard sunset bands, two diagonal stripes, save info on the right."""
    def __init__(self, title='VICE SAVE EDITOR', subtitle=''):
        super().__init__(); self.title, self.subtitle, self.info = title, subtitle, ('', '')
        self.setFixedHeight(92); self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_info(self, line1, line2=''):
        if (line1, line2) != self.info: self.info = (line1, line2); self.update()

    def paintEvent(self, _):
        t = themes.CURRENT; p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(t['bg0']))
        for i, c in enumerate(t.get('bands', ())):                     # hard bands, no gradient
            p.fillRect(0, h - 14 - i * 14, w, 14, QColor(c))
        p.setPen(Qt.PenStyle.NoPen)
        x = w - 430
        stripes = {'pause': ((0, 38, t['a1']), (52, 14, t['a2'])), 'poster': ((0, 90, t['a1']),),
                   'outline': (), 'phone': (), 'cartoon': (), 'pixel': ()}.get(t.get('style', 'pause'), ())
        if t.get('style') in ('cartoon', 'phone'):                     # round sun instead of stripes
            p.setBrush(QColor(t['a2'])); p.setPen(QPen(QColor('#17171c'), 3) if t.get('style') == 'cartoon' else Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(w - 330, h - 4), 46, 46); p.setPen(Qt.PenStyle.NoPen)
        for dx, wid, col in stripes:
            p.setBrush(QColor(col)); p.drawPolygon(QPolygon([QPoint(x + dx, 0), QPoint(x + dx + wid, 0), QPoint(x + dx + wid - 62, h), QPoint(x + dx - 62, h)]))
        style = t.get('style', 'pause'); ink = QColor('#ffffff' if t.get('dark', True) else t['text'])
        fam = {'phone': 'Segoe UI Semibold', 'cartoon': 'Segoe UI Black', 'pixel': 'Consolas', 'outline': 'Bahnschrift'}.get(style, 'Impact')
        f = QFont(fam, 40 if style == 'poster' else 32 if style in ('phone', 'cartoon') else 34)
        f.setItalic(style == 'pause'); f.setBold(style in ('phone', 'cartoon', 'pixel', 'outline'))
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3 if style == 'pixel' else 1)
        path = QPainterPath(); path.addText(QPointF(28, 60 if style != 'poster' else 64), f, self.title)
        if style == 'outline':                                         # hollow letters
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(t['a1']), 2)); p.drawPath(path)
        elif style == 'cartoon':                                       # thick black outline, accent fill, hard shadow
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#17171c')); p.drawPath(path.translated(3, 4))
            p.setPen(QPen(QColor('#17171c'), 5)); p.setBrush(QColor(t['a1'])); p.drawPath(path)
            p.setPen(Qt.PenStyle.NoPen); p.drawPath(path)
        elif style == 'pixel':
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(t['a2'])); p.drawPath(path.translated(3, 3))
            p.setBrush(QColor(t['a1'])); p.drawPath(path)
        else:                                                          # pause / poster / phone: white with an echo
            p.setPen(Qt.PenStyle.NoPen)
            if style != 'phone': p.setBrush(QColor(t['a1'])); p.drawPath(path.translated(3, 3))
            p.setBrush(ink); p.drawPath(path)
        if self.subtitle:
            g = QFont('Segoe UI', 8); g.setBold(True); g.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
            p.setFont(g); p.setPen(QColor(t['muted'])); p.drawText(QPoint(32, 80), self.subtitle.upper())
        a = QFont('Segoe UI', 10); a.setBold(True); a.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.5)
        p.setFont(a); p.setPen(ink)
        p.drawText(self.rect().adjusted(0, 18, -28, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, self.info[0].upper())
        b = QFont('Consolas', 10); b.setBold(True); p.setFont(b); p.setPen(QColor(t['a1']))
        p.drawText(self.rect().adjusted(0, 40, -28, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, self.info[1])
        p.end()


def key_chip(text):
    k = QLabel(text); k.setObjectName('keychip'); k.setAlignment(Qt.AlignmentFlag.AlignCenter); return k


class SectionTabs(QFrame):
    """Category tabs across the top; Q / E chips at the ends. Emits picked(title)."""
    picked = pyqtSignal(str)

    def __init__(self):
        super().__init__(); self.setObjectName('menutabs')
        self.lay = QHBoxLayout(self); self.lay.setContentsMargins(28, 0, 28, 0); self.lay.setSpacing(4)
        self.lay.addWidget(key_chip('Q')); self.buttons = {}; self.current = None
        self.end = key_chip('E'); self.lay.addWidget(self.end); self.lay.addStretch(1)

    def add(self, title):
        b = QPushButton(title.replace('&&', '&').upper().replace('&', '&&')); b.setObjectName('menutab'); b.setCheckable(True)
        b.setCursor(Qt.CursorShape.PointingHandCursor); b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.clicked.connect(lambda _=False, t=title: self.picked.emit(t))
        self.lay.insertWidget(self.lay.indexOf(self.end), b); self.buttons[title] = b; return b

    def select(self, title):
        self.current = title
        for t, b in self.buttons.items(): b.setChecked(t == title)

    def visible_titles(self):
        return [t for t, b in self.buttons.items() if not b.isHidden()]

    def step(self, d):
        ts = self.visible_titles()
        if not ts: return None
        i = ts.index(self.current) if self.current in ts else 0
        return ts[(i + d) % len(ts)]


class PromptBar(QFrame):
    """Key prompts, bottom right: [(key, action)]."""
    def __init__(self, prompts):
        super().__init__(); self.setObjectName('menuprompts')
        l = QHBoxLayout(self); l.setContentsMargins(28, 6, 28, 8); l.setSpacing(8); l.addStretch(1)
        for key, what in prompts:
            l.addWidget(key_chip(key)); t = QLabel(what.upper()); t.setObjectName('prompttext'); l.addWidget(t); l.addSpacing(14)


# ---- v1.02 controller glyphs (drawn shapes, no logos) and device-aware prompts ----------------------------------
from PyQt6.QtCore import QRectF, QPointF
from PyQt6.QtGui import QPen, QPainterPath

FACE = {   # position -> (playstation shape, xbox letter, switch letter, colour)
    'a': ('cross', 'A', 'B', '#7aa7ff', '#5cc85c'), 'b': ('circle', 'B', 'A', '#ff6b6b', '#e8534f'),
    'x': ('square', 'X', 'Y', '#ff8fd0', '#4c8df0'), 'y': ('triangle', 'Y', 'X', '#45d6a0', '#f0c43a')}
SHOULDER = {'playstation': {'lb': 'L1', 'rb': 'R1', 'lt': 'L2', 'rt': 'R2', 'start': 'OPTIONS', 'back': 'CREATE'},
            'xbox': {'lb': 'LB', 'rb': 'RB', 'lt': 'LT', 'rt': 'RT', 'start': 'MENU', 'back': 'VIEW'},
            'switch': {'lb': 'L', 'rb': 'R', 'lt': 'ZL', 'rt': 'ZR', 'start': '+', 'back': '−'}}
SHOULDER['generic'] = SHOULDER['xbox']


class Glyph(QWidget):
    """One prompt icon: a key chip (keyboard) or a controller button for the detected pad."""
    def __init__(self, name, kind='keyboard'):
        super().__init__(); self.name = name; self.set_kind(kind)

    def set_kind(self, kind):
        self.kind = kind
        if kind == 'keyboard' or self.name not in FACE and self.name not in ('lb', 'rb', 'lt', 'rt', 'start', 'back', 'dpad'):
            f = QFont('Consolas', 9); f.setBold(True); from PyQt6.QtGui import QFontMetrics
            self.setFixedSize(QFontMetrics(f).horizontalAdvance(self._key_text()) + 14, 20)
        elif self.name in FACE or self.name == 'dpad': self.setFixedSize(22, 22)
        else:
            from PyQt6.QtGui import QFontMetrics
            f = QFont('Segoe UI', 7); f.setBold(True)
            self.setFixedSize(max(30, QFontMetrics(f).horizontalAdvance(SHOULDER[kind][self.name]) + 14), 20)
        self.update()

    def _key_text(self):
        return {'lb': 'Q', 'rb': 'E', 'lt': 'Ctrl PgUp', 'rt': 'Ctrl PgDn', 'a': 'Enter', 'b': 'Esc', 'x': 'Ctrl Alt Z', 'y': 'Ctrl K',
                'start': 'Ctrl S', 'back': 'Ctrl O', 'dpad': 'Tab'}.get(self.name, self.name)

    def paintEvent(self, _):
        t = themes.CURRENT; p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1); ink = QColor(t.get('bg0', '#08080c'))
        if self.kind == 'keyboard' or self.width() > 22 and self.name in FACE:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#ffffff')); p.drawRoundedRect(r, 3, 3)
            f = QFont('Consolas', 9); f.setBold(True); p.setFont(f); p.setPen(ink)
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, self._key_text()); p.end(); return
        if self.name in FACE:
            shape, xl, sl, ps_col, xb_col = FACE[self.name]
            p.setPen(QPen(QColor('#ffffff'), 1.5)); p.setBrush(QColor('#1b1b26')); p.drawEllipse(r)
            c = r.center()
            if self.kind == 'playstation':
                p.setPen(QPen(QColor(ps_col), 2)); p.setBrush(Qt.BrushStyle.NoBrush); s = 5
                if shape == 'cross': p.drawLine(QPointF(c.x() - s, c.y() - s), QPointF(c.x() + s, c.y() + s)); p.drawLine(QPointF(c.x() - s, c.y() + s), QPointF(c.x() + s, c.y() - s))
                elif shape == 'circle': p.drawEllipse(c, s, s)
                elif shape == 'square': p.drawRect(QRectF(c.x() - s + 0.5, c.y() - s + 0.5, 2 * s - 1, 2 * s - 1))
                else:
                    path = QPainterPath(); path.moveTo(c.x(), c.y() - s - 0.5); path.lineTo(c.x() + s + 0.5, c.y() + s - 1)
                    path.lineTo(c.x() - s - 0.5, c.y() + s - 1); path.closeSubpath(); p.drawPath(path)
            else:
                f = QFont('Segoe UI', 9); f.setBold(True); p.setFont(f)
                p.setPen(QColor(xb_col if self.kind != 'switch' else '#ffffff'))
                p.drawText(r, Qt.AlignmentFlag.AlignCenter, sl if self.kind == 'switch' else xl)
        elif self.name == 'dpad':
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#ffffff')); c = r.center()
            p.drawRect(QRectF(c.x() - 3, r.top() + 1, 6, r.height() - 2)); p.drawRect(QRectF(r.left() + 1, c.y() - 3, r.width() - 2, 6))
        else:
            label = SHOULDER[self.kind][self.name]
            p.setPen(QPen(QColor('#ffffff'), 1.5)); p.setBrush(QColor('#1b1b26'))
            rad = 9 if self.name in ('start', 'back') else 4
            if self.name in ('lt', 'rt'):
                path = QPainterPath(); path.addRoundedRect(r, 4, 4); p.drawPath(path)
            else: p.drawRoundedRect(r, rad, rad)
            f = QFont('Segoe UI', 7); f.setBold(True); p.setFont(f); p.setPen(QColor('#ffffff'))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, label)
        p.end()


KEYBOARD_PROMPTS = [(('Q', 'E'), 'Section'), (('Ctrl K',), 'Search'), (('Ctrl O',), 'Open'), (('Ctrl Alt Z',), 'Undo'), (('Ctrl S',), 'Save'), (('F11',), 'Focus')]
PAD_PROMPTS = [(('lb', 'rb'), 'Section'), (('lt', 'rt'), 'Page'), (('dpad',), 'Move'), (('a',), 'Select'), (('b',), 'Back'),
               (('x',), 'Undo'), (('y',), 'Search'), (('back',), 'Focus'), (('start',), 'Export')]


class DevicePrompts(QFrame):
    """Bottom prompt bar that redraws for the input in use: keyboard chips or the connected pad's buttons."""
    def __init__(self):
        super().__init__(); self.setObjectName('menuprompts'); self.kind = None
        self.lay = QHBoxLayout(self); self.lay.setContentsMargins(28, 6, 28, 8); self.lay.setSpacing(6)
        self.set_kind('keyboard')

    def set_kind(self, kind, name=''):
        if kind == self.kind and name == getattr(self, 'device_name', None): return
        self.kind, self.device_name = kind, name
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget(): it.widget().hide(); it.widget().deleteLater()
        dev = QLabel((name or 'Keyboard & mouse').upper()); dev.setObjectName('devicetext'); self.lay.addWidget(dev)
        self.lay.addStretch(1)
        for keys, what in (KEYBOARD_PROMPTS if kind == 'keyboard' else PAD_PROMPTS):
            for k in keys: self.lay.addWidget(Glyph(k, kind))
            t = QLabel(what.upper()); t.setObjectName('prompttext'); self.lay.addWidget(t); self.lay.addSpacing(12)


def tab_glyphs(tabs, kind):
    """Swap the Q / E chips at the ends of the section tabs for the pad's shoulder buttons (or back)."""
    for old, name, attr in ((tabs.lay.itemAt(0).widget(), 'lb', 'start_glyph'), (tabs.end, 'rb', 'end_glyph')):
        g = getattr(tabs, attr, None)
        if g is None:
            g = Glyph(name, kind); i = tabs.lay.indexOf(old); tabs.lay.insertWidget(i, g); setattr(tabs, attr, g); old.hide()
        g.set_kind(kind)


# ---- v1.05 theme picker page: one card per theme, drawn as a small preview of that theme ------------------------
class ThemeCard(QPushButton):
    """Big focusable card showing a miniature of theme `name`; checked = the theme in use."""
    def __init__(self, name):
        super().__init__(); self.name = name; self.setCheckable(True); self.setObjectName('themecard')
        self.setFixedSize(300, 178); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setToolTip(themes.THEMES[name]['desc'])
        self.setAccessibleName(f'Theme {name}')

    def paintEvent(self, _):
        t = themes.THEMES[self.name]; cur = themes.CURRENT
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height(); m = 6
        inner = QRectF(m, m, W - 2 * m, H - 2 * m - 34)
        p.fillRect(inner, QColor(t['bg0']))
        bands = t.get('bands') or (t['bg1'], t['card'], t['card2'])
        for i, c in enumerate(bands[:4]): p.fillRect(QRectF(inner.left(), inner.top() + 38 - (i + 1) * 7, inner.width(), 7), QColor(c))
        if t.get('menu') and t.get('style', 'pause') in ('pause', 'poster'):   # diagonal stripe
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(t['a1'])); x = inner.right() - 70
            p.drawPolygon(QPolygon([QPoint(int(x), int(inner.top())), QPoint(int(x + 16), int(inner.top())), QPoint(int(x - 6), int(inner.top() + 38)), QPoint(int(x - 22), int(inner.top() + 38))]))
        f = QFont(t['head'] if t['head'] != 'Impact' else 'Impact', 13); f.setItalic(bool(t.get('menu'))); f.setBold(t['head'] != 'Impact')
        p.setFont(f); p.setPen(QColor(t['text'])); p.drawText(QPointF(inner.left() + 10, inner.top() + 26), 'VICE')
        top = inner.top() + 46
        if t.get('menu'):                                                # tabs across the top
            for i in range(4):
                p.fillRect(QRectF(inner.left() + 10 + i * 46, top, 42, 12), QColor('#ffffff' if i == 1 else t['card']))
            top += 18; listw = 78
        else:
            listw = 70
        p.fillRect(QRectF(inner.left() + 10, top, listw, inner.bottom() - top - 8), QColor(t.get('rail', t['card'])))
        for i in range(4):
            r = QRectF(inner.left() + 14, top + 6 + i * 13, listw - 8, 9)
            p.fillRect(r, QColor(t['a1'] if i == 1 else t['line2']))
        body = QRectF(inner.left() + listw + 18, top, inner.right() - inner.left() - listw - 28, inner.bottom() - top - 8)
        p.fillRect(body, QColor(t['card']))
        p.fillRect(QRectF(body.left(), body.top(), body.width(), 3), QColor(t['a1']))
        for i in range(3): p.fillRect(QRectF(body.left() + 8, body.top() + 10 + i * 10, body.width() * (0.8 - i * 0.2), 5), QColor(t['muted']))
        p.fillRect(QRectF(body.left() + 8, body.bottom() - 16, 46, 11), QColor(t['a1']))
        p.fillRect(QRectF(body.left() + 60, body.bottom() - 16, 46, 11), QColor(t['card2']))
        # label strip
        g = QFont('Segoe UI', 10); g.setBold(True); p.setFont(g)
        p.setPen(QColor(cur.get('text', '#ffffff'))); label = themes.short_name(self.name).upper()
        p.drawText(QRectF(m + 4, H - m - 32, W - 2 * m - 90, 28), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)
        if self.isChecked():
            tag = QRectF(W - m - 74, H - m - 27, 70, 18); p.fillRect(tag, QColor(cur.get('a1', '#fb75a4')))
            s = QFont('Segoe UI', 7); s.setBold(True); s.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.5); p.setFont(s)
            p.setPen(QColor(cur.get('on_accent', '#08080c'))); p.drawText(tag, Qt.AlignmentFlag.AlignCenter, 'IN USE')
        # frame: in use = accent edge; focused / hovered = loud white edge
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self.hasFocus() or self.underMouse(): p.setPen(QPen(QColor('#ffffff'), 4)); p.drawRect(QRectF(2, 2, W - 4, H - 4))
        elif self.isChecked(): p.setPen(QPen(QColor(cur.get('a1', '#fb75a4')), 3)); p.drawRect(QRectF(1.5, 1.5, W - 3, H - 3))
        else: p.setPen(QPen(QColor(cur.get('line2', '#3a3a4c')), 1)); p.drawRect(QRectF(0.5, 0.5, W - 1, H - 1))
        p.end()

    def enterEvent(self, e): self.update(); super().enterEvent(e)
    def leaveEvent(self, e): self.update(); super().leaveEvent(e)
    def focusInEvent(self, e): self.update(); super().focusInEvent(e)
    def focusOutEvent(self, e): self.update(); super().focusOutEvent(e)
