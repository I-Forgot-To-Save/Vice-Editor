"""v0.35 theme engine: every colour, font, radius and gradient is a token; the style sheet is a template.

A theme is a full design (palette + typography + shape), not only a colour swap. `build_style(name, accent)` returns
the Qt style sheet; `use(name, accent)` also sets CURRENT, which the painted widgets (logo, deck, page turn) read.
`accent` (optional) replaces the theme's gradient with a character colour (Lucia / Jason).
"""
from string import Template
from pathlib import Path

_ARROW = (Path(__file__).resolve().parent / 'assets' / 'down.png').as_posix()

THEMES = {
    'Leonida Dusk': dict(
        desc='Neon sunset over a night-indigo city.', dark=True,
        bg0='#0c0a18', bg1='#170f2c', rail='#0f0c20', header='#110e24', card='#151129', card2='#1d1840', input='#120f26', alt='#161230',
        line='#2c2552', line2='#3d3470', text='#efeaff', text2='#cfc8f0', muted='#a39cc9', dim='#6f6799',
        a1='#ff4fa3', a2='#ff9a3d', a3='#ffd166', focus='#2de2d0', on_accent='#1a0f1f', sel='#3b2a5e',
        notice='#16132c', warn='#21142a', warn_line='#4a2a4a', danger='#2a0f1e', danger_line='#6b1f3f',
        body='Segoe UI', head='Bahnschrift', head_size='30px', radius='14px', rs='9px', chip='14px', spacing='1px', upper='none'),
    'Vice Noir': dict(
        desc='Black-and-white crime title card with a single red accent. Sharp corners, all-caps headings.', dark=True,
        bg0='#08080a', bg1='#111114', rail='#0b0b0d', header='#0b0b0d', card='#121215', card2='#18181c', input='#0e0e11', alt='#141417',
        line='#26262c', line2='#3a3a42', text='#f4f4f6', text2='#d6d6dc', muted='#9a9aa6', dim='#5e5e68',
        a1='#ff2a3d', a2='#ff2a3d', a3='#ff6b5a', focus='#ffffff', on_accent='#ffffff', sel='#3a1418',
        notice='#111114', warn='#1a1012', warn_line='#4a1a20', danger='#220a0d', danger_line='#7a1c26',
        body='Segoe UI', head='Bahnschrift', head_size='32px', radius='2px', rs='2px', chip='2px', spacing='4px', upper='uppercase'),
    'Gulf Glass': dict(
        desc='Light theme: frosted sea-glass panels, aqua and coral, soft rounded shapes.', dark=False,
        bg0='#e6f0f5', bg1='#d7e7ef', rail='#eef5f8', header='#f4f9fb', card='#ffffff', card2='#f3f8fb', input='#ffffff', alt='#f3f8fb',
        line='#cfe0e8', line2='#b5ccd8', text='#16303d', text2='#2a4a5a', muted='#5a7584', dim='#8aa0ab',
        a1='#14b8c4', a2='#3fd0b0', a3='#ff8a6b', focus='#ff8a6b', on_accent='#ffffff', sel='#bfe8ec',
        notice='#eef8fb', warn='#fff3ee', warn_line='#ffc9b8', danger='#ffecef', danger_line='#f5a3b0',
        body='Segoe UI', head='Segoe UI Semibold', head_size='30px', radius='18px', rs='12px', chip='16px', spacing='0px', upper='none'),
    'Paper Map': dict(
        desc='A folded tourist map: cream paper, ink-brown text, red marker accents, serif headings.', dark=False,
        bg0='#f3ead7', bg1='#eadfc6', rail='#ece1c8', header='#efe5cf', card='#f8f1e2', card2='#f1e7d2', input='#fbf6ec', alt='#f1e8d5',
        line='#d8c9a8', line2='#c4b08a', text='#3b2c1e', text2='#4e3b28', muted='#7a6548', dim='#a08b6b',
        a1='#c8402f', a2='#d8643a', a3='#2f6f8f', focus='#2f6f8f', on_accent='#fffaf0', sel='#ecd3b8',
        notice='#efe6d0', warn='#f6e1cf', warn_line='#d9a47f', danger='#f5d6cf', danger_line='#c8402f',
        body='Segoe UI', head='Georgia', head_size='30px', radius='6px', rs='4px', chip='4px', spacing='0px', upper='none'),
    'Night Terminal': dict(
        desc='Phosphor green on black, monospace everywhere, like a hacked police terminal.', dark=True,
        bg0='#030806', bg1='#06110c', rail='#040a07', header='#040a07', card='#06100b', card2='#0a1a12', input='#030806', alt='#071209',
        line='#0f3a24', line2='#1a5c3a', text='#7dffb2', text2='#5ee69a', muted='#3fb878', dim='#2a7a50',
        a1='#39ff88', a2='#39ff88', a3='#b6ff5c', focus='#b6ff5c', on_accent='#021a0c', sel='#0f3a24',
        notice='#06140d', warn='#141405', warn_line='#5c5c1a', danger='#1a0606', danger_line='#7a1f1f',
        body='Cascadia Mono', head='Cascadia Mono', head_size='26px', radius='0px', rs='0px', chip='0px', spacing='2px', upper='uppercase'),
}
# Character accents ("accent follows the character"): Lucia warm magenta, Jason cool electric blue.
CHARACTER_ACCENTS = {'Lucia': ('#ff4fa3', '#ff7ac0', '#ffc1e0'), 'Jason': ('#3d8bff', '#4fd0ff', '#a6e4ff')}

CURRENT = dict(THEMES['Leonida Dusk'], name='Leonida Dusk')

TEMPLATE = Template("""
* {font-family:"$body","Segoe UI",sans-serif;}
QWidget {background:$bg0;color:$text;font-size:13px;}
QWidget#root {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 $bg0,stop:1 $bg1);}
QStackedWidget, QScrollArea {background:transparent;}
QToolTip {background:$card2;color:$text;border:1px solid $line2;padding:6px;}
QFrame#rail {background:$rail;border-right:1px solid $line;}
QFrame#header {background:$header;}
QFrame#sunsetline {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $a1,stop:0.5 $a2,stop:0.8 $a3,stop:1 $focus);min-height:2px;max-height:2px;}
QFrame#accentbar {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $a1,stop:1 $a2);min-height:3px;max-height:3px;min-width:56px;max-width:56px;}
QFrame#rail QLabel,QFrame#header QLabel,QFrame#card QLabel,QFrame#stat QLabel,QFrame#welcome QLabel {background:transparent;}
QWidget#navtree,QWidget#navsec,QWidget#navbody,QWidget#navsubs,QScrollArea#railscroll,QWidget#chipbar {background:transparent;}
QLabel#brand {color:$a1;font-size:20px;font-weight:800;}
QLabel#group {color:$dim;font-size:11px;font-weight:700;letter-spacing:2px;padding:14px 10px 4px 10px;}
QLabel#crumb {color:$muted;font-family:"$head";font-size:12px;letter-spacing:1px;}
QPushButton#navsection {background:transparent;border:none;padding:10px 8px 4px 12px;text-align:left;color:$dim;font-family:"$head";font-size:11px;font-weight:700;letter-spacing:3px;}
QPushButton#navsection:hover {color:$focus;background:transparent;}
QPushButton#navbtn {background:transparent;border:none;border-left:3px solid transparent;border-radius:0px;padding:6px 12px;text-align:left;color:$text2;font-size:13px;}
QPushButton#navbtn:hover {background:$card2;color:$text;border-left-color:$line2;}
QPushButton#navbtn:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $sel,stop:1 transparent);color:$text;font-weight:600;border-left:3px solid $a1;}
QPushButton#navsub {background:transparent;border:none;padding:4px 10px 4px 42px;text-align:left;color:$muted;font-size:12px;}
QPushButton#navsub:hover {color:$focus;background:transparent;}
QPushButton#navsub[active="true"] {color:$a3;font-weight:600;}
QLabel#heading {font-family:"$head";font-size:$head_size;font-weight:700;color:$text;letter-spacing:$spacing;}
QLabel#section {font-family:"$head";font-size:16px;font-weight:600;color:$text;letter-spacing:$spacing;}
QLabel#muted {color:$muted;}
QLabel#hint {color:$dim;font-size:12px;}
QFrame#railfoot {background:transparent;border-top:1px solid $line;}
QPushButton#navtoggle {background:transparent;border:none;padding:0;margin-right:4px;}
QPushButton#navtoggle:hover {background:$sel;border-radius:$rs;}
QListWidget#navcontents {background:transparent;border:none;margin:0 6px 4px 34px;color:$muted;font-size:12px;}
QListWidget#navcontents::item {padding:3px 6px;border-radius:$rs;}
QListWidget#navcontents::item:hover {background:$sel;color:$text;}
QLabel#credit {color:$dim;font-size:11px;letter-spacing:1px;}
QLabel#notice {color:$text2;background:$notice;border:1px solid $line;border-left:3px solid $focus;border-radius:6px;padding:10px 12px;}
QLabel#warning {color:$text;background:$warn;border:1px solid $warn_line;border-left:3px solid $a1;border-radius:6px;padding:10px 12px;}
QLabel#danger {color:$text;background:$danger;border:1px solid $danger_line;border-left:3px solid $danger_line;border-radius:6px;padding:10px 12px;font-weight:600;}
QLabel#badge_dirty {color:$on_accent;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $a1,stop:1 $a2);border-radius:11px;padding:4px 12px;font-weight:700;}
QLabel#badge_clean {color:$muted;background:transparent;border:none;padding:2px 2px;font-weight:500;}
QTabBar {qproperty-drawBase:0;}
QTabBar::tab {background:transparent;color:$muted;border:1px solid $line2;padding:5px 18px;margin:0;}
QTabBar::tab:first {border-top-left-radius:$rs;border-bottom-left-radius:$rs;}
QTabBar::tab:last {border-top-right-radius:$rs;border-bottom-right-radius:$rs;border-left:none;}
QTabBar::tab:hover {color:$text;}
QTabBar::tab:selected {background:$sel;color:$text;border-color:$a1;font-weight:600;}
QLabel#metric {font-family:"$head";font-size:26px;font-weight:700;color:$a3;}
QFrame#card {background:$card;border:1px solid $line;border-radius:$radius;}
QFrame#stat {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 $card2,stop:1 $card);border:1px solid $line;border-top:2px solid $a1;border-radius:$radius;}
QFrame#stat:hover {border-color:$line2;border-top-color:$a3;}
QLabel#stat_title {color:$muted;font-family:"$head";font-size:11px;font-weight:700;letter-spacing:2px;}
QLabel#stat_value {color:$text;font-family:"$head";font-size:24px;font-weight:700;}
QLabel#stat_sub {color:$muted;font-size:12px;}
QFrame#welcome {background:$card;border:2px dashed $line2;border-radius:$radius;}
QLabel#welcome_title {font-family:"$head";font-size:30px;font-weight:700;color:$text;}
QPushButton {background:$card2;border:1px solid $line2;border-radius:$rs;padding:8px 14px;color:$text;}
QPushButton:hover {border-color:$focus;color:$text;}
QPushButton:pressed {background:$card;}
QPushButton:disabled {background:$card;color:$dim;border-color:$line;}
QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $a1,stop:1 $a2);color:$on_accent;border:none;font-weight:800;}
QPushButton#primary:hover {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $a2,stop:1 $a3);}
QPushButton#primary:disabled {background:$line;color:$dim;}
QPushButton#chip {background:$card;border:1px solid $line2;border-radius:$chip;padding:5px 14px;color:$text2;font-size:12px;}
QPushButton#chip:hover {border-color:$focus;color:$text;}
QPushButton#chip:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $a1,stop:1 $a2);color:$on_accent;border:none;font-weight:700;}
QPushButton::menu-indicator {subcontrol-position:right center;right:8px;}
QPushButton#iconbtn {padding:8px 10px;font-size:15px;min-width:20px;}
QPushButton#glyphbtn {padding:1px 10px 5px 10px;font-size:22px;min-width:20px;}
QMenu {background:$card2;border:1px solid $line2;border-radius:$rs;padding:6px;}
QMenu::item {padding:8px 18px;border-radius:6px;}
QMenu::item:selected {background:$sel;color:$text;}
QMenu::item:disabled {color:$dim;}
QMenu::indicator:checked {background:$a1;border-radius:3px;width:8px;height:8px;margin-left:6px;}
QLineEdit,QComboBox,QPlainTextEdit {background:$input;border:1px solid $line;border-radius:$rs;selection-background-color:$a1;selection-color:$on_accent;}
QLineEdit,QComboBox {padding:7px 10px;}
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus {border-color:$focus;}
QComboBox::drop-down {border:none;width:26px;}
QComboBox::down-arrow {image:url("$combo_arrow");width:16px;height:16px;}
QComboBox QAbstractItemView {background:$card2;border:1px solid $line2;selection-background-color:$sel;}
QCheckBox {spacing:8px;color:$text2;background:transparent;}
QCheckBox::indicator {width:16px;height:16px;border-radius:4px;border:1px solid $line2;background:$input;}
QCheckBox::indicator:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 $a1,stop:1 $a2);border-color:$a1;}
QListWidget {background:$input;border:1px solid $line;border-radius:$rs;}
QListWidget::item {padding:8px;border-radius:6px;}
QListWidget::item:selected {background:$sel;color:$text;}
QTableView {background:$input;border:1px solid $line;border-radius:$rs;alternate-background-color:$alt;gridline-color:transparent;selection-background-color:$sel;selection-color:$text;}
QTableView::item {padding:4px 8px;}
QHeaderView::section {background:$card2;color:$muted;padding:8px;border:none;border-bottom:1px solid $line2;font-family:"$head";font-weight:600;letter-spacing:1px;}
QScrollBar:vertical {background:transparent;width:10px;margin:2px;}
QScrollBar::handle:vertical {background:$line2;border-radius:4px;min-height:30px;}
QScrollBar::handle:vertical:hover {background:$a1;}
QScrollBar:horizontal {background:transparent;height:10px;margin:2px;}
QScrollBar::handle:horizontal {background:$line2;border-radius:4px;min-width:30px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QSplitter::handle {background:$line;width:4px;}
QStatusBar {background:$rail;color:$muted;border-top:1px solid $line;}
QFrame#palette {background:$card2;border:1px solid $a1;border-radius:$radius;}
QFrame#palette QListWidget {background:$input;border:none;}
QFrame#palette QListWidget::item:selected {background:$sel;}
""")


def tokens(name='Leonida Dusk', accent=None):
    t = dict(THEMES.get(name, THEMES['Leonida Dusk'])); t['name'] = name if name in THEMES else 'Leonida Dusk'
    if accent in CHARACTER_ACCENTS:
        t['a1'], t['a2'], t['a3'] = CHARACTER_ACCENTS[accent]; t['accent'] = accent
    return t


def build_style(name='Leonida Dusk', accent=None):
    return TEMPLATE.substitute(tokens(name, accent), combo_arrow=_ARROW)


def use(name='Leonida Dusk', accent=None):
    """Make `name` the current theme for painted widgets; returns its style sheet."""
    CURRENT.clear(); CURRENT.update(tokens(name, accent))
    return TEMPLATE.substitute(CURRENT, combo_arrow=_ARROW)
