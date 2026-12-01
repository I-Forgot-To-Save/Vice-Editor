"""Look and feel (v0.27): theme, friendly snapshot names, sidebar buttons and dashboard cards.

Widgets here are presentation only; app.Window keeps all behaviour. The snapshot picker shows friendly names but
currentText() still returns the snapshot key ('sdimg_SAVEDATASARC0000/SARC0000') that the rest of the code uses.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QFrame, QLabel, QVBoxLayout
from collections import Counter

ACCENT = '#f2a65a'
STYLE = '''
* {font-family:"Segoe UI","Inter",sans-serif;}
QWidget {background:#12151c;color:#e8ebf2;font-size:13px;}
QToolTip {background:#262b38;color:#e8ebf2;border:1px solid #3a4152;padding:6px;}
QFrame#rail {background:#181c25;border-right:1px solid #232836;}
QFrame#header {background:#181c25;border-bottom:1px solid #232836;}
QFrame#rail QLabel,QFrame#header QLabel,QFrame#card QLabel,QFrame#stat QLabel,QFrame#welcome QLabel {background:transparent;}
QLabel#brand {color:#f2a65a;font-size:20px;font-weight:800;letter-spacing:1px;}
QLabel#group {color:#6f7891;font-size:11px;font-weight:700;letter-spacing:1px;padding:14px 10px 4px 10px;}
QPushButton#navbtn {background:transparent;border:none;border-radius:8px;padding:9px 12px;text-align:left;color:#c9cfdc;font-size:13px;}
QPushButton#navbtn:hover {background:#212634;color:#ffffff;}
QPushButton#navbtn:checked {background:#2b2530;color:#ffc48f;font-weight:600;}
QLabel#heading {font-size:24px;font-weight:700;color:#f4f6fa;}
QLabel#section {font-size:15px;font-weight:600;color:#f4f6fa;}
QLabel#muted {color:#9aa3b5;}
QLabel#hint {color:#7f889b;font-size:12px;}
QLabel#notice {color:#c9d2e3;background:#1b2230;border:1px solid #2a3446;border-left:3px solid #5b86c5;border-radius:6px;padding:10px 12px;}
QLabel#warning {color:#f2d3b0;background:#2a211a;border:1px solid #4a3a2c;border-left:3px solid #f2a65a;border-radius:6px;padding:10px 12px;}
QLabel#badge_dirty {color:#ffcf99;background:#3a2a1c;border-radius:11px;padding:4px 12px;font-weight:600;}
QLabel#badge_clean {color:#a5e3b5;background:#1c3326;border-radius:11px;padding:4px 12px;font-weight:600;}
QLabel#metric {font-size:24px;font-weight:700;color:#ffc48f;}
QFrame#card {background:#191d27;border:1px solid #262c3a;border-radius:12px;}
QFrame#stat {background:#191d27;border:1px solid #262c3a;border-radius:12px;}
QFrame#stat:hover {border-color:#3a4256;}
QLabel#stat_title {color:#8d96aa;font-size:11px;font-weight:700;letter-spacing:1px;}
QLabel#stat_value {color:#f4f6fa;font-size:22px;font-weight:700;}
QLabel#stat_sub {color:#8d96aa;font-size:12px;}
QFrame#welcome {background:#191d27;border:2px dashed #343b4d;border-radius:16px;}
QLabel#welcome_title {font-size:26px;font-weight:700;color:#f4f6fa;}
QPushButton {background:#232938;border:1px solid #333b4e;border-radius:8px;padding:8px 14px;color:#e8ebf2;}
QPushButton:hover {background:#2c3446;border-color:#465068;}
QPushButton:pressed {background:#1f2431;}
QPushButton:disabled {background:#1a1e28;color:#5d6578;border-color:#242a37;}
QPushButton#primary {background:#f2a65a;color:#1b1510;border:none;font-weight:700;}
QPushButton#primary:hover {background:#ffb86f;}
QPushButton#primary:disabled {background:#2a2620;color:#6b6152;}
QPushButton::menu-indicator {subcontrol-position:right center;right:8px;}
QPushButton#iconbtn {padding:8px 10px;font-size:15px;min-width:20px;}
QMenu {background:#1e2330;border:1px solid #333b4e;border-radius:8px;padding:6px;}
QMenu::item {padding:8px 18px;border-radius:6px;}
QMenu::item:selected {background:#2b3243;}
QMenu::item:disabled {color:#5d6578;}
QLineEdit,QComboBox,QPlainTextEdit {background:#191d27;border:1px solid #2d3445;border-radius:8px;selection-background-color:#3d5a85;selection-color:white;}
QLineEdit,QComboBox {padding:7px 10px;}
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus {border-color:#f2a65a;}
QComboBox::drop-down {border:none;width:24px;}
QComboBox QAbstractItemView {background:#1e2330;border:1px solid #333b4e;selection-background-color:#2b3243;}
QCheckBox {spacing:8px;color:#c9cfdc;}
QCheckBox::indicator {width:16px;height:16px;border-radius:4px;border:1px solid #3a4256;background:#191d27;}
QCheckBox::indicator:checked {background:#f2a65a;border-color:#f2a65a;}
QListWidget {background:#191d27;border:1px solid #262c3a;border-radius:8px;}
QListWidget::item {padding:8px;border-radius:6px;}
QListWidget::item:selected {background:#2b3243;color:#ffffff;}
QTableView {background:#191d27;border:1px solid #262c3a;border-radius:10px;alternate-background-color:#1d2230;gridline-color:transparent;selection-background-color:#2f3f5c;selection-color:#ffffff;}
QTableView::item {padding:4px 8px;}
QHeaderView::section {background:#1f2432;color:#9aa3b5;padding:8px;border:none;border-bottom:1px solid #2d3445;font-weight:600;}
QScrollBar:vertical {background:transparent;width:10px;margin:2px;}
QScrollBar::handle:vertical {background:#333b4e;border-radius:4px;min-height:30px;}
QScrollBar:horizontal {background:transparent;height:10px;margin:2px;}
QScrollBar::handle:horizontal {background:#333b4e;border-radius:4px;min-width:30px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QSplitter::handle {background:#232836;width:4px;}
QStatusBar {background:#181c25;color:#9aa3b5;border-top:1px solid #232836;}
'''


def friendly_slot(key):
    """'sdimg_SAVEDATASARC0000/SARC0000' -> 'Manual save · SARC0000'; 'sdimg_sce_sdmemory/memory.dat' -> 'Autosave'."""
    base = str(key).replace('\\', '/').rsplit('/', 1)[-1]
    low = str(key).lower()
    if 'sdmemory' in low or base.lower() == 'memory.dat': return 'Autosave'
    if base.upper().startswith('SARC'): return f'Manual save · {base}'
    return base or str(key)


def slot_labels(keys):
    keys=list(keys)
    labels=[friendly_slot(key) for key in keys]
    counts=Counter(labels)
    return [f'{label} ({key})' if counts[label]>1 else label for key,label in zip(keys,labels)]


class SlotBox(QComboBox):
    """Snapshot picker: shows friendly names, keeps the snapshot key as data (returned by currentText())."""
    def addItems(self, texts, names=None):
        """names (v0.66): {snapshot key: your name}; a named slot shows 'Name — Manual save · SARC0003'."""
        keys=list(texts); names=names or {}
        for key,label in zip(keys,slot_labels(keys)):
            self.addItem(f'{names[key]} — {label}' if names.get(key) else label,key)

    def currentText(self):
        d = self.currentData()
        return d if isinstance(d, str) else super().currentText()

    def itemText(self, index):
        d = self.itemData(index)
        return d if isinstance(d, str) else super().itemText(index)


from language_packs import tr


def stat_card(title):
    """A dashboard tile: small caps title, big value, muted subline. Returns (frame, value_label, sub_label)."""
    f = QFrame(); f.setObjectName('stat'); l = QVBoxLayout(f); l.setContentsMargins(16, 14, 16, 14); l.setSpacing(2)
    t = QLabel(tr(title).upper()); t.setObjectName('stat_title'); t.setWordWrap(True)
    v = QLabel('—'); v.setObjectName('stat_value'); v.setTextFormat(Qt.TextFormat.PlainText); v.setWordWrap(True)
    s = QLabel(''); s.setObjectName('stat_sub'); s.setTextFormat(Qt.TextFormat.PlainText); s.setWordWrap(True)
    l.addWidget(t); l.addWidget(v); l.addWidget(s)
    return f, v, s


def friendly_storage(label):
    """'9D966C16 vehicle_storage_personal' -> 'Personal vehicle'; 'B614395B garage_01' -> 'Garage 1'; unknown -> 'Other storage (hash)'."""
    parts = str(label).split(); name = parts[-1] if len(parts) > 1 else ''
    if name == 'vehicle_storage_personal': return 'Personal vehicle'
    if name.startswith('garage_') and name[7:].isdigit(): return f'Garage {int(name[7:])}'
    return f'Other storage ({parts[0]})' if parts else '—'


def friendly_space(label):
    """'slotid_vehicle_13' (possibly prefixed by its hash) -> 'Space 13'; unknown hashes stay as they are."""
    name = str(label).split()[-1] if str(label).split() else ''
    return f'Space {int(name[15:])}' if name.startswith('slotid_vehicle_') and name[15:].isdigit() else str(label)
