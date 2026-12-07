"""v1.08 per-family style rules, laid over the menu sheet (themes.MENU_EXTRA). $tokens come from the theme."""
from string import Template

INK = '#17171c'
STYLE_EXTRA = {
'phone': Template("""
QFrame#detailpanel QLabel#statechip, QLabel#statechip, QFrame#detailpanel QLabel#platebadge, QLabel#platebadge {border-radius:12px;}
QFrame#countbox {border-left:none;border-radius:14px;}
QPushButton#quickadd {border-left:none;border-radius:10px;}
QProgressBar#bigbar, QProgressBar#bigbar::chunk {border-radius:4px;}
QFrame#detailpanel {border-top:none;border-radius:20px;}
QLabel#detailtitle {font-family:"$head";font-weight:900;}
QListWidget#sectionlist {font-family:"$head";font-weight:900;font-size:18px;}
QLabel#heading {font-style:normal;}
QPushButton#menutab {border-radius:16px;padding:8px 20px;margin:0 2px;}
QPushButton#menutab:checked {background:$a1;color:$on_accent;}
QFrame#rail {border-top:none;border-radius:18px;}
QFrame#card, QFrame#stat {border:none;border-radius:18px;background:$card;}
QPushButton {border-radius:12px;border:none;background:$card2;padding:9px 18px;}
QPushButton:hover {background:$sel;}
QPushButton:focus, QPushButton#tile:focus, QPushButton#tile:hover {background:$a1;color:$on_accent;}
QPushButton#primary {border-radius:12px;}
QPushButton#tile {border-radius:14px;border:none;padding:12px 20px;}
QPushButton#navbtn {border-radius:12px;}
QFrame#fieldrow {border-left:none;border-radius:14px;}
QLineEdit, QComboBox, QPlainTextEdit, QAbstractSpinBox {border-radius:10px;border:2px solid transparent;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QAbstractSpinBox:focus {border:2px solid $a1;}
QTableView, QListWidget, QTreeView {border-top:none;border-radius:14px;}
QTabBar::tab {border-radius:14px;}
QTabBar::tab:selected {background:$a1;color:$on_accent;}
QLabel#section {border-left:none;padding-left:0;color:$a1;}
QLabel#keychip {border-radius:8px;}
QLabel#notice, QLabel#warning, QLabel#danger {border-radius:14px;}
"""),
'cartoon': Template("""
QFrame#detailpanel QLabel#statechip, QLabel#statechip {border:3px solid #17171c;border-radius:12px;color:#17171c;}
QFrame#detailpanel QLabel#platebadge, QLabel#platebadge {border-radius:10px;}
QFrame#countbox {background:#fff0d6;border:3px solid #17171c;border-radius:14px;}
QLabel#bignumber, QLabel#moneybig, QLabel#stat_value {color:#17171c;}
QPushButton#quickadd {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:12px;}
QProgressBar#bigbar {background:#fff0d6;border:2px solid #17171c;border-radius:5px;}
QProgressBar#bigbar::chunk {background:$a1;border-radius:3px;}
QFrame#detailpanel {background:#ffffff;border:3px solid #17171c;border-radius:18px;}
QLabel#detailtitle {font-family:"$head";font-weight:900;}
QListWidget#sectionlist {font-family:"$head";font-weight:900;font-size:18px;}
QLabel#heading {font-style:normal;color:#17171c;}
QFrame#card, QFrame#stat {background:$card;border:3px solid #17171c;border-radius:16px;}
QFrame#rail {background:$card2;border:none;border-right:3px solid #17171c;}
QPushButton {background:#ffffff;color:#17171c;border:3px solid #17171c;border-bottom:6px solid #17171c;border-radius:18px;padding:6px 18px;font-weight:800;}
QPushButton:hover {background:$sel;}
QPushButton:pressed {border-bottom:3px solid #17171c;}
QPushButton:focus {background:$a2;color:#17171c;border-bottom:6px solid #17171c;}
QPushButton:disabled {background:#f1eadc;color:$dim;border-color:#b9ae98;}
QPushButton#primary {background:$a1;color:#17171c;border:3px solid #17171c;border-bottom:6px solid #17171c;}
QPushButton#tile {background:#ffffff;color:#17171c;border:3px solid #17171c;border-bottom:6px solid #17171c;border-radius:18px;}
QPushButton#tile:hover, QPushButton#tile:focus {background:$a1;color:#17171c;}
QPushButton#menutab {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:18px;margin:0 3px;}
QPushButton#menutab:checked {background:$a1;color:#17171c;}
QPushButton#navbtn {border-radius:16px;color:#17171c;border:3px solid transparent;}
QPushButton#navbtn:checked {background:$a1;color:#17171c;border:3px solid #17171c;}
QPushButton#navbtn:focus {background:$a2;color:#17171c;}
QLineEdit, QComboBox, QPlainTextEdit, QAbstractSpinBox {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:12px;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QAbstractSpinBox:focus {border:3px solid #17171c;background:$sel;}
QComboBox QAbstractItemView {background:#ffffff;color:#17171c;border:3px solid #17171c;}
QTableView, QListWidget, QTreeView {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:14px;}
QTableView::item:selected, QListWidget::item:selected {background:$a1;color:#17171c;}
QHeaderView::section {background:$card2;color:#17171c;border:none;border-bottom:3px solid #17171c;}
QTabBar::tab {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:14px;margin-right:6px;}
QTabBar::tab:selected {background:$a1;color:#17171c;border:3px solid #17171c;}
QFrame#fieldrow {background:#ffffff;border:3px solid #17171c;border-radius:16px;}
QLabel#fieldlabel {color:#17171c;}
QLabel#keychip {background:#17171c;color:#ffffff;}
QLabel#prompttext, QLabel#devicetext, QLabel#crumb {color:#17171c;}
QLabel#section {border-left:none;padding-left:0;color:#17171c;font-size:14px;}
QCheckBox::indicator {border:3px solid #17171c;border-radius:6px;background:#ffffff;}
QCheckBox::indicator:checked {background:$a1;border:3px solid #17171c;}
QLabel#notice, QLabel#warning, QLabel#danger {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:12px;}
QMenu {background:#ffffff;color:#17171c;border:3px solid #17171c;border-radius:12px;}
QMenu::item:selected {background:$a1;color:#17171c;}
QToolTip {background:#17171c;color:#ffffff;}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {background:#17171c;border-radius:4px;}
QStatusBar {background:$card2;color:#17171c;border-top:3px solid #17171c;}
QFrame#menutabs, QFrame#menuprompts {background:$bg0;}
QPushButton#iconbtn, QPushButton#glyphbtn {background:$a2;}
"""),
'poster': Template("""
QLabel#detailtitle {font-size:56px;color:$a1;}
QFrame#detailpanel {background:transparent;border:3px solid $text;}
QLabel#heading {font-size:46px;font-style:normal;}
QFrame#card, QFrame#stat {background:transparent;border:3px solid $text;}
QFrame#rail {border-top:none;border-right:3px solid $text;}
QPushButton {background:transparent;border:3px solid $text;color:$text;font-weight:900;letter-spacing:2px;padding:7px 18px;}
QPushButton:hover, QPushButton:focus, QPushButton#tile:hover, QPushButton#tile:focus {background:$a1;color:$on_accent;border-color:$a1;}
QPushButton#primary {background:$a1;color:$on_accent;border-color:$a1;}
QPushButton#tile {background:transparent;border:3px solid $text;}
QPushButton#menutab {background:transparent;border:3px solid $text;font-size:15px;letter-spacing:3px;margin:0 2px;}
QPushButton#menutab:checked {background:$a1;color:$on_accent;border-color:$a1;}
QPushButton#navbtn {font-family:Impact;font-size:17px;letter-spacing:1px;font-weight:400;}
QPushButton#navbtn:checked {font-weight:400;}
QLabel#section {border-left:none;padding-left:0;font-family:Impact;font-size:20px;letter-spacing:2px;color:$a1;font-weight:400;}
QLineEdit, QComboBox, QPlainTextEdit, QAbstractSpinBox {background:transparent;border:3px solid $line2;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QAbstractSpinBox:focus {border:3px solid $a1;}
QTableView, QListWidget, QTreeView {background:transparent;border:3px solid $text;}
QFrame#fieldrow {background:transparent;border:3px solid $text;}
QTabBar::tab {background:transparent;border:3px solid $text;}
QTabBar::tab:selected {background:$a1;color:$on_accent;border-color:$a1;}
"""),
'pixel': Template("""
QFrame#detailpanel {border:2px solid $a1;border-top:8px solid $a1;}
QLabel#detailtitle {font-family:"$head";font-weight:900;}
QListWidget#sectionlist {font-family:"$head";font-weight:900;font-size:18px;}
QLabel#heading {font-style:normal;color:$a1;}
QFrame#card, QFrame#stat {background:$card;border:2px solid $a1;}
QFrame#rail {border-top:none;border-right:2px solid $a1;}
QPushButton {background:$card;border:2px solid $a1;color:$a1;font-weight:700;}
QPushButton:hover, QPushButton:focus, QPushButton#tile:hover, QPushButton#tile:focus {background:$a1;color:$on_accent;}
QPushButton#tile {border:2px solid $a1;border-left:8px solid $a1;color:$a1;background:$card;}
QPushButton#menutab {background:$bg0;border:2px solid $a1;color:$a1;}
QPushButton#menutab:checked {background:$a1;color:$on_accent;}
QPushButton#navbtn {color:$a1;}
QLineEdit, QComboBox, QPlainTextEdit, QAbstractSpinBox {border:2px dashed $a1;background:$bg0;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QAbstractSpinBox:focus {border:2px solid $a1;}
QTableView, QListWidget, QTreeView {border:2px solid $a1;}
QFrame#fieldrow {background:$card;border:2px dashed $a1;border-left:8px solid $a1;}
QLabel#section {border-left:8px solid $a1;color:$a1;}
QTabBar::tab {border:2px solid $a1;color:$a1;background:$bg0;}
QTabBar::tab:selected {background:$a1;color:$on_accent;}
QHeaderView::section {color:$a1;}
"""),
'outline': Template("""
QFrame#countbox {background:transparent;border:2px solid $a2;}
QPushButton#quickadd {background:transparent;color:$a2;border:2px solid $a2;}
QFrame#detailpanel QLabel#statechip, QLabel#statechip {background:transparent;border:2px solid $line2;}
QFrame#detailpanel QLabel#statechip[found="true"], QLabel#statechip[found="true"] {background:transparent;color:$a1;border:2px solid $a1;}
QFrame#detailpanel {background:transparent;border:2px solid $a1;border-radius:4px;}
QLabel#detailtitle {font-family:"$head";font-weight:900;}
QListWidget#sectionlist {font-family:"$head";font-weight:900;font-size:18px;}
QLabel#heading {font-style:normal;color:$a1;}
QFrame#card, QFrame#stat {background:transparent;border:2px solid $a1;border-radius:4px;}
QFrame#rail {background:transparent;border-top:none;border-right:2px solid $a1;}
QPushButton {background:transparent;border:2px solid $a1;color:$a1;border-radius:4px;}
QPushButton:hover, QPushButton:focus, QPushButton#tile:hover, QPushButton#tile:focus {background:$a1;color:$on_accent;}
QPushButton#primary {background:$a1;color:$on_accent;}
QPushButton#tile {background:transparent;border:2px solid $a1;color:$a1;border-radius:4px;}
QPushButton#menutab {background:transparent;border:2px solid $a2;color:$a2;border-radius:4px;}
QPushButton#menutab:checked {background:$a2;color:$bg0;}
QPushButton#navbtn {border:2px solid transparent;border-radius:4px;}
QPushButton#navbtn:checked {background:transparent;color:$a1;border:2px solid $a1;}
QPushButton#navbtn:focus {background:$a1;color:$on_accent;}
QLineEdit, QComboBox, QPlainTextEdit, QAbstractSpinBox {background:transparent;border:2px solid $line2;border-radius:4px;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QAbstractSpinBox:focus {border:2px solid $a1;}
QTableView, QListWidget, QTreeView {background:transparent;border:2px solid $a1;border-radius:4px;}
QFrame#fieldrow {background:transparent;border:2px solid $line2;border-left:2px solid $a1;border-radius:4px;}
QLabel#section {border-left:none;padding-left:0;color:$a2;}
QTabBar::tab {background:transparent;border:2px solid $line2;}
QTabBar::tab:selected {background:transparent;color:$a1;border:2px solid $a1;}
"""),
}
