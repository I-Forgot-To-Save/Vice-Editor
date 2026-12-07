"""Is this save ready? (v1.41): the export checks as pass / warning / fail cards, before you export or save.

checks(saves, source) -> [(slot name, [(title, status, detail)])] with status 'pass', 'warn', 'fail' or 'info'.
Nothing is written. The same rules Export enforces (validation.validate_export) decide pass / fail, so a pass here
means Export will accept it; warnings are things the game might still mind.
"""
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

import money
from jsav import Save
from inventory import BLOCK

LIMIT = 4095   # inventory records per character the game is reported to handle


def _one(name, save, source, labels=()):
    out = []
    import validation, review
    if not save.edits: out.append(('Changes', 'info', 'Nothing changed in this save; it is exported as it is.'))
    else: out.append(('Changes', 'info', f'{len(save.edits)} part(s) of the save changed.'))
    if save.edits and labels:   # v1.47 audit: which of your edits nobody has tried on a console yet
        import evidence
        new = evidence.untested(labels)
        out.append(('Tested in the game?', 'info',
                    ('Not tried on a console yet: ' + ', '.join(new) + '. Test one at a time on a save you can lose.') if new
                    else 'Every edit you made has been tried on a PS5 (by this editor or another one using the same method).'))
    try:
        validation.check_parallel_arrays(save)
        out.append(('Side-by-side lists match', 'pass', 'Lists the game keeps in step (cheats, inventory columns) still have equal lengths.'))
    except ValueError as exc:
        out.append(('Side-by-side lists match', 'fail', str(exc))); return out
    try:
        rebuilt = Save(validation.validate_export(save))
        out.append(('Rebuilds and reopens', 'pass', 'The edited save was rebuilt and read back without errors.'))
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        out.append(('Rebuilds and reopens', 'fail', f'Export would refuse this save: {exc}')); return out
    try:   # v1.48: a body value that isn't 4 x strength + weight stays stuck in the game (no muscle or fat gained or lost)
        import character_condition as cc
        stuck = [(n, p) for n in ('Lucia', 'Jason') for p in [cc.body_problem(rebuilt, n)] if p]
        if stuck:
            out.append(('Body', 'warn', '; '.join(f'{n}: body value {b}, should be {w} for strength {s}' for n, (s, b, w) in stuck)
                        + '. The game keeps it, so the body stops changing. Character condition › Repair body fixes it.'))
    except (KeyError, TypeError, ValueError, IndexError):
        pass
    if BLOCK in rebuilt.entries:
        try:
            from mapping import audit
            rows = [(money.LIKELY_CHARACTER.get(g['group'] + 1), g['rows']) for g in audit(rebuilt)['groups']]
            rows = [(who, n) for who, n in rows if who]
            worst = max((n for _, n in rows), default=0)
            text = ', '.join(f'{who} {n:,} of {LIMIT:,}' for who, n in rows)
            out.append(('Inventory room', 'pass' if worst < LIMIT * 0.9 else 'warn' if worst <= LIMIT else 'fail', text or 'No character inventories found.'))
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            out.append(('Inventory room', 'warn', f'Could not count: {exc}'))
    try:
        import character_condition, stats
        def odd(sv):
            caps = character_condition._capacity_entries(sv, stats.all_rows(sv))
            return caps, {f'{o} {k.replace("_", " ")}' for (o, k), (copies, _) in caps.items() if len(set(copies)) != 1}
        caps, bad = odd(rebuilt); _, was = odd(Save(save.raw))
        new = sorted(bad - was); old = sorted(bad & was)
        if caps:
            if new: out.append(('Capacity copies agree', 'warn', 'Your edits left these copies different: ' + ', '.join(new) + '.'))
            elif old: out.append(('Capacity copies agree', 'info', 'These copies already differed in the save as opened (the game wrote them): ' + ', '.join(old) + '.'))
            else: out.append(('Capacity copies agree', 'pass', 'Every copy of health, armour and other capacities matches.'))
    except (ValueError, TypeError, KeyError, IndexError):
        pass
    try:
        lines = review.chives_lines(source, name, save)
        if lines:
            text = ' '.join(lines)
            odd = any(w in text.lower() for w in ('differ', 'does not match', 'mismatch', 'missing', 'failed'))
            out.append(('Console copy (chives.dat)', 'warn' if odd else 'pass', text))
    except Exception as exc:
        out.append(('Console copy (chives.dat)', 'warn', f'Could not check: {exc}'))
    return out


def checks(saves, source=None, labels=None):
    labels = labels or {}
    return [(name, _one(name, save, source, labels.get(name, ()))) for name, save in saves.items()]


def verdict(results):
    flat = [st for _, rows in results for _, st, _ in rows]
    return 'fail' if 'fail' in flat else 'warn' if 'warn' in flat else 'pass'


TITLE = {'pass': 'READY TO EXPORT', 'warn': 'READY, WITH WARNINGS', 'fail': 'NOT READY'}
CHIP = {'pass': 'PASS', 'warn': 'CHECK', 'fail': 'FAIL', 'info': 'INFO'}


class Readiness(QWidget):
    def __init__(self, host, results, friendly, on_close, on_export=None):
        super().__init__(host)
        self.host, self.on_close = host, on_close
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        v = verdict(results); self.verdict = v
        outer = QVBoxLayout(self); outer.setContentsMargins(60, 36, 60, 36); outer.setSpacing(10)
        top = QHBoxLayout(); outer.addLayout(top)
        t = QLabel(TITLE[v]); t.setObjectName('detailtitle'); top.addWidget(t); top.addStretch(1)
        if on_export is not None and v != 'fail':
            e = QPushButton('Export now…'); e.setObjectName('primary'); e.setMinimumHeight(44)
            e.clicked.connect(lambda: (self.finish(), on_export())); top.addWidget(e); self.export_btn = e
        c = QPushButton('Close (Esc)'); c.setMinimumHeight(44); c.clicked.connect(self.finish); top.addWidget(c)
        n = QLabel('Nothing was written. A pass means Export will accept the save; it cannot promise the game will '
                   'load it, so test one change at a time on a save you can lose. When re-encrypting, the New Account '
                   'ID must equal the Previous one the service shows.')
        n.setObjectName('detailvalue'); n.setWordWrap(True); outer.addWidget(n)
        area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame); outer.addWidget(area, 1)
        body = QWidget(); area.setWidget(body); g = QVBoxLayout(body); g.setSpacing(12); self.rows = []
        for name, rows in results:
            h = QLabel(friendly(name).upper()); h.setObjectName('fieldlabel'); g.addWidget(h)
            grid = QGridLayout(); grid.setHorizontalSpacing(14); grid.setVerticalSpacing(8); grid.setColumnStretch(1, 1); g.addLayout(grid)
            for i, (title, st, detail) in enumerate(rows):
                chip = QLabel(CHIP[st]); chip.setObjectName('statechip'); chip.setProperty('found', st == 'pass')
                chip.setAlignment(Qt.AlignmentFlag.AlignCenter); chip.setMinimumWidth(80); grid.addWidget(chip, i, 0, Qt.AlignmentFlag.AlignTop)
                box = QVBoxLayout(); grid.addLayout(box, i, 1)
                a = QLabel(title); a.setObjectName('detailvalue'); box.addWidget(a)
                b = QLabel(detail); b.setObjectName('muted'); b.setWordWrap(True); box.addWidget(b)
                self.rows.append((name, title, st, detail))
        g.addStretch(1)
        host.installEventFilter(self)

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
        p = QPainter(self); pal = QWidget.palette(self.host); p.fillRect(self.rect(), pal.color(pal.ColorRole.Window))
        p.fillRect(self.rect(), QColor(0, 0, 0, 60))


def show(window, results, friendly, on_export=None):
    host = window.centralWidget() or window
    def done(): window.tour = None
    r = Readiness(host, results, friendly, done, on_export)
    r.setGeometry(host.rect()); r.show(); r.raise_(); r.setFocus(); window.tour = r
    return r
