"""Task-oriented desktop UI for Vice Save Editor. Backend remains unchanged."""
import sys
from pathlib import Path, PurePosixPath
import zipfile
from datetime import datetime
from PyQt6.QtCore import Qt,QSettings,QThread,QStandardPaths,pyqtSlot,QTimer,QUrl
from PyQt6.QtGui import QFont,QShortcut,QKeySequence,QAction,QIcon,QDesktopServices
from PyQt6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QPushButton,QComboBox,QListWidget,QPlainTextEdit,QLineEdit,QLabel,QFileDialog,QMessageBox,QSplitter,QStackedWidget,QTableWidget,QTableWidgetItem,QAbstractItemView,QHeaderView,QFrame,QScrollArea,QCheckBox,QInputDialog,QDialog,QDialogButtonBox)
from legacy_window import Window as BaseWindow,LABELS
from ask_card import CardBox as QMessageBox,choose as ask_choose   # v1.36: questions and notices as cards in the window
import legacy_window as _lw_cards;_lw_cards.QMessageBox=QMessageBox
from theme import STYLE as THEME_STYLE, NavTree, ChipBar, FlowLayout, BrandMark, CommandPalette, glow
import themes
from language_packs import tr, mnemonic
from icons import icon
from deck import DeckView, PageTurn
from theme import SearchCombo
import slots as slot_tools
import os
from ui import SlotBox, friendly_slot, slot_labels, friendly_storage, friendly_space, stat_card
from PyQt6.QtWidgets import QMenu, QButtonGroup, QSizePolicy
import money
from amounts import parse_amount
import quick
from review import changes as change_review, compare as change_compare, purchases, purchases_text
from jsav import Save
import vehicles as vehicle_tools
import weapons as weapon_tools
import weapon_add
import map_reveal
import collectibles as collectible_tools
import challenges as challenge_tools
import item_add
import item_groups
import vehicle_mods as mod_tools
import ammo as ammo_tools
import outfits as outfit_tools
import save_browser
import vehicle_share
import wardrobe as wardrobe_tools
import garment_names
import names as name_tools
import stats as statistics
import unlocks as unlock_tools
import discoveries
import character as char_tools
import missions as mission_tools
from inventory import dacity_coin, set_dacity_coin, set_quantity, quantity_editable, parent_uids, max_quantity
from workspace import export_workspace, export_workspaces, slot_folder, workspace_targets
from names import label as slot_label, section as section_label, display as display_name, text as game_text
from inventory import BLOCK,records
from research import AMMO,ammo_rows,set_ammo,refill
from world import coords,clock,set_coords,set_clock
from mapping import active_character
from history import History
from mapping_registry import observed
import io
from jobs import Worker
import legacy_window as lw
from multi_compare import compare_files
from jsav import load, capture_source, WrappedStoryError
from validation import validate_export,write_new_file
import menu_shell, gamepad, pad_nav
from research import export_package, export_folder
from structural_research import report as structural_report
from typed_research import compare as typed_report
from binary_research import report as binary_report
import json
VERSION='1.48'
LABELS.update({0xd3f59a5e:'Inventory (items, money, vehicles, weapons, wardrobe)',0xe528fe31:'Player position, character (code)',0xec2a7ce9:'Player position, clock timestamp, save time (script)',0x765fb4e3:'World clock (0-based month)',0x6296c122:'Bank ledgers (checking, savings)',0x5399d3f4:'World clock copy / records',0x0635cbd9:'Statistics tables',0x7e56d644:'Vehicle customisation records (plates)',0x940e954d:'Packed flags',0xc5c89169:'Script variables',0x9653b39d:'Duplicate-key data',0x557e6aef:'Indexed catalog',0xd78473bf:'Fixed state table'})
STYLE=THEME_STYLE   # v0.34 Leonida dusk (theme.py); the v0.27 sheet stays in ui.py
COLLECTION_GROUPS=('Vehicles','Activities','Animals','Weapons','Equip')
class Window(BaseWindow):
    def __init__(self):
        QMainWindow.__init__(self)
        self.setWindowIcon(icon('vice'))
        self.setWindowTitle('Vice Save Editor — GTA VI');self.resize(1280,820);self.setMinimumSize(980,640);self.setAcceptDrops(True)
        self.saves={};self.source=None;self.drafts={};self.inv_rows=[];self.inv_slot=None;self.companion_status={}
        self.histories={};self.job=None
        self.rec_timer=QTimer(self);self.rec_timer.setSingleShot(True);self.rec_timer.setInterval(2000);self.rec_timer.timeout.connect(self.keep_recovery)   # v1.33
        # v0.24: the opened file is held in memory; nothing is written until an export.
        self.source_bytes=None;self.source_is_zip=False;self.exported={};self.import_members=[]
        self.settings=QSettings('iforgottosave','ViceSaveEditor');self.headings=[];self.theme_key=None;self.buttons=[];self.pages=[];self.account_rows=[];self.ammunition_rows=[]
        self.setup_language()
        root=QWidget();self.setCentralWidget(root);rootv=QVBoxLayout(root);rootv.setContentsMargins(0,0,0,0);rootv.setSpacing(0)
        root.setObjectName('root')
        # v1.01 Vice Menu shell (menu_shell.py): title header, section tabs, prompts; shown only in that theme
        self.menu_header=menu_shell.MenuHeader('VICE SAVE EDITOR','GTA VI story saves · v'+VERSION);rootv.addWidget(self.menu_header)
        self.menu_tabs=menu_shell.SectionTabs();self.menu_tabs.picked.connect(self.menu_tab);rootv.addWidget(self.menu_tabs);rootv.addSpacing(0)
        body=QWidget();body.setObjectName('menubody');outer=QHBoxLayout(body);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0);rootv.addWidget(body,1);self.menu_body=outer
        self.menu_prompts=menu_shell.DevicePrompts();rootv.addWidget(self.menu_prompts)
        rail=QFrame();rail.setObjectName('rail');rail.setFixedWidth(252);self.rail=rail;r=QVBoxLayout(rail);r.setContentsMargins(6,10,4,10);r.setSpacing(0)
        self.brand=BrandMark('GTA VI story saves · v'+VERSION);r.addWidget(self.brand)
        # Logical page list (index = page number, used by handlers and tests); the visible tree below drives it.
        self.page_names=['Overview','Money & banking','Ammunition','World & location','Inventory','Save comparison','Research tools','Research results','Statistics','Vehicles','Unlocks & cheats','Collections','Weapons','Pocket & tools','Player model','Collectibles','Stats','Challenges','Game data','Scooter Bros','Save slots','Wardrobe','Completion','Character condition','Missions','Themes','Backups']
        self.nav=QListWidget();self.nav.setObjectName('nav');self.nav.addItems([tr(name) for name in self.page_names]);self.nav.setVisible(False);r.addWidget(self.nav)
        # v0.34: collapsible sections -> pages -> sub-menus (a sub-menu entry is a filter or tab on that page)
        self.nav_sub=None;self.nav_sub_page=None;T=self.nav_tree=NavTree(self.nav_pick);r.addWidget(T,1)
        T.on_contents=self.nav_content_pick;T.has_save=lambda:bool(self.saves)
        sec=T.section('Save');T.item(sec,0,'home','Overview');T.item(sec,20,'slots','Save slots');T.item(sec,25,'theme','Themes');T.item(sec,26,'database','Backups')   # v1.05, v1.32
        sec=T.section('Character');T.item(sec,1,'money','Money && banking',contents=self.nav_money);T.item(sec,13,'list','Pocket && tools',[('pocket','Pocket'),('tool','Tools'),('storage','Safehouse storage')],contents=self.nav_pocket);T.item(sec,2,'ammo','Ammunition');T.item(sec,12,'weapon','Weapons',contents=self.nav_weapons);T.item(sec,21,'outfit','Wardrobe',contents=self.nav_wardrobe);T.item(sec,14,'person','Player model');T.item(sec,23,'health','Character condition');T.item(sec,4,'list','Every record')   # v0.77: inventory joins Character
        sec=T.section('Garage');T.item(sec,9,'car','Vehicles',contents=self.nav_vehicles);T.item(sec,19,'scooter','Scooter Bros')
        sec=T.section('World');T.item(sec,3,'location','Location && time')
        sec=T.section('Progress');T.item(sec,24,'flag','Missions');T.item(sec,17,'flag','Challenges');T.item(sec,22,'done','Completion');T.item(sec,10,'star','Unlocks && cheats',[(c,c) for c,_ in unlock_tools.CATEGORIES]);T.item(sec,11,'diamond','Collections',[(g,g) for g in COLLECTION_GROUPS]);T.item(sec,15,'location','Collectibles');T.item(sec,16,'stats','Stats')   # v0.77: story first
        adv=T.section('Advanced');T.item(adv,8,'stats','Statistics');T.item(adv,5,'slots','Compare saves');T.item(adv,6,'search','Research tools');T.item(adv,18,'database','Game data')
        for title in T.sections:self.menu_tabs.add(title)
        self.nav_group=QButtonGroup(self);self.nav_group.setExclusive(True);self.nav_buttons={}
        for page,it in T.items.items():self.nav_group.addButton(it.button);self.nav_buttons[page]=it.button
        self.advanced_widgets=[adv]
        self.adv_toggle=QCheckBox(mnemonic('Show advanced tools'));self.adv_toggle.setToolTip(tr('Statistics, save comparison, research tools and game data'));footer=QFrame();footer.setObjectName('railfoot');fl=QVBoxLayout(footer);fl.setContentsMargins(12,10,10,2);fl.setSpacing(4)
        fl.addWidget(self.adv_toggle);foot=self.label('Offline. Edits stay in memory until you save or export.','hint');foot.setWordWrap(True);fl.addWidget(foot)
        fl.addWidget(self.label('Created by iforgottosave','credit'));r.addWidget(footer);outer.addWidget(rail)
        main=QWidget();m=QVBoxLayout(main);m.setContentsMargins(0,0,0,0);m.setSpacing(0);outer.addWidget(main,1)
        header=QFrame();header.setObjectName('header');self.header_frame=header;hl=QVBoxLayout(header);hl.setContentsMargins(18,12,18,10);hl.setSpacing(8);bar=QHBoxLayout();bar.setSpacing(8);hl.addLayout(bar);m.addWidget(header)   # v0.77: one row
        bar.addWidget(self.button('Open save…',self.open,True,False))
        bar.addWidget(self.button('Open folder…',self.open_folder,False,False))
        self.saves_btn=self.button('Saves  ▾',self.open_save_browser,False,False);self.saves_btn.setToolTip(tr('Every decrypted save in your saves folder and its subfolders; open one to pick a slot.'));bar.addWidget(self.saves_btn)
        self.slots=SlotBox();self.slots.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);self.slots.setMinimumContentsLength(13);self.slots.setToolTip(tr('Snapshot inside the opened save: the manual save slot or the autosave. Click the text and type a name to label this slot, then press Enter.'));bar.addWidget(self.slots)
        self.slots.setEditable(True);self.slots.setInsertPolicy(QComboBox.InsertPolicy.NoInsert);self.slots.lineEdit().editingFinished.connect(self.slot_text_edited)   # v0.66: type a name in the dropdown
        self.name_box=QLineEdit();self.name_box.setPlaceholderText(tr('Name this save…'));self.name_box.setMaxLength(60);self.name_box.setFixedWidth(170);self.name_box.setClearButtonEnabled(True)
        self.name_box.addAction(icon('edit'),QLineEdit.ActionPosition.LeadingPosition);self.name_box.setAccessibleName('Name this save')
        self.name_box.setToolTip(tr('Type a name for this save slot and press Enter. It shows in the dropdown and the Saves list. Clear it to remove the name.'))
        self.name_box.editingFinished.connect(self.name_box_edited);self.name_box.setEnabled(False);self.name_box.hide()   # v0.66; v0.77 off the toolbar (type in the slot box)
        self.undo_button=self.button('Undo',self.undo);self.redo_button=self.button('Redo',self.redo)
        for b,glyph,name in ((self.undo_button,'↶','Undo'),(self.redo_button,'↷','Redo')):   # v0.62: compact, keeps the toolbar on one row
            b.setText(glyph);b.setAccessibleName(name);b.setObjectName('glyphbtn')
        bar.setStretchFactor(self.slots,1);self.slots.setMaximumWidth(340);bar.addStretch(1);bar.addWidget(self.undo_button);bar.addWidget(self.redo_button)
        self.palette_button=self.button('',self.open_palette,False,False);self.palette_button.setIcon(icon('search'));self.palette_button.setAccessibleName('Search');self.palette_button.setObjectName('iconbtn');self.palette_button.setToolTip(tr('Jump to any page or category (Ctrl+K)'));bar.addWidget(self.palette_button)
        self.deck_button=self.button('',self.open_deck,False,False);self.deck_button.setIcon(icon('deck'));self.deck_button.setAccessibleName('Page deck');self.deck_button.setObjectName('iconbtn');self.deck_button.setToolTip(tr('Deck: every page on a 3D ring (Ctrl+Space)'));bar.addWidget(self.deck_button)
        self.theme_button=self.button('',lambda:None,False,False);self.theme_button.setIcon(icon('theme'));self.theme_button.setAccessibleName('Theme');self.theme_button.setObjectName('iconbtn');self.theme_button.setToolTip(tr('Theme, character accent and page turns'));tm=QMenu(self.theme_button);self.theme_actions={}
        tm.addAction(QAction('All themes with previews (Save › Themes)…',self,triggered=lambda:self.nav_pick(25,None)));tm.addSeparator()
        for group,desc,names in themes.groups():   # v1.06: one sub-menu per group
            sm=tm.addMenu(group);sm.setToolTipsVisible(True)
            for name in names:
                t=themes.THEMES[name];a=QAction(themes.short_name(name),self);a.setCheckable(True);a.setToolTip(t['desc']);a.triggered.connect(lambda _=False,n=name:self.set_theme(n));sm.addAction(a);self.theme_actions[name]=a
        tm.addSeparator();self.accent_action=QAction('Recolour to match who you play as (Lucia / Jason)',self);self.accent_action.setCheckable(True);self.accent_action.toggled.connect(lambda on:(self.settings.setValue('accent_follow',on),self.apply_theme()));tm.addAction(self.accent_action)
        self.turn_action=QAction('3D page turns',self);self.turn_action.setCheckable(True);self.turn_action.toggled.connect(lambda on:self.settings.setValue('page_turns',on));tm.addAction(self.turn_action)
        self.theme_button.setMenu(tm);bar.addWidget(self.theme_button)
        bar.addWidget(self.make_language_button())
        self.dirty_label=self.label('','badge_clean');self.dirty_label.setVisible(False)
        self.hundred_btn=QPushButton('');self.hundred_btn.setObjectName('badge_clean');self.hundred_btn.setVisible(False);self.hundred_btn.setCursor(Qt.CursorShape.PointingHandCursor);self.hundred_btn.setToolTip(tr('The 100% checklist: what is left, worth most first'));self.hundred_btn.clicked.connect(self.open_checklist)   # v1.35
        self.save_button=self.button('Save',self.save_source,True)
        self.save_button.setToolTip(tr('Save the whole opened ZIP or loose save after backing it up (Ctrl+S)'))
        bar.addWidget(self.save_button)
        self.export_button=self.button('Export  ▾',lambda:None);menu=QMenu(self.export_button)
        self.ready_action=QAction('Is it ready? Check before exporting…',self);self.ready_action.triggered.connect(self.check_ready);menu.addAction(self.ready_action);menu.addSeparator()   # v1.41
        self.autosave_action=QAction('Autosave ZIP for console (safest)…',self);self.autosave_action.triggered.connect(self.export_autosave);menu.addAction(self.autosave_action)
        self.workspace_button=QAction('Selected slot ZIP for re-encryption…',self);self.workspace_button.triggered.connect(self.export_slot);menu.addAction(self.workspace_button)
        self.native_asav_action = QAction('Selected slot ZIP with rebuilt ASAV…', self)
        self.native_asav_action.triggered.connect(lambda: self.export_slot(native_asav=True))
        menu.addAction(self.native_asav_action)
        self.workspace_all_button=QAction('Separate ZIPs for pending edited slots…',self);self.workspace_all_button.triggered.connect(self.export_all_slots);menu.addAction(self.workspace_all_button)
        self.native_batch_action = QAction('Separate rebuilt ASAV ZIPs for pending slots…', self)
        self.native_batch_action.triggered.connect(lambda: self.export_all_slots(native_asav=True))
        menu.addAction(self.native_batch_action)
        self.native_zip_action = QAction('Whole ZIP with rebuilt ASAV…', self)
        self.native_zip_action.triggered.connect(lambda: self.package(native_asav=True))
        menu.addAction(self.native_zip_action)
        menu.addSeparator();self.zip_button=QAction(mnemonic('Whole decrypted ZIP…'),self);self.zip_button.triggered.connect(self.package);menu.addAction(self.zip_button)
        self.folder_action=QAction(mnemonic('Whole decrypted folder…'),self);self.folder_action.triggered.connect(lambda:self.package(as_folder=True));menu.addAction(self.folder_action)
        self.jsav_action=QAction(mnemonic('Raw save file (JSAV)…'),self);self.jsav_action.triggered.connect(self.export);menu.addAction(self.jsav_action)
        self.verify_return_action = QAction(tr('Verify re-encryption return…'), self)
        self.verify_return_action.triggered.connect(self.verify_reencryption_return)
        menu.addAction(self.verify_return_action)
        menu.addSeparator();self.backup_action=QAction(mnemonic('Back up source before exporting'),self)
        self.backup_action.setCheckable(True)
        self.backup_action.setChecked(self.settings.value('export_backup',False) in (True,'true','1',1))
        self.backup_action.toggled.connect(lambda value:self.settings.setValue('export_backup',value))
        menu.addAction(self.backup_action)
        self.export_button.setMenu(menu);bar.addWidget(self.export_button);glow(self.export_button,'#ff4fa3',22)
        self._toolbar=bar
        self.info=self.label('No save open','hint');self.info.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter);self.info.setMinimumWidth(0);self.info.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.crumb=self.label('','crumb');self.crumb.setTextFormat(Qt.TextFormat.RichText)
        self.focus_exit=self.button('Show menus (F11)',lambda:self.set_focus_mode(False),False,False);self.focus_exit.hide()   # v1.09
        status=QHBoxLayout();status.setSpacing(14);status.addWidget(self.crumb);status.addStretch(1);status.addWidget(self.focus_exit);status.addWidget(self.info);status.addWidget(self.hundred_btn);status.addWidget(self.dirty_label);hl.addLayout(status);line=QFrame();line.setObjectName('sunsetline');m.addWidget(line)
        self.stack=QStackedWidget();m.addWidget(self.stack,1)
        self.tabs=QStackedWidget() # inventory at index 0, research results at index 1
        self.make_pages();self.make_theme_page();self.stack.addWidget(self.tabs)
        import page_polish;self.polish_counts=[page_polish.polish(pg) for pg in self.pages+[self.tabs] if pg is not None]   # v1.08: game-menu blocks
        self.nav.currentRowChanged.connect(self.navigate);self.nav.currentRowChanged.connect(self.sync_nav);self.nav.itemClicked.connect(self.return_from_report);self.slots.currentIndexChanged.connect(self.slot);self.slots.currentIndexChanged.connect(lambda _:self.update_menu_info());self.tabs.currentChanged.connect(self.result_changed)
        self.keys=[]
        self.palette=CommandPalette(root,self.palette_pick);self.deck=DeckView(root,lambda page:self.nav_pick(page,None));self.turn=PageTurn(self.stack)
        for key,fn in [('Ctrl+K',self.open_palette),('Ctrl+Space',self.open_deck),('Ctrl+O',self.open),('Ctrl+S',self.save_source),('Ctrl+Shift+S',self.save_as),('Ctrl+Alt+Z',self.undo),('Ctrl+Alt+Y',self.redo)]:
            q=QShortcut(QKeySequence(key),self);q.activated.connect(fn);self.keys.append(q)
        self.menu_keys=[];self.focus_mode=False;self._focus_saved={}
        q=QShortcut(QKeySequence('F11'),self);q.activated.connect(lambda:self.set_focus_mode(not self.focus_mode));self.keys.append(q)   # v1.09
        # v1.02 controller: SDL pad -> pad_nav; prompts follow the last input used (pad or keyboard)
        self.input_kind='keyboard';self.gamepad=gamepad.Gamepad(self,defer=True)
        self.gamepad.pressed.connect(self.pad_button);self.gamepad.scroll.connect(lambda dy:pad_nav.scroll_page(self,dy));self.gamepad.device.connect(self.pad_device)
        self.key_watch=gamepad.KeyWatch(lambda:self.set_input_kind('keyboard'));QApplication.instance().installEventFilter(self.key_watch)
        for key,d in (('Ctrl+PgUp',-1),('Ctrl+PgDown',1)):
            q=QShortcut(QKeySequence(key),self);q.activated.connect(lambda d=d:self.pad_page(d));self.menu_keys.append(q)
        for key,d in (('Q',-1),('E',1)):   # v1.01: section tabs, Vice Menu only (text boxes keep their letters)
            q=QShortcut(QKeySequence(key),self);q.activated.connect(lambda d=d:self.menu_tab(self.menu_tabs.step(d)));self.menu_keys.append(q)
        geometry=self.settings.value('geometry')
        if geometry:self.restoreGeometry(geometry)
        adv=self.settings.value('advanced',False);self.adv_toggle.setChecked(adv in (True,'true','1',1));self.adv_toggle.toggled.connect(self.show_advanced);self.show_advanced(self.adv_toggle.isChecked())
        on=lambda k,d:self.settings.value(k,d) in (True,'true','1',1)
        self.accent_action.blockSignals(True);self.accent_action.setChecked(on('accent_follow',False));self.accent_action.blockSignals(False)
        self.turn_action.blockSignals(True);self.turn_action.setChecked(on('page_turns',False));self.turn_action.blockSignals(False)
        self.apply_theme()
        if on('focus_mode',False):QTimer.singleShot(0,lambda:self.set_focus_mode(True))   # v1.28: focus mode remembered
        if QApplication.platformName()!='offscreen':QTimer.singleShot(300,lambda:__import__('tour').show(self))   # v1.29 first start only
        if QApplication.platformName()!='offscreen' and on('update_check',False):QTimer.singleShot(3000,self.check_updates)   # v1.34 opt-in
        self.fit_toolbar()
        self.nav.setCurrentRow(0);self.sync_nav(0);self.update_state();self.statusBar().showMessage(tr('Open or drop a decrypted ZIP, story file, or save folder.'))
    def fit_toolbar(self):
        """v0.77: after the theme is applied, toolbar buttons keep their text width and the window minimum fits them."""
        bar=self._toolbar;need=0;n=bar.count()
        if not isinstance(n,int):return   # stub-Qt smoke harness
        for k in range(n):
            wid=bar.itemAt(k).widget()
            if wid is None:continue
            wid.ensurePolished()
            if isinstance(wid,QPushButton):wid.setMinimumWidth(wid.sizeHint().width())
            need+=max(wid.minimumWidth(),wid.minimumSizeHint().width())+bar.spacing()
        self.setMinimumWidth(max(980,252+need+32))
    def setup_language(self):
        from PyQt6.QtCore import QLocale
        from language_packs import LANGUAGE_NAMES, resolve_language, use_language

        self.language_preference = self.settings.value('language', 'system', type=str)
        if self.language_preference not in LANGUAGE_NAMES:
            self.language_preference = 'system'
        self.language = resolve_language(self.language_preference, str(QLocale.system().bcp47Name()))
        use_language(self.language)
        direction = Qt.LayoutDirection.RightToLeft if self.language == 'ar' else Qt.LayoutDirection.LeftToRight
        self.setLayoutDirection(direction)

    @staticmethod
    def add_choices(combo, labels):
        for label in labels:
            combo.addItem(tr(label), label)

    def make_language_button(self):
        from PyQt6.QtGui import QActionGroup
        from language_packs import LANGUAGE_NAMES

        button = self.button('Language', lambda: None, loaded=False)
        button.setText('🌐'); button.setAccessibleName(tr('Language')); button.setToolTip(tr('Language')); button.setObjectName('iconbtn')   # v0.62: compact
        menu = QMenu(button)
        group = QActionGroup(menu)
        self.language_actions = {}
        self.language_switch_pending = False
        for code, label in [('system', tr('System language')), *LANGUAGE_NAMES.items()]:
            action = menu.addAction(label)
            group.addAction(action)
            action.setCheckable(True)
            action.setChecked(code == self.language_preference)
            action.triggered.connect(lambda checked, key=code: self.choose_language(key) if checked else None)
            self.language_actions[code] = action
        button.setMenu(menu)
        return button

    def choose_language(self, code):
        if code == self.language_preference:
            return
        if self.language_switch_pending:
            return
        if self.job:
            self.language_actions[self.language_preference].setChecked(True)
            self.statusBar().showMessage(tr('Finish the current operation before closing.'))
            return
        # Leave the menu action before replacing the window that owns it.
        self.language_switch_pending = True
        QTimer.singleShot(0, lambda: self.switch_language(code))

    def switch_language(self, code):
        from language_packs import use_language

        self.language_switch_pending = False
        app = QApplication.instance()
        if self.job or not self.isVisible() or code == self.language_preference:
            self.language_actions[self.language_preference].setChecked(True)
            return
        page = self.nav.currentRow()
        member = self.slots.currentText()
        show_report = self.stack.currentWidget() is self.tabs and self.tabs.currentIndex() == 1
        geometry = self.saveGeometry()
        self.settings.setValue('language', code)
        replacement = None
        try:
            replacement = Window()
            replacement.restoreGeometry(geometry)
            replacement.extended_limits.setChecked(self.extended_limits.isChecked())
            replacement.of_labels = dict(self.of_labels)
            if self.saves:
                replacement.set_source(self.source, self.source_bytes, self.saves, self.import_members)
                replacement.histories = self.histories
                replacement.exported = self.exported
                replacement.drafts.update(self.drafts)
                slot = list(self.saves).index(member)
                replacement.slots.setCurrentIndex(slot)
                replacement.update_state()
            replacement.nav_pick(page, self.nav_sub)
            if show_report:
                replacement.show_report(self.results.toPlainText())
        except Exception as exc:
            if replacement is not None:
                replacement.deleteLater()
            self.settings.setValue('language', self.language_preference)
            self.language_actions[self.language_preference].setChecked(True)
            use_language(self.language)
            self.apply_theme()
            self.error(exc)
            return
        self.turn.cancel()
        app.active_vice_window = replacement
        replacement.show()
        self.hide()
        self.deleteLater()

    @staticmethod
    def label(text,role=None):
        w=QLabel(tr(text));w.setTextFormat(Qt.TextFormat.PlainText)
        if role:w.setObjectName(role)
        return w
    def button(self,text,fn,primary=False,loaded=True):
        if text.endswith('  ▾'):
            text = mnemonic(text[:-3]) + '  ▾'
        else:
            text = mnemonic(text)
        # v0.73: call with no arguments. Qt's clicked(checked) passed False into handlers' first optional parameter
        # (bank_history_dialog(show=False) built the dialog but never showed it; same for other v0.68+ handlers).
        b=QPushButton(text);b.clicked.connect(lambda *_a, _fn=fn: _fn())
        if primary:b.setObjectName('primary')
        if loaded:self.buttons.append(b)
        return b
    def page(self,title,description):
        w=QWidget();l=QVBoxLayout(w);l.setContentsMargins(28,22,28,22);l.setSpacing(14);hd=self.label(title,'heading');hd.setWordWrap(True);hd.setProperty('title',tr(title));self.headings.append(hd);l.addWidget(hd);hd.hide();bar=QFrame();bar.setObjectName('accentbar');l.addWidget(bar);bar.hide();d=self.label(description,'muted');d.setWordWrap(True);l.addWidget(d);return w,l
    def card(self,layout,title):
        w=QFrame();w.setObjectName('card');l=QVBoxLayout(w);l.setContentsMargins(14,12,14,12);l.addWidget(self.label(title,'section'));layout.addWidget(w);return l
    def menu_sections(self,l,hero=None):
        '''v1.27: turn a page of cards into a game settings screen: the card titles as a big list on the left, the
        picked card on the right. Notices that follow a card move into it. Returns (list, stack).'''
        from PyQt6.QtWidgets import QListWidget,QStackedWidget
        items=[l.takeAt(0) for _ in range(l.count())]
        lst=QListWidget();lst.setObjectName('sectionlist');stack=QStackedWidget();stack.setObjectName('sectionstack');last=None;keep=[]
        for it in items:
            w=it.widget()
            if w is not None and w.objectName()=='card':
                title=w.findChild(QLabel);lst.addItem(title.text() if title else f'Section {lst.count()+1}')
                if title:title.hide()
                w.setObjectName('detailpanel');stack.addWidget(w);last=w
            elif w is not None and last is not None and w.objectName()!='hint' and isinstance(w,QLabel):last.layout().addWidget(w)
            elif w is not None:keep.append(w)
            elif it.layout() is not None:keep.append(it.layout())
        for w in keep:(l.addWidget if isinstance(w,QWidget) else l.addLayout)(w)
        if hero is not None:l.addWidget(hero)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);split.addWidget(lst,3);split.addWidget(stack,7)
        for i in range(stack.count()):stack.widget(i).layout().addStretch(1)
        lst.setWordWrap(True);lst.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lst.currentRowChanged.connect(stack.setCurrentIndex);lst.setCurrentRow(0);lst.setMinimumHeight(360)
        return lst,stack
    def notice(self,l,text,role='notice'):
        n=self.label(text,role);n.setWordWrap(True);l.addWidget(n)
    def table(self,headers,fast=False):
        from theme import FastTable
        if fast:t=FastTable(headers)
        else:t=QTableWidget(0,len(headers));t.setHorizontalHeaderLabels([tr(header) for header in headers])
        t.setAlternatingRowColors(True);t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection);t.verticalHeader().hide();t.verticalHeader().setDefaultSectionSize(34);t.setShowGrid(False);t.setWordWrap(False);t.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter);t.horizontalHeader().setStretchLastSection(True)
        self.style_columns(t,headers);return t
    def style_columns(self,t,headers):
        '''v0.62: raw ID columns show only with advanced tools; number columns are right-aligned.'''
        from theme import ID_COLUMNS,NUMERIC_COLUMNS,NumberDelegate
        advanced=self.settings.value('advanced',False) in (True,'true','1',1)
        if not hasattr(self,'id_columns'):self.id_columns=[]
        delegate=None
        for c,h in enumerate(headers):
            if h in ID_COLUMNS and len(headers)>1:
                self.id_columns.append((t,c));t.setColumnHidden(c,not advanced)
            elif h in NUMERIC_COLUMNS:
                delegate=delegate or NumberDelegate(t);t.setItemDelegateForColumn(c,delegate)
                item=t.horizontalHeaderItem(c) if isinstance(t,QTableWidget) else None
                if item is not None:item.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
                elif hasattr(t.model(),'right_headers'):t.model().right_headers.add(c)
    def enable_cell_edits(self,table,handler):
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        table.setEditTriggers(QAbstractItemView.EditTrigger.CurrentChanged |
                              QAbstractItemView.EditTrigger.SelectedClicked |
                              QAbstractItemView.EditTrigger.EditKeyPressed)
        table.itemChanged.connect(handler)

    def mark_editable_cells(self,table,column,writable):
        columns=table.columnCount()
        if not isinstance(columns,int):return
        was_blocked=table.blockSignals(True)
        try:
            for row,editable in enumerate(writable):
                for index in range(columns):
                    item=table.item(row,index)
                    flags=item.flags() & ~Qt.ItemFlag.ItemIsEditable
                    if index==column and editable:
                        flags|=Qt.ItemFlag.ItemIsEditable
                    item.setFlags(flags)
        finally:
            table.blockSignals(was_blocked)

    def fill(self,t,rows):
        from theme import FastTable
        if isinstance(t,FastTable):   # v0.38: model reset, Qt sizes columns from a sample of rows
            t.blockSignals(True)
            try:t.set_rows(rows);t.clearSelection()
            finally:t.blockSignals(False)
            return
        # v0.38 fix: with 'resize to contents' columns Qt re-measured the whole column on every setItem once the table had
        # been shown (quadratic: 150 s for the 2,901-row Stats table after an edit -> "Not Responding"). Columns are
        # fixed while filling and measured once afterwards.
        n=t.columnCount();n=n if isinstance(n,int) else 0   # stub Qt (headless smoke) returns placeholders
        h=t.horizontalHeader();modes=[h.sectionResizeMode(c) for c in range(n)];sorting=t.isSortingEnabled()
        t.setUpdatesEnabled(False);t.blockSignals(True);t.setSortingEnabled(False)
        for c in range(n):h.setSectionResizeMode(c,QHeaderView.ResizeMode.Fixed)
        try:
            t.clearContents();t.setRowCount(len(rows));t.setCurrentCell(-1,-1)
            for i,row in enumerate(rows):
                t.setRowHidden(i,False)
                for j,v in enumerate(row):it=QTableWidgetItem(str(v));it.setToolTip(str(v));t.setItem(i,j,it)
        finally:
            for c,m in enumerate(modes):h.setSectionResizeMode(c,m)
            t.setSortingEnabled(sorting);t.blockSignals(False);t.setUpdatesEnabled(True)
    def money_columns(self,width=None):
        '''v0.65: 3 money cards per row on wide windows, 2 on medium, 1 on narrow.'''
        width=width if type(width) is int else getattr(self,'win_width',1500)
        width=(width if type(width) is int else 1500)-252-56-24
        return 3 if width>=1000 else 2 if width>=560 else 1
    def resizeEvent(self,event):
        super().resizeEvent(event)
        cards=[self.money_grid.itemAt(i).widget() for i in range(self.money_grid.count())] if hasattr(self,'money_grid') else []
        ww=event.size().width();self.win_width=ww if type(ww) is int else 1500;cols=self.money_columns(self.win_width)
        if cards and cols!=getattr(self,'money_cols_now',None):
            self.money_cols_now=cols
            for i,card in enumerate(cards):
                self.money_grid.removeWidget(card);self.money_grid.addWidget(card,i//cols,i%cols)
        if not getattr(self,'dashboard_cards',None):
            return
        # Reserve the sidebar, page margins, and room for the page scrollbar.
        available=event.size().width()-252-56-24
        card_width=max(card.minimumSizeHint().width() for card in self.dashboard_cards)
        columns=4 if available>=4*card_width+36 else 2
        if columns!=self.dashboard_columns:
            self.dashboard_columns=columns
            for index,card in enumerate(self.dashboard_cards):
                self.dashboard_grid.removeWidget(card)
                self.dashboard_grid.addWidget(card,index//columns,index%columns)

    def scroll_page(self, widget):
        scroller=QScrollArea()
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QFrame.Shape.NoFrame)
        scroller.setWidget(widget)
        return scroller

    def add_page(self,w):
        page=self.scroll_page(w)
        self.pages.append(page)
        self.stack.addWidget(page)
    def make_pages(self):
        p,l=self.page('Overview','Change the most common things right here. Everything else is in the pages on the left.');self.add_page(p);self.overview_desc=l.itemAt(2).widget()   # 0 title, 1 accent bar (both hidden), 2 description
        self.welcome=QFrame();self.welcome.setObjectName('welcome');wl=QVBoxLayout(self.welcome);wl.setContentsMargins(40,48,40,48);wl.setSpacing(12)
        wl.addWidget(self.label('Open a decrypted save to begin','welcome_title'),0,Qt.AlignmentFlag.AlignHCenter)
        t=self.label('Open or drop a decrypted ZIP, an extracted save folder, or a story file containing JSAV. Edits stay in memory until you save or export.','muted');t.setWordWrap(True);t.setAlignment(Qt.AlignmentFlag.AlignHCenter);wl.addWidget(t)
        ob=self.button('Open save…',self.open,True,False);ob.setMinimumWidth(200);ob.setMinimumHeight(48);wl.addWidget(ob,0,Qt.AlignmentFlag.AlignHCenter);l.addWidget(self.welcome)
        self.recent_title=self.label('Recent saves','section');wl.addSpacing(10);wl.addWidget(self.recent_title,0,Qt.AlignmentFlag.AlignHCenter)   # v1.19
        self.recent_box=QVBoxLayout();self.recent_box.setSpacing(8);wl.addLayout(self.recent_box);self.refresh_recent()
        self.dashboard=QWidget();dl=QVBoxLayout(self.dashboard);dl.setContentsMargins(0,0,0,0);dl.setSpacing(14);l.addWidget(self.dashboard)
        self.ov_title=self.label('','section');dl.addWidget(self.ov_title)
        grid=self.dashboard_grid=QGridLayout();grid.setSpacing(12);dl.addLayout(grid);self.dashboard_cards=[];self.dashboard_columns=4;self.stats_cards={};self.quick_edits={};self.quick_accounts={};self.quick_widgets={}
        for i,key in enumerate(['Lucia · cash','Jason · cash','Bank checking','Family savings']):
            f,v,sub=stat_card(key);self.stats_cards[key]=(v,sub);grid.addWidget(f,0,i);self.dashboard_cards.append(f)
            row=QHBoxLayout();row.setSpacing(6);e=QLineEdit();e.setPlaceholderText(tr('New amount'));row.addWidget(e,1)
            bm=self.button('Max',lambda checked=False,k=key:self.quick_money(k,True));bs=self.button('Set',lambda checked=False,k=key:self.quick_money(k),True);row.addWidget(bm);row.addWidget(bs);self.quick_widgets[key]=(e,bm,bs)
            e.returnPressed.connect(lambda k=key:self.quick_money(k));f.layout().addLayout(row);self.quick_edits[key]=e
        f,v,sub=stat_card('Playing as');self.stats_cards['Playing as']=(v,sub);grid.addWidget(f,1,0);self.dashboard_cards.append(f)
        row=QHBoxLayout();self.char_box=QComboBox();self.char_box.addItems(list(char_tools.CHARACTERS));row.addWidget(self.char_box,1);row.addWidget(self.button('Switch',self.apply_character,True));f.layout().addLayout(row)
        f,v,sub=stat_card('In-game date');self.stats_cards['In-game date']=(v,sub);grid.addWidget(f,1,1);self.dashboard_cards.append(f)
        row=QHBoxLayout();self.quick_date=QLineEdit();self.quick_date.setPlaceholderText(tr('YYYY-MM-DD HH:MM:SS'));row.addWidget(self.quick_date,1);row.addWidget(self.button('Set',self.quick_clock,True));self.quick_date.returnPressed.connect(self.quick_clock);f.layout().addLayout(row)
        f,v,sub=stat_card('Unlocks');self.stats_cards['Unlocks']=(v,sub);grid.addWidget(f,1,2);self.dashboard_cards.append(f);f.layout().addWidget(self.button('Max',self.max_unlocks))
        f,v,sub=stat_card('Collections');self.stats_cards['Collections']=(v,sub);grid.addWidget(f,1,3);self.dashboard_cards.append(f);f.layout().addWidget(self.button('Max',self.complete_collections))
        f,v,sub=stat_card('Collectibles');self.stats_cards['Collectibles']=(v,sub);grid.addWidget(f,2,0);self.dashboard_cards.append(f)
        f.layout().addWidget(self.button('Max',lambda:self.mark_collectibles(True)))
        f,v,sub=stat_card('Weapons & variants');self.stats_cards['Weapons & variants']=(v,sub)
        grid.addWidget(f,2,1);self.dashboard_cards.append(f)
        row=QHBoxLayout();f.layout().addLayout(row)
        row.addWidget(self.button('Max weapons & variants…',self.max_weapon_inventory))
        row.addWidget(self.button('Unlock variants…',lambda:self.unlock_variants(True)))
        f,v,sub=stat_card('DaCity Coin');self.stats_cards['DaCity Coin']=(v,sub)
        grid.addWidget(f,2,2);self.dashboard_cards.append(f)
        row=QHBoxLayout();f.layout().addLayout(row)
        self.coin_amount=QLineEdit();self.coin_amount.setPlaceholderText(tr('New coin amount'))
        row.addWidget(self.coin_amount,1)
        self.coin_apply=self.button('Set',self.apply_dacity_coin,True);row.addWidget(self.coin_apply)
        self.coin_amount.returnPressed.connect(self.apply_dacity_coin)
        self.extended_limits=QCheckBox(mnemonic('Allow values above normal edit limits'))
        self.extended_limits.setToolTip(tr('Raises supported limits and shows more existing pocket, tool and storage quantities in Inventory. GTA VI may clamp oversized values on load.'))
        self.extended_limits.toggled.connect(self.refresh_limit_controls)
        dl.addWidget(self.extended_limits)
        dl.addWidget(self.label('Quick cheats','section'))
        actions=FlowLayout(spacing=8);dl.addLayout(actions)
        actions.addWidget(self.button('Refill all ammo…',lambda:self.fill_up('ammo')))
        actions.addWidget(self.button('Max all money…',lambda:self.fill_up('money')))
        actions.addWidget(self.button('Max consumables…',lambda:self.fill_up('consumables')))
        actions.addWidget(self.button('Remove map fog…',lambda:self.reveal_map(True,True)))
        actions.addWidget(self.button('Unlock all cheats…',self.unlock_all_cheats))
        actions.addWidget(self.button('Cheats before the ending',self.toggle_cheats_before_ending))   # v0.94
        actions.addWidget(self.button('Complete all collections…',self.complete_collections))
        actions.addWidget(self.button('Find all collectibles…',lambda:self.mark_collectibles(True)))
        actions.addWidget(self.button('Completion boost…',self.quick_completion))
        dl.addWidget(self.label('Goals','section'))   # v1.30: one pick, several edits, preview first
        import goals as _goals;row=FlowLayout(spacing=8);dl.addLayout(row);self.goal_buttons={}
        for key,title,desc,_steps in _goals.GOALS:
            b=self.button(title,lambda _c=False,k=key:self.goal_preview(k));b.setToolTip(desc);row.addWidget(b);self.goal_buttons[key]=b
        gp=QFrame();gp.setObjectName('detailpanel');self.goal_panel=gp;gl=QVBoxLayout(gp);gl.setContentsMargins(22,14,22,16);gl.setSpacing(8);dl.addWidget(gp);gp.hide()
        self.goal_sub=self.label('','fieldlabel');gl.addWidget(self.goal_sub)
        self.goal_title=QLabel('');self.goal_title.setObjectName('detailtitle');self.goal_title.setProperty('size','m');gl.addWidget(self.goal_title)
        self.goal_list=QLabel('');self.goal_list.setObjectName('detailvalue');self.goal_list.setWordWrap(True);gl.addWidget(self.goal_list)
        grow=QHBoxLayout();gl.addLayout(grow);self.goal_apply=self.button('Do it',self.goal_apply_now,True);self.goal_apply.setMinimumHeight(44);grow.addWidget(self.goal_apply)
        grow.addWidget(self.button('Not now',lambda:self.goal_panel.hide()));grow.addStretch(1);self.goal_key=None
        row=FlowLayout(spacing=10);dl.addLayout(row)
        row.addWidget(self.button('Fill up everything…',lambda:self.fill_up(),True));row.addWidget(self.button('Review changes…',self.review_changes));row.addWidget(self.button('Is it ready?',self.check_ready))   # v1.41;row.addWidget(self.button('Discard changes in this snapshot…',self.reset_snapshot))
        dl.addWidget(self.button('Import summary…',self.show_import_summary),0,Qt.AlignmentFlag.AlignLeft)
        self.summary=self.label('No save loaded.','muted');self.metrics=[self.label('—','muted') for _ in range(3)]  # kept for the research report, not shown
        self.notice(dl,'Exports are decrypted saves; re-encrypt them with the same service you used to decrypt.')
        l.addStretch()
        p,l=self.page('Money & banking','Every balance in this save. Type a new amount and press Set, or Max for the current limit. Wallets belong to one character; bank checking and family savings are shared.');self.add_page(p)
        self.money_cards_box=QWidget();self.money_grid=QGridLayout(self.money_cards_box);self.money_grid.setContentsMargins(0,0,0,0);self.money_grid.setSpacing(12);l.addWidget(self.money_cards_box);self.money_cards=[]
        self.money_table=self.table(['Account','Balance','Current limit']);l.addWidget(self.money_table,1);self.money_table.hide();self.money_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.money_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.money_hidden_row=QWidget();row=QHBoxLayout(self.money_hidden_row);row.setContentsMargins(0,0,0,0);l.addWidget(self.money_hidden_row);self.money_hidden_row.hide();row.addWidget(self.label('New balance','muted'));self.money_value=QLineEdit();self.money_value.setPlaceholderText(tr('e.g. 85000'));row.addWidget(self.money_value,1);self.money_max=self.button('Use max',self.fill_money_max);row.addWidget(self.money_max);self.money_apply=self.button('Apply',self.apply_money,True);row.addWidget(self.money_apply);self.money_reset=self.button('Reset checking to 0…',self.reset_checking);row.addWidget(self.money_reset);self.money_table.currentCellChanged.connect(self.money_selected)
        self.enable_cell_edits(self.money_table,self.edit_balance_cell)
        self.money_opts=QWidget();opts=FlowLayout(self.money_opts,spacing=8);l.addWidget(self.money_opts);self.money_opts.hide()   # v0.65: options hidden (owner asked); defaults kept
        self.money_sync=QCheckBox(mnemonic('Keep stats and bank history consistent'));self.money_sync.setChecked(True);self.money_sync.setToolTip(tr('Updates stats 262/265/274/275 and the newest bank ledger entry so in-game totals agree with the inventory.'));opts.addWidget(self.money_sync);self.money_all=QCheckBox(mnemonic('Also change the autosave'));self.money_all.setToolTip(tr('Also stage the same balance in every other snapshot (e.g. the autosave), each with its own capacity checks and mirrors.'));opts.addWidget(self.money_all)
        self.money_details=self.label('Select an account to see its limits.','hint');self.money_details.setWordWrap(True);l.addWidget(self.money_details);self.money_details.hide()
        srow=FlowLayout(spacing=8);l.addLayout(srow)   # v0.66: safehouse cash stash
        b=self.button('Safehouse cash…',self.edit_safehouse_cash);b.setToolTip(tr('Cash kept at the house: the safe and Jason\'s rainy day fund (two separate boxes).'));srow.addWidget(b)   # v0.72: one button
        srow.addWidget(self.button('Bank history…',self.bank_history_dialog))   # v0.70
        self.money_log=self.label('','muted');self.money_log.setWordWrap(True);l.addWidget(self.money_log)
        l.addStretch(1)
        self.notice(l,'Wallets hold up to 20,000 and the game cuts larger amounts back when it loads. An account must already hold some money to appear here. Tick Allow values above normal edit limits (Overview) to go higher.')
        p,l=self.page('Ammunition','Pick an ammo type and set a new amount, or refill everything you already have.');self.add_page(p)
        self.ammo_table=self.table(['Character','Ammunition','Amount','Full amount','Record ID']);l.addWidget(self.ammo_table,1);self.ammo_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        row=QHBoxLayout();l.addLayout(row);row.addWidget(self.label('New amount','muted'));self.ammo_value=QLineEdit();row.addWidget(self.ammo_value,1);self.ammo_apply=self.button('Apply',self.apply_ammo,True);row.addWidget(self.ammo_apply);row.addWidget(self.button('Refill all',self.apply_refill));row.addWidget(self.button('Set all to 9,999,999…',self.set_high_ammo));row.addWidget(self.button('Add ammo type…',self.add_ammo_type));row.addWidget(self.button('Add every ammo type',self.add_all_ammo));self.ammo_table.currentCellChanged.connect(self.ammo_selected)
        self.enable_cell_edits(self.ammo_table,self.edit_ammo_cell)
        self.notice(l,'Full amounts are the largest seen in real saves, not confirmed limits. Refill never adds weapons. ')
        p,l=self.page('World & time','Where you load in, and the in-game date and time.');self.add_page(p)
        c=self.card(l,'Position');row=QHBoxLayout();c.addLayout(row);self.xyz=[]
        for axis in 'XYZ':
            col=QVBoxLayout();col.addWidget(self.label(axis,'muted'));v=QLineEdit();col.addWidget(v);row.addLayout(col);self.xyz.append(v)
        prow=QHBoxLayout();c.addLayout(prow);prow.addWidget(self.button('Apply position',self.apply_coords,True));prow.addWidget(self.button('Copy from other snapshot…',self.position_from_snapshot));prow.addWidget(self.button('Game save spots…',self.teleport_spot));prow.addWidget(self.button('Save as bookmark…',self.bookmark_position));prow.addWidget(self.button('Go to bookmark…',self.load_bookmark));c=self.card(l,'In-game date and time');self.date_value=QLineEdit();self.date_value.setPlaceholderText(tr('YYYY-MM-DD HH:MM:SS'));c.addWidget(self.date_value);c.addWidget(self.button('Apply date and time',self.apply_clock,True));self.notice(l,'A bad position can load you inside a wall or under the map. Use bookmarks or copy a position from another save.','warning');l.addStretch()
        import upkeep
        c=self.card(l,'Weather');wrow=QHBoxLayout();c.addLayout(wrow);wrow.addWidget(self.label('Season','muted'))
        self.season_box=QComboBox();self.season_box.addItems([tr(n) for n in upkeep.SEASONS]);wrow.addWidget(self.season_box)
        wrow.addWidget(self.button('Apply season',self.apply_season,True));wrow.addStretch(1)
        self.season_label=self.label('','hint');c.addWidget(self.season_label)
        c=self.card(l,'Launch');lrow=QHBoxLayout();c.addLayout(lrow)
        for _label,_metres in upkeep.LAUNCHES.items():
            lrow.addWidget(self.button(f'{_label} (+{_metres:,.0f} m)',lambda _checked=False,m=_metres,t=_label:self.apply_launch(t,m)))
        lrow.addStretch(1)
        self.notice(l,'Launch moves where you load in straight up; the game drops you from there. Season changes the weather pattern the game resumes with.')
        c=self.card(l,'World resets');rrow=QHBoxLayout();c.addLayout(rrow)
        for _title,_prompt,_name in (
                ('Expire business cooldowns','Fast-forward store and crime-business cooldown, recovery and restock timers to now? Robbery history is kept.','expire_business_timers'),
                ('Clear gang retaliation','Clear pending gang retaliation (escalation) in this slot?','clear_gang_retaliation'),
                ('Clear store alarms','Clear triggered store alarm history in this slot?','clear_store_alarms'),
                ('Reset vehicle deliveries','Reset today\'s personal-vehicle delivery count?','reset_vehicle_summons'),
                ('Clear police heat','Reset police heat requests to the empty state the game writes when nothing is active?','clear_heat')):
            rrow.addWidget(self.button(_title+'…',lambda _checked=False,t=_title,p=_prompt,n=_name:self.upkeep_action(t,p,n)))
        rrow.addWidget(self.button('Phone texts…',self.phone_texts_dialog))   # v0.70
        rrow.addStretch(1)
        c=self.card(l,'Map');self.map_label=self.label('Open a save to see how much of Leonida you have uncovered.','muted');self.map_label.setWordWrap(True);c.addWidget(self.map_label)
        self.map_regions=self.label('','hint');self.map_regions.setWordWrap(True);c.addWidget(self.map_regions)
        mrow=QHBoxLayout();c.addLayout(mrow);self.map_all=self.button('Reveal the whole map',lambda:self.reveal_map(True,True),True);mrow.addWidget(self.map_all)
        mrow.addWidget(self.button('Regions only',lambda:self.reveal_map(False,True)));mrow.addWidget(self.button('All but one region',lambda:self.reveal_map(True,True,leave_one=True)));mrow.addWidget(self.button('Discover all shops && places',self.discover_places));mrow.addStretch()   # v0.84/v0.89
        self.notice(l,'Uncovering adds the missing areas to the list the game keeps of places you have explored; nothing you found is removed.')
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(6)   # v1.27 world screen
        self.world_big=QLabel('');self.world_big.setObjectName('detailtitle');self.world_big.setProperty('size','m');hv.addWidget(self.world_big)
        from PyQt6.QtWidgets import QProgressBar as _Bar;self.world_bar=_Bar();self.world_bar.setObjectName('bigbar');self.world_bar.setTextVisible(False);self.world_bar.setFixedHeight(14);hv.addWidget(self.world_bar)
        self.world_sub=self.label('','hint');hv.addWidget(self.world_sub)
        self.world_sections,self.world_stack=self.menu_sections(l,hero)
        self.pages.append(None) # inventory uses nested stack
        p,l=self.page('Compare saves','See what changed between this snapshot and another save.');self.add_page(p);c=self.card(l,'Compare');c.addWidget(self.button('What changed? (vs another snapshot or save)…',self.readable_compare,True));c.addWidget(self.button('New records since an older save (name purchases)…',self.purchases_report));c.addWidget(self.button('Block-by-block comparison…',self.compare));c.addWidget(self.button('Compare external archives…',self.compare_external));self.notice(l,'"New records" lists what was added since an older save in the order it happened, which is how unnamed items get identified.');l.addStretch()
        p,l=self.page('Research tools','Read-only analysis of the save format, for research.');self.add_page(p)
        l.addWidget(self.button('Saved script state…',self.script_state_report))
        c=self.card(l,'Raw save data editor');d=self.label('Change any single value in the save directly: pick a section, search, select a value, edit it. Its type is kept (number, true/false, id). No game rules are applied — for things no other page covers.','muted');d.setWordWrap(True);c.addWidget(d);c.addWidget(self.button('Open raw save data editor…',self.raw_editor_dialog))   # v0.74
        for title,desc,fn in [('Inventory audit','Validate inventory tables, parent references and serialization order.',self.audit_inventory),('Forensics','Inspect wrappers, cross-block references and packed states.',self.forensics),('Deep research','Compare statistics, catalogs and embedded binary payloads.',self.deep_research),('Find hashes or values','Search a JOAAT name, number or hexadecimal hash.',self.search),('Mapping registry','Review documented fields, evidence and confidence levels.',self.mapping_report),('Missions and activities','Read-only list of the mission and activity tracker with titles and state bits.',self.missions_report)]:
            c=self.card(l,title);d=self.label(desc,'muted');d.setWordWrap(True);c.addWidget(d);c.addWidget(self.button('Run '+title.lower(),fn))
        l.addStretch();self.pages.append(None)
        self.make_nested()
        p,l=self.page('Statistics','Raw game statistics. Only a few are identified (money totals, time played); money edits keep those in step automatically.');self.add_page(p)
        row=QHBoxLayout();l.addLayout(row);self.stat_filter=QLineEdit();self.stat_filter.setPlaceholderText(tr('Search statistics by ID, value or label…'));row.addWidget(self.stat_filter,1)
        self.stat_table=self.table(['Index','Stat ID','Key','Character','Value','Readable','Label']);l.addWidget(self.stat_table,1)
        row=QHBoxLayout();l.addLayout(row);row.addWidget(self.label('New value','muted'));self.stat_value=QLineEdit();row.addWidget(self.stat_value,1);self.stat_apply=self.button('Apply',self.apply_stat,True);row.addWidget(self.stat_apply)
        self.stat_rows=[];self.stat_filter.textChanged.connect(self.filter_stats);self.stat_table.currentCellChanged.connect(self.stat_selected)
        self.notice(l,'Most raw statistics are unidentified; the game may recalculate some of them.')
        p,l=self.page('Vehicles','Your stored vehicles. Pick one to change its licence plate, swap its modifications or turn it into another car.');self.add_page(p)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1)   # v1.10 garage screen: list left, the picked car right
        left=QVBoxLayout();left.setSpacing(8);split.addLayout(left,4)
        self.vehicle_filter=QLineEdit();self.vehicle_filter.setPlaceholderText(tr('Filter by vehicle, plate, location or ID…'));left.addWidget(self.vehicle_filter)
        self.vehicle_filter.textChanged.connect(self.filter_vehicles)
        self.vehicle_table=self.table(['Vehicle','Plate','Stored at','Space','Special version','Payload ID']);left.addWidget(self.vehicle_table,1);self.vehicle_table.setObjectName('bigrows')
        for c in (2,3,4,5):self.vehicle_table.setColumnHidden(c,True)
        self.id_columns=[(t,c) for t,c in getattr(self,'id_columns',[]) if t is not self.vehicle_table]   # the panel shows the ID
        hh=self.vehicle_table.horizontalHeader();hh.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);hh.setSectionResizeMode(1,QHeaderView.ResizeMode.ResizeToContents)
        self.vehicle_table.verticalHeader().setDefaultSectionSize(46);self.vehicle_table.setMinimumHeight(560);self.vehicle_table.setMinimumWidth(340);self.vehicle_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.vehicle_count=self.label('','hint');left.addWidget(self.vehicle_count)
        detail=QFrame();detail.setObjectName('detailpanel');dl=QVBoxLayout(detail);dl.setContentsMargins(24,18,24,20);dl.setSpacing(12);split.addWidget(detail,7)
        self.vehicle_detail=detail
        top=QHBoxLayout();dl.addLayout(top);self.vehicle_title=QLabel(tr('Pick a vehicle'));self.vehicle_title.setObjectName('detailtitle');self.vehicle_title.setWordWrap(True);top.addWidget(self.vehicle_title,1)
        self.vehicle_plate_badge=QLabel('');self.vehicle_plate_badge.setObjectName('platebadge');self.vehicle_plate_badge.setAlignment(Qt.AlignmentFlag.AlignCenter);top.addWidget(self.vehicle_plate_badge,0,Qt.AlignmentFlag.AlignTop)
        facts=QGridLayout();facts.setHorizontalSpacing(28);facts.setVerticalSpacing(4);dl.addLayout(facts);self.vehicle_facts={}
        for k,(cap) in enumerate(('Stored at','Space','Special version','Payload ID')):
            c=self.label(cap,'fieldlabel');v=QLabel('—');v.setObjectName('detailvalue');v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            facts.addWidget(c,0,k);facts.addWidget(v,1,k);self.vehicle_facts[cap]=v
        dl.addWidget(self.label('Licence plate','section'))
        row=QHBoxLayout();dl.addLayout(row);row.addWidget(self.label('New plate','muted'));self.plate_value=QLineEdit();self.plate_value.setMaxLength(8);self.plate_value.setPlaceholderText(tr('e.g. ABC 123 (shown as ABC ▪ 123); up to 8'));self.plate_value.setToolTip(tr('The state emblem covers positions 4–5, so ABC123 or ABC 123 is written as ABC  123, like the game. A full 8-character plate is kept as typed.'));row.addWidget(self.plate_value,1);self.plate_apply=self.button('Apply to selected',self.apply_plate,True);row.addWidget(self.plate_apply);row.addWidget(self.button('Apply to all plates…',lambda:self.apply_plate(True)))
        self.plate_note=self.label('','muted');self.plate_note.setWordWrap(True);dl.addWidget(self.plate_note)   # v1.45
        dl.addWidget(self.label('Turn it into another car','section'))
        row=QHBoxLayout();dl.addLayout(row);row.addWidget(self.label('Change model to','muted'));self.swap_box=SearchCombo('Search vehicle name, model or hash…','All classes',exact_parts=True);self.swap_models=sorted(vehicle_tools.swap_models(),key=lambda m:m[1].lstrip("'0123456789 ").lower());self.swap_box.set_entries(vehicle_tools.model_picker_entries(self.swap_models));row.addWidget(self.swap_box.group_box);row.addWidget(self.swap_box,1);self.swap_apply=self.button('Change model',self.apply_swap);row.addWidget(self.swap_apply);row.addWidget(self.button('Call in with the phone…',self.call_in_vehicle))   # v1.48
        dl.addWidget(self.label('Parts fitted','section'));self.mod_table=self.table(['Modification','Fitted part','Availability']);mh=self.mod_table.horizontalHeader();mh.setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents);mh.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch);mh.setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents);self.mod_table.setMinimumHeight(340);self.mod_table.verticalHeader().setDefaultSectionSize(52);dl.addWidget(self.mod_table,1)
        row=QHBoxLayout();dl.addLayout(row)
        self.mod_add=self.button('Add missing parts…',self.add_missing_mods,loaded=False);self.mod_add.setEnabled(False);row.addWidget(self.mod_add)
        b=self.button('Turbo, transmission, nitrous…',self.add_vehicle_upgrades);b.setToolTip(tr('Fit turbo, transmission and nitrous to the selected stored car.'));row.addWidget(b)   # v0.69
        dl.addWidget(self.label('Garage','section'))
        row=FlowLayout(spacing=8);dl.addLayout(row)
        row.addWidget(self.label('Space','muted'));self.space_box=QComboBox();self.add_choices(self.space_box,[str(n) for n in vehicle_share.SPACES]);self.space_box.setToolTip(tr('The game only uses spaces 0, 1, 2 and 13 and gives them no names; most cars sit in space 0.'));row.addWidget(self.space_box)
        row.addWidget(self.button('Move to space',self.apply_space))
        row.addWidget(self.button('Remove tracker',self.remove_trackers))   # v0.96
        row.addWidget(self.button('Copy share code',self.copy_vehicle_code));row.addWidget(self.button('Insert from code…',self.insert_vehicle_code));row.addWidget(self.button('Add vehicle by model…',self.insert_vehicle_model));row.addWidget(self.button('Discover vehicles…',self.discover_vehicles))
        self.mod_rows=[];self.vehicle_index=-1
        self.vehicle_rows=[];self.vehicle_table.currentCellChanged.connect(self.vehicle_selected)
        self.vehicle_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.vehicle_table.cellDoubleClicked.connect(self.edit_vehicle_model_cell)
        self.notice(l,'Choose a fitted part in the table to stage a change. Missing parts are available when this save shows a compatible slot on the same model.')
        p,l=self.page('Unlocks & cheats','Cheats, races, arcade games, story activities and garages the game tracks as unlocked. Pick one or more and unlock or lock them.');self.add_page(p)
        from PyQt6.QtWidgets import QProgressBar
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(6);l.addWidget(hero)   # v1.20 unlocks screen
        self.unlock_big=QLabel('—');self.unlock_big.setObjectName('detailtitle');self.unlock_big.setProperty('size','m');hv.addWidget(self.unlock_big)
        self.unlock_bar=QProgressBar();self.unlock_bar.setObjectName('bigbar');self.unlock_bar.setTextVisible(False);self.unlock_bar.setFixedHeight(14);hv.addWidget(self.unlock_bar)
        row=QHBoxLayout();l.addLayout(row);self.unlock_filter=QLineEdit();self.unlock_filter.setPlaceholderText(tr('Search, e.g. rhino, racing, garage…'));row.addWidget(self.unlock_filter,1);self.unlock_cat=QComboBox();self.unlock_cat.setVisible(False);row.addWidget(self.unlock_cat)
        self.unlock_chips=ChipBar(lambda k:self.nav_pick(10,k));self.unlock_chips.set_chips([(c,c) for c,_ in unlock_tools.CATEGORIES]);l.addWidget(self.unlock_chips)
        self.unlock_table=self.table(['Unlock','Category','Status']);self.unlock_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);self.unlock_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);left=QVBoxLayout();split.addLayout(left,6);left.addWidget(self.unlock_table,1)
        self.unlock_table.setObjectName('bigrows');self.unlock_table.verticalHeader().setDefaultSectionSize(44);self.unlock_table.setMinimumHeight(460)
        self.unlock_count=self.label('','hint');left.addWidget(self.unlock_count)
        up=QFrame();up.setObjectName('detailpanel');self.unlock_panel=up;ul=QVBoxLayout(up);ul.setContentsMargins(22,16,22,18);ul.setSpacing(10);split.addWidget(up,4)
        self.unlock_sub=self.label('','fieldlabel');ul.addWidget(self.unlock_sub)
        self.unlock_title=QLabel(tr('Pick one or more on the left'));self.unlock_title.setObjectName('detailtitle');self.unlock_title.setProperty('size','m');self.unlock_title.setWordWrap(True);ul.addWidget(self.unlock_title)
        self.unlock_state=QLabel('');self.unlock_state.setObjectName('statechip');ul.addWidget(self.unlock_state,0,Qt.AlignmentFlag.AlignLeft);self.unlock_state.hide()
        row=QHBoxLayout();ul.addLayout(row);self.unlock_do=self.button('Unlock selected',lambda:self.apply_unlocks(True),True);self.unlock_do.setMinimumHeight(44);row.addWidget(self.unlock_do)
        self.unlock_undo=self.button('Lock selected',lambda:self.apply_unlocks(False));self.unlock_undo.setMinimumHeight(44);row.addWidget(self.unlock_undo)
        ul.addStretch(1);ul.addWidget(self.label('Everything shown','section'));row=FlowLayout(spacing=8);ul.addLayout(row)
        row.addWidget(self.button('Unlock everything shown',lambda:self.apply_unlocks(True,shown=True)));row.addWidget(self.button('Unlock activity menus',self.unlock_activity_menus))
        self.unlock_table.itemSelectionChanged.connect(self.unlock_picked)
        self.unlock_rows=[];self.unlock_filter.textChanged.connect(self.filter_unlocks);self.unlock_cat.currentIndexChanged.connect(self.filter_unlocks)
        self.notice(l,'Unlocking sets the unlocked flag on the entry the save already keeps, the way the game does; nothing is added or moved.')
        p,l=self.page('Collections','Animals, fish, vehicles, weapons and equipment the game counts as discovered.');self.add_page(p)
        row=QHBoxLayout();l.addLayout(row);self.coll_filter=QLineEdit();self.coll_filter.setPlaceholderText(tr('Search, e.g. heron, buccaneer…'));row.addWidget(self.coll_filter,1);self.coll_cat=QComboBox();row.addWidget(self.coll_cat);self.coll_missing=QCheckBox(mnemonic('Only missing'));row.addWidget(self.coll_missing)
        self.coll_group=None;self.coll_chips=ChipBar(lambda k:self.nav_pick(11,k));self.coll_chips.set_chips([(g,g) for g in COLLECTION_GROUPS]);l.addWidget(self.coll_chips)
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(6);l.insertWidget(l.count()-2,hero)   # v1.21 collections screen
        self.coll_big=QLabel('');self.coll_big.setObjectName('detailtitle');self.coll_big.setProperty('size','m');hv.addWidget(self.coll_big)
        self.coll_bar=QProgressBar();self.coll_bar.setObjectName('bigbar');self.coll_bar.setTextVisible(False);self.coll_bar.setFixedHeight(14);hv.addWidget(self.coll_bar)
        self.coll_table=self.table(['Name','Collection','Found']);self.coll_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);self.coll_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.coll_table.setObjectName('bigrows');self.coll_table.verticalHeader().setDefaultSectionSize(44);self.coll_table.setMinimumHeight(460);self.coll_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);left=QVBoxLayout();split.addLayout(left,6);left.addWidget(self.coll_table,1)
        self.coll_count=self.label('','hint');left.addWidget(self.coll_count)
        cp=QFrame();cp.setObjectName('detailpanel');self.coll_panel=cp;cl=QVBoxLayout(cp);cl.setContentsMargins(22,16,22,18);cl.setSpacing(10);split.addWidget(cp,4)
        self.coll_sub=self.label('','fieldlabel');cl.addWidget(self.coll_sub)
        self.coll_title=QLabel(tr('Pick one or more on the left'));self.coll_title.setObjectName('detailtitle');self.coll_title.setProperty('size','m');self.coll_title.setWordWrap(True);cl.addWidget(self.coll_title)
        self.coll_state=QLabel('');self.coll_state.setObjectName('statechip');cl.addWidget(self.coll_state,0,Qt.AlignmentFlag.AlignLeft);self.coll_state.hide()
        self.coll_do=self.button('Mark selected as found',lambda:self.apply_collections(False),True);self.coll_do.setMinimumHeight(44);cl.addWidget(self.coll_do)
        cl.addStretch(1);cl.addWidget(self.label('Everything shown','section'));row=FlowLayout(spacing=8);cl.addLayout(row)
        row.addWidget(self.button('Mark everything shown as found',lambda:self.apply_collections(True)))
        self.coll_table.itemSelectionChanged.connect(self.coll_picked)
        self.coll_rows=[];self.coll_filter.textChanged.connect(self.filter_collections);self.coll_cat.currentIndexChanged.connect(self.filter_collections);self.coll_missing.toggled.connect(self.filter_collections)
        self.notice(l,'Entries come from the game\'s own collection lists; marking one adds it to the save the way the game records a discovery.')
        p,l=self.page('Weapons','Your weapons and their parts. Pick a weapon, then a part, and swap it for another part the game allows on that weapon.');self.add_page(p)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1)   # v1.12 armoury screen: list left, the picked weapon right
        self.weapon_table=self.table(['Character','Weapon','Parts','Changeable','Variants']);h=self.weapon_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch);split.addWidget(self.weapon_table,4)
        for c in (2,3,4):self.weapon_table.setColumnHidden(c,True)
        self.weapon_table.setObjectName('bigrows');self.weapon_table.verticalHeader().setDefaultSectionSize(46);self.weapon_table.setMinimumHeight(560);self.weapon_table.setMinimumWidth(340);self.weapon_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        wp=QFrame();wp.setObjectName('detailpanel');self.weapon_panel=wp;dl=QVBoxLayout(wp);dl.setContentsMargins(24,18,24,20);dl.setSpacing(12);split.addWidget(wp,7)
        self.weapon_sub=self.label('','fieldlabel');dl.addWidget(self.weapon_sub)
        self.weapon_title=QLabel(tr('Pick a weapon on the left'));self.weapon_title.setObjectName('detailtitle');self.weapon_title.setWordWrap(True);dl.addWidget(self.weapon_title)
        dl.addWidget(self.label('Parts','section'))
        self.part_table=self.table(['Part','Fitted','Choices']);ph=self.part_table.horizontalHeader();ph.setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.part_table.setObjectName('bigrows');self.part_table.verticalHeader().setDefaultSectionSize(44);self.part_table.setMinimumHeight(300);dl.addWidget(self.part_table,1)
        row=QHBoxLayout();dl.addLayout(row);row.addWidget(self.label('Replace with','muted'));self.part_box=SearchCombo('Search part name or hash…',exact_parts=True);row.addWidget(self.part_box,1);self.part_apply=self.button('Change part',self.apply_part,True);row.addWidget(self.part_apply)
        dl.addWidget(self.label('Named variants','section'));self.variant_label=self.label('Pick a weapon to see its named variants','hint');self.variant_label.setWordWrap(True);dl.addWidget(self.variant_label);row=FlowLayout(spacing=8);dl.addLayout(row)
        self.variant_one=self.button('Unlock variants of this weapon',lambda:self.unlock_variants(False));row.addWidget(self.variant_one);self.variant_all=self.button('Unlock all variants',lambda:self.unlock_variants(True));row.addWidget(self.variant_all);row.addWidget(self.button('Camo && finish…',self.weapon_look))   # v0.99
        l.addWidget(self.label('Add a weapon','section'));row=QHBoxLayout();l.addLayout(row);row.addWidget(self.label('Add weapon','muted'));self.add_weapon_box=SearchCombo('Type a weapon, e.g. pistol, knife…','All types');row.addWidget(self.add_weapon_box.group_box);row.addWidget(self.add_weapon_box,1)
        self.add_weapon_who=QComboBox();self.add_choices(self.add_weapon_who,['Both characters','Lucia','Jason']);row.addWidget(self.add_weapon_who);self.add_weapon_button=self.button('Add weapon',lambda:self.add_weapons(False),True);row.addWidget(self.add_weapon_button);self.add_all_button=self.button('Add all missing',lambda:self.add_weapons(True));row.addWidget(self.add_all_button)
        self.add_weapon_rows=[];self.variant_rows={}
        self.weapon_rows=[];self.part_options=[];self.weapon_index=-1;self.weapon_table.currentCellChanged.connect(self.weapon_selected);self.part_table.currentCellChanged.connect(self.part_selected)
        self.notice(l,'Choices come from the game weapon data: only parts listed for this weapon (finishes and wood tones fit every weapon) that have an in-game name. Part types are inferred from the part names. Parts you have not unlocked may be ignored or reset by the game. Adding a weapon builds it the way the game builds a newly bought one (default parts, no ammunition); buying gives both characters a copy, so both is the default.')
        p,l=self.page('Pocket & tools','Things your characters carry: drugs, snacks, jewellery, cards and data in the pocket; lockpicks, jammers, lures and other tools; food and drink in the safehouse storage. Double-click a Lucia or Jason quantity to set it, or use Give to update selected items.');self.add_page(p)
        row=QHBoxLayout();l.addLayout(row);self.item_filter=QLineEdit();self.item_filter.setPlaceholderText(tr('Search, e.g. lockpick, cigar, necklace…'));row.addWidget(self.item_filter,1);self.item_kind=QComboBox();self.add_choices(self.item_kind,['Pocket','Tools','Safehouse storage']);row.addWidget(self.item_kind)
        self.item_group=None;self.item_chips=ChipBar(self.pick_item_group);l.addWidget(self.item_chips)
        self.item_table=self.table(['Item','Lucia','Jason','Stack limit']);h=self.item_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);split.addWidget(self.item_table,6);self.item_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.item_table.setObjectName('bigrows');self.item_table.verticalHeader().setDefaultSectionSize(44);self.item_table.setMinimumHeight(520)   # v1.13 pocket screen
        ip=QFrame();ip.setObjectName('detailpanel');self.item_panel=ip;il=QVBoxLayout(ip);il.setContentsMargins(22,16,22,18);il.setSpacing(10);split.addWidget(ip,4)
        self.item_sub=self.label('','fieldlabel');il.addWidget(self.item_sub)
        self.item_title=QLabel(tr('Pick an item on the left'));self.item_title.setObjectName('detailtitle');self.item_title.setProperty('size','m');self.item_title.setWordWrap(True);il.addWidget(self.item_title)
        counts=QHBoxLayout();counts.setSpacing(12);il.addLayout(counts);self.item_counts={}
        for who in ('Lucia','Jason'):
            box=QFrame();box.setObjectName('countbox');bl=QVBoxLayout(box);bl.setContentsMargins(14,8,14,10);bl.setSpacing(0);bl.addWidget(self.label(who.upper(),'fieldlabel'))
            n=QLabel('—');n.setObjectName('bignumber');bl.addWidget(n);self.item_counts[who]=n;counts.addWidget(box,1)
        il.addWidget(self.label('Give','section'))
        self.item_table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked |
                                        QAbstractItemView.EditTrigger.EditKeyPressed)
        self.item_table.itemChanged.connect(self.edit_item_quantity)
        row=QHBoxLayout();il.addLayout(row);row.addWidget(self.label('Amount','muted'));self.item_amount=QLineEdit();self.item_amount.setPlaceholderText(tr('Pick an item first'));row.addWidget(self.item_amount,1);self.item_who=QComboBox();self.add_choices(self.item_who,['Both characters','Lucia','Jason']);row=QHBoxLayout();il.addLayout(row);row.addWidget(self.label('To','muted'));row.addWidget(self.item_who,1)
        self.item_give=self.button('Give',self.give_item,True);row=QHBoxLayout();il.addLayout(row);row.addWidget(self.item_give);self.item_give.setMinimumHeight(44);il.addStretch(1)
        il.addWidget(self.label('Everything in the list','section'));self.item_max=self.button('Give max of everything shown',lambda:self.give_item(True));il.addWidget(self.item_max)
        self.item_rows=[];self.item_filter.textChanged.connect(self.filter_items);self.item_kind.currentIndexChanged.connect(self.refresh_items);self.item_table.currentCellChanged.connect(self.item_selected)
        self.notice(l,'Items and stack limits come from the game item definitions. A character who already carries an item gets the new amount; otherwise the item is added the way the game adds it (one record in the pocket or tool slot). Story items you have not reached may confuse missions.')
        p,l=self.page('Player model','Who you load in as. The save stores a ped personality here (Lucia and Jason are two of the 297 in the game data); everything else is a test of whether the game accepts another personality in the player slot.');self.add_page(p)
        hero=QFrame();hero.setObjectName('detailpanel');hl2=QHBoxLayout(hero);hl2.setContentsMargins(22,14,22,14);hl2.setSpacing(16);l.addWidget(hero)   # v1.15 player model screen
        nv=QVBoxLayout();nv.setSpacing(0);hl2.addLayout(nv,1);nv.addWidget(self.label('NOW PLAYING AS','fieldlabel'));self.model_now=QLabel('—');self.model_now.setObjectName('detailtitle');self.model_now.setProperty('size','m');nv.addWidget(self.model_now)
        for who in ('Lucia','Jason'):
            b=self.button('Play as '+who,lambda _w=who:self.apply_model(char_tools.CHARACTERS[_w]));b.setObjectName('tile');b.setMinimumHeight(48);hl2.addWidget(b)
        row=QHBoxLayout();l.addLayout(row);self.model_filter=QLineEdit();self.model_filter.setPlaceholderText(tr('Search, e.g. gang, cop, military, hippy, shark…'));row.addWidget(self.model_filter,1)
        self.model_group=None;self.model_chips=ChipBar(self.pick_model_group);l.addWidget(self.model_chips)
        self.model_table=self.table(['Personality','Group','Id']);h=self.model_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);split.addWidget(self.model_table,6)
        self.model_table.setColumnHidden(2,True);self.id_columns=[(t,c) for t,c in getattr(self,'id_columns',[]) if t is not self.model_table];self.model_table.setObjectName('bigrows');self.model_table.verticalHeader().setDefaultSectionSize(44);self.model_table.setMinimumHeight(480)
        mp=QFrame();mp.setObjectName('detailpanel');self.model_panel=mp;dl=QVBoxLayout(mp);dl.setContentsMargins(22,16,22,18);dl.setSpacing(10);split.addWidget(mp,4)
        self.model_sub=self.label('','fieldlabel');dl.addWidget(self.model_sub)
        self.model_title=QLabel(tr('Pick a personality on the left'));self.model_title.setObjectName('detailtitle');self.model_title.setProperty('size','m');self.model_title.setWordWrap(True);dl.addWidget(self.model_title)
        self.model_risk=QLabel(tr('TEST: THE GAME MAY RESET IT OR REFUSE THE SAVE'));self.model_risk.setObjectName('statechip');dl.addWidget(self.model_risk,0,Qt.AlignmentFlag.AlignLeft);self.model_risk.hide()
        dl.addStretch(1);dl.addWidget(self.label('Or type a model name or ID','section'))
        row=QHBoxLayout();dl.addLayout(row);row.addWidget(self.label('Model name or hex ID','muted'));self.model_hex=QLineEdit();self.model_hex.setPlaceholderText(tr('e.g. A122F760 (standard_ped)'));row.addWidget(self.model_hex,1)
        self.model_apply=self.button('Use this personality (test)',lambda:self.apply_model(None),True);self.model_apply.setMinimumHeight(44);dl.addWidget(self.model_apply)
        l.addWidget(self.label('Browse every personality','section'));row=FlowLayout(spacing=8);l.addLayout(row)
        self.model_picker=SearchCombo('Browse personalities or type a name…','All personalities',exact_parts=True)
        row.addWidget(self.model_picker.group_box);row.addWidget(self.model_picker)
        row.addWidget(self.button('Use picker selection',self.apply_picked_model))
        self.model_rows=[];self.model_filter.textChanged.connect(self.filter_models);self.model_table.currentCellChanged.connect(self.model_selected)
        self.notice(l,'Another model may be reset to Jason or Lucia, behave strangely, or stop this save from loading.')
        p,l=self.page('Collectibles','Photo ops, shipwreck and dive-spot treasure, trading cards and other discoveries: what you have found, when, and what is left.');self.add_page(p)
        self.coll2_summary=self.label('Open a save to see your collectibles.','muted');self.coll2_summary.setWordWrap(True);l.addWidget(self.coll2_summary)
        row=QHBoxLayout();l.addLayout(row);self.coll2_filter=QLineEdit();self.coll2_filter.setPlaceholderText(tr('Search, e.g. photo, shipwreck, ratface…'));row.addWidget(self.coll2_filter,1);self.coll2_missing=QCheckBox(mnemonic('Only missing'));row.addWidget(self.coll2_missing)
        self.coll2_cat=None;self.coll2_chips=ChipBar(self.pick_coll2_cat);l.addWidget(self.coll2_chips)
        self.coll2_table=self.table(['Collectible','Category','Found (UTC)','Location']);h=self.coll2_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);left=QVBoxLayout();split.addLayout(left,6);left.addWidget(self.coll2_table,1)   # v1.14 collectibles screen
        self.coll2_table.setColumnHidden(3,True);self.coll2_table.setColumnHidden(1,True);self.coll2_table.setColumnHidden(2,True);   # v1.44: panel shows category + date; the list keeps the name readable
        self.coll2_table.setObjectName('bigrows');self.coll2_table.verticalHeader().setDefaultSectionSize(44);self.coll2_table.setMinimumHeight(520)
        self.coll2_count=self.label('','hint');left.addWidget(self.coll2_count)
        cp=QFrame();cp.setObjectName('detailpanel');self.coll2_panel=cp;cl=QVBoxLayout(cp);cl.setContentsMargins(22,16,22,18);cl.setSpacing(10);split.addWidget(cp,4)
        self.coll2_sub=self.label('','fieldlabel');cl.addWidget(self.coll2_sub)
        self.coll2_title=QLabel(tr('Pick a collectible on the left'));self.coll2_title.setObjectName('detailtitle');self.coll2_title.setProperty('size','m');self.coll2_title.setWordWrap(True);cl.addWidget(self.coll2_title)
        self.coll2_state=QLabel('');self.coll2_state.setObjectName('statechip');cl.addWidget(self.coll2_state,0,Qt.AlignmentFlag.AlignLeft)
        self.coll2_facts={}
        for cap in ('Found (UTC)','Location'):
            cl.addWidget(self.label(cap,'fieldlabel'));v=QLabel('—');v.setObjectName('detailvalue');v.setWordWrap(True);v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);cl.addWidget(v);self.coll2_facts[cap]=v
        cl.addStretch(1);self.coll2_go=self.button('Go there (sets your position)',self.go_to_collectible,True);self.coll2_go.setMinimumHeight(44);cl.addWidget(self.coll2_go)
        self.coll2_rows=[];self.coll2_filter.textChanged.connect(self.filter_coll2);self.coll2_missing.toggled.connect(self.filter_coll2);self.coll2_table.currentCellChanged.connect(self.coll2_selected)
        row=FlowLayout(spacing=8);l.addLayout(row)
        row.addWidget(self.button('Mark selected found…',lambda:self.mark_collectibles(False)))
        row.addWidget(self.button('Mark all found…',lambda:self.mark_collectibles(True)))
        self.notice(l,'Newly found entries use the snapshot’s saved time in UTC. Location shows whether this editor has coordinates for the entry, and can be missing even after it is found. Collectible rewards are separate. Go there uses approximate height.')
        p,l=self.page('Stats','Every statistic the game keeps, named from its own stats screen: crimes, kills, money earned and spent, distances, vehicles, weapons, animals, activities and more, in total and for Lucia and Jason.');self.add_page(p)
        row=QHBoxLayout();l.addLayout(row);self.stat2_filter=QLineEdit();self.stat2_filter.setPlaceholderText(tr('Search, e.g. stolen, accuracy, Kozlov, golf…'));row.addWidget(self.stat2_filter,1)
        self.stat2_screen=QCheckBox(mnemonic('Only stats from the game stats screen'));self.stat2_screen.setChecked(True);row.addWidget(self.stat2_screen)
        self.stat2_cat=None;self.stat2_chips=ChipBar(self.pick_stat2_cat);l.addWidget(self.stat2_chips)
        self.stat2_table=self.table(['Statistic','For','Who / where','Value','Kind'],fast=True);h=self.stat2_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setStretchLastSection(True)
        # v0.55: long 'For' / 'Who / where' texts sized to contents squeezed a stretched Statistic column to 20 px in
        # narrower windows. Name and scope columns get fixed, user-resizable widths; a narrow window scrolls instead.
        for c,width in ((0,280),(1,180),(2,180)):h.setSectionResizeMode(c,QHeaderView.ResizeMode.Interactive);h.resizeSection(c,width)
        h.setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch);self.stat2_table.setColumnHidden(4,True);self.stat2_table.setObjectName('bigrows');self.stat2_table.verticalHeader().setDefaultSectionSize(44);self.stat2_table.setMinimumHeight(460)   # v1.23 stats screen
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);left=QVBoxLayout();split.addLayout(left,5);left.addWidget(self.stat2_table,1)
        self.stat2_table.rows_model.edit_column=3
        self.stat2_table.rows_model.edit_callback=self.edit_stat2_cell
        self.stat2_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.stat2_table.setEditTriggers(QAbstractItemView.EditTrigger.CurrentChanged |
                                        QAbstractItemView.EditTrigger.SelectedClicked |
                                        QAbstractItemView.EditTrigger.EditKeyPressed)
        self.stat2_count=self.label('','hint');left.addWidget(self.stat2_count)
        sp=QFrame();sp.setObjectName('detailpanel');self.stat2_panel=sp;sl=QVBoxLayout(sp);sl.setContentsMargins(22,16,22,18);sl.setSpacing(10);split.addWidget(sp,4)
        self.stat2_sub=self.label('','fieldlabel');sl.addWidget(self.stat2_sub)
        self.stat2_title=QLabel(tr('Pick a statistic on the left'));self.stat2_title.setObjectName('detailtitle');self.stat2_title.setProperty('size','m');self.stat2_title.setWordWrap(True);sl.addWidget(self.stat2_title)
        self.stat2_big=QLabel('');self.stat2_big.setObjectName('bignumber');sl.addWidget(self.stat2_big)
        self.stat2_facts=QLabel('');self.stat2_facts.setObjectName('detailvalue');self.stat2_facts.setWordWrap(True);sl.addWidget(self.stat2_facts)
        row=QHBoxLayout();sl.addLayout(row);row.addWidget(self.label('New value','muted'));self.stat2_value=QLineEdit();self.stat2_value.setMinimumWidth(160);self.stat2_value.setPlaceholderText(tr('Pick a statistic first'));self.stat2_value.returnPressed.connect(self.apply_stat2);row.addWidget(self.stat2_value,1);self.stat2_apply=self.button('Apply',self.apply_stat2,True);row.addWidget(self.stat2_apply)
        sl.addStretch(1);sl.addWidget(self.label('Everything shown','section'))
        row=FlowLayout(spacing=8);sl.addLayout(row)
        self.stat2_hidden=QCheckBox(mnemonic('Include hidden stats'))
        self.stat2_hidden.setToolTip(tr('Bulk edits normally apply only to the rows shown by the current filters.'))
        row.addWidget(self.stat2_hidden)
        for title,value in (('Set all to No',False),('Set all to Yes',True),
                            ('Set all values to 0',0)):
            row.addWidget(self.button(title,lambda checked=False,v=value:self.bulk_stats(v)))
        row.addWidget(self.button('Apply realistic completion stats…',self.apply_reference_stats))
        self.stat2_all=[];self.stat2_view=[];self.stat2_filter.textChanged.connect(self.filter_stat2);self.stat2_screen.toggled.connect(self.filter_stat2);self.stat2_table.currentCellChanged.connect(self.stat2_selected)
        self.notice(l,'Statistics are what the game counts, not what it uses to run the story. Raising a counter changes what the stats screen shows; the game may still recount some of them. Money totals are kept in step on the Money page instead.')
        p,l=self.page('Challenges','The 80 story challenges from the game progress menu: Combat, Criminal, Exploration, Fitness, High Roller, Sports, Survivalist and Vehicle.');self.add_page(p)
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(6);l.addWidget(hero)   # v1.22 challenges screen
        self.chal_big=QLabel('');self.chal_big.setObjectName('detailtitle');self.chal_big.setProperty('size','m');hv.addWidget(self.chal_big)
        self.chal_bar=QProgressBar();self.chal_bar.setObjectName('bigbar');self.chal_bar.setTextVisible(False);self.chal_bar.setFixedHeight(14);hv.addWidget(self.chal_bar)
        self.chal_summary=self.label('Open a save to see your challenges.','hint');hv.addWidget(self.chal_summary);self.chal_summary.hide()   # kept for search + tests
        self.chal_cat=None;self.chal_chips=ChipBar(self.pick_chal_cat);l.addWidget(self.chal_chips)
        self.chal_table=self.table(['Challenge','Group','What to do','Done']);self.chal_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);h=self.chal_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.chal_table.setColumnHidden(2,True);self.chal_table.setObjectName('bigrows');self.chal_table.verticalHeader().setDefaultSectionSize(44);self.chal_table.setMinimumHeight(460);self.chal_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);left=QVBoxLayout();split.addLayout(left,6);left.addWidget(self.chal_table,1)
        self.chal_count=self.label('','hint');left.addWidget(self.chal_count)
        cp=QFrame();cp.setObjectName('detailpanel');self.chal_panel=cp;cl=QVBoxLayout(cp);cl.setContentsMargins(22,16,22,18);cl.setSpacing(10);split.addWidget(cp,4)
        self.chal_sub=self.label('','fieldlabel');cl.addWidget(self.chal_sub)
        self.chal_title=QLabel(tr('Pick one or more on the left'));self.chal_title.setObjectName('detailtitle');self.chal_title.setProperty('size','m');self.chal_title.setWordWrap(True);cl.addWidget(self.chal_title)
        self.chal_state=QLabel('');self.chal_state.setObjectName('statechip');cl.addWidget(self.chal_state,0,Qt.AlignmentFlag.AlignLeft);self.chal_state.hide()
        self.chal_goal=QLabel('');self.chal_goal.setObjectName('detailvalue');self.chal_goal.setWordWrap(True);cl.addWidget(self.chal_goal)
        self.chal_do=self.button('Complete selected',lambda:self.complete_challenges(False),True);self.chal_do.setMinimumHeight(44);cl.addWidget(self.chal_do)
        cl.addStretch(1);cl.addWidget(self.label('Everything shown','section'));row=FlowLayout(spacing=8);cl.addLayout(row)
        row.addWidget(self.button('Complete everything shown',lambda:self.complete_challenges(True)))
        self.chal_table.itemSelectionChanged.connect(self.chal_picked)
        self.chal_rows=[]
        self.notice(l,'Completing ticks the challenge and updates the challenge counters, progress percentage and the achievement trackers that count challenges the way the game did between the sample saves. Rewards the game hands out on completion (if any) are not added.')
        l.addWidget(self.label('Achievement and goal trackers','section'))
        row=FlowLayout(spacing=8);l.addLayout(row)
        row.addWidget(self.button('Mark all achievements and goals done…',
                                  lambda:self.complete_achievement_flags(include_goals=True)))
        row.addWidget(self.button('Achievements only…',self.complete_achievement_flags))
        self.track_summary=self.label('','hint')
        l.addWidget(self.track_summary)
        self.track_rows=[]
        self.track_table=self.table(['Group','Entry','Done','Progress the game tracks']);h=self.track_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch);l.addWidget(self.track_table,1)
        self.track_table.cellDoubleClicked.connect(self.toggle_tracker_flag)
        self.notice(l,'Double-click a completion status to change its save flag. Progress values show the counters recorded by the game.')
        p,l=self.page('Game data','Every table the editor uses: vehicles, peds, weapons, items, unlocks, collectibles, statistics names and more, from our research. Pick a table, search it, or export everything as a database.');self.add_page(p)
        row=QHBoxLayout();l.addLayout(row);self.gdb_pick=SearchCombo('Type a table, e.g. vehicle, ped, weapon…','All areas');row.addWidget(self.gdb_pick.group_box);row.addWidget(self.gdb_pick,1);self.gdb_filter=QLineEdit();self.gdb_filter.setPlaceholderText(tr('Search this table, e.g. Elegy, pistol, 7E1A9EAB…'));row.addWidget(self.gdb_filter,2)
        row.addWidget(self.button('Export database…',self.export_gamedb,False,False))
        self.gdb_info=self.label('','hint');l.addWidget(self.gdb_info)
        self.gdb_table=self.table(['Value'],fast=True);l.addWidget(self.gdb_table,1)
        self.gdb_tables=[];self.gdb_usage={};self.gdb_pick.currentIndexChanged.connect(self.show_gamedb);self.gdb_filter.textChanged.connect(self.show_gamedb)
        self.notice(l,'Read only. These are ids, names and numbers from our research (no game content is included). "Used by" shows which part of the editor reads each table.')
        p,l=self.page('Scooter Bros','Your personal vehicles the way the Scooter Bros phone app manages them: which garage each one is in, or out in the world, with plate and last driver. Change a car into another model right here.');self.add_page(p)
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(4);l.addWidget(hero)   # v1.25 garage app screen
        self.sb_big=QLabel('');self.sb_big.setObjectName('detailtitle');self.sb_big.setProperty('size','m');hv.addWidget(self.sb_big)
        self.sb_summary=self.label('Open a save to see your vehicles.','hint');hv.addWidget(self.sb_summary)
        self.sb_where=None;self.sb_chips=ChipBar(self.pick_sb_where);l.addWidget(self.sb_chips)
        self.sb_table=self.table(['Vehicle','Where','Plate','Last driver','Slot']);h=self.sb_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        for c in (3,4):self.sb_table.setColumnHidden(c,True)
        self.sb_table.setObjectName('bigrows');self.sb_table.verticalHeader().setDefaultSectionSize(44);self.sb_table.setMinimumHeight(420);self.sb_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);split.addWidget(self.sb_table,5)
        sp=QFrame();sp.setObjectName('detailpanel');self.sb_panel=sp;sl=QVBoxLayout(sp);sl.setContentsMargins(22,16,22,18);sl.setSpacing(10);split.addWidget(sp,5)
        self.sb_sub=self.label('','fieldlabel');sl.addWidget(self.sb_sub)
        top=QHBoxLayout();sl.addLayout(top)
        self.sb_title=QLabel(tr('Pick a vehicle on the left'));self.sb_title.setObjectName('detailtitle');self.sb_title.setProperty('size','m');self.sb_title.setWordWrap(True);top.addWidget(self.sb_title,1)
        self.sb_plate=QLabel('');self.sb_plate.setObjectName('platebadge');self.sb_plate.setAlignment(Qt.AlignmentFlag.AlignCenter);top.addWidget(self.sb_plate,0,Qt.AlignmentFlag.AlignTop);self.sb_plate.hide()
        self.sb_facts=QLabel('');self.sb_facts.setObjectName('detailvalue');self.sb_facts.setWordWrap(True);sl.addWidget(self.sb_facts)
        sl.addWidget(self.label('Turn it into another car','section'))
        row=QHBoxLayout();sl.addLayout(row);self.sb_model=SearchCombo('Search vehicle name, model or hash…','All classes',exact_parts=True);row.addWidget(self.sb_model.group_box);row.addWidget(self.sb_model,1)
        self.sb_swap_btn=self.button('Change model',self.apply_sb_swap,True);row.addWidget(self.sb_swap_btn)
        sl.addWidget(self.label('Park it somewhere else','section'))
        row=QHBoxLayout();sl.addLayout(row)
        self.sb_garage=SearchCombo(tr('Search owned garages…'),exact_parts=True);row.addWidget(self.sb_garage,1)
        self.sb_move=self.button('Move to garage',self.apply_sb_garage,loaded=False);self.sb_move.setEnabled(False);row.addWidget(self.sb_move)
        self.sb_edit_btn=self.button('Plate and parts…',self.sb_open_vehicles);sl.addWidget(self.sb_edit_btn)
        sl.addStretch(1);sl.addWidget(self.label('All vehicles','section'))
        row=FlowLayout(spacing=8);sl.addLayout(row)
        row.addWidget(self.button('Clear repair bills & impounds…',lambda _checked=False:self.upkeep_action(
            'Vehicle upkeep','Clear repair bills and release impounded personal vehicles in this slot?','vehicle_upkeep')))
        b=self.button('Grant garages…',self.grant_garages);b.setToolTip(tr('Give garages the way the game records a bought one, so cars can be moved into them.'));row.addWidget(b)   # v0.69
        self.sb_table.itemSelectionChanged.connect(self.sb_picked)
        self.sb_table.cellDoubleClicked.connect(lambda *_:self.sb_open_vehicles())
        self.sb_table.currentCellChanged.connect(self.update_sb_move);self.sb_garage.currentTextChanged.connect(self.update_sb_move)
        self.sb_sources=set();self.sb_garages=[]
        self.sb_rows=[]
        self.notice(l,'Changing the model keeps the plate, garage and fitted parts; the game may reset parts that do not fit the new model. Garages without a known name show their id.')
        p,l=self.page('Save slots','Every save in the file you opened. Put one save into another slot (for example the autosave into a manual slot), swap two slots, or keep copies in your save library and bring them back into any slot later.');self.add_page(p)
        self.slot_table=self.table(['Slot','Playing as','In-game date','Bank','Cash','Saved (real time)','Changes','Companions']);h=self.slot_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        for c in range(3,8):self.slot_table.setColumnHidden(c,True)   # v1.26 slots screen: the panel shows the rest
        self.slot_table.setObjectName('bigrows');self.slot_table.verticalHeader().setDefaultSectionSize(46);self.slot_table.setMinimumHeight(300);self.slot_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);split.addWidget(self.slot_table,5)
        sp=QFrame();sp.setObjectName('detailpanel');self.slot_panel=sp;sl=QVBoxLayout(sp);sl.setContentsMargins(22,16,22,18);sl.setSpacing(10);split.addWidget(sp,5)
        self.slot_sub=self.label('','fieldlabel');sl.addWidget(self.slot_sub)
        self.slot_title=QLabel(tr('Pick a save on the left'));self.slot_title.setObjectName('detailtitle');self.slot_title.setProperty('size','m');self.slot_title.setWordWrap(True);sl.addWidget(self.slot_title)
        self.slot_money=QLabel('');self.slot_money.setObjectName('moneybig');sl.addWidget(self.slot_money)
        self.slot_facts=QLabel('');self.slot_facts.setObjectName('detailvalue');self.slot_facts.setWordWrap(True);sl.addWidget(self.slot_facts)
        sl.addWidget(self.label('Do with this save','section'))
        row=FlowLayout(spacing=8);sl.addLayout(row);self.slot_actions=[]
        for t,f,pr in (('Save to new slot…',self.save_slot_as_new,True),('Copy into another slot…',self.copy_slot,False),('Write to multiple slots…',self.write_multiple_slots,False),('Duplicate to another ZIP…',self.duplicate_slot_to_zip,False),('Swap with another slot…',self.swap_slot,False),('Restore original',self.restore_slot,False),('Store in library…',self.store_slot,False)):b=self.button(t,f,pr);row.addWidget(b);self.slot_actions.append(b)
        sl.addStretch(1)
        self.slot_table.itemSelectionChanged.connect(self.slot_picked)
        l.addWidget(self.label('Save library','section'))
        lrow=QHBoxLayout();l.addLayout(lrow);self.lib_label=self.label('','hint');self.lib_label.setWordWrap(True);lrow.addWidget(self.lib_label,1);lrow.addWidget(self.button('Choose folder…',self.choose_library,False,False));lrow.addWidget(self.button('Open folder',self.open_library,False,False))
        self.lib_table=self.table(['Name','Playing as','In-game date','Bank','Cash','Stored']);h=self.lib_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);l.addWidget(self.lib_table,1)
        brow=QHBoxLayout();l.addLayout(brow);brow.addWidget(self.button('Put into slot…',self.put_library,True));brow.addStretch()
        self.slot_names=[];self.lib_rows=[]
        self.notice(l,'Save to new slot writes a new decrypted ZIP with one added manual slot. Copy and swap stage edits in existing slots. Store in library writes a separate copy immediately.')
        p,l=self.page('Wardrobe','Outfits for Lucia and Jason: what each is wearing, the 31 saved outfit slots, and the clothing in each one. Search clothing on the right and equip it into the selected outfit.');self.add_page(p)
        from PyQt6.QtWidgets import QTabBar
        top=QHBoxLayout();l.addLayout(top)
        self.wd_chars=QTabBar();self.wd_chars.setDrawBase(False);self.wd_chars.setExpanding(False)
        for name in ('Lucia','Jason'):self.wd_chars.addTab(name)
        try:
            from themes import CHARACTER_ACCENTS
            from PyQt6.QtGui import QColor
            for i,name in enumerate(('Lucia','Jason')):self.wd_chars.setTabTextColor(i,QColor(CHARACTER_ACCENTS[name][1]))
        except Exception:pass
        top.addWidget(self.wd_chars);self.of_summary=self.label('Open a save to see your outfits.','muted');top.addWidget(self.of_summary,1)
        now=QFrame();now.setObjectName('card');nl=QVBoxLayout(now);nl.setContentsMargins(14,10,14,10);nl.setSpacing(4);l.addWidget(now)
        nl.addWidget(self.label('Wearing now','section'))
        self.wd_now=self.label('','');self.wd_now.setObjectName('detailvalue');self.wd_now.setWordWrap(True);nl.addWidget(self.wd_now)   # v1.11 larger
        self.wd_extra=self.label('','muted');self.wd_extra.setWordWrap(True);nl.addWidget(self.wd_extra)
        split=QSplitter();l.addWidget(split,1)
        self.of_table=self.table(['#','Outfit','Items']);outfit_header=self.of_table.horizontalHeader()
        for col in (0,2):outfit_header.setSectionResizeMode(col,QHeaderView.ResizeMode.ResizeToContents)
        outfit_header.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch);outfit_header.setStretchLastSection(False);split.addWidget(self.of_table)
        self.of_table.setObjectName('bigrows');self.of_table.verticalHeader().setDefaultSectionSize(44);self.of_table.setMinimumHeight(520)   # v1.11 wardrobe screen
        mid=QFrame();mid.setObjectName('detailpanel');self.wd_panel=mid;ml=QVBoxLayout(mid);ml.setContentsMargins(20,14,20,16);ml.setSpacing(10)
        self.wd_sub=self.label('','fieldlabel');ml.addWidget(self.wd_sub)
        self.wd_title=QLabel(tr('Pick an outfit'));self.wd_title.setObjectName('detailtitle');self.wd_title.setProperty('size','m');self.wd_title.setWordWrap(True);ml.addWidget(self.wd_title)
        self.wd_actions=FlowLayout(spacing=8);ml.addLayout(self.wd_actions)
        ml.addWidget(self.label('Clothing in this outfit','section'))
        self.of_pieces=self.table(['Clothing','Slot','']);piece_header=self.of_pieces.horizontalHeader()
        piece_header.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);piece_header.setStretchLastSection(False)
        for col in (1,2):piece_header.setSectionResizeMode(col,QHeaderView.ResizeMode.ResizeToContents)
        self.of_pieces.setWordWrap(True);self.of_pieces.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.of_pieces.verticalHeader().setDefaultSectionSize(52);self.of_pieces.setWordWrap(False);self.of_pieces.setObjectName('bigrows')
        self.of_pieces.cellDoubleClicked.connect(self.edit_outfit_piece_cell);ml.addWidget(self.of_pieces,1)
        self.of_empty_hint=self.label('','muted');ml.addWidget(self.of_empty_hint);self.of_empty_hint.hide()
        split.addWidget(mid)
        side=QFrame();side.setObjectName('card');sl=QVBoxLayout(side);sl.setContentsMargins(12,10,12,10);sl.setSpacing(6)
        sl.addWidget(self.label('Quick equip','section'))
        self.wd_search=QLineEdit();self.wd_search.setPlaceholderText(tr('Search clothing: jeans, sneakers, red cap…'));self.wd_search.setClearButtonEnabled(True);sl.addWidget(self.wd_search)
        self.wd_unnamed=QCheckBox(mnemonic('Include unnamed records (type a hex ID)'));sl.addWidget(self.wd_unnamed)
        self.wd_results=QListWidget();self.wd_results.setUniformItemSizes(True);self.wd_results.setSpacing(1);self.wd_results.setObjectName('bigrows');sl.addWidget(self.wd_results,1)
        self.wd_count=self.label('','muted');sl.addWidget(self.wd_count)
        eq=QHBoxLayout();sl.addLayout(eq);eq.addWidget(self.button('Equip ▸',self.of_add,True));eq.addWidget(self.button('Replace selected',self.of_replace));eq.addStretch()
        split.addWidget(side);split.setStretchFactor(0,2);split.setStretchFactor(1,5);split.setStretchFactor(2,3);split.setSizes([330,620,330]);split.setHandleWidth(14)
        row=self.wd_actions   # v1.11: the outfit's actions sit under its name
        for txt,f,pr in (('Wear this outfit',self.wd_wear,True),('Rename…',self.wd_rename,False),('Save outfit…',self.of_save_preset,False),('Load outfit…',self.of_load_preset,False),('Swap with…',self.wd_swap,False),('Copy over…',self.of_copy,False)):row.addWidget(self.button(txt,f,pr))
        more=self.button('More',lambda:None);more.setObjectName('tile');more.setMinimumHeight(44);more.setMinimumWidth(110);menu=QMenu(more);more.setMenu(menu)
        for txt,f in (('Edit equipped clothing…',self.of_edit_equipped),('Import wardrobe from another slot…',self.of_import_wardrobe),('Unlock all clothing…',self.of_unlock_clothing),('Wear the vest',self.of_wear_vest),('Take off items worn outside the outfit…',self.of_take_off_extras),("Lucia's story hair…",self.of_story_hair),('Copy saved outfits from another slot…',self.of_copy_outfits),('Copy outfit code',self.copy_outfit_code),('Paste a code…',self.paste_code),('Import clothing labels…',self.of_import_labels),('Load a game outfit kit…',self.of_load_kit),('Outfit names file…',self.wd_names_file)):
            a=menu.addAction(tr(txt));a.triggered.connect(f)
        row.addWidget(more)
        self.of_rows=[];self.of_labels={};self.wd_info={};self.wd_names=None
        self.of_table.currentCellChanged.connect(self.of_selected);self.wd_char_idx=0;self.wd_chars.currentChanged.connect(self.wd_set_char)
        self.wd_search.textChanged.connect(self.wd_filter);self.wd_unnamed.toggled.connect(self.wd_filter)
        self.wd_results.itemDoubleClicked.connect(lambda _:self.of_add())
        self.notice(l,'Equip / unequip edits only the selected outfit’s piece list; Wear this outfit changes which slot is active. Clothing names are built from the game’s internal garment codes. Custom outfit names are stored in a names file beside the editor, not in the save.')
        p,l=self.page('Completion','Review story progress, activity counters, and trophy-related save trackers.');self.add_page(p)
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(6);l.addWidget(hero)   # v1.24 completion screen
        self.completion_big=QLabel('');self.completion_big.setObjectName('detailtitle');self.completion_big.setProperty('size','m');hv.addWidget(self.completion_big)
        self.completion_bar=QProgressBar();self.completion_bar.setObjectName('bigbar');self.completion_bar.setTextVisible(False);self.completion_bar.setFixedHeight(14);self.completion_bar.setMaximum(10000);hv.addWidget(self.completion_bar)
        self.completion_status=self.label('Open a save to see completion.','hint');self.completion_status.setWordWrap(True);hv.addWidget(self.completion_status)
        self.completion_table=self.table(['Category','Requirement','Current','Target','Progress','Earned weight'])
        h=self.completion_table.horizontalHeader();h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);h.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        for c in (0,5):self.completion_table.setColumnHidden(c,True)
        self.completion_table.setObjectName('bigrows');self.completion_table.verticalHeader().setDefaultSectionSize(44);self.completion_table.setMinimumHeight(460);self.completion_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        split=QHBoxLayout();split.setSpacing(20);l.addLayout(split,1);split.addWidget(self.completion_table,6)
        cp=QFrame();cp.setObjectName('detailpanel');self.completion_panel=cp;cl=QVBoxLayout(cp);cl.setContentsMargins(22,16,22,18);cl.setSpacing(10);split.addWidget(cp,4)
        self.comp_sub=self.label('','fieldlabel');cl.addWidget(self.comp_sub)
        self.comp_title=QLabel(tr('Pick a requirement on the left'));self.comp_title.setObjectName('detailtitle');self.comp_title.setProperty('size','m');self.comp_title.setWordWrap(True);cl.addWidget(self.comp_title)
        self.comp_big=QLabel('');self.comp_big.setObjectName('bignumber');cl.addWidget(self.comp_big)
        self.comp_bar=QProgressBar();self.comp_bar.setObjectName('bigbar');self.comp_bar.setTextVisible(False);self.comp_bar.setFixedHeight(12);self.comp_bar.setMaximum(1000);cl.addWidget(self.comp_bar)
        self.comp_state=QLabel('');self.comp_state.setObjectName('statechip');cl.addWidget(self.comp_state,0,Qt.AlignmentFlag.AlignLeft);self.comp_state.hide()
        row=QHBoxLayout();cl.addLayout(row);row.addWidget(self.label('Set to','muted'));self.comp_value=QLineEdit();self.comp_value.setMinimumWidth(120);self.comp_value.returnPressed.connect(self.comp_set);row.addWidget(self.comp_value,1)
        self.comp_set_btn=self.button('Set',self.comp_set);row.addWidget(self.comp_set_btn)
        self.comp_finish=self.button('Finish this one',self.comp_finish_one,True);self.comp_finish.setMinimumHeight(44);cl.addWidget(self.comp_finish)
        cl.addStretch(1);cl.addWidget(self.label('Whole checklist','section'))
        row=FlowLayout(spacing=8);cl.addLayout(row)
        row.addWidget(self.button('Mark all complete…',self.complete_checklist,True))
        row.addWidget(self.button('Trophies…',self.trophies_dialog))
        row.addWidget(self.button('Missed events…',self.missed_events))
        self.completion_table.itemSelectionChanged.connect(self.comp_picked)
        l.addWidget(self.label('Finish activities','section'))
        row=FlowLayout(spacing=8);l.addLayout(row)
        from save_activities import add_gym_memberships, complete_meditation
        row.addWidget(self.button('Add gym memberships…',lambda:self.apply_activity(
            'Add gym memberships', 'Add the missing gym membership documents in this slot?', add_gym_memberships)))
        row.addWidget(self.button('Complete meditation spots…',lambda:self.apply_activity(
            'Complete meditation spots', 'Mark all meditation spots in this slot and update their counters?', complete_meditation)))
        from upkeep import unlock_photos
        row.addWidget(self.button('Unlock phone photos…',lambda:self.apply_activity(
            'Unlock phone photos', 'Unlock every phone photo the game has been seen to unlock, in the albums this slot already has?', unlock_photos)))
        from upkeep import unlock_radio
        row.addWidget(self.button('Unlock radio…',lambda:self.apply_activity(
            'Unlock radio', 'Unlock the hidden radio station (The Vault Radio) and every track the game has been seen to unlock?', unlock_radio)))
        row.addWidget(self.button('Shooting ranges…',self.shooting_range_dialog))
        row.addWidget(self.button('Repair Jason’s house…',self.house_repairs))   # v0.68
        row.addWidget(self.button('Stunts…',self.stunts_dialog))   # v0.78
        row.addWidget(self.button('Robberies…',self.robberies_dialog))   # v0.80
        row.addWidget(self.button("Win Hit 'n' Run VC",self.win_vc_races))   # v0.93

        self.completion_rows=[]
        self.enable_cell_edits(self.completion_table,self.apply_completion_edit)
        p,l=self.page('Character condition','Health, armour, fitness and capacity for each character. Change any number of fields and press Apply changes, or use Max all / Push past max at the bottom.');self.add_page(p)
        from PyQt6.QtWidgets import QTabBar
        self.cond_tabs=QTabBar();self.cond_tabs.setDrawBase(False);self.cond_tabs.setExpanding(False)
        for name in ('Lucia','Jason','Both'):self.cond_tabs.addTab(tr(name))
        try:
            from themes import CHARACTER_ACCENTS
            from PyQt6.QtGui import QColor
            for i,name in enumerate(('Lucia','Jason')):self.cond_tabs.setTabTextColor(i,QColor(CHARACTER_ACCENTS[name][1]))
        except Exception:pass
        self.cond_idx=0;self.cond_tabs.currentChanged.connect(self.cond_set_tab);trow=QHBoxLayout();trow.addWidget(self.cond_tabs);trow.addStretch(1);l.addLayout(trow)
        cbox=QFrame();cbox.setObjectName('card');self.cond_grid=QGridLayout(cbox);self.cond_grid.setContentsMargins(18,14,18,14);self.cond_grid.setHorizontalSpacing(18);self.cond_grid.setVerticalSpacing(8)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.Shape.NoFrame);scroll.setWidget(cbox);l.addWidget(scroll,1);self.cond_edits={}
        brow=QHBoxLayout();l.addLayout(brow)
        self.cond_apply=self.button('Apply changes',self.cond_apply_changes,True);brow.addWidget(self.cond_apply)
        brow.addWidget(self.button('Max all',lambda:self.cond_bulk(False)));brow.addWidget(self.button('Push past max…',lambda:self.cond_bulk(True)));brow.addWidget(self.button('Repair body',self.cond_repair_body))   # v1.48
        self.cond_both=QCheckBox(mnemonic('Both characters'));self.cond_both.setToolTip(tr('Max all / Push past max apply to Lucia and Jason together'));brow.addWidget(self.cond_both);brow.addStretch(1)
        self.condition_table=self.table(['Character','Field','Value','Range','Notes']);l.addWidget(self.condition_table,1);self.condition_table.hide()
        for column,width in enumerate((145,180,100,165)):self.condition_table.setColumnWidth(column,width)
        self.enable_cell_edits(self.condition_table,self.edit_character_condition)
        crow=QHBoxLayout();l.addLayout(crow)
        crow.addWidget(self.button('Clean up Jason & Lucia…',self.clean_appearance))
        crow.addWidget(self.button('Heal wounds & blood…',self.heal_decals))
        crow.addWidget(self.button('Clear death & arrest stats…',lambda _checked=False:self.upkeep_action(
            'Clear death & arrest stats','Reset the death, arrest and died-or-busted counters to 0 in this slot?','clear_death_arrest')))
        crow.addWidget(self.button('Clear cheat flags…',lambda _checked=False:self.upkeep_action(
            'Clear cheat flags','Reset the money-cheated flag and times-cheated counter in this slot?','clear_cheat_flags')))
        crow.addStretch(1)
        self.condition_rows=[]
        # v0.71: Missions (page 24) — mission_editor.py
        p,l=self.page('Missions','Story missions and optional tasks in chapter order. Mark done or reset writes the tracker, completion record and progress the way the game does. Story-flow unlocks (what each mission opens up) are on their own tab.');self.add_page(p)
        from PyQt6.QtWidgets import QTabWidget
        from PyQt6.QtWidgets import QProgressBar
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,12,22,14);hv.setSpacing(6);l.addWidget(hero)   # v1.16 missions screen
        self.mis_big=QLabel('—');self.mis_big.setObjectName('detailtitle');self.mis_big.setProperty('size','m');hv.addWidget(self.mis_big)
        self.mis_bar=QProgressBar();self.mis_bar.setObjectName('bigbar');self.mis_bar.setTextVisible(False);self.mis_bar.setFixedHeight(14);hv.addWidget(self.mis_bar)
        self.mis_status=self.label('Open a save to see its missions.','muted');self.mis_status.setWordWrap(True);hv.addWidget(self.mis_status)
        top=FlowLayout(spacing=8);l.addLayout(top)
        top.addWidget(self.button('Import from another save…',self.mission_import))   # v0.73
        top.addWidget(self.button("Fix: Raul won't call Lucia",self.fix_raul_call))   # v0.95
        self.mis_tabs=QTabWidget();l.addWidget(self.mis_tabs,1)
        w1=QWidget();l1=QVBoxLayout(w1);self.mis_tabs.addTab(w1,tr('Missions'))
        self.mis_table=self.table(['Ch.','#','Mission','Type','Status','Bits'])
        split=QHBoxLayout();split.setSpacing(20);l1.addLayout(split,1);split.addWidget(self.mis_table,6)
        for c in (1,3,5):self.mis_table.setColumnHidden(c,True)
        self.id_columns=[(t,c) for t,c in getattr(self,'id_columns',[]) if t is not self.mis_table]
        self.mis_table.setObjectName('bigrows');self.mis_table.verticalHeader().setDefaultSectionSize(44);self.mis_table.setMinimumHeight(460);self.mis_table.currentCellChanged.connect(self.mission_selected)
        mp=QFrame();mp.setObjectName('detailpanel');self.mis_panel=mp;ml2=QVBoxLayout(mp);ml2.setContentsMargins(22,16,22,18);ml2.setSpacing(10);split.addWidget(mp,4)
        self.mis_sub=self.label('','fieldlabel');ml2.addWidget(self.mis_sub)
        self.mis_title=QLabel(tr('Pick a mission on the left'));self.mis_title.setObjectName('detailtitle');self.mis_title.setProperty('size','m');self.mis_title.setWordWrap(True);ml2.addWidget(self.mis_title)
        self.mis_state=QLabel('');self.mis_state.setObjectName('statechip');ml2.addWidget(self.mis_state,0,Qt.AlignmentFlag.AlignLeft);self.mis_state.hide()
        row=QHBoxLayout();ml2.addLayout(row);self.mis_done_btn=self.button('Mark done',lambda:self.mission_set('done'),True);self.mis_done_btn.setMinimumHeight(44);row.addWidget(self.mis_done_btn)
        self.mis_reset_btn=self.button('Reset mission',lambda:self.mission_set('active'));self.mis_reset_btn.setMinimumHeight(44);row.addWidget(self.mis_reset_btn)
        ml2.addStretch(1);ml2.addWidget(self.label('Whole chapters','section'))
        row=FlowLayout(spacing=8);ml2.addLayout(row)
        row.addWidget(self.button('Mark chapter done…',self.mission_chapter_done));row.addWidget(self.button('Reset from chapter…',self.mission_reset_from))   # v0.72
        w2=QWidget();l2=QVBoxLayout(w2);self.mis_tabs.addTab(w2,tr('Story-flow unlocks'))   # v0.73: own sub-tab
        l2.addWidget(self.label('Switches the story sets as missions open up later content (0 = not yet; 2, 6, 15 = the values the game writes).','hint'))
        self.flow_table=self.table(['Unlock','Value']);l2.addWidget(self.flow_table,1)
        frow=QHBoxLayout();l2.addLayout(frow);self.flow_pick=QComboBox()
        for v in (0,2,6,15):self.flow_pick.addItem(str(v),v)
        frow.addWidget(self.flow_pick);frow.addWidget(self.button('Set value',self.flow_set));frow.addStretch(1)
        self.mis_rows=[];self.flow_rows=[]
    def mission_selected(self,i,*_):
        '''v1.16: the picked mission's panel.'''
        ok=type(i) is int and 0<=i<len(self.mis_rows);m=self.mis_rows[i] if ok else None
        self.mis_title.setText(m['name'] if ok else tr('Pick a mission on the left'))
        self.mis_sub.setText(f"CHAPTER {m['chapter']}   ·   {'OPTIONAL' if m['kind']=='optional' else 'STORY'}"+('' if m['order']=='O' else f"   ·   #{m['order']}") if ok else '')
        done=ok and m['status']=='done';self.mis_state.setVisible(ok);self.mis_state.setText(tr('DONE') if done else str(m['status']).upper() if ok else '')
        self.mis_state.setProperty('found',done);self.mis_state.style().unpolish(self.mis_state);self.mis_state.style().polish(self.mis_state)
        self.mis_done_btn.setEnabled(ok and not done);self.mis_reset_btn.setEnabled(ok and done)
    def refresh_missions(self):
        import mission_editor as me
        keep=None
        i=self.mis_table.currentRow()
        if type(i) is int and 0<=i<len(self.mis_rows):keep=self.mis_rows[i]['id']
        self.mis_rows=[];self.flow_rows=[]
        if not self.saves:self.fill(self.mis_table,[]);self.fill(self.flow_table,[]);self.mission_selected(-1);self.mis_big.setText('—');self.mis_bar.setValue(0);return
        try:self.mis_rows=me.missions(self.current());self.flow_rows=me.flow_unlocks(self.current())
        except Exception as e:self.mis_status.setText(str(e));self.fill(self.mis_table,[]);return
        done=sum(m['status']=='done' for m in self.mis_rows)
        self.mis_status.setText(f"{done} of {len(self.mis_rows)} listed missions done. Titles come from the game's mission list; {len(self.mis_rows)} of about 135 are matched so far.")
        self.fill(self.mis_table,[(str(m['chapter']),'' if m['order']=='O' else m['order'],m['name'],'Optional' if m['kind']=='optional' else 'Story',m['status'].capitalize(),'' if m['bits'] is None else f"0x{m['bits']:X}") for m in self.mis_rows])
        self.mis_table.setColumnWidth(2,260)
        self.mis_big.setText(f'{done} / {len(self.mis_rows)} MISSIONS DONE');self.mis_bar.setRange(0,max(1,len(self.mis_rows)));self.mis_bar.setValue(done)   # v1.16
        j=next((k for k,m in enumerate(self.mis_rows) if m['id']==keep),-1) if keep is not None else -1
        if j>=0:self.mis_table.selectRow(j)
        self.mission_selected(self.mis_table.currentRow())
        self.fill(self.flow_table,[(n.replace('unlock_flow_',''),str(v)) for _,n,v in self.flow_rows]);self.flow_table.setColumnWidth(0,380)
    def mission_set(self,status,row=None):
        import mission_editor as me
        i=self.mis_table.currentRow() if row is None else row
        if not 0<=i<len(self.mis_rows):QMessageBox.information(self,tr('Missions'),tr('Select a mission first.'));return
        m=self.mis_rows[i]
        if self.edit_current(f"Mission {m['name']}",lambda s:me.set_status(s,m['id'],status)):
            self.refresh_missions();self.statusBar().showMessage(f"{m['name']}: {status}.")
    def mission_chapter_done(self,chapter=None):
        import mission_editor as me
        if not self.mis_rows:return
        if chapter is None:
            chapters=sorted({m['chapter'] for m in self.mis_rows})
            pick,ok=QInputDialog.getItem(self,tr('Missions'),tr('Mark every listed mission done up to and including chapter:'),[str(c) for c in chapters],0,False)
            if not ok:return
            chapter=int(pick)
        ids=[m['id'] for m in self.mis_rows if m['chapter']<=chapter and m['status']!='done']
        if self.edit_current(f'Missions through chapter {chapter}',lambda s:[me.set_status(s,x,'done') for x in ids]):
            self.refresh_missions();self.statusBar().showMessage(f'{len(ids)} mission(s) marked done.')
    def mission_import(self,path=None,member=None,replace=None):
        """v0.73: copy mission statuses and story-flow unlocks from another decrypted save (mission_editor.import_from)."""
        import mission_editor as me
        if not self.saves or self.job:return
        if path is None:
            path,_=QFileDialog.getOpenFileName(self,tr('Import missions from'),'',tr('Decrypted saves (*.zip *.jsav);;All files (*)'))
            if not path:return
        try:
            from jsav import load
            src=load(path)
        except Exception as e:self.error(e);return
        names=list(src)
        if not names:self.error('No story save found in that file.');return
        if member is None:
            if len(names)==1:member=names[0]
            else:
                pick,ok=QInputDialog.getItem(self,tr('Import missions'),tr('Which slot of that save?'),names,0,False)
                if not ok:return
                member=pick
        if replace is None:
            modes=[tr('Add missing only (keep my missions)'),tr('Replace all (match that save; missions it has not done become not completed)')]
            pick,ok=QInputDialog.getItem(self,tr('Import missions'),tr('How?'),modes,0,False)
            if not ok:return
            replace=modes.index(pick)==1
        got=[]
        if self.edit_current('Import missions',lambda s:got.append(me.import_from(s,src[member],replace))):
            c=got[0];self.refresh_missions()
            self.statusBar().showMessage(f"Imported from {member.split('/')[-1]}: {c['done']} done, {c['active']} not completed/active, {c['flow']} story-flow unlock(s).")
    def mission_reset_from(self,chapter=None):
        """v0.72: every finished mission from `chapter` on back to not done (active), with its record and progress."""
        import mission_editor as me
        if not self.mis_rows:return
        if chapter is None:
            chapters=sorted({m['chapter'] for m in self.mis_rows})
            pick,ok=QInputDialog.getItem(self,tr('Missions'),tr('Reset every finished mission from this chapter on:'),[str(c) for c in chapters],0,False)
            if not ok:return
            chapter=int(pick)
        ids=[m['id'] for m in self.mis_rows if m['chapter']>=chapter and m['status']=='done']
        if not ids:self.statusBar().showMessage('No finished missions from that chapter on.');return
        if self.edit_current(f'Reset missions from chapter {chapter}',lambda s:[me.set_status(s,x,'active') for x in ids]):
            self.refresh_missions();self.statusBar().showMessage(f'{len(ids)} mission(s) reset.')
    def flow_set(self):
        import mission_editor as me
        i=self.flow_table.currentRow()
        if not 0<=i<len(self.flow_rows):self.statusBar().showMessage(tr('Select an unlock first.'));return
        h,n,_=self.flow_rows[i];v=self.flow_pick.currentData()
        if self.edit_current('Story-flow unlock',lambda s:me.set_flow_unlock(s,h,v)):
            self.refresh_missions()
            # v1.46 audit: an unlock set ahead of the story can keep its task from starting (seen with Streetart 1010)
            if v:self.statusBar().showMessage(tr('Story-flow unlock set. Set ahead of the story, it can keep that task from starting; Undo takes it back.'))
    def make_nested(self):
        p,l=self.page('Inventory','Everything your characters own. Search by name, or show only one kind of thing.');self.inventory_page=p;row=QHBoxLayout();l.addLayout(row);self.inv_filter=QLineEdit();self.inv_filter.setPlaceholderText(tr('Search, e.g. Sprunk, pistol, wardrobe…'));row.addWidget(self.inv_filter,1);self.inv_section=QComboBox();self.add_choices(self.inv_section,['Everything','Items','Weapons & tools','Wardrobe','Vehicles','Characters']);row.addWidget(self.inv_section);self.inv_editable=QCheckBox(mnemonic('Only things I can change'));self.inv_editable.setChecked(True);row.addWidget(self.inv_editable);self.inv_tech=QCheckBox(mnemonic('Technical columns'));row.addWidget(self.inv_tech);row.addWidget(self.button('Edit cash record…',self.cash));row.addWidget(self.button('Export CSV…',self.csv_export));self.inv=self.table(['Character','Section','Record ID','Container ref','Item hash','Name','In-game name','Slot','Quantity'])
        isplit=QHBoxLayout();isplit.setSpacing(16);l.addLayout(isplit,1);isplit.addWidget(self.inv,3);self.inv.setObjectName('bigrows')   # v1.37: list + panel
        ip=QFrame();ip.setObjectName('detailpanel');ip.setMaximumWidth(460);ipl=QVBoxLayout(ip);ipl.setContentsMargins(22,16,22,16);ipl.setSpacing(10);isplit.addWidget(ip,2);self.inv_panel=ip
        self.inv_sub=self.label('','fieldlabel');ipl.addWidget(self.inv_sub)
        self.inv_title=QLabel(tr('Nothing picked'));self.inv_title.setObjectName('detailtitle');self.inv_title.setProperty('size','m');self.inv_title.setWordWrap(True);ipl.addWidget(self.inv_title)
        self.inv_big=QLabel('');self.inv_big.setObjectName('bignumber');ipl.addWidget(self.inv_big)
        self.inv_facts=QLabel(tr('Pick something in the list to see it here.'));self.inv_facts.setObjectName('detailvalue');self.inv_facts.setWordWrap(True);self.inv_facts.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);ipl.addWidget(self.inv_facts)
        for i,w in enumerate([58,80,140,105,80,185,150,150]):self.inv.setColumnWidth(i,w)
        row=QVBoxLayout();ipl.addLayout(row);ipl.addStretch(1);row.addWidget(self.label('New amount','fieldlabel'));self.inv_qty=QLineEdit();self.inv_qty.setPlaceholderText(tr('Pick an item first'));row.addWidget(self.inv_qty,1);self.inv_apply=self.button('Set amount',self.apply_inventory_qty,True);row.addWidget(self.inv_apply);self.inv_containers=set();self.inv.currentCellChanged.connect(self.inv_selected);self.inv_editable.toggled.connect(self.filter_inventory)
        self.inv_count=self.label('No records loaded','hint');l.addWidget(self.inv_count);self.inv_filter.textChanged.connect(self.filter_inventory);self.inv_section.currentIndexChanged.connect(self.filter_inventory);self.inv_tech.toggled.connect(self.show_technical);self.show_technical(False);self.tabs.addWidget(self.scroll_page(p))
        p,l=self.page('Research results','Read-only report from comparison or forensic tools.');self.results=QPlainTextEdit();self.results.setReadOnly(True);self.results.setFont(QFont('Consolas',10));l.addWidget(self.results,1);row=QHBoxLayout();l.addLayout(row);row.addWidget(self.button('← Back',lambda:self.navigate(6),loaded=False));row.addStretch();row.addWidget(self.button('Save report…',self.save_report,loaded=False));self.tabs.addWidget(self.scroll_page(p))
    def sync_nav(self,i):
        if self.nav_sub is not None and self.nav_sub_page!=i:self.nav_sub=None
        self.nav_tree.show_page(i,self.nav_sub)
        b=self.nav_buttons.get(i)
        if b is not None:b.setChecked(True)
        sec=next((t for t,sc in self.nav_tree.sections.items() if i in [it.page for it in sc.items]),'')
        name=self.page_names[i] if 0<=i<len(self.page_names) else ''
        sub={'pocket':'Pocket','tool':'Tools','storage':'Safehouse storage'}.get(self.nav_sub,self.nav_sub) if self.nav_sub else ''
        from html import escape   # v0.77: section small, page name as the title
        parts=[f'<span style="font-size:11px;letter-spacing:2px">{escape(tr(sec).upper())}</span>' if sec else '']
        st=themes.CURRENT.get('style','pause');fam=themes.CURRENT.get('head','Impact')   # v1.08: the page title follows the style family
        big=(f"font-family:'{fam}';font-size:{34 if st=='poster' else 26}px;font-style:{'italic' if st=='pause' else 'normal'};font-weight:{400 if fam=='Impact' else 800};letter-spacing:1px;text-transform:uppercase" if menu_shell.active() else 'font-size:19px;font-weight:700;letter-spacing:0px')
        parts+=[f'<span style="{big}">{escape(tr(x))}</span>' for x in (name,sub) if x]
        self.crumb.setText('&nbsp;&nbsp;&nbsp;'.join(p for p in parts if p))
        if sec and menu_shell.active() and self.menu_tabs.current!=sec:self.menu_tabs.select(sec);self.apply_menu_layout()
        self.update_menu_info()
    def pad_button(self,b):
        '''v1.02: a controller button (gamepad.py); the prompts switch to the pad's icons on first use.'''
        if self.input_kind!=self.gamepad.kind:self.set_input_kind(self.gamepad.kind)
        try:pad_nav.handle(self,b)
        except Exception as e:self.statusBar().showMessage(f'Controller: {e}')
    def pad_device(self,kind,name):
        if kind=='keyboard':self.statusBar().showMessage('Controller disconnected');self.set_input_kind('keyboard');return
        self.statusBar().showMessage(f'Using {name}: shoulder buttons change section, D-pad moves, bottom button selects, right button goes back')
        self.input_kind=None;self.set_input_kind(kind)
    def set_input_kind(self,kind):
        if kind!='keyboard' and kind!=self.gamepad.kind:return
        if kind==self.input_kind and kind=='keyboard':return
        self.input_kind=kind;self.menu_prompts.set_kind(kind,self.gamepad.name if kind!='keyboard' else '')
        menu_shell.tab_glyphs(self.menu_tabs,kind)
    def pad_page(self,d,across=False):
        '''v1.02: previous / next page in the list (the current tab's pages; every visible page when across).'''
        order=[]
        for t,sec in self.nav_tree.sections.items():
            if t=='Advanced' and not self.adv_toggle.isChecked():continue
            if across or not menu_shell.active() or t==self.menu_tabs.current:order+=[it.page for it in sec.items]
        if not order:return
        i=self.nav.currentRow();j=order.index(i) if i in order else -1
        self.nav_pick(order[(j+d)%len(order)],None)
    def menu_tab(self,title):
        '''v1.01: a section tab (or Q / E): show that section's pages and open its first one.'''
        sec=self.nav_tree.sections.get(title)
        if not sec or not sec.items:return
        self.menu_tabs.select(title);self.apply_menu_layout()
        if self.nav.currentRow() not in [it.page for it in sec.items]:self.nav_pick(sec.items[0].page,None)
    def apply_menu_layout(self):
        '''v1.01: switch between the Vice Menu shell (tabs + one section in the list) and the classic sidebar.'''
        if not hasattr(self,'menu_tabs') or not hasattr(self,'adv_toggle'):return
        on=menu_shell.active();adv=self.adv_toggle.isChecked()
        for w in (self.menu_header,self.menu_tabs,self.menu_prompts):w.setVisible(on)
        self.brand.setVisible(not on);self.rail.setFixedWidth(300 if on else 252)
        for q in self.menu_keys[2:]:q.setEnabled(on)   # Q / E only in the menu look
        if 'Advanced' in self.menu_tabs.buttons:self.menu_tabs.buttons['Advanced'].setVisible(adv)
        if on and (self.menu_tabs.current not in self.nav_tree.sections or (self.menu_tabs.current=='Advanced' and not adv)):
            i=self.nav.currentRow();self.menu_tabs.select(next((t for t,sc in self.nav_tree.sections.items() if i in [it.page for it in sc.items]),'Save'))
        for t,sec in self.nav_tree.sections.items():
            sec.header.setVisible(not on)
            if on:
                sec.setVisible(t==self.menu_tabs.current)
                if not sec.expanded:sec.set_expanded(True)
            else:sec.setVisible(adv or t!='Advanced')
        if getattr(self,'focus_mode',False):
            for w in (self.menu_header,self.menu_tabs,self.menu_prompts,self.rail):w.hide()
        else:self.rail.show()
        self.update_menu_info()
    def set_focus_mode(self,on):
        '''v1.09: hide everything but the page (title bar, tabs, page list, toolbar, prompts). F11 / View or Share button.'''
        on=bool(on);self.focus_mode=on
        for i in range(self._toolbar.count()):
            w=self._toolbar.itemAt(i).widget()
            if w is None:continue
            if on:self._focus_saved[w]=w.isVisible();w.hide()
            elif self._focus_saved.get(w,True):w.show()
        if not on:self._focus_saved.clear()
        self.focus_exit.setVisible(on)
        self.apply_menu_layout()
        self.statusBar().showMessage('Focus mode: only the page. F11, the View / Share button or "Show menus" brings everything back.' if on else 'Menus shown.')
    def update_menu_info(self):
        if not hasattr(self,'menu_header') or not self.menu_header.isVisible():return
        if not self.saves:self.menu_header.set_info('No save open','DROP A SAVE ZIP HERE OR PRESS CTRL O');return
        who=''
        try:who=char_tools.active(self.current()) or ''
        except Exception:pass
        changes=len(self.current().edits)
        self.menu_header.set_info(QComboBox.itemText(self.slots,self.slots.currentIndex()) or self.slots.currentText(),'   ·   '.join(x for x in ((f'PLAYING AS {who.upper()}' if who else ''),(f'{changes} BLOCK(S) EDITED' if changes else 'NO EDITS')) if x))
    def make_theme_page(self):
        '''v1.05: Themes page: a card per theme (D-pad to move, Cross / A or a click applies), plus the look options.'''
        assert len(self.pages)==25,'Themes must be page 25'
        p,l=self.page('Themes','Pick a look. It applies straight away and is remembered next time. Move with the D-pad, press Cross / A (or click) to use one.')
        cl=self.card(l,'Options (these change every theme)')
        self.theme_accent_box=QCheckBox(tr('Recolour to match who you play as: Lucia pink, Jason blue (Pink menu look and the five original classic looks only)'))
        self.theme_turn_box=QCheckBox(tr('3D page turns when you change page'))
        for box,act in ((self.theme_accent_box,self.accent_action),(self.theme_turn_box,self.turn_action)):
            box.setChecked(act.isChecked());box.toggled.connect(act.setChecked);act.toggled.connect(lambda on,b=box:b.isChecked()!=on and b.setChecked(on));cl.addWidget(box)
        import update_check as _uc   # v1.34: opt-in update check (never downloads)
        self.update_box=QCheckBox(tr('Check for a new version when the editor starts (only reads a small version file; nothing is downloaded or installed)'))
        self.update_box.setChecked(self.settings.value('update_check',False) in (True,'true','1',1));self.update_box.toggled.connect(lambda on:self.settings.setValue('update_check',on))
        urow=QHBoxLayout();cl.addWidget(self.update_box);cl.addLayout(urow)
        self.update_now=self.button('Check for a new version now',lambda:self.check_updates(True));urow.addWidget(self.update_now)
        self.update_page_btn=self.button('Open the download page',lambda:QDesktopServices.openUrl(QUrl(self.update_page)));self.update_page_btn.hide();urow.addWidget(self.update_page_btn);urow.addStretch(1)
        self.update_page=''
        if not _uc.UPDATE_URL:
            for w_ in (self.update_box,self.update_now):w_.setEnabled(False);w_.setToolTip(tr('Not set up in this build yet.'))
        row=QHBoxLayout();cl.addLayout(row);row.addWidget(self.label('Text size','muted'));self.text_size_box=QComboBox();self.add_choices(self.text_size_box,list(themes.TEXT_SIZES))   # v1.09
        self.text_size_box.setCurrentText(self.settings.value('text_size','Large'));self.text_size_box.currentTextChanged.connect(lambda t:(self.settings.setValue('text_size',t),self.apply_theme()));row.addWidget(self.text_size_box);row.addStretch(1)
        fm=self.button('Focus mode: only the page (F11)',lambda:self.set_focus_mode(True));cl.addWidget(fm)
        import tour as _tour;self.tour=None;cl.addWidget(self.button('Show the tour',self.show_tour))   # v1.29
        self.theme_cards={}
        for group,desc,names in themes.groups():   # v1.06: grouped
            title=f'{group}  ·  {desc}'
            cl=self.card(l,title);grid=QGridLayout();grid.setSpacing(16);grid.setAlignment(Qt.AlignmentFlag.AlignLeft);cl.addLayout(grid)
            for i,n in enumerate(names):
                c=menu_shell.ThemeCard(n);c.clicked.connect(lambda _=False,n=n:self.set_theme(n));grid.addWidget(c,i//3,i%3);self.theme_cards[n]=c
        l.addStretch(1);self.add_page(p)
        self.make_backups_page()
    def make_backups_page(self):
        '''v1.32: every backup Vice made (Save makes one each time; Export can too), newest first. Pick one to see what
        it was and restore a copy to a NEW file. A backup is never changed or overwritten.'''
        from PyQt6.QtWidgets import QProgressBar as _Bar
        assert len(self.pages)==26,'Backups must be page 26'
        p,l=self.page('Backups','Every backup Vice made of your saves, newest first. Restoring writes a copy to a new file; the backup itself is never changed.')
        hero=QFrame();hero.setObjectName('detailpanel');hv=QVBoxLayout(hero);hv.setContentsMargins(22,14,22,14)
        self.bk_big=QLabel('');self.bk_big.setObjectName('detailtitle');self.bk_big.setProperty('size','m');hv.addWidget(self.bk_big);l.addWidget(hero)
        split=QHBoxLayout();split.setSpacing(16);l.addLayout(split,1)
        self.bk_table=QTableWidget(0,3);self.bk_table.setObjectName('bigrows');self.bk_table.setHorizontalHeaderLabels([tr('Save'),tr('Made'),tr('Size')])
        self.bk_table.verticalHeader().setVisible(False);self.bk_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.bk_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);self.bk_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.bk_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        for c in (1,2):self.bk_table.horizontalHeader().setSectionResizeMode(c,QHeaderView.ResizeMode.ResizeToContents)
        split.addWidget(self.bk_table,3)
        pn=QFrame();pn.setObjectName('detailpanel');pn.setMaximumWidth(480);pv=QVBoxLayout(pn);pv.setContentsMargins(22,16,22,16);pv.setSpacing(10);split.addWidget(pn,2)
        self.bk_sub=self.label('','fieldlabel');pv.addWidget(self.bk_sub)
        self.bk_title=QLabel('');self.bk_title.setObjectName('detailtitle');self.bk_title.setProperty('size','m');self.bk_title.setWordWrap(True);pv.addWidget(self.bk_title)
        self.bk_state=QLabel('');self.bk_state.setObjectName('statechip');pv.addWidget(self.bk_state,0,Qt.AlignmentFlag.AlignLeft)
        self.bk_facts=QLabel('');self.bk_facts.setObjectName('detailvalue');self.bk_facts.setWordWrap(True);self.bk_facts.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);pv.addWidget(self.bk_facts)
        self.bk_restore=self.button('Restore to a new file…',self.backup_restore,True);self.bk_restore.setMinimumHeight(44);pv.addWidget(self.bk_restore)
        self.bk_open=self.button('Open a copy in the editor',self.backup_open_copy);pv.addWidget(self.bk_open)
        self.bk_folder=self.button('Show the folder',self.backup_show_folder);pv.addWidget(self.bk_folder)
        pv.addStretch(1);pv.addWidget(self.button('Look again',self.refresh_backups))
        self.bk_rows=[];self.bk_table.itemSelectionChanged.connect(self.backup_picked)
        self.add_page(p)
    def backup_folders(self):
        '''Where Vice writes backups: Vice Backups next to each save it saved, and the app's own backups folder.'''
        out=[]
        loc=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
        if loc:out.append(Path(loc)/'backups')
        for x in ([str(self.source)] if getattr(self,'source',None) else [])+self.recent_paths():
            f=Path(x);out.append((f if f.is_dir() else f.parent)/'Vice Backups')
        seen=set();keep=[]
        for f in out:
            k=os.path.normcase(os.path.normpath(str(f)))
            if k not in seen:seen.add(k);keep.append(f)
        return keep
    def refresh_backups(self):
        from storage import list_backups
        picked=self.bk_rows[self.bk_table.currentRow()]['path'] if 0<=self.bk_table.currentRow()<len(self.bk_rows) else None
        rows=[]
        for f in self.backup_folders():
            try:rows.extend(list_backups(f,verify=True))
            except OSError:pass
        rows.sort(key=lambda e:e['modified'],reverse=True);self.bk_rows=rows
        self.bk_big.setText(f'{len(rows)} BACKUP{"S" if len(rows)!=1 else ""}' if rows else tr('NO BACKUPS YET'))
        self.bk_table.setRowCount(len(rows))
        for i,e in enumerate(rows):
            for c,v in enumerate((e['original_name'] or tr('(name not recorded)'),e['modified'][:16].replace('T','  '),f"{e['bytes']/1024/1024:.1f} MB")):
                self.bk_table.setItem(i,c,QTableWidgetItem(v))
        keep=next((i for i,e in enumerate(rows) if e['path']==picked),0 if rows else -1)
        if keep>=0:self.bk_table.selectRow(keep)
        self.backup_picked()
    def backup_pick(self):
        i=self.bk_table.currentRow();return self.bk_rows[i] if 0<=i<len(self.bk_rows) and self.bk_table.selectedItems() else None
    def backup_picked(self):
        e=self.backup_pick()
        for b in (self.bk_restore,self.bk_open,self.bk_folder):b.setEnabled(e is not None)
        if e is None:
            self.bk_sub.setText(tr('BACKUP'));self.bk_title.setText(tr('Nothing picked'));self.bk_state.setText('');self.bk_state.hide()
            self.bk_facts.setText(tr('Saving to the opened file always makes a backup first. Turn on Export › Back up source before exporting to keep one for exports too.'));return
        ok=e.get('verified');self.bk_state.show();self.bk_state.setText(tr('CHECKED OK') if ok else tr('DAMAGED'));self.bk_state.setProperty('found',bool(ok));self.bk_state.style().unpolish(self.bk_state);self.bk_state.style().polish(self.bk_state)
        self.bk_sub.setText(tr('BACKUP'));self.bk_title.setText((e['original_name'] or tr('(name not recorded)')).replace('_',' '))
        self.bk_facts.setText(chr(10).join([f"Made {e['modified'].replace('T',' ')}",f"{e['bytes']:,} bytes",f"Fingerprint {e['sha256'][:16]}…",f"In {Path(e['path']).parent}"]))
        self.bk_restore.setEnabled(bool(ok));self.bk_open.setEnabled(bool(ok))
    def backup_restore(self,dest=None):
        e=self.backup_pick()
        if not e:return
        if dest is None:
            name=e['original_name'] or 'restored_save'+Path(e['path']).suffix
            stem,ext=os.path.splitext(name);start=str(Path(self.recent_paths()[0]).parent/f'{stem} (restored){ext}') if self.recent_paths() else f'{stem} (restored){ext}'
            dest,_=QFileDialog.getSaveFileName(self,tr('Restore backup to a new file'),start)
            if not dest:return
        from storage import restore_backup
        try:out=restore_backup(e['path'],dest)
        except FileExistsError:self.statusBar().showMessage(tr('That file already exists. Pick a new name; Restore never overwrites.'));return
        except (OSError,ValueError) as exc:self.statusBar().showMessage(f'Not restored: {exc}');return
        self.statusBar().showMessage(f'Restored a checked copy to {out}');return out
    def backup_open_copy(self):
        '''Open the backup through a temporary copy, so Save can never write over the backup itself.'''
        import tempfile
        e=self.backup_pick()
        if not e:return
        name=e['original_name'] or 'backup'+Path(e['path']).suffix
        d=Path(tempfile.mkdtemp(prefix='vice_backup_'));dest=d/name
        if self.backup_restore(str(dest)):self.open_path(str(dest))
    def backup_show_folder(self):
        e=self.backup_pick()
        if e:QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(e['path']).parent)))
    def refresh_hundred(self,loaded=True):
        '''v1.35: the live 100% button in the header (about 60 ms; runs after every change).'''
        import checklist
        ok=False
        if loaded:
            try:pct,left,text=checklist.summary(self.current());self.hundred_btn.setText(text);ok=True
            except Exception:pass
        self.hundred_btn.setVisible(ok)
    def open_checklist(self):
        if not self.saves or getattr(self,'tour',None) is not None:return
        import checklist;checklist.show(self,self.current())
    def check_updates(self,manual=False):
        '''v1.34: ask once in the background; the answer goes to the status bar (no pop-ups).'''
        import update_check as uc,concurrent.futures as cf
        if not uc.UPDATE_URL:
            if manual:self.statusBar().showMessage(tr('The update check is not set up in this build.'))
            return
        if manual:self.statusBar().showMessage(tr('Checking for a new version…'))
        fut=cf.ThreadPoolExecutor(1).submit(uc.fetch);self._update_future=fut
        def poll():
            if not fut.done():QTimer.singleShot(200,poll);return
            try:new,msg=uc.message(fut.result(),VERSION);page=fut.result().get('page','')
            except (OSError,ValueError) as exc:
                if manual:self.statusBar().showMessage(f'Could not check for a new version: {exc}')
                return
            if new or manual:self.statusBar().showMessage(msg)
            self.update_page=page if new else '';self.update_page_btn.setVisible(bool(self.update_page))
        QTimer.singleShot(200,poll)
    def set_theme(self,name):
        self.settings.setValue('theme',name);self.apply_theme()
    def fit_toolbar(self):
        '''v1.44: text buttons in the top bar keep their full text width in every look (chunky looks clipped
        "Open save…" to ")pen save…"); the save picker is the part that gives way.'''
        h=getattr(self,'header_frame',None)
        if h is None:return
        for b in h.findChildren(QPushButton):
            if b.text() and b.objectName() not in ('glyphbtn','iconbtn'):b.setMinimumWidth(0);b.setMinimumWidth(b.sizeHint().width())
        self.slots.setMinimumWidth(150)
    def apply_theme(self):
        '''Apply the chosen theme (and the character accent if enabled); cheap when nothing changed.'''
        QTimer.singleShot(0,self.fit_toolbar)
        if self.settings.value('menu_look_v1') is None:self.settings.setValue('menu_look_v1',True);self.settings.setValue('theme',menu_shell.MENU_THEME)   # v1.01: once
        name=self.settings.value('theme',menu_shell.MENU_THEME)
        if name not in themes.THEMES:name=menu_shell.MENU_THEME
        accent=None
        if self.accent_action.isChecked() and self.saves:
            try:accent=char_tools.active(self.current())
            except Exception:accent=None
        key=(name,accent,self.settings.value('text_size','Large'))
        for n,a in self.theme_actions.items():a.setChecked(n==name)
        for n,c in getattr(self,'theme_cards',{}).items():c.setChecked(n==name);c.update()
        for box,act in ((getattr(self,'theme_accent_box',None),self.accent_action),(getattr(self,'theme_turn_box',None),self.turn_action)):
            if box is not None and box.isChecked()!=act.isChecked():box.blockSignals(True);box.setChecked(act.isChecked());box.blockSignals(False)
        app=QApplication.instance()
        if key==self.theme_key and (app is None or app.styleSheet()==getattr(self,'applied_sheet',None)):return
        self.theme_key=key;sheet=themes.use(name,accent)+themes.size_css(self.settings.value('text_size','Large'));self.applied_sheet=sheet   # v1.09 text size
        if app is not None:
            if app.styleSheet()!=sheet:app.setStyleSheet(sheet)   # v0.65: re-styling every widget costs ~0.35 s; skip when identical
            apply_color_scheme(app,themes.CURRENT.get('rail',''))
        up=themes.CURRENT.get('upper')=='uppercase'
        for h in self.headings:
            t=h.property('title')
            if isinstance(t,str):h.setText(t.upper() if up else t)
        self.apply_menu_layout()
        for w in (self.brand,self.deck,self.turn,self.menu_header):
            try:w.update()
            except Exception:pass
        for b,r in ((self.export_button,22),(self.palette,40)):
            try:
                if menu_shell.active():b.setGraphicsEffect(None);continue   # v1.01: the menu look has no glow
                glow(b,themes.CURRENT['a1'],r)
            except Exception:pass
    def deck_cards(self):
        '''[(page, name, section, snapshot)] for every page in the navigation, in menu order.'''
        cards=[]
        for title,sec in self.nav_tree.sections.items():
            if title=='Advanced' and not self.adv_toggle.isChecked():continue
            for it in sec.items:
                w=self.tabs if it.page in (4,7) else self.pages[it.page]
                was=self.tabs.currentIndex()
                if it.page in (4,7):self.tabs.setCurrentIndex(0 if it.page==4 else 1)
                try:
                    if not w.isVisible():w.setGeometry(self.stack.geometry());w.layout() and w.layout().activate()
                    pix=w.grab()
                except Exception:pix=None
                if it.page in (4,7):self.tabs.setCurrentIndex(was)
                cards.append((it.page,tr(self.page_names[it.page]),tr(title),pix))
        return cards
    def open_deck(self):
        cards=self.deck_cards();cur=next((k for k,c in enumerate(cards) if c[0]==self.nav.currentRow()),0)
        try:back=self.centralWidget().grab()
        except Exception:back=None
        self.deck.open(cards,cur,back)
    def open_palette(self):
        if self.palette.isVisible():
            self.palette.dismiss()
            return
        entries=[]
        for title,sec in self.nav_tree.sections.items():
            if title=='Advanced' and not self.adv_toggle.isChecked():continue
            for it in sec.items:
                name=tr(self.page_names[it.page]);entries.append((f'{name}   ·   {tr(title)}',it.page,None))
                entries+=[(f'{name} › {tr(lab)}   ·   {tr(title)}',it.page,key) for key,lab in it.subs]
        entries+=self.action_entries()   # v1.40: things you can do, not just pages
        entries+=self.search_entries()   # v0.66: everything editable in the open slot, in folders
        self.palette.set_entries(entries);self.palette.open(self.palette_button)
    def action_entries(self):
        '''v1.40: the palette also finds actions: goals, the 100% checklist, review, backups, the tour, update check.'''
        import goals
        A=tr('Actions');out=[(f'Show the tour   ·   {A}',25,('call','show_tour'),None),(f'Backups: restore an older copy   ·   {A}',26,None,None)]
        if update_check_ready():out.append((f'Check for a new version   ·   {A}',25,('call','check_updates',True),None))
        if self.saves:
            out+=[(f'Is it ready? Check before exporting   ·   {A}',0,('call','check_ready'),None)]
            out+=[(f'100% checklist: what is left   ·   {A}',22,('call','open_checklist'),None),(f'Review changes   ·   {A}',0,('call','review_changes'),None)]
            out+=[(f'Goal: {title.title()} ({desc.rstrip(".")})   ·   {A}',0,('call','goal_preview',key),None) for key,title,desc,_ in goals.GOALS]
        return out
    def showEvent(self,event):
        super().showEvent(event)
        if not getattr(self,'_pad_started',False):   # v1.43: controller library (~0.7 s) after the first paint
            self._pad_started=True
            # v1.45: offscreen test windows never read the real controller on this PC (a pad plugged in or not changed results)
            if QApplication.platformName()!='offscreen' or os.environ.get('VICE_PAD_IN_TESTS'):QTimer.singleShot(200,self.gamepad.start)
    def check_ready(self):
        '''v1.41: the export checks as pass / check / fail cards (nothing written); Export now… opens the Export menu.'''
        if not self.saves or self.job:return
        import readiness
        saves,source=dict(self.saves),self.source_bytes
        labels={n:[c.label for c in h.past] for n,h in self.histories.items()}   # v1.47: what each edit is (tested?)
        self.run_job('Checking whether the save is ready',lambda:readiness.checks(saves,source,labels),
                     lambda res:readiness.show(self,res,friendly_slot,lambda:QTimer.singleShot(0,self.export_button.showMenu)))
    def show_tour(self):
        import tour;tour.show(self,True)
    def search_entries(self):
        '''v0.66: search_index entries for the current slot, cached until the slot or its edits change.'''
        if not self.saves:return []
        save=self.current();key=(id(save),tuple(sorted((h,id(o)) for h,o in save.edits.items())) if isinstance(save.edits,dict) else len(save.edits))
        cached=getattr(self,'_search_cache',None)
        if cached and cached[0]==key:return cached[1]
        import search_index
        try:out=search_index.entries(save,self.wd_load_names())
        except Exception as e:self.statusBar().showMessage(f'Search index: {e}');out=[]
        self._search_cache=(key,out);return out
    def palette_pick(self,page,sub):
        if isinstance(sub,tuple) and sub and sub[0] in ('filter','select','call','item','outfit','text'):
            self.nav_content_pick(page,sub)
        else:self.nav_pick(page,sub)
    # v0.65: sidebar "in this save" drop-downs. Each runs only when its list is opened (never at start-up).
    def nav_money(self):
        if not self.saves:return []
        names={'checking':'Bank checking','savings':'Family savings','wallet':'Cash'}
        return [(f"{a['character'] or 'Shared'} · {names.get(a['kind'],a['kind'])}: ${a['total']:,}",('page',)) for a in money.summary(self.current())]
    def nav_pocket(self):
        if not self.saves:return []
        out=[]
        for kind,label in (('pocket','Pocket'),('tool','Tools'),('storage','Storage')):
            for _,n,_,own in item_add.catalogue(self.current(),kind):
                total=sum(v for v in own.values() if isinstance(v,int))
                if total:out.append((f'{label} · {n} ×{total:,}',('item',kind,n)))
        return out
    def nav_weapons(self):
        if not self.saves:return []
        return [(f"{w['character']} · {w['weapon_name']}",('text',w['weapon_name'])) for w in weapon_tools.loadouts(self.current())]
    def nav_vehicles(self):
        if not self.saves:return []
        return [(f"{v['model_name'] or v['model']} · {(v['plate'] or '').strip() or 'no plate'}",('text',v['model_name'] or v['model'])) for v in vehicle_tools.vehicles(self.current())]
    def nav_wardrobe(self):
        if not self.saves:return []
        out=[]
        for c,d in wardrobe_tools.overview(self.current(),self.wd_load_names()).items():
            for r in d['outfits']:
                if r['pieces']:out.append((f"{d['character']} · {r['slot']}. {r['title']}"+(' ●' if r['outfit']==d['active'] else ''),('outfit',c,r['outfit'])))
        return out
    def nav_content_pick(self,page,key):
        self.nav_pick(page,None)
        try:
            if key[0]=='outfit':
                self.wd_chars.setCurrentIndex(0 if key[1]==0xD058819F else 1);self.wd_set_char(0 if key[1]==0xD058819F else 1)
                i=next((i for i,r in enumerate(self.of_rows) if r['outfit']==key[2]),None)
                if i is not None:self.of_table.selectRow(i)
            elif key[0]=='item':
                self.nav_pick(page,key[1]);self.item_group=None;self.item_chips.select(None);self.filter_items();self.select_row_text(self.item_table,key[2])
            elif key[0]=='text':
                table={12:getattr(self,'weapon_table',None),9:getattr(self,'vehicle_table',None)}.get(page)
                if table is not None:self.select_row_text(table,key[1])
            elif key[0]=='filter':   # v0.66 search: type the name into that page's filter box
                box=getattr(self,key[1],None)
                if box is not None:box.setText(key[2]);box.setFocus()
            elif key[0]=='select':   # the page fills itself right after it opens: select once it has rows
                def pick(tries=10):
                    table=getattr(self,key[1],None)
                    if table is None:return
                    if not self.select_row_text(table,key[2],key[3] if len(key)>3 else 0,key[4] if len(key)>4 else None) and tries:QTimer.singleShot(100,lambda:pick(tries-1))
                QTimer.singleShot(0,pick);QTimer.singleShot(350,lambda:pick(0))   # again after the page's own refresh
            elif key[0]=='call':
                getattr(self,key[1])(*key[2:])   # v1.40: actions may carry arguments
        except Exception as e:self.statusBar().showMessage(str(e))
    def select_row_text(self,table,text,col=0,also=None):
        """Select and show the first row whose column `col` equals (or starts with) text; also=(column, text) must
        match too (v0.66 search: the right character's row)."""
        for i in range(table.rowCount()):
            it=table.item(i,col) if hasattr(table,'item') else None
            value=it.text() if it is not None else ''
            if also is not None:
                other=table.item(i,also[0]) if hasattr(table,'item') else None
                if other is None or other.text()!=also[1]:continue
            if value==text or value.startswith(text):
                table.selectRow(i)
                try:table.setCurrentCell(i,col)   # tables with per-cell editing ignore selectRow
                except Exception:pass
                try:table.scrollToItem(it)
                except Exception:pass
                return True
        return False
    def nav_pick(self,page,sub):
        '''v0.34 tree or chip click: show `page`, then apply the sub-menu entry (a category filter or a tab).'''
        self.nav_sub=sub;self.nav_sub_page=page
        if self.nav.currentRow()!=page:self.nav.setCurrentRow(page)
        if page==10:
            self.unlock_chips.select(sub);self.unlock_cat.setCurrentText(sub or 'All categories');self.filter_unlocks()
        elif page==11:
            self.coll_group=sub;self.coll_chips.select(sub);self.coll_cat.setCurrentIndex(0);self.filter_collections()
        elif page==13 and sub:
            self.item_kind.setCurrentIndex(self.item_kind.findData({'pocket':'Pocket','tool':'Tools','storage':'Safehouse storage'}[sub]))
        self.sync_nav(page)
    def show_technical(self,on):
        for c in (2,3,4,5,7):self.inv.setColumnHidden(c,not on)   # v1.37: code name and slot live in the panel
        self.inv.horizontalHeader().setSectionResizeMode(6,QHeaderView.ResizeMode.Stretch)
        for c in (0,1,8):self.inv.horizontalHeader().setSectionResizeMode(c,QHeaderView.ResizeMode.ResizeToContents)
    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls() and not self.job:event.acceptProposedAction()
    def dropEvent(self,event):
        urls=[u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if urls:event.acceptProposedAction();self.open_with_picker(urls[0])
    def navigate(self,i):
        '''v0.35: wraps the page switch in a 3D turn (Theme menu › 3D page turns).'''
        old=self.stack.currentWidget();before=None;prev=getattr(self,'shown_page',None)
        if self.turn.isVisible():
            self.turn.cancel()
        turn=i>=0 and self.nav.currentRow()==i and prev is not None and prev!=i and self.turn_action.isChecked() and self.window_shown()
        if turn:
            try:before=old.grab()
            except Exception:before=None
        self.navigate_core(i)
        if i>=0 and self.nav.currentRow()==i:self.shown_page=i
        if turn and before is not None:
            try:self.turn.play(before,self.stack.currentWidget().grab(),1 if i>prev else -1)
            except Exception:pass
    def window_shown(self):
        try:return QMainWindow.isVisible(self) is True
        except Exception:return False
    def navigate_core(self,i):
        if i<0:return
        if self.nav.currentRow()!=i:
            self.nav.setCurrentRow(i);return
        self.stack.setCurrentWidget(self.tabs if i in (4,7) else self.pages[i])
        if i==26:self.refresh_backups()   # v1.32
        if i==4:
            self.tabs.setCurrentIndex(0)
            if self.saves:self.inventory()
        elif i==7:self.tabs.setCurrentIndex(1)
        elif i==8:self.refresh_stats()
        elif i==9:self.refresh_vehicles()
        elif i==10:self.refresh_unlocks()
        elif i==11:self.refresh_collections()
        elif i==12:self.refresh_weapons()
        elif i==13:self.refresh_items()
        elif i==14:self.refresh_model()
        elif i==15:self.refresh_collectibles()
        elif i==16:self.refresh_stats2()
        elif i==17:self.refresh_challenges()
        elif i==18:self.refresh_gamedb()
        elif i==19:self.refresh_scooter()
        elif i==20:self.refresh_slots()
        elif i==21:self.refresh_outfits()
        elif i==22:self.refresh_completion()
        elif i==23:self.refresh_character_condition()
        elif i==24:self.refresh_missions()
        elif i==1:self.refresh_money()
        elif i==2:self.refresh_ammo()
        elif i==3:self.refresh_world()
        elif i==0:self.update_state()
    def return_from_report(self,item):
        if self.tabs.currentIndex()==1 and self.stack.currentWidget() is self.tabs:
            self.navigate(self.nav.row(item))
    def result_changed(self,i):
        if i==1:self.stack.setCurrentWidget(self.tabs)
    def run_report(self,fn):
        if not self.saves:return
        self.results.clear();fn()
        if self.results.toPlainText():self.stack.setCurrentWidget(self.tabs);self.tabs.setCurrentIndex(1)
    def compare(self):self.run_report(super().compare)
    def readable_compare(self,choice=None,path=None):
        '''v1.42 cards: compare this snapshot (with your edits) to another one; each difference is a before → after card.'''
        if not self.saves or self.job:return
        import review_cards
        current=self.slots.currentText()
        s=self.current();choices={f'{friendly_slot(n)} (in this file)':(n,v) for n,v in self.saves.items() if v is not s};file_label='Another decrypted file…'
        if choice is None:
            choice=ask_choose(self,tr('Compare saves'),tr('Compare this save, with your changes, to:'),list(choices)+[file_label])
            if choice is None:return
        if choice==file_label:
            if path is None:path,_=QFileDialog.getOpenFileName(self,'Decrypted save to compare',str(self.source.parent if self.source else ''),'All files (*)')
            if not path:return
            def operation():
                snapshot=Save(s.build())
                return [(f'{Path(path).name} · {friendly_slot(n)}',[],[review_cards.card(x) for x in change_compare(snapshot,v)]) for n,v in load(path).items()]
        elif choice in choices:
            n,other=choices[choice]
            def operation():return [(friendly_slot(n),[],[review_cards.card(x) for x in change_compare(Save(s.build()),Save(other.build()))])]
        else:return
        note=f'Left: {friendly_slot(current)} with your changes. Right: the other save. Nothing is written.'
        self.run_job('Comparing saves',operation,lambda data:review_cards.show(self,data,title=tr('COMPARE SAVES'),note=note))
    def purchases_report(self):
        """Records the current snapshot has that an older one lacks, oldest first, grouped per action."""
        if not self.saves or self.job:return
        s=self.current();choices={f'Open snapshot: {n}':v for n,v in self.saves.items() if v is not s};file_label='Older decrypted file…'
        choice,ok=QInputDialog.getItem(self,'New records','Which save is OLDER than the current snapshot?',list(choices)+[file_label],0,False)
        if not ok:return
        current=self.slots.currentText();after=Save(s.raw)
        if choice==file_label:
            path,_=QFileDialog.getOpenFileName(self,'Older decrypted save',str(self.source.parent if self.source else ''),'All files (*)')
            if not path:return
            def operation():
                others=load(path);pick={n:v for n,v in others.items() if n==current} or others
                return '\n\n'.join(f'{Path(path).name} [{n}] → {current}\n'+'\n'.join(purchases_text(purchases(v,after))) for n,v in pick.items())
        elif choice in choices:
            before=Save(choices[choice].raw)
            def operation():return f'{choice[15:]} → {current}\n'+'\n'.join(purchases_text(purchases(before,after)))
        else:return
        self.run_job('Listing new records',operation,self.show_report)
    def compare_external(self):
        if not self.saves or self.job:return
        paths,_=QFileDialog.getOpenFileNames(self,"Select decrypted comparison archives")
        if not paths:return
        base=self.current()
        self.run_job("Comparing archives",lambda:json.dumps(compare_files(base,paths),indent=2),self.show_report)
    def forensics(self):
        if not self.saves or self.job:return
        s=self.current();saves=dict(self.saves);source=self.source_bytes if self.source_is_zip else None
        def operation():
            others={n:v for n,v in saves.items() if v is not s}
            result={'cross_block_references':lw.cross_refs(s),'duplicate_keys':lw.duplicate_report(s)}
            if source is not None:result['original_package']=lw.package_report(io.BytesIO(source))
            result['indexed_world_comparison']={n:lw.world_report(s,v) for n,v in others.items()}
            result['packed_state_comparison']={n:lw.progression_report(s,v) for n,v in others.items()}
            result['automatic_table_discovery']={n:lw.discovery_report(s,v) for n,v in others.items()}
            size=len(s.build());result['current_staged_size']=size;result['size_change']=size-len(s.raw)
            result['catalog_comparison']={n:lw.compare_states(s,v) for n,v in others.items()}
            return json.dumps(result,indent=2)
        self.run_job('Running forensics',operation,self.show_report)
    def mapping_report(self):
        if not self.saves or self.job:return
        s=self.current()
        self.run_job('Checking documented mappings',lambda:json.dumps(observed(s),indent=2),self.show_report)
    def show_report(self,text):
        self.results.setPlainText(text);self.stack.setCurrentWidget(self.tabs);self.tabs.setCurrentIndex(1);self.statusBar().showMessage(tr('Research complete.'))
    def deep_research(self):
        if not self.saves or self.job:return
        s=self.current();others={n:v for n,v in self.saves.items() if v is not s}
        if not others:self.error('Open an archive with at least two JSAV snapshots');return
        def operation():
            return json.dumps({n:{'structural':structural_report(s,v),'typed':typed_report(s,v),'binary':binary_report(s,v)} for n,v in others.items()},indent=2)
        self.run_job('Analyzing save structures',operation,self.show_report)
    def audit_inventory(self):
        if not self.saves or self.job:return
        s=self.current()
        def operation():
            result=lw.audit(s);_,result['serialization_groups']=lw.deep_index(s);result['money']=money.summary(s)
            return json.dumps(result,indent=2)
        self.run_job('Auditing inventory',operation,self.show_report)
    def search(self):self.run_report(super().search)
    def slot(self,*args):
        self.sync_name_box()
        try:self.slots.lineEdit().setCursorPosition(0)
        except Exception:pass
        self.inv_slot=None;self.inv_rows=[];self.inv.setRowCount(0)
        self.results.clear();self.update_state();self.navigate(self.nav.currentRow())
    def history(self):
        return self.histories.setdefault(self.slots.currentText(),History())
    def record_change(self,label,before):
        self.history().record(label,before,self.current().edits)
        self.update_state()
    def travel_history(self,redo=False):
        if not self.saves or self.job:return
        try:
            self.require_staged()
            label=(self.history().redo if redo else self.history().undo)(self.current())
            if label:
                self.slot();self.statusBar().showMessage(('Redid ' if redo else 'Undid ')+label)
        except Exception as exc:self.error(exc)
    def undo(self):self.travel_history()
    def redo(self):self.travel_history(True)
    def run_job(self,description,operation,complete):
        if self.job:return
        thread=QThread(self);worker=Worker(operation);worker.moveToThread(thread)
        self.job=(thread,worker);self.centralWidget().setEnabled(False)
        for shortcut in self.keys:shortcut.setEnabled(False)
        self.statusBar().showMessage(description+'…')
        thread.started.connect(worker.run)
        self.job_complete=complete;self.job_outcome=None
        worker.result.connect(self.job_result)
        worker.failed.connect(self.job_failed)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(self.finish_job)
        thread.finished.connect(thread.deleteLater)
        thread.start()
    # Results are held until the thread has finished. Delivering them earlier let a dialog inside a completion
    # handler (its nested event loop) run finish_job half-way through, e.g. with saves loaded but no slot listed.
    @pyqtSlot(object)
    def job_result(self,result):self.job_outcome=('ok',result)
    @pyqtSlot(str)
    def job_failed(self,message):self.job_outcome=('error',message)
    @pyqtSlot()
    def finish_job(self):
        complete,outcome=self.job_complete,self.job_outcome
        self.job=None;self.job_complete=None;self.job_outcome=None;self.centralWidget().setEnabled(True)
        for shortcut in self.keys:shortcut.setEnabled(True)
        try:
            if outcome and outcome[0]=='ok' and complete:complete(outcome[1])
            elif outcome and outcome[0]=='error':self.error(outcome[1])
        except Exception as exc:self.error(exc)
        finally:self.update_state()
    def open(self):
        if self.job:return
        p,_=QFileDialog.getOpenFileName(self,'Open decrypted save',self.settings.value('folder',''),'Decrypted saves (*.zip *.jsav *.dat SARC* sarc*);;All files (*)')
        if not p:return
        self.open_with_picker(p)
    def recent_paths(self):
        v=self.settings.value('recent_saves',[]) or []
        return [str(x) for x in (v if isinstance(v,list) else [v]) if x]
    def remember_recent(self,path):
        '''v1.19: the last 5 saves opened, shown on the start screen (paths stay in this PC's settings only).'''
        if Path(str(path)).parent.name.startswith(('vice_backup_','vice-shots-')) or Path(str(path)).parent.parent.name.startswith('vice-shots-'):return   # v1.36: the editor's own throwaway copies stay off the list
        p=os.path.normpath(str(path));rows=[p]+[x for x in self.recent_paths() if os.path.normcase(os.path.normpath(x))!=os.path.normcase(p)]
        self.settings.setValue('recent_saves',rows[:5]);self.refresh_recent()
    def refresh_recent(self):
        if not hasattr(self,'recent_box'):return
        while self.recent_box.count():
            it=self.recent_box.takeAt(0)
            if it.widget():it.widget().hide();it.widget().deleteLater()
        rows=[p for p in self.recent_paths() if os.path.exists(p)]
        self.recent_title.setVisible(bool(rows));self.recent_buttons=[]
        import recovery;meta=recovery.read(self.recovery_file()) if not getattr(self,'saves',None) else None;self.rec_tile=None   # v1.33
        if meta:
            f=QFrame();f.setObjectName('detailpanel');h=QHBoxLayout(f);h.setContentsMargins(18,12,18,12)
            t=QLabel(f"UNSAVED EDITS FROM LAST TIME  ·  {meta['count']} change(s) to {os.path.basename(meta['source'])}  ·  {meta['saved'].replace('T',' ')}");t.setObjectName('detailvalue');t.setWordWrap(True);h.addWidget(t,1)
            b=self.button('Put them back',self.recover_edits,True);h.addWidget(b);h.addWidget(self.button('Throw away',self.discard_recovery))
            self.recent_box.addWidget(f);self.rec_tile=f
        for p in rows:
            b=QPushButton(f'{os.path.basename(p.rstrip(chr(47)+chr(92)))}    ·    {os.path.dirname(p)}');b.setObjectName('tile');b.setMinimumHeight(46);b.setToolTip(p)
            b.clicked.connect(lambda _=False,x=p:self.open_with_picker(x));self.recent_box.addWidget(b);self.recent_buttons.append(b)
    def open_with_picker(self,p):
        '''v1.04: a ZIP or save folder first shows what is inside it; only the picked saves are loaded.'''
        if self.job:return
        path=Path(p)
        try:
            import jsav
            is_pack=path.is_dir() or zipfile.is_zipfile(path)
            stories=[n for n,k,_,_ in jsav.zip_contents(path) if k=='story'] if is_pack else []
        except Exception:stories=[]
        if not stories:self.open_path(p);return
        from zip_picker import ZipPicker
        dlg=ZipPicker(self,path,kind=self.input_kind)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        self.open_path(p,only=dlg.chosen)
    def open_folder(self):
        if self.job:return
        p=QFileDialog.getExistingDirectory(self,'Open decrypted save folder',self.settings.value('folder',''))
        if p:self.open_with_picker(p)
    # v0.65: Saves panel (library folder of decrypted saves, slot drop-downs). Nothing is parsed until a slot is picked.
    def library_root(self):
        root=self.settings.value('library_root','')
        if root and os.path.isdir(str(root)):return str(root)
        last=self.settings.value('folder','')
        return str(last) if last and os.path.isdir(str(last)) else ''
    def open_save_browser(self):
        if not hasattr(self,'save_browser'):
            from save_browser_ui import SaveBrowser
            self.save_browser=SaveBrowser(self.centralWidget(),self.pick_library_save,self.choose_library_root,self.import_library_slot,self.copy_to_library_slot)
            self.save_browser.names_path=self.save_names_path;self.save_browser.on_renamed=lambda:self.fill_slot_box(keep=self.slots.currentText()) if self.saves else None
        if self.save_browser.isVisible():self.save_browser.hide();return
        self.save_browser.open(self.library_root())
    def choose_library_root(self):
        d=QFileDialog.getExistingDirectory(self,tr('Folder with your decrypted saves'),self.library_root())
        if not d:return
        self.settings.setValue('library_root',d);self.save_browser.root='';self.save_browser.open(d)
    def import_library_slot(self,path,member):
        """v0.65: copy a slot from another save (folder or ZIP) into the slot that is open now (staged, undoable)."""
        if not self.saves or self.job:self.error('Open the save you want to import into first.');return
        target=self.slots.currentText()
        def read():
            data=capture_source(path);return load(path,data)[member]
        def done(src):
            if QMessageBox.question(self,tr('Import slot'),f'Replace {friendly_slot(target)} with {save_browser.slot_label(member)} from {Path(path).name}?\n\nThe change is staged: review, undo or export it as usual.')!=QMessageBox.StandardButton.Yes:return
            if self.edit_current('Import slot',lambda s:slot_tools.copy_into(src,s)):
                self.statusBar().showMessage(f'Imported {save_browser.slot_label(member)} from {Path(path).name} into {friendly_slot(target)} (staged)')
        self.run_job('Reading the other save',read,done)
    def copy_to_library_slot(self,path,member):
        """v0.65: write a NEW copy of another save with one slot replaced by the slot that is open now."""
        if not self.saves or self.job:self.error('Open the save you want to copy from first.');return
        try:self.require_staged()
        except ValueError as exc:self.error(exc);return
        source=self.current();source_name=self.slots.currentText()
        stem=Path(path).stem if Path(path).suffix.lower()=='.zip' else Path(path).name
        default=Path(path).parent/f"{stem} ({PurePosixPath(member).name} from {PurePosixPath(source_name).name}).zip"
        if QMessageBox.question(self,tr('Copy slot into another save'),f'Put {friendly_slot(source_name)} (with its staged changes) into {save_browser.slot_label(member)} of {Path(path).name}?\n\nA new ZIP is written; {Path(path).name} itself is not changed.')!=QMessageBox.StandardButton.Yes:return
        out,_=QFileDialog.getSaveFileName(self,tr('Save the new copy as'),str(default),'ZIP (*.zip)')
        if not out:return
        if Path(out).resolve()==Path(path).resolve():self.error('Choose a new file name; the original is never overwritten.');return
        def work():
            from research import export_package
            data=capture_source(path);dest=load(path,data)
            slot_tools.copy_into(source,dest[member])
            export_package(data,out,dest);return out
        self.run_job('Writing the new copy',work,lambda o:self.statusBar().showMessage(f'Wrote {o}: {save_browser.slot_label(member)} now holds {friendly_slot(source_name)}'))
    def pick_library_save(self,path,member):
        if member is None:self.pending_slot=None;self.open_with_picker(path);return   # v1.04: show the ZIP's files
        self.pending_slot=member;self.open_path(path,only={member})
    def open_path(self,p,only=None):
        '''Load a save. only (v1.04): the ZIP members to open; None opens every story save in it.'''
        if self.job:return
        if self.unexported() and QMessageBox.question(self,tr('Discard unexported edits?'),tr('Edits are kept in memory until you save or export them. Open another save and discard them?'))!=QMessageBox.StandardButton.Yes:return
        path=Path(p)
        def operation():
            data=capture_source(path)
            members=[]
            try:
                saves=load(path,data,members=members,only=only)
            except WrappedStoryError:
                return data,None,members
            return data,saves,members
        def complete(result):
            data,saves,members=result
            if saves is None:
                self.open_matching_decoded_zip(path,data)
                return
            self.open_only=set(only) if only else None
            self.set_source(path,data,saves,members);self.remember_recent(path);self.restore_last_page()
            if getattr(self,'_pending_recovery',False):self.finish_recovery()   # v1.33
            rest=sum(1 for _,k in members if k=='Story save (not opened)')
            self.statusBar().showMessage(tr('Save loaded into memory. Nothing is written until you save or export.')+(f' {rest} other save(s) in this ZIP were not opened; saving keeps them as they are.' if rest else ''))
        self.run_job('Loading and validating save',operation,complete)
    def open_matching_decoded_zip(self, source, data):
        from jsav import load_matching_decoded_zip
        if QMessageBox.question(self,tr('Find matching decoded ZIP'),
                'This input contains wrapped story data. Select a decoded ZIP containing the same original story data in its chives.dat files. '
                'Vice will open that decoded ZIP, including any edits it already contains. '
                'Later Save operations will target the decoded ZIP.')!=QMessageBox.StandardButton.Yes:
            return
        selected,_=QFileDialog.getOpenFileName(self,tr('Find matching decoded ZIP'),str(source.parent),'ZIP (*.zip)')
        if not selected:return
        def complete(result):
            decoded,saves,members=result
            self.set_source(selected,decoded,saves,members)
            self.statusBar().showMessage(tr('Opened matching decoded ZIP.'))
        self.run_job('Matching retained story wrappers',lambda:load_matching_decoded_zip(data,selected,source.name),complete)

    def set_source(self,path,data,saves,members=None):
        if hasattr(self,'nav_tree'):self.nav_tree.generation+=1
        """Adopt an opened save: original bytes and parsed snapshots stay in memory."""
        self.saves=saves;self.source=Path(path);self.source_bytes=bytes(data)
        self.import_members=members if members is not None else [(n,'Editable JSAV v3') for n in saves]
        self.wd_info={}
        self.source_is_zip=zipfile.is_zipfile(io.BytesIO(self.source_bytes));self.exported={};self.drafts.clear();self.histories.clear()
        from workspace import companion_preflight
        self.companion_status = companion_preflight(self.source_bytes, saves) if self.source_is_zip else {}
        self.fill_slot_box()
        self.settings.setValue('folder',str(self.source.parent))
        pending=getattr(self,'pending_slot',None);self.pending_slot=None   # v0.65: slot picked in the Saves panel
        if pending and pending not in self.saves:   # folders may key slots differently: match the last two path parts
            tail='/'.join(pending.replace('\\','/').split('/')[-2:]).lower()
            pending=next((k for k in self.saves if k.replace('\\','/').lower().endswith(tail)),None)
        if pending in self.saves:
            self.slots.blockSignals(True);self.slots.setCurrentIndex(list(self.saves).index(pending));self.slots.blockSignals(False)
        self.slot()
    def show_import_summary(self):
        if self.saves:
            self.show_report('\n'.join(f'{kind}\t{name}' + (
                f'\n  {self.companion_status[name]}' if name in self.companion_status else '')
                for name,kind in self.import_members))
            self.statusBar().showMessage(tr('Import summary'))
    def unexported(self):
        """Snapshots whose staged edits have not been exported since they last changed."""
        names=set()
        for n,s in self.saves.items():
            seen=self.exported.get(n)
            if s.edits and not (seen is not None and seen.keys()==s.edits.keys() and all(seen[h] is v for h,v in s.edits.items())):names.add(n)
        return sorted(names)
    def mark_exported(self,snapshot):
        for n,edits in snapshot.items():self.exported[n]=edits
    def save_source(self):
        if not self.saves or self.job:return
        try:self.require_staged(all_slots=True)
        except ValueError as exc:self.error(exc);return
        if not any(save.edits for save in self.saves.values()):return
        path=self.source
        if not path.is_file():
            self.error('Use Export when the opened source is a folder.');return
        scope = f'the whole decrypted ZIP ({len(self.saves)} save entries)' if self.source_is_zip else 'the opened save'
        message=(f'Save {scope} to {path.name} with all staged changes? A verified backup will be saved in Vice Backups. '
                 'Saving reloads the file and starts a new Undo history.')
        if QMessageBox.question(self,tr('Save to opened file'),message)!=QMessageBox.StandardButton.Yes:return
        from storage import save_in_place
        original,saves=self.source_bytes,dict(self.saves)
        selected=self.slots.currentText()
        def done(result):
            data,reloaded,members,backup=result
            self.set_source(path,data,reloaded,members)
            if selected in reloaded:self.slots.setCurrentIndex(list(reloaded).index(selected))
            self.statusBar().showMessage(f'Saved {scope} to {path.name}. Original backed up to {backup}')
        self.run_job('Saving to opened file',lambda:save_in_place(path,original,saves,getattr(self,'open_only',None)),done)

    def fill_up(self,kind=None):
        if not self.saves or self.job:return
        try:self.require_staged();steps=quick.plan(self.current(),kind,extended=self.extended_limits.isChecked())
        except Exception as e:self.error(e);return
        if not steps:QMessageBox.information(self,tr('Fill up'),tr('Everything is already at its known limit.'));return
        text='\n'.join(f'• {label}: {old:,} → {new:,}' for _,_,_,old,new,label in steps)
        if QMessageBox.question(self,tr('Fill up'),'Stage these changes? No new records are created.\n\n'+text)!=QMessageBox.StandardButton.Yes:return
        before=dict(self.current().edits)
        try:log=quick.apply(self.current(),steps,extended=self.extended_limits.isChecked());self.after_edit();self.statusBar().showMessage(f'Staged {len(log)} changes.')
        except Exception as e:self.error(e)
        self.record_change('Fill up',before)
    def quick_completion(self):
        if not self.saves or self.job:return
        from completion import complete_activity, report
        try:
            self.require_staged()
            challenge=next(row for row in report(self.current())['rows'] if row.key=='challenges')
        except (ValueError,KeyError,TypeError) as exc:self.error(exc);return
        message=('Mark all known collection entries and story achievement flags. '
                 + ('Stage the challenge requirement too. ' if challenge.editable else 'Leave the challenge requirement as stored. ')
                 + 'Other checklist requirements are separate. Continue?')
        if QMessageBox.question(self,tr('Completion boost'),message)!=QMessageBox.StandardButton.Yes:return
        def apply(save):
            names=[row[0] for _,_,rows in discoveries.catalogue(save) for row in rows if not row[2]]
            if names:discoveries.mark(save,names)
            if challenge.editable:complete_activity(save,'challenges')
            challenge_tools.complete_achievement_flags(save)
        self.edit_current('Completion boost',apply)
    def export_backup(self):
        if self.backup_action.isChecked() is not True:return None
        from storage import backup_snapshot
        location=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
        folder=Path(location)/'backups' if location else self.source.parent/'Vice Backups'
        data=self.source_bytes
        name=self.source.name
        if self.source_is_zip and not name.lower().endswith('.zip'):name+='.zip'
        return lambda:backup_snapshot(data,name,folder)
    def verify_reencryption_return(self):
        if self.job:
            return
        from workspace import verify_reencryption

        folder = str(self.source.parent) if self.source else ''
        original, _ = QFileDialog.getOpenFileName(
            self, tr('Select the exact ZIP sent for encryption'), folder, 'ZIP (*.zip)')
        if not original:
            return
        returned, _ = QFileDialog.getOpenFileName(
            self, tr('Select the ZIP from decrypting the encrypted return'), folder, 'ZIP (*.zip)')
        if not returned:
            return

        def done(names):
            rows = '\n'.join(f'{name} · story bytes, account ID and save directory match' for name in names)
            QMessageBox.information(
                self, tr('Re-encryption verified'), rows)

        self.run_job('Verifying re-encryption return', lambda: verify_reencryption(original, returned), done)

    def save_as(self):
        if self.source_is_zip:
            self.package()
        else:
            self.export(original_format=True)

    def export(self, *, original_format=False):
        if not self.saves or self.job:return
        try:self.require_staged()
        except Exception as exc:self.error(exc);return
        s = self.current()
        kind = {'asav': 'game-level ASAV', 'slayer1': 'SLAYER1 chives.dat'}.get(
            s.source_format, 'decrypted JSAV') if original_format else 'decrypted JSAV'
        title = f'Export {kind}'
        basename = Path(self.slots.currentText()).name
        suggestion = basename if original_format and s.source_format == 'asav' else 'edited_' + basename
        p,_=QFileDialog.getSaveFileName(self,title,str(self.source.parent/suggestion))
        if not p:return
        name=self.slots.currentText();snap={name:dict(s.edits)}
        backup=self.export_backup()
        def operation():
            if backup:backup()
            from validation import rebuild_loose_save
            data = rebuild_loose_save(s, Path(name).name) if original_format else validate_export(s)
            write_new_file(p, data)
            return p
        def done(path):self.mark_exported(snap);self.statusBar().showMessage(f'Exported {kind} to {path}')
        self.run_job('Validating and exporting save',operation,done)
    def export_slot_summary(self, members):
        lines = []
        for name in members:
            save = self.saves[name]
            slot = Path(name).name
            changes = ', '.join(LABELS.get(h, f'{h:08X}') for h in sorted(save.edits))
            lines.append(f'{slot} · {changes or "No staged edits"}')
            if name in self.companion_status:
                lines.append(f'  {self.companion_status[name]}')
        return '\n'.join(lines)

    def package(self,as_folder=False, *, native_asav=False):
        if not self.saves or self.job:return
        try:self.require_staged(all_slots=True)
        except Exception as exc:self.error(exc);return
        if not self.source_is_zip:return
        changed = [Path(name).name for name, save in self.saves.items() if save.edits]
        format_note = ('Story entries will be rebuilt in game-level ASAV format.'
                       if native_asav else 'Edited slots will also have their existing chives.dat synchronized.')
        scope = f'All {len(self.saves)} save entries and their companion files will be included. {format_note}'
        detail = self.export_slot_summary(self.saves)
        if QMessageBox.question(self, tr('Whole save export'),
                                scope + '\n\n' + detail + '\n\nContinue?') != QMessageBox.StandardButton.Yes:
            return
        filename = ('rebuilt_asav_save' if native_asav else 'edited_save' if changed else 'copy_of_save')
        if not as_folder:
            filename += '.zip'
        title = 'Name the new save folder' if as_folder else 'Export save ZIP'
        p,_=QFileDialog.getSaveFileName(self,title,str(self.source.parent/filename),'' if as_folder else 'ZIP (*.zip)')
        if not p:return
        data=self.source_bytes;saves=dict(self.saves);snap={n:dict(v.edits) for n,v in saves.items()}
        backup=self.export_backup()
        def operation():
            if backup:backup()
            writer=export_folder if as_folder else export_package
            writer(data,p,saves,native_asav=native_asav);return p
        def done(path):self.mark_exported(snap);self.statusBar().showMessage('Exported save to '+str(path))
        self.run_job('Validating and exporting save',operation,done)
    def export_autosave(self):
        '''v0.61: export the current slot's content as the autosave folder only (manual slots come back corrupt).'''
        if not self.saves or self.job:return
        try:self.require_staged(all_slots=True)
        except Exception as exc:self.error(exc);return
        if not self.source_is_zip:
            self.error(ValueError('Open the decrypted ZIP or save folder to export the autosave.'));return
        from workspace import autosave_copy
        member=self.slots.currentText()
        try:target,temp=autosave_copy(self.saves,member)
        except Exception as exc:self.error(exc);return
        what=('the autosave' if member==target else f'{Path(member).name} (with its edits), placed in the autosave')
        steps=('1. Re-encrypt this ZIP.\n2. Put it on the console (it replaces only the autosave).\n'
               '3. In GTA VI, load the autosave.\n4. Save to a manual slot from the game menu.')
        if QMessageBox.question(self,tr('Autosave for console'),
                f'Export {what} for the console?\n\nOnly the autosave folder is exported, so your manual save slots on '
                f'the console are not touched. Some externally rebuilt manual slots failed to load. This exports only the autosave.\n\n{steps}')!=QMessageBox.StandardButton.Yes:return
        p,_=QFileDialog.getSaveFileName(self,'Export autosave ZIP',str(self.source.parent/'sdimg_sce_sdmemory_for_console.zip'),'ZIP (*.zip)')
        if not p:return
        data=self.source_bytes;snap={member:dict(self.current().edits)}
        backup=self.export_backup()
        def operation():
            if backup:backup()
            return export_workspace(data,p,target,temp)
        def done(info):
            self.mark_exported(snap);self.statusBar().showMessage(f'Exported the autosave to {p}')
            QMessageBox.information(self,tr('Autosave for console'),tr('Exported. Next:')+'\n\n'+steps)
        self.run_job('Validating and exporting the autosave',operation,done)
    def export_slot(self, *, native_asav=False):
        if not self.saves or self.job:return
        try:self.require_staged()
        except Exception as exc:self.error(exc);return
        if not self.source_is_zip:
            self.error(ValueError('Open the decrypted ZIP or save folder to export a re-encryption workspace.'));return
        member=self.slots.currentText();s=self.current()
        try:folder=slot_folder(member)
        except ValueError as exc:self.error(exc);return
        inner = Path(member).name
        detail = self.export_slot_summary((member,))
        mode = 'with a locally rebuilt game-level ASAV' if native_asav else 'with its companion files'
        message = f'Export only {inner} {mode} for re-encryption?\n\n{detail}'
        if native_asav:
            message += ('\n\nVice rebuilds the game file locally. '
                        'Use a PS5 container tool that accepts a raw ASAV story file.')
        elif inner.lower() != 'memory.dat':
            message += ('\n\nWarning: manual slots rebuilt by re-encryption have come back corrupt (wrong file size). '
                        'Export > Autosave ZIP for console is the safe route.')
        if QMessageBox.question(self, tr('Export selected slot'), message) != QMessageBox.StandardButton.Yes:
            return
        suffix = '_rebuilt_asav.zip' if native_asav else ('_edited.zip' if s.edits else '_copy.zip')
        p,_=QFileDialog.getSaveFileName(self,'Export selected slot ZIP',str(self.source.parent/(folder+suffix)),'ZIP (*.zip)')
        if not p:return
        data=self.source_bytes;snap={member:dict(s.edits)}
        backup=self.export_backup()
        def operation():
            if backup:backup()
            return export_workspace(data,p,member,s,native_asav=native_asav)
        def done(info):self.mark_exported(snap);self.statusBar().showMessage(f"Exported {info['folder']} ({info['members']} files) to {p}")
        self.run_job('Validating and exporting slot workspace',operation,done)
    def export_all_slots(self, *, native_asav=False):
        if not self.saves or self.job:return
        try:self.require_staged(all_slots=True)
        except Exception as exc:self.error(exc);return
        if not self.source_is_zip:self.error(ValueError('Open the decrypted ZIP or save folder to export workspaces.'));return
        pending=set(self.unexported())
        edited={n:v for n,v in self.saves.items() if n in pending and v.edits}
        if not edited:self.error(ValueError('No snapshot has unexported staged changes.'));return
        folder=QFileDialog.getExistingDirectory(self,'Folder for re-encryption workspaces',str(self.source.parent))
        if not folder:return
        try:targets=workspace_targets(folder,edited)
        except ValueError as exc:self.error(exc);return
        data=self.source_bytes;snap={n:dict(v.edits) for n,v in edited.items()}
        backup=self.export_backup()
        def operation():
            completed={}
            try:
                if backup:backup()
                for name, info in export_workspaces(data,targets,edited,native_asav=native_asav):
                    completed[name]=info['folder']
            except Exception as exc:
                return completed,str(exc) or type(exc).__name__
            return completed,None
        def done(result):
            completed,error=result
            self.mark_exported({n:snap[n] for n in completed})
            if completed:self.statusBar().showMessage('Exported '+', '.join(completed.values())+' to '+folder)
            if error:self.error(error)
        self.run_job('Validating and exporting workspaces',operation,done)
    def closeEvent(self,event):
        if self.job:
            event.ignore();self.statusBar().showMessage(tr('Finish the current operation before closing.'));return
        pending=self.unexported()
        if pending:
            if QMessageBox.question(self,tr('Close editor?'),'Edits in '+', '.join(Path(n).name for n in pending)+' have not been exported. They are kept only in memory and will be lost. Close anyway?')!=QMessageBox.StandardButton.Yes:event.ignore();return
        event.accept();self.settings.setValue('geometry',self.saveGeometry())
        import recovery;recovery.clear(self.recovery_file())   # v1.33: a clean close keeps no crash copy
        if QApplication.platformName()!='offscreen':self.save_view_state()   # v1.28 (offscreen test runs leave your settings alone)
    def save_view_state(self):
        '''v1.28: remember focus mode and the page you were on for the next start.'''
        self.settings.setValue('focus_mode',bool(self.focus_mode));self.settings.setValue('last_page',int(self.nav.currentRow()))
    def restore_last_page(self):
        '''v1.28: after the first save of a run opens, go back to the page you were on last time.'''
        if getattr(self,'_page_restored',False):return
        self._page_restored=True
        try:page=int(self.settings.value('last_page',0) or 0)
        except (TypeError,ValueError):return
        if 0<page<len(self.pages) and self.pages[page] is not None:self.nav_pick(page,None)
    def recovery_file(self):
        '''v1.33: where staged edits are kept against a crash. Offscreen (test) runs use their own temp file.'''
        if QApplication.platformName()=='offscreen':
            import tempfile;return Path(tempfile.gettempdir())/f'vice_recovery_test_{os.getpid()}.zip'
        loc=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
        return Path(loc or user_data_dir())/'recovery.zip'
    def keep_recovery(self):
        '''Write the staged edits now (called 2 s after the last change). Only removes the file once this run wrote it,
        so opening another save does not throw away edits waiting to be put back.'''
        import recovery
        try:
            if self.saves and any(x.edits for x in self.saves.values()):
                recovery.write(self.recovery_file(),self.source,self.source_bytes,self.saves);self._rec_written=True
            elif getattr(self,'_rec_written',False):
                recovery.clear(self.recovery_file());self._rec_written=False
        except OSError as exc:self.statusBar().showMessage(f'Could not keep a crash copy of your edits: {exc}')
    def recover_edits(self):
        import recovery
        meta=recovery.read(self.recovery_file())
        if not meta:self.refresh_recent();return
        if not os.path.exists(meta['source']):self.statusBar().showMessage(f"The save the edits belong to is gone: {meta['source']}");return
        self._pending_recovery=True;self.open_path(meta['source'])
    def finish_recovery(self):
        import recovery
        self._pending_recovery=False
        try:names=recovery.apply(self.recovery_file(),self.source_bytes,self.saves)
        except ValueError as exc:self.statusBar().showMessage(str(exc));return
        for n in names:self.histories.setdefault(n,History()).record('Edits put back after a crash',{},self.saves[n].edits)
        self._rec_written=True;self.slot()
        self.statusBar().showMessage(f'Put back your unsaved edits in {len(names)} save(s). Undo removes them.')
    def discard_recovery(self):
        import recovery
        recovery.clear(self.recovery_file());self.refresh_recent();self.statusBar().showMessage(tr('Unsaved edits from last time thrown away.'))
    def update_state(self):
        if hasattr(self,'rec_timer'):self.rec_timer.start()   # v1.33
        if hasattr(self,'accent_action'):self.apply_theme()   # v0.35: character accent follows the open snapshot
        loaded=bool(self.saves) and self.slots.currentText() in self.saves
        try:
            from PyQt6 import sip
            self.buttons=[b for b in self.buttons if not sip.isdeleted(b)]   # v0.67: a closed dialog's buttons are gone
        except ImportError:pass
        for b in self.buttons:b.setEnabled(loaded)
        self.slots.setEnabled(loaded)
        self.zip_button.setEnabled(loaded and self.source_is_zip);self.jsav_action.setEnabled(loaded);self.export_button.setEnabled(loaded)
        self.folder_action.setEnabled(loaded and self.source_is_zip)
        self.welcome.setVisible(not loaded);self.dashboard.setVisible(loaded);self.overview_desc.setVisible(loaded)
        pending=self.unexported() if loaded else []
        self.save_button.setEnabled(loaded and self.source is not None and self.source.is_file()
                                    and any(s.edits for s in self.saves.values()))
        self.dirty_label.setVisible(loaded)
        self.refresh_hundred(loaded)   # v1.35
        if loaded:
            self.dirty_label.setObjectName('badge_dirty' if pending else 'badge_clean');self.dirty_label.setText(f'● Not exported: {", ".join(friendly_slot(n) for n in pending)}' if pending else '✓ No unexported changes');self.dirty_label.style().unpolish(self.dirty_label);self.dirty_label.style().polish(self.dirty_label)
        self.workspace_button.setEnabled(loaded and self.source_is_zip)
        self.native_asav_action.setEnabled(loaded and self.source_is_zip)
        self.native_zip_action.setEnabled(loaded and self.source_is_zip)
        self.native_batch_action.setEnabled(loaded and self.source_is_zip
                                            and any(self.saves[n].edits for n in pending))
        self.workspace_all_button.setEnabled(loaded and self.source_is_zip and any(self.saves[n].edits for n in pending))
        self.money_selected(self.money_table.currentRow() if loaded else -1);self.ammo_selected(self.ammo_table.currentRow() if loaded else -1)
        self.undo_button.setEnabled(loaded and bool(self.history().past) if loaded else False)
        self.redo_button.setEnabled(loaded and bool(self.history().future) if loaded else False)
        if loaded:
            h=self.history()
            self.undo_button.setToolTip('Undo: '+h.past[-1].label if h.past else 'Nothing to undo')
            self.redo_button.setToolTip('Redo: '+h.future[-1].label if h.future else 'Nothing to redo')
        if not loaded:return
        s=self.current()
        self.info.setText(self.info_text(s))
        companion = self.companion_status.get(self.slots.currentText(), '')
        self.info.setToolTip(companion)
        if 'misconfigured' in companion:
            self.info.setText(self.info.text() + '   ·   Companion misconfigured')
        try:character=active_character(s)
        except Exception:character='Unknown'
        for widget,value in zip(self.metrics,[character,len(s.entries),len(s.edits)]):widget.setText(str(value))
        try:
            accts=money.scan(s.block(BLOCK))
            cash=' • '.join(f"{'Checking' if a.kind=='checking' else 'Savings' if a.kind=='savings' else 'Wallet '+money.LIKELY_CHARACTER.get(a.character,str(a.character))+'?'} ${a.total:,}" for a in accts)
        except Exception:cash='Money: unavailable'
        played=statistics.time_played(s)
        if 0 in played:cash+='\nTime played (candidate): '+statistics.readable(139,played[0])+''.join(f" • {money.LIKELY_CHARACTER.get(c,c)}? {statistics.readable(139,played[c])}" for c in (1,2) if c in played)
        try:
            from world import saved_at
            when=saved_at(s);when=f"Saved {when.astimezone().strftime('%Y-%m-%d %H:%M')} (local time)" if when else ''
        except Exception:when=''
        self.summary.setText((f'{when}\n' if when else '')+f'{self.slots.currentText()}'+(' (game-level ASAV)' if s.source_format=='asav' else '')+f'\n{len(s.raw):,} bytes • {s.code} code / {s.script} script blocks\nSource: {self.source.name if self.source else "—"}\n{cash}')
        self.fill_dashboard(s,character,when)
    def info_text(self,s):
        where=f'{self.source.name}  ›  {friendly_slot(self.slots.currentText())}' if self.source else friendly_slot(self.slots.currentText())
        return f'{where}   ·   {len(s.edits)} staged' + (f'   ·   {len(self.saves)} snapshots in this file' if len(self.saves)>1 else '')
    def fill_dashboard(self,s,character,when):
        """Overview quick-edit cards. Every value is read again from the current (edited) snapshot."""
        def put(key,value,sub=''):
            v,sl=self.stats_cards[key];v.setText(value);sl.setText(sub)
        self.ov_title.setText(f"{friendly_slot(self.slots.currentText())}" + (f'  ·  {when}' if when else ''))
        for key in self.stats_cards:put(key,'—')
        self.quick_accounts={}
        try:
            for a in money.scan(s.block(BLOCK)):
                key={'checking':'Bank checking','savings':'Family savings'}.get(a.kind) or f"{money.LIKELY_CHARACTER.get(a.character,'?')} · cash"
                if key in self.stats_cards:
                    self.quick_accounts[key]=a;put(key,f'${a.total:,}',('read-only: changed by another tool' if a.nonstandard and not a.stacked else f'up to {money.limits(self.current(),a,self.extended_limits.isChecked())[1]:,} now')+(' · shared' if a.kind!='wallet' else ''))
        except Exception:pass
        for key,ws in self.quick_widgets.items():
            a=self.quick_accounts.get(key);ok=a is not None and (not a.nonstandard or a.stacked)
            for w_ in ws:w_.setEnabled(ok)
            ws[0].setToolTip('' if ok else 'Read-only: this account was changed by another tool' if a is not None else 'Not in this save')
        try:
            coin, reason = dacity_coin(s)
        except (KeyError, ValueError):
            coin, reason = None, 'Coin inventory unavailable'
        writable = coin is not None and BLOCK not in s.readonly
        put('DaCity Coin', f'{coin.quantity:,}' if coin else '—',
            'Existing coin stack' if writable else ('Read-only inventory' if coin else reason))
        self.coin_amount.setEnabled(writable);self.coin_apply.setEnabled(writable)
        put('Playing as',character or '?','who you load in as');self.char_box.blockSignals(True);self.char_box.setCurrentText(character if character in char_tools.CHARACTERS else 'Lucia');self.char_box.blockSignals(False)
        try:
            when_game=clock(s);put('In-game date',when_game.strftime('%d %b %Y  %H:%M'))
            if not self.quick_date.hasFocus():self.quick_date.setText(str(when_game))
        except Exception:pass
        try:
            rows=[r for _,rs in unlock_tools.catalogue(s) for r in rs]
            cheats=unlock_tools.cheat_rows(s)
            put('Unlocks',f"{sum(r[2]=='unlocked' for r in rows)} / {len(rows)}",
                f"{sum(r[2]=='unlocked' for r in cheats)} / {len(cheats)} cheats")
        except Exception:pass
        try:
            cat=discoveries.catalogue(s);put('Collections',f"{sum(x[2] for _,_,r in cat for x in r)} / {sum(len(r) for _,_,r in cat)}",'entries found')
        except Exception:pass
        try:
            rows=collectible_tools.rows(s)
            unresolved=sum(row[0] in collectible_tools.UNRESOLVED_SECONDARY and not row[3] for row in rows)
            put('Collectibles',f'{sum(row[3] for row in rows)} / {len(rows)}',
                f'{unresolved} unresolved tracker rows' if unresolved else 'entries found')
        except Exception:pass
        try:
            catalog=weapon_add.catalogue(s)
            owned=sum(sum(owners.values()) for _,_,_,owners in catalog)
            total=sum(len(owners) for _,_,_,owners in catalog)
            variants=[done for *_,kits in weapon_add.variants(s) for _,_,done in kits]
            put('Weapons & variants',f'{owned} / {total} weapons',f'{sum(variants)} / {len(variants)} variants for owned weapons')
        except (KeyError, TypeError, ValueError):pass
    def edit_current(self,label,fn):
        """Run one edit on the current snapshot with undo history; shows errors instead of raising."""
        if not self.saves or self.job:return False
        save=self.current();before=dict(save.edits)
        try:self.require_staged();fn(save)
        except Exception as e:
            save.edits=before;self.error(e);return False
        self.after_edit();self.record_change(label,before);return True
    def refresh_limit_controls(self,*_):
        self.update_state()
        self.refresh_character_condition()
        self.refresh_items()
        self.filter_inventory()

    def apply_dacity_coin(self):
        if not self.saves or self.job:
            return
        try:
            amount = parse_amount(self.coin_amount.text())
        except ValueError as e:
            self.error(e)
            return
        if self.edit_current('DaCity Coin', lambda save: set_dacity_coin(save, amount)):
            self.coin_amount.clear()
            self.statusBar().showMessage(f'DaCity Coin set to {amount:,}.')

    def quick_money(self,key,use_max=False):
        a=self.quick_accounts.get(key)
        if a is None:self.error(ValueError('This account is not in the save'));return
        big=a.kind=='checking'   # v0.76: checking grows in 1,500,000 rows up to the 32-bit max
        ext=self.extended_limits.isChecked()
        try:target=money.limits(self.current(),a,ext)[1] if use_max else parse_amount(self.quick_edits[key].text())
        except ValueError as e:self.error(e);return
        target,note=money.fit(self.current(),a,target,ext)   # v0.76: worked out from the rest of the save
        import evidence
        if self.edit_current(evidence.balance_label(a.kind,target),lambda s:money.set_balance(s,a.group,a.kind,target,False,True,big=big,extended=ext)):self.quick_edits[key].clear();self.statusBar().showMessage(f'{key}: set to ${target:,}'+(f' — {note}' if note else ''))
    def apply_character(self):
        name=self.char_box.currentText()
        if self.edit_current('Character',lambda s:char_tools.set_active(s,name)):self.statusBar().showMessage(f'You will load in as {name}')
    def quick_clock(self):
        try:when=datetime.fromisoformat(self.quick_date.text().strip())
        except ValueError:self.error(ValueError('Use the form 2019-08-15 10:03:14'));return
        if self.edit_current('World clock',lambda s:set_clock(s,when)):self.statusBar().showMessage(tr('In-game date and time set'))
    def max_unlocks(self):
        if not self.saves or self.job:return
        names=unlock_tools.bulk_names(self.current())   # v0.82: story-set entries and garages left out
        if not names:return
        if QMessageBox.question(self,tr('Unlock all'),f'Stage all {len(names)} missing mapped unlocks?')!=QMessageBox.StandardButton.Yes:return
        self.edit_current('Unlock all',lambda save:unlock_tools.set_unlocked(save,names))

    def unlock_activity_menus(self):
        """v0.82: arcade games, race series, race challenges and drone venue fees; story-set entries left out."""
        if not self.saves or self.job:return
        changed=[]
        if self.edit_current('Unlock activity menus',lambda s:changed.append(unlock_tools.unlock_activities(s))):
            self.refresh_unlocks();self.statusBar().showMessage(f'Activity menus: {changed[0]} unlocked.')
    def toggle_cheats_before_ending(self):
        """v0.94: turn the story-complete marker's unlocked bit on (or off again) so cheats work before the ending."""
        if not self.saves or self.job:return
        try:on=not unlock_tools.cheats_before_ending(self.current())
        except ValueError as e:self.error(str(e));return
        if self.edit_current('Cheats before the ending',lambda s:unlock_tools.set_cheats_before_ending(s,on)):
            self.statusBar().showMessage('Cheats usable before the ending: '+('on' if on else 'off'))
    def unlock_all_cheats(self):
        if not self.saves:return
        cheats=unlock_tools.cheat_rows(self.current())
        names_=[name for name,_,status in cheats if status!='unlocked']
        if not names_:
            QMessageBox.information(self,tr('Unlock all cheats'),f'All {len(cheats)} mapped cheat flags are already unlocked.')
            return
        message=(f'Stage {len(names_)} missing flags for {len(cheats)} mapped cheats? '
                 'The game may still require input combos or story progression.')
        if QMessageBox.question(self,tr('Unlock all cheats'),message)!=QMessageBox.StandardButton.Yes:return
        if self.edit_current('Unlock all cheats',lambda s:unlock_tools.set_unlocked(s,names_)):
            rows=unlock_tools.cheat_rows(self.current())
            done=sum(status=='unlocked' for _,_,status in rows)
            self.statusBar().showMessage(f'{done}/{len(rows)} mapped cheat flags unlocked')
    def goal_preview(self,key):
        '''v1.30: work out on a copy what a goal would change, then show it in the goal panel with Do it / Not now.'''
        if not self.saves or self.job:self.statusBar().showMessage(tr('Open a save first.'));return
        import goals
        _,title,desc,_steps=goals.goal(key);save=self.current()
        def done(result):
            self.goal_key=key;self.goal_title.setText(title);self.goal_sub.setText(tr('THIS WILL'))
            self.goal_list.setText(chr(10).join(f'•  {t}: {what}' for t,what in result)+chr(10)+chr(10)+desc+' '+tr('Undo takes it all back in one step.'))
            self.goal_panel.show();self.goal_apply.setEnabled(True);self.goal_apply.setFocus()
        self.run_job(f'Working out what {title.title()} would change',lambda:goals.preview(save,key),done)
    def goal_apply_now(self):
        import goals
        key=self.goal_key
        if not key or not self.saves:return
        out=[]
        if self.edit_current('Goal: '+goals.goal(key)[1].title(),lambda s:out.extend(goals.run(s,key))):
            self.goal_panel.hide();self.goal_key=None
            self.statusBar().showMessage(f"{goals.goal(key)[1].title()}: "+'; '.join(w for _,w in out))
    def complete_collections(self):
        if not self.saves:return
        names_=[x[0] for _,_,r in discoveries.catalogue(self.current()) for x in r if not x[2]]
        if not names_:QMessageBox.information(self,tr('Collections'),tr('Every collection is already complete.'));return
        self.edit_current('Complete collections',lambda s:discoveries.mark(s,names_))
    def save_names_path(self):
        saved=self.settings.value('save_names','')
        return str(saved) if saved else str(user_data_dir()/'Vice Names'/'save_names.json')
    def custom_slot_names(self):
        """{snapshot key: your name} for the opened save (v0.66)."""
        import save_names
        try:stored=save_names.read(self.save_names_path())
        except (OSError,ValueError) as exc:self.statusBar().showMessage(f'Save names not loaded: {exc}');return {}
        out={}
        for k,s in (self.saves or {}).items():
            n=stored.get(save_names.key(s,k,getattr(self,'source','')))
            if n:out[k]=n
        return out
    def fill_slot_box(self,keep=None):
        self.slots.blockSignals(True);self.slots.clear();self.slots.addItems(self.saves,self.custom_slot_names())
        if keep is not None:
            for i in range(len(self.saves)):
                if self.slots.itemData(i)==keep:self.slots.setCurrentIndex(i);break
        self.slots.blockSignals(False);self.sync_name_box()
        try:self.slots.lineEdit().setCursorPosition(0)   # show the start of a long 'Name — slot' label
        except Exception:pass
    def sync_name_box(self):
        """v0.66: show the current slot's name in the box next to the dropdown."""
        box=getattr(self,'name_box',None)
        if box is None:return
        slot=self.slots.currentText() if self.saves else None
        box.blockSignals(True);box.setText(self.custom_slot_names().get(slot,'') if slot in (self.saves or {}) else '');box.blockSignals(False)
        box.setEnabled(bool(self.saves))
    def name_box_edited(self,text=None):
        if not self.saves or self.job:return
        slot=self.slots.currentText()
        if slot not in self.saves:return
        name=' '.join(str(self.name_box.text() if text is None else text).split())
        if name==self.custom_slot_names().get(slot,''):return
        self.name_slot(name)
    def slot_text_edited(self,text=None):
        """v0.66: text typed into the slot dropdown becomes this slot's name ('Name — Manual save · SARC0003' or just
        'Name'); clearing the name part (leaving the slot label) removes it."""
        if not self.saves or self.job:return
        slot=self.slots.currentText()
        if slot not in self.saves:return
        keys=list(self.saves);base=slot_labels(keys)[keys.index(slot)]
        text=' '.join(str(self.slots.lineEdit().text() if text is None else text).split())
        if text.endswith(' — '+base):name=text[:-len(' — '+base)].strip()
        elif text==base or not text:name=''
        else:name=text
        if name==self.custom_slot_names().get(slot,''):
            self.fill_slot_box(keep=slot);return
        self.name_slot(name)
    def name_slot(self,name=None):
        """Name the current slot (v0.66). Empty removes the name. Written to the save names file only here."""
        if not self.saves or self.job:return
        import save_names
        slot=self.slots.currentText();save=self.saves.get(slot)
        if save is None:return
        path=self.save_names_path()
        try:names=save_names.read(path)
        except (OSError,ValueError) as exc:self.error(exc);return
        k=save_names.key(save,slot,getattr(self,'source',''))
        if name is None:
            name,ok=QInputDialog.getText(self,tr('Name this save'),tr('Your name for this slot (leave empty to remove it)'),text=names.get(k,''))
            if not ok:return
        try:new=save_names.rename(names,k,name);save_names.write(path,new,{k:(str(getattr(self,'source','')),slot)} if getattr(self,'source',None) else None)
        except (OSError,ValueError) as exc:self.error(exc);return
        self.fill_slot_box(keep=slot)
        if getattr(self,'slot_table',None) is not None:self.refresh_slots()
        if hasattr(self,'save_browser'):self.save_browser.refresh()
        self.statusBar().showMessage(f"Saved the name for this slot{(': ' + name) if name else ' (removed)'}.")
    def edit_stash(self,amount=None):
        """v0.66: set the safehouse stash cash (existing stash row only, 0-20,000)."""
        if not self.saves or self.job:return
        import stash
        try:rows=stash.stashes(self.current())
        except Exception as e:self.error(e);return
        if not rows:QMessageBox.information(self,tr('Safehouse stash'),tr('This slot has no cash in a safehouse stash. Put some cash in the stash in game first, then save.'));return
        if len(rows)>1:self.error('This slot has more than one stash cash row; not supported yet.');return
        r=rows[0]
        if amount is None:
            amount,ok=QInputDialog.getInt(self,tr('Safehouse stash'),f"Cash in the house safe (safehouse stash; now ${r['amount']:,}; up to ${r['limit']:,}):",r['limit'],0,r['limit'],1000)
            if not ok:return
        if self.edit_current('Safehouse stash',lambda s:stash.set_amount(s,amount)):
            self.statusBar().showMessage(f'Safehouse stash set to ${amount:,}.')
    def raw_editor_dialog(self, show=True):
        """v0.74 any value of any block; v0.75 labels, meanings and record tables (raw_edit.py)."""
        if not self.saves or self.job:return
        import raw_edit
        from PyQt6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLineEdit,QTabWidget,QWidget
        d=QDialog(self);d.setWindowTitle(tr('Raw save data editor'));d.resize(1100,680);lay=QVBoxLayout(d)
        top=QHBoxLayout();lay.addLayout(top)
        blk=QComboBox();blk.setEditable(True);blk.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        for h,lab in raw_edit.block_names(self.current()):blk.addItem(lab,h)
        top.addWidget(blk,2)
        tabs=QTabWidget();lay.addWidget(tabs,1)
        # Values tab
        w1=QWidget();l1=QVBoxLayout(w1);tabs.addTab(w1,tr('Values'))
        q=QLineEdit();q.setPlaceholderText(tr('Search field names, values or meanings…'));l1.addWidget(q)
        info=self.label('','hint');l1.addWidget(info)
        t=self.table(['Field','Value','Means','Type'],fast=True);l1.addWidget(t,1)
        r1=QHBoxLayout();l1.addLayout(r1);val=QLineEdit();r1.addWidget(val,1)
        # Tables tab
        w2=QWidget();l2=QVBoxLayout(w2);tabs.addTab(w2,tr('Tables'))
        l2.addWidget(self.label('Every list of records in this section as a table. Click a cell, type the new value, Set value. Ids show their meaning in brackets.','hint'))
        tsel=QComboBox();l2.addWidget(tsel)
        t2=self.table([''],fast=True);l2.addWidget(t2,1)
        r2=QHBoxLayout();l2.addLayout(r2);val2=QLineEdit();r2.addWidget(val2,1)
        st={'rows':[],'cells':[],'cell':None}
        kind=lambda v:'id' if isinstance(v,str) and v.startswith('0x') else type(v).__name__
        def load_rows(*_):
            h=blk.currentData()
            if h is None:return
            try:st['rows']=raw_edit.leaves(self.current(),h,q.text())
            except Exception as e:self.error(e);st['rows']=[]
            info.setText(f"{len(st['rows'])} value(s){' (first '+str(raw_edit.MAX_ROWS)+' shown; search to narrow)' if len(st['rows'])>=raw_edit.MAX_ROWS else ''}.")
            self.fill(t,[(raw_edit.path_text(p),str(v),raw_edit.meaning(v),kind(v)) for p,v in st['rows']])
        def load_tables(*_):
            h=blk.currentData();tsel.blockSignals(True);tsel.clear()
            try:
                for p,lab,n in raw_edit.tables(self.current(),h):tsel.addItem(f'{lab}  ({n} rows)',p)
            except Exception as e:self.error(e)
            tsel.blockSignals(False);load_table()
        def load_table(*_):
            h=blk.currentData();p=tsel.currentData();st['cells']=[]
            if h is None or p is None:self.fill(t2,[]);return
            try:cols,rows=raw_edit.table(self.current(),h,p)
            except Exception as e:self.error(e);return
            st['cells']=rows
            t2.rows_model.headers=['#']+[lab for _,lab in cols]
            cell=lambda c:'' if c is None else (str(c[1])+(f'  ({m})' if (m:=raw_edit.meaning(c[1])) else ''))
            self.fill(t2,[[str(i)]+[cell(c) for c in r] for i,r in enumerate(rows)])
        def picked(*_):
            i=t.currentRow()
            if 0<=i<len(st['rows']):val.setText(str(st['rows'][i][1]))
        def picked2(r,c,*_):
            st['cell']=None
            if 0<=r<len(st['cells']) and 1<=c<=len(st['cells'][r]) and st['cells'][r][c-1]:
                st['cell']=st['cells'][r][c-1];val2.setText(str(st['cell'][1]))
        def apply():
            i=t.currentRow()
            if not 0<=i<len(st['rows']):QMessageBox.information(d,tr('Raw save data editor'),tr('Select a value first.'));return
            p,_v=st['rows'][i];h=blk.currentData();text=val.text()
            if self.edit_current('Raw value',lambda s:raw_edit.set_value(s,h,p,text)):load_rows();t.selectRow(min(i,len(st['rows'])-1))
        def apply2():
            if not st['cell']:QMessageBox.information(d,tr('Raw save data editor'),tr('Select a cell first.'));return
            p=st['cell'][0];h=blk.currentData();text=val2.text();keep=(t2.currentIndex().row(),t2.currentIndex().column())
            if self.edit_current('Raw value',lambda s:raw_edit.set_value(s,h,p,text)):load_table();t2.setCurrentCell(*keep)
        r1.addWidget(self.button('Set value',apply));r2.addWidget(self.button('Set value',apply2))
        blk.currentIndexChanged.connect(lambda *_:(load_rows(),load_tables()));q.returnPressed.connect(load_rows);q.textChanged.connect(lambda s:load_rows() if len(s)!=1 else None)
        tsel.currentIndexChanged.connect(load_table)
        t.currentCellChanged.connect(picked);t2.currentCellChanged.connect(picked2);load_rows();load_tables()
        if show:d.exec()
        return d
    def phone_texts_dialog(self, show=True):
        """v0.70 list; v0.72 replace a message with another game message, or delete messages (phone_texts.py)."""
        if not self.saves or self.job:return
        import phone_texts
        from PyQt6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLineEdit,QAbstractItemView
        d=QDialog(self);d.setWindowTitle(tr('Phone texts'));d.resize(860,600);lay=QVBoxLayout(d)
        info=self.label('','hint');info.setWordWrap(True);lay.addWidget(info)
        q=QLineEdit();q.setPlaceholderText(tr('Search texts…'));lay.addWidget(q)
        t=self.table(['Slot','Message','Flags']);t.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);lay.addWidget(t,1)
        row=QHBoxLayout();lay.addLayout(row)
        pick=QComboBox();pick.setEditable(True);pick.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        for h,txt in sorted(phone_texts.choices().items(),key=lambda kv:kv[1].lower()):pick.addItem(txt[:120],h)
        row.addWidget(pick,1)
        st={'msgs':[],'rows':[]}
        def load_rows():
            try:st['msgs']=phone_texts.texts(self.current())
            except Exception as e:self.error(e);st['msgs']=[]
            st['rows']=[(str(m['slot']),m['text'] or f"Message {m['id']:08X}",f"{m['flags']:06X}") for m in st['msgs']]
            info.setText(f"{len(st['msgs'])} text messages in this slot, grouped by conversation. Replace swaps a message for another one the game uses (the save stores which message, not its words, so you can't type your own). Delete empties the slot.")
            self.fill(t,st['rows']);t.setColumnWidth(0,55);t.setColumnWidth(1,650);filt(q.text())
        def filt(s):
            for i,r in enumerate(st['rows']):t.setRowHidden(i,bool(s) and s.lower() not in r[1].lower())
        def selected():
            return sorted({ix.row() for ix in t.selectionModel().selectedRows()} or ({t.currentRow()} if t.currentRow()>=0 else set()))
        def replace():
            rs=selected()
            if len(rs)!=1:QMessageBox.information(d,tr('Phone texts'),tr('Select one message to replace.'));return
            m=st['msgs'][rs[0]];new=pick.currentData()
            if self.edit_current('Replace text message',lambda s:phone_texts.replace(s,m['slot'],new)):load_rows()
        def delete():
            rs=selected()
            if not rs:QMessageBox.information(d,tr('Phone texts'),tr('Select messages to delete.'));return
            slots=[st['msgs'][i]['slot'] for i in rs]
            if self.edit_current('Delete text messages',lambda s:phone_texts.delete(s,slots)):load_rows()
        row.addWidget(self.button('Replace with',replace));row.addWidget(self.button('Delete selected',delete))
        q.textChanged.connect(filt);load_rows()
        if show:d.exec()
        return d
    def bank_history_dialog(self, show=True):
        """v0.70: checking / savings history with relabel and trim (bank_history.py)."""
        if not self.saves or self.job:return
        import bank_history as bh
        from PyQt6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QComboBox,QTabBar
        d=QDialog(self);d.setWindowTitle(tr('Bank history'));d.resize(760,560);lay=QVBoxLayout(d)
        lay.addWidget(self.label('Your BuckMe statement (− = money out, + = money in). Add a new entry (pick its label below, then Add entry…), change an entry\'s label or amount, or keep only the newest entries (the game itself keeps 100). Changing an amount moves every later balance and your account by the same difference, so the statement still adds up.','hint'))
        tabs=QTabBar();tabs.addTab(tr('Checking'));tabs.addTab(tr('Savings'));lay.addWidget(tabs)
        t=self.table(['Entry','Label','Amount','Balance']);lay.addWidget(t,1)
        row=QHBoxLayout();lay.addLayout(row)
        pick=QComboBox();labels=sorted(bh.labels().items(),key=lambda kv:kv[1].lower())
        for h,txt in labels:pick.addItem(txt,h)
        row.addWidget(pick,1)
        state={'rows':[]}
        kind=lambda:('checking','savings')[tabs.currentIndex()]
        def load_rows():
            try:state['rows']=bh.history(self.current(),kind())
            except Exception as e:self.error(e);state['rows']=[]
            money_s=lambda v:('−' if v<0 else '+')+f'${abs(v):,}'
            self.fill(t,[(str(r['id']),r['label'],money_s(r['amount']) if isinstance(r['amount'],int) else '',f"${r['balance']:,}" if isinstance(r['balance'],int) else '') for r in state['rows']])
            t.setColumnWidth(1,330)
        def relabel():
            i=t.currentRow()
            if not 0<=i<len(state['rows']):QMessageBox.information(d,tr('Bank history'),tr('Select an entry first.'));return
            r=state['rows'][i];lid=pick.currentData()
            if self.edit_current('Bank history label',lambda s:bh.relabel(s,kind(),r['id'],lid)):load_rows()
        def trim():
            n,ok=QInputDialog.getInt(d,tr('Bank history'),tr('Keep how many of the newest entries?'),20,1,100,1)
            if ok and self.edit_current('Trim bank history',lambda s:bh.trim(s,kind(),n)):load_rows()
        def amount():   # v0.74
            i=t.currentRow()
            if not 0<=i<len(state['rows']):QMessageBox.information(d,tr('Bank history'),tr('Select an entry first.'));return
            r=state['rows'][i]
            if not isinstance(r['amount'],int):return
            v,ok=QInputDialog.getText(d,tr('Bank history'),tr('New amount (+ = money in, − = money out, e.g. 5000, -250, 20k):'),text=str(r['amount']))
            if not ok:return
            try:v=parse_amount(v.replace('+',''),'5000')
            except ValueError as e:self.error(e);return
            v,note=bh.fit_amount(self.current(),kind(),v,r['id'])   # v0.76
            if self.edit_current('Bank history amount',lambda s:bh.set_amount(s,kind(),r['id'],v)):load_rows();self.refresh_money();self.statusBar().showMessage(f'Amount set to {v:+,}'+(f' — {note}' if note else ''))
        def add():   # v0.76
            lid=pick.currentData()
            v,ok=QInputDialog.getText(d,tr('Bank history'),tr('Add a "%s" entry. Amount (+ = money in, − = money out, e.g. 5000, -250, 20k):')%pick.currentText())
            if not ok:return
            try:v=parse_amount(v.replace('+',''),'5000')
            except ValueError as e:self.error(e);return
            v,note=bh.fit_amount(self.current(),kind(),v)   # v0.76
            if not v:self.error(ValueError(note or 'Amount is $0'));return
            if self.edit_current('Bank history entry',lambda s:bh.add_entry(s,kind(),lid,v)):load_rows();t.selectRow(0);self.refresh_money();self.statusBar().showMessage(f'Entry added: {v:+,}'+(f' — {note}' if note else ''))
        row.addWidget(self.button('Add entry…',add));row.addWidget(self.button('Set label',relabel));row.addWidget(self.button('Change amount…',amount));row.addWidget(self.button('Keep newest…',trim))
        tabs.currentChanged.connect(lambda *_:load_rows());load_rows()
        if show:d.exec()
        return d
    def edit_safehouse_cash(self, which=None):
        """v0.72: one entry point for the house safe (F03AF3B9) and the rainy day fund (809F0363)."""
        if not self.saves or self.job:return
        import stash
        try:safe=stash.stashes(self.current());rainy=stash.rainy_fund(self.current())
        except Exception as e:self.error(e);return
        opts=[]
        if safe:opts.append((f"House safe (${safe[0]['amount']:,}, up to ${safe[0]['limit']:,})",self.edit_stash))
        if rainy:opts.append((f"Jason's rainy day fund (${rainy[0]['amount']:,})",self.edit_rainy_fund))
        if not opts:QMessageBox.information(self,tr('Safehouse cash'),tr('This slot has no cash in the house safe or the rainy day fund. Put some in either in game first, then save.'));return
        if which is None:
            if len(opts)==1:which=0
            else:
                pick,ok=QInputDialog.getItem(self,tr('Safehouse cash'),tr('Which one?'),[o[0] for o in opts],0,False)
                if not ok:return
                which=[o[0] for o in opts].index(pick)
        opts[which][1]()
    def edit_rainy_fund(self,amount=None):
        """v0.68: set Jason's rainy day fund (box 809F0363; existing cash row only)."""
        if not self.saves or self.job:return
        import stash
        try:rows=stash.rainy_fund(self.current())
        except Exception as e:self.error(e);return
        if not rows:QMessageBox.information(self,tr('Rainy day fund'),tr("This slot has no cash in Jason's rainy day fund. Put some in it in game first, then save."));return
        if len(rows)>1:self.error('This slot has more than one rainy day fund cash row; not supported yet.');return
        r=rows[0]
        if amount is None:
            amount,ok=QInputDialog.getInt(self,tr('Rainy day fund'),f"Jason's rainy day fund (now ${r['amount']:,}; up to ${r['limit']:,}):",r['amount'],0,r['limit'],1000)
            if not ok:return
        if self.edit_current('Rainy day fund',lambda s:stash.set_rainy_fund(s,amount)):
            self.statusBar().showMessage(f'Rainy day fund set to ${amount:,}.')
    def shooting_range_dialog(self):
        """v0.66: pick shooting-range courses to raise to gold (medal counters recounted)."""
        if not self.saves or self.job:return
        import shooting_range
        try:rows=shooting_range.courses(self.current())
        except Exception as e:self.error(e);return
        if not rows:QMessageBox.information(self,tr('Shooting ranges'),tr('This slot has no shooting-range courses.'));return
        dialog=QDialog(self);dialog.setWindowTitle(tr('Shooting ranges'));dialog.resize(620,560)
        layout=QVBoxLayout(dialog)
        layout.addWidget(self.label('Select courses to raise to gold (Ctrl/Shift for several). Each gets gold, its unlock and one completion; '
                                    'every medal counter is recounted from all 42 courses. Scores are not changed.'))
        options=QListWidget(dialog);options.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);layout.addWidget(options,1)
        for n,r in enumerate(rows):
            options.addItem(f"{r['label']}  ·  {r['medal_text']}");item=options.item(n)
            item.setData(Qt.ItemDataRole.UserRole,r['course'])
            if r['medal']>=shooting_range.GOLD:item.setFlags(item.flags()&~Qt.ItemFlag.ItemIsSelectable)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        self.gold_ranges([i.data(Qt.ItemDataRole.UserRole) for i in options.selectedItems()])
    def trophies_dialog(self):
        """v0.67: the 55 story trophies; set the save progress behind the selected ones (never PlayStation data)."""
        if not self.saves or self.job:return
        import trophies
        try:rows=trophies.status(self.current())
        except Exception as e:self.error(e);return
        from PyQt6.QtWidgets import QTabWidget
        dialog=QDialog(self);dialog.setWindowTitle(tr('Trophies'));dialog.resize(760,620)
        outer=QVBoxLayout(dialog);tabs=QTabWidget(dialog);outer.addWidget(tabs,1)
        page=QWidget();layout=QVBoxLayout(page);tabs.addTab(page,tr('Trophies'))
        layout.addWidget(self.label('Select trophies to set the save progress behind them (Ctrl/Shift for several). '
                                    'This changes only the save; PlayStation awards a trophy itself when the game next checks. '
                                    'Greyed trophies need playing; hover one to see why.'))
        options=QListWidget(dialog);options.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);layout.addWidget(options,1)
        # v0.67: the save's 54 achievement records (one per trophy but the Platinum), ticked = complete; edit freely
        apage=QWidget();al=QVBoxLayout(apage);tabs.addTab(apage,tr('Achievement records'))
        al.addWidget(self.label('Tick or untick records; completing one also clears its tracker, as the game does. '
                                'Which record belongs to which trophy is not known.'))
        records=QListWidget(apage);al.addWidget(records,1);ach=[]
        try:ach=[(key,done,detail) for group,key,done,detail in challenge_tools.trackers(self.current()) if group=='Achievements']
        except (ValueError,KeyError,TypeError):pass
        for n,(key,done,detail) in enumerate(ach):
            records.addItem(f'{key:08X}'+(f'  ·  {detail}' if detail else ''));it=records.item(n)
            it.setFlags(it.flags()|Qt.ItemFlag.ItemIsUserCheckable);it.setCheckState(Qt.CheckState.Checked if done else Qt.CheckState.Unchecked)
        arow=QHBoxLayout();al.addLayout(arow)
        arow.addWidget(self.button('Tick all',loaded=False,fn=lambda:[records.item(i).setCheckState(Qt.CheckState.Checked) for i in range(records.count())]))
        arow.addStretch(1)
        for n,(t,have,want,done) in enumerate(rows):
            state='done' if done else (f'{have:,}/{want:,}' if have is not None and want is not None else 'play it')
            options.addItem(f"{t.name}  ·  {t.grade}  ·  {t.need}  ·  {state}");item=options.item(n)
            item.setData(Qt.ItemDataRole.UserRole,t.key)
            if not t.how or done:
                item.setFlags(item.flags()&~Qt.ItemFlag.ItemIsSelectable)
                if not t.how:item.setToolTip(trophies.REASONS[t.reason])
        row=QHBoxLayout();layout.addLayout(row)
        row.addWidget(self.button('Select all settable',loaded=False,fn=lambda:[options.item(i).setSelected(True) for i in range(options.count())
                                                                  if options.item(i).flags()&Qt.ItemFlag.ItemIsSelectable]))
        row.addStretch(1)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);outer.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        flips={key:records.item(n).checkState()==Qt.CheckState.Checked for n,(key,done,_) in enumerate(ach)
               if (records.item(n).checkState()==Qt.CheckState.Checked)!=done}
        if flips and self.edit_current('Achievement records',lambda s:[challenge_tools.set_achievement_flag(s,k,v) for k,v in flips.items()]):
            self.statusBar().showMessage(f'{len(flips)} achievement record(s) changed.')
        self.set_trophies([i.data(Qt.ItemDataRole.UserRole) for i in options.selectedItems()])
    def set_trophies(self,keys):
        import trophies
        if not keys:return
        done=[]
        if self.edit_current('Trophy progress',lambda s:done.extend(trophies.apply(s,k) for k in keys)):
            self.refresh_completion();self.statusBar().showMessage(f'Trophies: {len(keys)} set. '+'; '.join(done)[:300])
    def discover_vehicles(self, choice=None):
        """v0.67 (experimental): add base-model vehicles to the compendium; page counters, totals and % follow."""
        if not self.saves or self.job:return
        import vehicle_compendium as vc
        try:st=vc.status(self.current())
        except Exception as e:self.error(e);return
        if not st['missing']:QMessageBox.information(self,tr('Discover vehicles'),tr('Every offered vehicle is already discovered.'));return
        options=['Enough for 100% (200 base models)',f"Every offered vehicle ({len(st['missing'])} more)"]
        if choice is None:
            pages='\n'.join(f'{c}: {n}/{t}' for c,n,t in st['pages'])
            choice,ok=QInputDialog.getItem(self,tr('Discover vehicles'),
                f"Base models discovered: {st['base']}. Vehicles are added as discovered, never driven.\n\n{pages}",options,0,False)
            if not ok:return
        target=200 if choice==options[0] else None
        added=[]
        if self.edit_current('Discover vehicles',lambda s:added.append(vc.discover(s,target))):
            self.refresh_completion();self.statusBar().showMessage(f'Vehicle compendium: {added[0]} vehicle(s) discovered.')
    def missed_events(self, confirm=True):
        """v0.67 (experimental): re-offer the 1010 x Grotti Collab by marking its post read (forum method)."""
        if not self.saves or self.job:return
        import missed_events as me
        st=me.status(self.current());label=me.EVENTS['grotti'][1]
        if st!='missed':
            QMessageBox.information(self,tr('Missed events'),f"{label}: "+('the post is not in this save yet (it appears in Chapter 3).' if st=='not yet' else 'already offered or done.'));return
        if self.edit_current('Missed event',lambda s:me.reoffer(s)):
            self.statusBar().showMessage(f'{label}: post marked read; check the phone in game.')
    def gold_ranges(self,courses):
        import shooting_range
        if not courses:return
        changed=[]
        if self.edit_current('Shooting range gold',lambda s:changed.append(shooting_range.gold(s,courses))):
            self.refresh_completion();self.statusBar().showMessage(f'Shooting ranges: {changed[0]} course(s) raised to gold.')
    def choose_catalog_entry(self,title,entries,default=None):
        dialog=QDialog(self)
        dialog.setWindowTitle(tr(title))
        dialog.resize(760,480)
        layout=QVBoxLayout(dialog)
        search=QLineEdit(dialog)
        search.setPlaceholderText(tr('Search name or ID…'))
        layout.addWidget(search)
        groups=QComboBox(dialog)
        groups.addItem(tr('All categories'),None)
        for group in sorted({group for _,_,group in entries if group},key=str.casefold):
            groups.addItem(tr(group),group)
        groups.setVisible(groups.count()>1)
        layout.addWidget(groups)
        options=QListWidget(dialog)
        layout.addWidget(options,1)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        submit=buttons.button(QDialogButtonBox.StandardButton.Ok)
        def populate():
            group=groups.currentData()
            terms=search.text().casefold().split()
            options.clear()
            for label,value,category in entries:
                if group is not None and group!=category:continue
                if not all(term in f'{label} {category or ""}'.casefold() for term in terms):continue
                options.addItem(label)
                item=options.item(options.count()-1)
                item.setData(Qt.ItemDataRole.UserRole,value)
                item.setToolTip(label)
                if value==default:options.setCurrentItem(item)
            if options.currentRow()<0 and options.count()==1:options.setCurrentRow(0)
        search.textChanged.connect(populate)
        groups.currentIndexChanged.connect(populate)
        options.currentItemChanged.connect(lambda item,_:submit.setEnabled(item is not None))
        def accept():
            if options.currentItem() is not None:dialog.accept()
        options.itemActivated.connect(accept)
        search.returnPressed.connect(accept)
        buttons.accepted.connect(accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        populate()
        submit.setEnabled(options.currentItem() is not None)
        search.setFocus()
        if dialog.exec()!=QDialog.DialogCode.Accepted:return None
        return options.currentItem().data(Qt.ItemDataRole.UserRole)

    def edit_vehicle_model_cell(self,row,column):
        if column!=0 or not 0<=row<len(self.vehicle_rows) or self.job:return
        vehicle=self.vehicle_rows[row]
        default=next((i for i,(model,_,_) in enumerate(self.swap_models)
                      if f'{model:08X}'==vehicle['model']),None)
        choice=self.choose_catalog_entry('Change vehicle model',self.swap_box.entries,default)
        if choice is not None:self.apply_vehicle_model(vehicle,choice)

    def apply_swap(self):
        i=self.vehicle_table.currentRow()
        if not 0<=i<len(self.vehicle_rows):self.error(ValueError('Pick a vehicle first'));return
        try:k=self.swap_box.picked('a model')   # v0.38 searchable dropdown: typed names work
        except ValueError as e:self.error(e);return
        self.apply_vehicle_model(self.vehicle_rows[i],k)

    def apply_vehicle_model(self,v,k):
        m,n,_=self.swap_models[k]
        if QMessageBox.question(self,tr('Change model'),f"Change {v['model_name'] or 'this vehicle'} into a {n}?. This changes the inventory model ID only. The saved preset, fitted parts and linked payload stay in place. Incompatible combinations may fail to spawn or crash the game." + (" This model is outside the road-vehicle classes; delivery is unverified." if vehicle_tools.is_special(m) else ""))!=QMessageBox.StandardButton.Yes:return
        if self.edit_current('Vehicle model',lambda s:vehicle_tools.swap_model(s,v['group'],v['uid'],m)):self.refresh_vehicles();self.statusBar().showMessage(f'Vehicle changed to {n}')
    def call_in_vehicle(self,choice=None,path=None,pick=None):
        """v1.48: a garage car keeps its name in the phone app but brings an aircraft or military vehicle when called."""
        i=self.vehicle_table.currentRow()
        if not self.saves or not 0<=i<len(self.vehicle_rows):self.error(ValueError('Pick a car parked in one of your garages first'));return
        v=self.vehicle_rows[i];file_label=tr('Another decrypted file…')
        donors=vehicle_tools.call_donors(self.saves)
        labels={f"{d['label']} · {friendly_slot(d['source'])}":d for d in donors}
        if choice is None:
            choice=ask_choose(self,tr('Call in with the phone'),tr('Add a car beside this one, in the same garage, that brings an aircraft or military vehicle when you call it with the phone (the app shows it under this car’s name). This car stays as it is. It needs a record the game wrote for that vehicle:'),list(labels)+[file_label])
            if choice is None:return
        if choice==file_label:
            if path is None:path,_=QFileDialog.getOpenFileName(self,tr('Save holding the vehicle'),str(self.source.parent if self.source else ''),tr('Decrypted saves (*.zip *.jsav);;All files (*)'))
            if not path:return
            try:labels={f"{d['label']} · {Path(path).name}":d for d in vehicle_tools.call_donors(load(path))}
            except (OSError,ValueError) as e:self.error(e);return
            if not labels:self.statusBar().showMessage(tr('No aircraft or military vehicle record in that file. Use a save where the game has one (one you flew or drove).'));return
            choice=pick or ask_choose(self,tr('Call in with the phone'),tr('Pick the vehicle:'),list(labels))
            if choice is None:return
        d=labels.get(choice)
        if d is None:
            self.statusBar().showMessage(tr('No aircraft or military vehicle record in this file. Pick Another decrypted file… with a save where the game has one.'));return
        msg=[]
        if self.edit_current('Call in: '+d['name'],lambda s:msg.append(vehicle_share.call_in(s,v['group'],v['uid'],d['raw']))):
            self.refresh_vehicles()
            self.statusBar().showMessage(msg[0]+'. '+tr("Call it with the phone outside in an open area, and don't open the garage door where it is parked (it can clip and explode).")+(' '+tr('A wheelchair called this way crashed a player’s game.') if d['model'] in vehicle_tools.WARN else ''))
    def missions_report(self):
        if not self.saves or self.job:return
        s=self.current();self.run_job('Reading mission tracker',lambda:chr(10).join(mission_tools.report(s)),self.show_report)
    def script_state_report(self):
        if not self.saves or self.job:
            return
        name = self.slots.currentText()
        others = [member for member in self.saves if member != name]
        reference = None
        heading = f'Selected slot {name}'
        if others:
            choices = ['Inventory only', *slot_labels(others)]
            choice, accepted = QInputDialog.getItem(
                self, tr('Saved script state'), tr('Reference slot'), choices, 0, False)
            if not accepted:
                return
            if choice != choices[0]:
                member = others[choices.index(choice) - 1]
                reference = self.saves[member]
                heading += f'\nReference slot {member}'
        save = self.current()
        self.run_job('Reading saved script state',
                     lambda: '\n'.join([heading, '', *mission_tools.script_state_report(save, reference)]),
                     self.show_report)
    def show_advanced(self,on):
        for w in self.advanced_widgets:w.setVisible(bool(on))
        self.apply_menu_layout()
        if on and self.isVisible() and menu_shell.active() and hasattr(self,'menu_tabs'):self.menu_tab('Advanced')   # v1.01: show what was just turned on
        for t,c in getattr(self,'id_columns',[]):
            if t is not getattr(self,'inv',None):t.setColumnHidden(c,not on)   # Inventory has its own technical-columns switch
        self.settings.setValue('advanced',bool(on))
        if not on and self.nav.currentRow() in (5,6,7,8):self.nav.setCurrentRow(0)
    def refresh_unlocks(self):
        keep={self.unlock_rows[ix.row()][0] for ix in self.unlock_table.selectionModel().selectedRows() if ix.row()<len(self.unlock_rows)} if getattr(self,'unlock_rows',None) else set()   # v1.20 keep picks
        self.unlock_rows=[]
        if not self.saves:self.fill(self.unlock_table,[]);self.filter_unlocks();return
        try:cat=unlock_tools.catalogue(self.current())
        except Exception as e:self.error(e);return
        self.unlock_rows=[(n,lab,st,c) for c,rows in cat for n,lab,st in rows]
        words={'unlocked':'✓ Unlocked','known':'Locked','absent':'Locked (not seen yet)'}
        self.fill(self.unlock_table,[(lab,c,words.get(st,st)) for n,lab,st,c in self.unlock_rows])
        if keep:
            from PyQt6.QtCore import QItemSelectionModel
            sm=self.unlock_table.selectionModel()
            for k,r in enumerate(self.unlock_rows):
                if r[0] in keep:sm.select(self.unlock_table.model().index(k,0),QItemSelectionModel.SelectionFlag.Select|QItemSelectionModel.SelectionFlag.Rows)
        cur=self.unlock_cat.currentText();self.unlock_cat.blockSignals(True);self.unlock_cat.clear();self.unlock_cat.addItems(['All categories']+[c for c,_ in cat]);self.unlock_cat.setCurrentText(cur or 'All categories');self.unlock_cat.blockSignals(False)
        self.filter_unlocks()
    def filter_unlocks(self,*_):
        q=self.unlock_filter.text().strip().lower();c=self.unlock_cat.currentText();n=0
        for i,(name,lab,st,cat) in enumerate(self.unlock_rows):
            show=(c in ('','All categories') or cat==c) and q in f'{name} {lab} {cat}'.lower();self.unlock_table.setRowHidden(i,not show);n+=show
        done=sum(r[2]=='unlocked' for r in self.unlock_rows);self.unlock_count.setText(f'{done} of {len(self.unlock_rows)} unlocked · {n} shown')
        self.unlock_big.setText(f'{done} / {len(self.unlock_rows)} UNLOCKED' if self.unlock_rows else '—');self.unlock_bar.setRange(0,max(1,len(self.unlock_rows)));self.unlock_bar.setValue(done);self.unlock_picked()   # v1.20
    def unlock_picked(self):
        '''v1.20: the panel shows the one picked unlock, or how many are picked.'''
        rows=sorted({ix.row() for ix in self.unlock_table.selectionModel().selectedRows() if not self.unlock_table.isRowHidden(ix.row())}) if self.unlock_rows else []
        rows=[r for r in rows if r<len(self.unlock_rows)]
        if len(rows)==1:
            n,lab,st,c=self.unlock_rows[rows[0]];self.unlock_title.setText(lab);self.unlock_sub.setText(str(c).upper())
            self.unlock_state.setText({'unlocked':tr('UNLOCKED'),'absent':tr('LOCKED · NOT SEEN YET')}.get(st,tr('LOCKED')));self.unlock_state.setProperty('found',st=='unlocked')
        elif rows:
            on=sum(self.unlock_rows[r][2]=='unlocked' for r in rows);self.unlock_title.setText(f'{len(rows)} SELECTED');self.unlock_sub.setText(', '.join(sorted({self.unlock_rows[r][3] for r in rows}))[:80].upper())
            self.unlock_state.setText(f'{on} UNLOCKED · {len(rows)-on} LOCKED');self.unlock_state.setProperty('found',on==len(rows))
        else:self.unlock_title.setText(tr('Pick one or more on the left'));self.unlock_sub.setText('')
        self.unlock_state.setVisible(bool(rows));self.unlock_state.style().unpolish(self.unlock_state);self.unlock_state.style().polish(self.unlock_state)
        self.unlock_do.setEnabled(bool(self.saves) and any(self.unlock_rows[r][2]!='unlocked' for r in rows));self.unlock_undo.setEnabled(bool(self.saves) and any(self.unlock_rows[r][2]=='unlocked' for r in rows))
    def apply_unlocks(self,unlock,shown=False):
        if shown:rows=[i for i in range(len(self.unlock_rows)) if not self.unlock_table.isRowHidden(i)]
        else:rows=sorted({ix.row() for ix in self.unlock_table.selectionModel().selectedRows()})
        names_=[self.unlock_rows[i][0] for i in rows if 0<=i<len(self.unlock_rows)]
        if shown and unlock:names_=[n for n in names_ if not unlock_tools.story_set(n)]   # v0.82: the story sets these
        if not names_:self.error(ValueError('Pick one or more unlocks first'));return
        if self.edit_current('Unlocks' if unlock else 'Locks',lambda s:unlock_tools.set_unlocked(s,names_,unlock)):self.refresh_unlocks();self.statusBar().showMessage(f"{'Unlocked' if unlock else 'Locked'} {len(names_)} entries")
    def refresh_collections(self):
        keep={self.coll_rows[ix.row()][0] for ix in self.coll_table.selectionModel().selectedRows() if ix.row()<len(self.coll_rows)} if getattr(self,'coll_rows',None) else set()   # v1.21 keep picks
        self.coll_rows=[]
        if not self.saves:return
        try:cat=discoveries.catalogue(self.current())
        except Exception as e:self.error(e);return
        self.coll_rows=[(n,t,lab,f) for c,lab,rows in cat for n,t,f in rows]
        self.fill(self.coll_table,[(t,lab,'✓ Found' if f else '—') for n,t,lab,f in self.coll_rows])
        cur=self.coll_cat.currentData();self.coll_cat.blockSignals(True);self.coll_cat.clear();self.add_choices(self.coll_cat,['All collections']+[lab for _,lab,_ in cat]);self.coll_cat.setCurrentIndex(max(0,self.coll_cat.findData(cur)));self.coll_cat.blockSignals(False)
        self.filter_collections()
        if keep:
            from PyQt6.QtCore import QItemSelectionModel
            sm=self.coll_table.selectionModel();sm.clearSelection()
            for k,r in enumerate(self.coll_rows):
                if r[0] in keep:sm.select(self.coll_table.model().index(k,0),QItemSelectionModel.SelectionFlag.Select|QItemSelectionModel.SelectionFlag.Rows)
        self.coll_picked()
    def coll_picked(self):
        '''v1.21: the panel shows the one picked entry, or how many are picked.'''
        rows=[r for r in sorted({ix.row() for ix in self.coll_table.selectionModel().selectedRows() if not self.coll_table.isRowHidden(ix.row())}) if r<len(self.coll_rows)]
        if len(rows)==1:
            n,t,lab,f=self.coll_rows[rows[0]];self.coll_title.setText(t);self.coll_sub.setText(str(lab).upper())
            self.coll_title.setProperty('size','s' if any(len(x)>18 for x in str(t).split()) else 'm')
            self.coll_state.setText(tr('FOUND') if f else tr('NOT FOUND YET'));self.coll_state.setProperty('found',bool(f))
        elif rows:
            on=sum(bool(self.coll_rows[r][3]) for r in rows);self.coll_title.setText(f'{len(rows)} SELECTED');self.coll_title.setProperty('size','m')
            self.coll_sub.setText(', '.join(sorted({self.coll_rows[r][2] for r in rows}))[:80].upper())
            self.coll_state.setText(f'{on} FOUND · {len(rows)-on} NOT FOUND');self.coll_state.setProperty('found',on==len(rows))
        else:self.coll_title.setText(tr('Pick one or more on the left'));self.coll_sub.setText('')
        for x in (self.coll_state,self.coll_title):x.style().unpolish(x);x.style().polish(x)
        self.coll_state.setVisible(bool(rows))
        self.coll_do.setEnabled(bool(self.saves) and any(not self.coll_rows[r][3] for r in rows))
    def filter_collections(self,*_):
        q=self.coll_filter.text().strip().lower();c=self.coll_cat.currentData();miss=self.coll_missing.isChecked();n=0
        for i,(name,t,lab,f) in enumerate(self.coll_rows):
            show=(c in ('','All collections') or lab==c) and (not self.coll_group or lab.startswith(self.coll_group)) and (not miss or not f) and q in f'{name} {t} {lab}'.lower();self.coll_table.setRowHidden(i,not show);n+=show
        done=sum(bool(r[3]) for r in self.coll_rows);self.coll_count.setText(f'{done} of {len(self.coll_rows)} found · {n} shown')
        self.coll_big.setText(f'{done:,} / {len(self.coll_rows):,} FOUND' if self.coll_rows else tr('OPEN A SAVE TO SEE YOUR COLLECTIONS'));self.coll_bar.setMaximum(max(1,len(self.coll_rows)));self.coll_bar.setValue(done)
        if hasattr(self,'coll_title'):self.coll_picked()
    def apply_collections(self,shown):
        if shown:rows=[i for i in range(len(self.coll_rows)) if not self.coll_table.isRowHidden(i)]
        else:rows=sorted({ix.row() for ix in self.coll_table.selectionModel().selectedRows()})
        names_=[self.coll_rows[i][0] for i in rows if 0<=i<len(self.coll_rows) and not self.coll_rows[i][3]]
        if not names_:self.error(ValueError('Pick entries that are not found yet'));return
        if self.edit_current('Collections',lambda s:discoveries.mark(s,names_)):self.refresh_collections();self.statusBar().showMessage(f'Marked {len(names_)} entries as found')
    def inv_selected(self,i,*_):
        r=self.inv_rows[i] if 0<=i<len(self.inv_rows) else None
        extended = self.extended_limits.isChecked()
        ok,why=quantity_editable(r,self.inv_containers,extended=extended) if r else (False,'Pick an item first')
        cap = (2**31-1 if extended else max_quantity(r)) if ok else None
        self.inv_apply.setEnabled(bool(self.saves) and ok);self.inv_qty.setPlaceholderText(f'Now {r.quantity:,}, up to {cap:,}' if ok else why)
        self.inv_show(i,r,ok,cap,why)
    def inv_show(self,i,r,ok,cap,why):
        '''v1.37: the Inventory panel: friendly name big, who and where, the amount big, codes as facts.'''
        if r is None:
            self.inv_sub.setText('');self.inv_title.setText(tr('Nothing picked'));self.inv_big.setText('');self.inv_facts.setText(tr('Pick something in the list to see it here.'));return
        cell=lambda c:(self.inv.item(i,c).text() if self.inv.item(i,c) else '')
        who,sec,code,name,slot=cell(0),cell(1),cell(5),cell(6),cell(7)
        self.inv_sub.setText(' · '.join(x for x in (who.upper(),sec.upper()) if x));self.inv_title.setText(name or code or tr('Unnamed record'))
        self.inv_big.setText(f'×{r.quantity:,}')
        import friendly;facts=[f'Kept in: {friendly.slot(slot)}' if slot else '',f'Code name: {code}' if code and code!=name else '',f'Record {cell(2)}' if cell(2) else '',
               (f'You can set 0 to {cap:,}.' if ok else why)]
        self.inv_facts.setText(chr(10).join(x for x in facts if x))
    def apply_inventory_qty(self):
        i=self.inv.currentRow()
        if not 0<=i<len(self.inv_rows):self.error(ValueError('Pick an item first'));return
        r=self.inv_rows[i]
        try:q=parse_amount(self.inv_qty.text(),'99')
        except ValueError as e:self.error(e);return
        key=(r.owner,r.section,r.uid)
        if self.edit_current('Item amount',lambda s:set_quantity(s,r,q,extended=self.extended_limits.isChecked())):
            self.inv_qty.clear();self.inventory()
            j=next((k for k,x in enumerate(self.inv_rows) if (x.owner,x.section,x.uid)==key),-1)   # v1.37: keep the pick
            if j>=0 and not self.inv.isRowHidden(j):self.inv.setCurrentCell(j,6)
            self.statusBar().showMessage(f'Amount set to {q}')
    def after_edit(self):
        self.nav_tree.invalidate()
        self.inv_slot=None;self.inv_rows=[];self.inv.setRowCount(0);self.inv_count.setText('Refresh inventory to view records');self.update_state();self.statusBar().showMessage(tr('Changes staged. Export a separate decrypted copy when ready.'))
    def refresh_money(self):
        self.account_rows=[]
        if self.saves:
            try:self.account_rows=money.scan(self.current().block(BLOCK))
            except Exception as e:self.statusBar().showMessage(str(e))
        rows=[]
        for account in self.account_rows:
            read_only=account.nonstandard and not account.stacked
            label=account.label + (' (read-only)' if read_only else '')
            rows.append((label,f'{account.total:,}','—' if read_only else f'{account.capacity:,}'))
        self.fill(self.money_table,rows)
        self.mark_editable_cells(self.money_table,1,
                                 [not a.nonstandard or a.stacked for a in self.account_rows])
        self.money_log.clear()
        self.money_selected(-1)
        self.build_money_cards()
    def build_money_cards(self):
        '''v0.65: one card per balance (and DaCity Coin): name, value, limit, amount box, Max, Set.'''
        while self.money_grid.count():
            w_=self.money_grid.takeAt(0).widget()
            if w_ is not None:w_.hide();w_.deleteLater()
        self.money_cards=[]
        names={'checking':'Bank checking','savings':'Family savings','wallet':'Cash'}
        cards=[]
        for i,a in enumerate(self.account_rows):
            ok=not (a.nonstandard and not a.stacked)
            who=(money.LIKELY_CHARACTER.get(a.character) or f'Character {a.character}') if a.kind=='wallet' else 'Shared'
            limit=f'limit {self._money_max(a):,}' if ok else 'read-only (unfamiliar layout)'
            cards.append((f"{who} · {names.get(a.kind,a.kind)}",a.total,limit,ok,('account',i)))
        coin=None
        if self.saves:
            try:coin,_=dacity_coin(self.current())
            except (KeyError,ValueError):coin=None
        cards.append(('DaCity Coin',coin.quantity if coin else None,'existing coin stack' if coin else 'no coin stack in this save',coin is not None and BLOCK not in self.current().readonly,('coin',)))
        cols=self.money_columns();self.money_cols_now=cols
        for n,(title,value,limit,ok,key) in enumerate(cards):
            card=QFrame();card.setObjectName('stat');cl=QVBoxLayout(card);cl.setContentsMargins(16,12,16,12);cl.setSpacing(4)
            cl.addWidget(self.label(title.upper(),'section'))
            big=self.label('—' if value is None else (f'${value:,}' if key[0]=='account' else f'{value:,}'),'metric');big.setObjectName('moneybig');cl.addWidget(big)   # v1.17 bigger
            cap=self._money_max(self.account_rows[key[1]]) if key[0]=='account' and ok else None
            if cap:   # v1.17: how full it is
                from PyQt6.QtWidgets import QProgressBar
                bar=QProgressBar();bar.setObjectName('bigbar');bar.setTextVisible(False);bar.setFixedHeight(8);bar.setRange(0,1000);bar.setValue(min(1000,int(1000*(value or 0)/cap)));cl.addWidget(bar)
            cl.addWidget(self.label(limit,'muted'))
            row=QHBoxLayout();edit=QLineEdit();edit.setPlaceholderText(tr('New amount'));row.addWidget(edit,1)
            quick=QHBoxLayout();quick.setSpacing(6)
            for step,txt in ((1000,'+1K'),(10000,'+10K'),(100000,'+100K')):   # v1.17: fills the box only; Set writes
                q=QPushButton(txt);q.setObjectName('quickadd');q.setEnabled(bool(ok));quick.addWidget(q)
                q.clicked.connect(lambda _=False,e=edit,v=value,s_=step,c_=cap:e.setText(str(min((int(e.text().replace(',','') or 0) if e.text().replace(',','').isdigit() else (v or 0))+s_,c_ or 2**31-1))))
            quick.addStretch(1);cl.addLayout(quick)
            mx=QPushButton(tr('Max'));st=QPushButton(tr('Set'));st.setObjectName('primary');row.addWidget(mx);row.addWidget(st);cl.addLayout(row)
            for w_ in (edit,mx,st):w_.setEnabled(bool(ok))
            mx.clicked.connect(lambda _=False,k=key,e=edit:self.money_card_max(k,e))
            st.clicked.connect(lambda _=False,k=key,e=edit:self.money_card_set(k,e));edit.returnPressed.connect(lambda k=key,e=edit:self.money_card_set(k,e))
            self.money_grid.addWidget(card,n//cols,n%cols);self.money_cards.append((key,edit,big))
    def money_card_max(self,key,edit):
        if key[0]=='account':
            self.money_table.setCurrentCell(key[1],0);edit.setText(str(self._money_max(self.account_rows[key[1]])))
        else:edit.setText(str(2**31-1 if self.extended_limits.isChecked() else 99999))
    def money_card_set(self,key,edit):
        text=edit.text().replace(',','').replace('_','').replace('$','').strip()
        if not text:return
        if key[0]=='account':
            self.money_table.setCurrentCell(key[1],0);self.money_value.setText(text);self.apply_money()
        else:
            self.coin_amount.setText(text);self.apply_dacity_coin();self.refresh_money()

    def money_selected(self,i,*_,preserve_input=False):
        valid=bool(self.saves) and 0<=i<len(self.account_rows)
        account=self.account_rows[i] if valid else None
        editable=valid and not (account.nonstandard and not account.stacked)
        self.money_reset.setEnabled(bool(valid and account.kind=='checking' and account.total))
        for widget in (self.money_apply,self.money_value,self.money_max):
            widget.setEnabled(editable)
        if not preserve_input:
            self.money_value.setText(str(account.total) if valid else '')
        if not valid:
            self.money_details.setText('Select an account to see its limits.')
            return
        if not editable:
            self.money_details.setText('This balance uses an unfamiliar layout.' +
                                       (' Reset checking to 0 to recover it.' if account.kind=='checking' else ''))
            return
        details=[f'Allowed range: {account.minimum():,} to {self._money_max(account):,}']
        if account.kind=='checking' and account.total:details.append('Use Reset checking to set the balance to 0.')
        if account.kind!='wallet':
            boxes=[f'{box.quantity:,}/{box.capacity:,}' if box.capacity is not None else f'{box.quantity:,}/?'
                   for box in account.boxes if box.money_row is not None]
            if boxes:
                details.append('Capacity boxes: '+', '.join(boxes))
            expanded=account.maximum(True)
            if expanded>account.capacity:
                details.append(f'With extra boxes: {expanded:,}')
        self.money_details.setText('\n'.join(details))
    def edit_balance_cell(self,item):
        if not self.saves or self.job or item.column()!=1:return
        account=self.account_rows[item.row()]
        if account.nonstandard and not account.stacked:return
        row,raw=item.row(),item.text()
        if self.money_table.currentRow()!=row:self.money_table.setCurrentCell(row,0)
        self.money_value.setText(raw)
        self.apply_money()
        actual=money.find(self.current().block(BLOCK),account.group,account.kind).total
        if actual==account.total:
            self.refresh_money()

    def reset_checking(self):
        index=self.money_table.currentRow()
        if not self.saves or self.job or not 0<=index<len(self.account_rows):return
        account=self.account_rows[index]
        if account.kind!='checking' or not account.total:return
        if QMessageBox.question(self,tr('Reset checking'),f'Reset the checking balance of ${account.total:,} to 0 in this snapshot?')!=QMessageBox.StandardButton.Yes:
            return
        if self.edit_current('Reset checking',lambda save:money.set_balance(
                save,account.group,account.kind,0,sync=self.money_sync.isChecked())):
            self.refresh_money()
            self.money_table.setCurrentCell(index,0)

    def fill_money_max(self):
        i=self.money_table.currentRow()
        if 0<=i<len(self.account_rows):self.money_value.setText(str(self._money_max(self.account_rows[i])))
    def apply_money(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._apply_money()
        self.record_change('Balance',before)
    def _money_big(self,a):return a.kind=='checking'   # v0.76: checking grows in 1,500,000 rows (no checkbox)
    def _money_max(self,a):return money.limits(self.current(),a,self.extended_limits.isChecked())[1]
    def _apply_money(self):
        i=self.money_table.currentRow()
        if not 0<=i<len(self.account_rows):return
        try:
            self.require_staged(all_slots=self.money_all.isChecked());a=self.account_rows[i]
            target,note=money.fit(self.current(),a,parse_amount(self.money_value.text()),self.extended_limits.isChecked())   # v0.76
            log=([note[0].upper()+note[1:]+'.'] if note else [])+money.set_balance(self.current(),a.group,a.kind,target,False,self.money_sync.isChecked(),self._money_big(a),extended=self.extended_limits.isChecked())
            if self.money_all.isChecked():
                for name,other in self.saves.items():
                    if other is self.current():continue
                    before=dict(other.edits)
                    try:
                        oa=next(x for x in money.scan(other.block(money.BLOCK)) if (x.group,x.kind)==(a.group,a.kind))
                        extra=money.set_balance(other,a.group,a.kind,money.fit(other,oa,target,self.extended_limits.isChecked())[0],False,self.money_sync.isChecked(),self._money_big(a),extended=self.extended_limits.isChecked())
                        self.histories.setdefault(name,History()).record('Balance (all snapshots)',before,other.edits)
                        log.append(f'{Path(name).name}: '+extra[0])
                    except Exception as exc:log.append(f'{Path(name).name}: skipped ({exc})')
            self.after_edit();self.refresh_money()
            selected=next((i for i,account in enumerate(self.account_rows)
                           if (account.group,account.kind)==(a.group,a.kind)),-1)
            if selected>=0:self.money_table.setCurrentCell(selected,0)
            self.money_log.setText('\n'.join(log))
        except Exception as e:self.error(e)
    def refresh_weapons(self,keep=None):
        self.weapon_rows=[]
        if self.saves:
            try:self.weapon_rows=weapon_tools.loadouts(self.current())
            except Exception as e:self.statusBar().showMessage(str(e))
        self.variant_rows={(g,u):ks for g,_,u,_,_,ks in (weapon_add.variants(self.current()) if self.saves else [])}
        vtxt=lambda w:(lambda ks:f"{sum(k[2] for k in ks)}/{len(ks)}" if ks else '—')(self.variant_rows.get((w['group'],w['uid'])))
        self.fill(self.weapon_table,[(w['character'],w['weapon_name'],len(w['parts']),sum(1 for p in w['parts'] if p['options']),vtxt(w)) for w in self.weapon_rows])
        self.variant_all.setEnabled(bool(self.saves) and any(not k[2] for ks in self.variant_rows.values() for k in ks))
        self.refresh_add_weapons()
        k=next((i for i,w in enumerate(self.weapon_rows) if (w['group'],w['uid'])==keep),-1) if keep else -1
        if k>=0:self.weapon_table.selectRow(k)
        self.weapon_selected(k)
    def max_weapon_inventory(self):
        if not self.saves or self.job:return
        if QMessageBox.question(self,tr('Max weapons and variants'),
                'Add all supported weapons to both available characters and unlock their named variants?')!=QMessageBox.StandardButton.Yes:return
        result=[]
        def apply(save):
            ids=[ident for ident,_,_,owners in weapon_add.catalogue(save) if not all(owners.values())]
            result.append(weapon_add.add(save,ids) if ids else 0)
            result.append(weapon_add.unlock_variants(save))
            result.append(weapon_add.sync_shared_unlocks(save))
        if self.edit_current('Max weapons and variants',apply):
            self.refresh_weapons()
            self.statusBar().showMessage(f'Added {result[0]} weapons · unlocked {result[1]} variants · enabled {result[2]} shared flags')

    def refresh_add_weapons(self):
        self.add_weapon_rows=weapon_add.catalogue(self.current()) if self.saves else []
        self.add_weapon_box.set_entries([(f"{n}  ·  {k}"+('  (owned by both)' if own and all(own.values()) else '  (owned by '+', '.join(c for c,v in own.items() if v)+')' if any(own.values()) else ''),j,k) for j,(_,n,k,own) in enumerate(self.add_weapon_rows)])
        ok=bool(self.saves and self.add_weapon_rows);self.add_weapon_button.setEnabled(ok);self.add_all_button.setEnabled(ok)
    def add_weapons(self,everything):
        if not self.saves or self.job:return
        who=self.add_weapon_who.currentData();chars=dict((n,g) for g,n in weapon_add.characters(self.current()))
        groups_=None if who.startswith('Both') else [chars[who]] if who in chars else []
        if groups_==[]:self.error(ValueError(f'{who} not found in this save'));return
        if everything:ids=[w for w,_,_,own in self.add_weapon_rows if not all(own.get(c,False) for c in ([who] if groups_ else own))];label=f'{len(ids)} missing weapons'
        else:
            try:k=self.add_weapon_box.picked('a weapon')
            except ValueError as e:self.error(e);return
            ids=[self.add_weapon_rows[k][0]];label=self.add_weapon_rows[k][1]
        if not ids:QMessageBox.information(self,tr('Add weapons'),tr('Nothing to add: already owned.'));return
        n=[0]
        def go(s):n[0]=weapon_add.add(s,ids,groups_)
        if self.edit_current('Add weapons',go):self.refresh_weapons();self.statusBar().showMessage(f'Added {n[0]} weapon(s)' if n[0] else 'Nothing added: already owned')
    def weapon_look(self,choice=None):
        """v0.99: swap a gun's camo or finish for one the game has shown on that gun (weapon_looks.py).
        choice=(index into looks, option index) skips the dialogs (tests)."""
        if not self.saves or self.job:return
        import weapon_looks as wl
        rows=wl.looks(self.current())
        if not rows:self.statusBar().showMessage('No gun in this save has another camo or finish the game has shown');return
        if choice is None:
            labels=[f"{('Lucia','Jason')[r[0]] if r[0]<2 else 'Group '+str(r[0])} · {wl.label(r[2])} · {wl.KIND[r[3]]}: {wl.label(r[4])}" for r in rows]
            pick,ok=QInputDialog.getItem(self,tr('Camo & finish'),tr('Gun:'),labels,0,False)
            if not ok:return
            r=rows[labels.index(pick)];opts=[o for o in r[5] if o!=r[4]]
            if not opts:self.statusBar().showMessage('No other option for that gun');return
            names_=[wl.label(o) for o in opts]
            new,ok=QInputDialog.getItem(self,tr('Camo & finish'),tr(f'{wl.KIND[r[3]]}:'),names_,0,False)
            if not ok:return
            item=opts[names_.index(new)]
        else:
            r=rows[choice[0]];item=[o for o in r[5] if o!=r[4]][choice[1]]
        if self.edit_current(f'{wl.KIND[r[3]]}: {wl.label(item)}',lambda s:wl.set_look(s,r[0],r[1],item)):
            self.statusBar().showMessage(f'{wl.label(r[2])}: {wl.KIND[r[3]].lower()} set to {wl.label(item)}')
    def unlock_variants(self,everything):
        if not self.saves or self.job:return
        if everything:targets=None;label='every named variant of every weapon both characters own'
        else:
            w=self.weapon_index
            if not 0<=w<len(self.weapon_rows):self.error(ValueError('Pick a weapon first'));return
            targets=[(self.weapon_rows[w]['group'],self.weapon_rows[w]['uid'])];label=f"every named variant of {self.weapon_rows[w]['character']}'s {self.weapon_rows[w]['weapon_name']}"
        n=[0];keep=(self.weapon_rows[self.weapon_index]['group'],self.weapon_rows[self.weapon_index]['uid']) if 0<=self.weapon_index<len(self.weapon_rows) else None
        def go(s):n[0]=weapon_add.unlock_variants(s,targets)
        if self.edit_current('Unlock variants',go):self.refresh_weapons(keep);self.statusBar().showMessage(f'Unlocked {n[0]} variant(s)')
    def weapon_selected(self,i,*_):
        self.weapon_index=i if 0<=i<len(self.weapon_rows) else -1;parts=self.weapon_rows[i]['parts'] if self.weapon_index>=0 else []
        ks=self.variant_rows.get((self.weapon_rows[i]['group'],self.weapon_rows[i]['uid'])) if self.weapon_index>=0 else None
        self.variant_label.setText(', '.join(n+(' ✓' if h else '') for _,n,h in ks) if ks else ('This weapon has no named variants' if self.weapon_index>=0 else 'Pick a weapon to see its named variants'))
        self.variant_one.setEnabled(bool(ks) and any(not h for _,_,h in ks))
        self.fill(self.part_table,[(p['label'],p['name'],p['note'] or (len(p['options']) if p['options'] else 'none')) for p in parts]);self.part_selected(-1)
        if hasattr(self,'weapon_title'):   # v1.12 weapon panel
            ok=self.weapon_index>=0;r=self.weapon_rows[i] if ok else None
            self.weapon_title.setText(r['weapon_name'] if ok else tr('Pick a weapon on the left'))
            vt=(f"   ·   VARIANTS {sum(k[2] for k in ks)}/{len(ks)}" if ks else '')
            self.weapon_sub.setText(f"{str(r['character']).upper()}   ·   {len(parts)} PARTS   ·   {sum(1 for p in parts if p['options'])} CHANGEABLE{vt}" if ok else '')
    def part_selected(self,i,*_):
        w=self.weapon_index;parts=self.weapon_rows[w]['parts'] if 0<=w<len(self.weapon_rows) else []
        self.part_options=parts[i]['options'] if 0<=i<len(parts) else []
        self.part_box.set_entries([(f'{n}  ·  0x{h:08X}',k,None) for k,(h,n) in enumerate(self.part_options)],keep=False);ok=bool(self.saves and self.part_options)
        self.part_box.setEnabled(ok);self.part_apply.setEnabled(ok)
    def apply_part(self):
        w=self.weapon_index;i=self.part_table.currentRow()
        try:k=self.part_box.picked('a replacement part') if self.part_options else -1
        except ValueError as e:self.error(e);return
        if not 0<=w<len(self.weapon_rows) or not 0<=i<len(self.weapon_rows[w]['parts']):self.error(ValueError('Pick a weapon and a part first'));return
        if not 0<=k<len(self.part_options):self.error(ValueError('Pick a replacement part from the list'));return
        wp=self.weapon_rows[w];p=wp['parts'][i];new,n=self.part_options[k]
        if self.edit_current('Weapon part',lambda s:weapon_tools.set_part(s,wp['group'],p['uid'],new)):self.refresh_weapons((wp['group'],wp['uid']));self.statusBar().showMessage(f"{wp['weapon_name']}: {p['label'].lower()} changed to {n}")
    def refresh_mods(self):
        vehicle=self.vehicle_rows[self.vehicle_index] if 0<=self.vehicle_index<len(self.vehicle_rows) else None
        self.mod_rows=[]
        self.missing_mods=[]
        if vehicle and self.saves:
            try:
                self.mod_rows=mod_tools.mods(self.current(),vehicle['group'],vehicle['uid'])
                self.missing_mods=mod_tools.missing_mods(self.current(),vehicle['group'],vehicle['uid'])
            except Exception as e:
                self.statusBar().showMessage(str(e))
        self.mod_add.setEnabled(bool(self.missing_mods))
        self.mod_add.setToolTip(tr('Choose parts to fit in verified empty slots.') if self.missing_mods else
                                tr('No compatible empty slots were identified on the selected vehicle.'))
        self.fill(self.mod_table,[(m['type'],m['name'],m['note'] or
                                  (len(m['options']) if m['options'] else tr('No alternatives')))
                                 for m in self.mod_rows])
        if not vehicle or not self.saves:
            return
        snapshot=self.current()
        for row, mod in enumerate(self.mod_rows):
            if not mod['options']:
                continue
            picker=SearchCombo(tr('Search part name or hash…'),exact_parts=True)
            picker.set_entries([(f'{name}  ·  0x{part:08X}',part,None)
                                for part,name in [(mod['item'],mod['name']), *mod['options']]])
            self.mod_table.setRowHeight(row,max(42,picker.sizeHint().height()+6))
            self.mod_table.item(row,1).setText('')
            self.mod_table.setCellWidget(row,1,picker)
            def commit(*_args, box=picker, choice=mod):
                self.pick_fitted_mod(box,vehicle,choice,snapshot)
            picker.activated.connect(commit)
            picker.completer().activated.connect(commit)
            picker.lineEdit().returnPressed.connect(commit)

    def pick_fitted_mod(self,picker,vehicle,mod,snapshot):
        if not self.saves or self.current() is not snapshot:
            return
        try:
            part=picker.picked(tr('a part'))
        except ValueError as e:
            self.statusBar().showMessage(str(e))
            return
        if part is None or part==mod['item']:
            return
        if self.apply_fitted_mod(vehicle,mod,part):
            # Qt may emit activated and returnPressed for a single completer choice.
            mod['item']=part
        QTimer.singleShot(0,self.refresh_mods)

    def apply_fitted_mod(self,vehicle,mod,part):
        if self.edit_current('Vehicle modification',
                             lambda save:mod_tools.set_mod(save,vehicle['group'],vehicle['uid'],mod['uid'],part)):
            self.statusBar().showMessage(f"{mod['type']} · {mod_tools.option_name(part)}")
            return True
        return False

    def add_vehicle_upgrades(self, keys=None):
        """v0.69: turbo / transmission / nitrous for the selected vehicle (vehicle_upgrades.py)."""
        if not self.saves or self.job or not 0<=self.vehicle_index<len(self.vehicle_rows):
            QMessageBox.information(self,tr('Vehicle upgrades'),tr('Select a vehicle first.'));return
        import vehicle_upgrades as vu
        v=self.vehicle_rows[self.vehicle_index]
        try:st=vu.status(self.current()).get((v['group'],v['uid']))
        except Exception as e:self.error(e);return
        name=v.get('model_name') or 'This vehicle'
        if st is None or st['why']:
            QMessageBox.information(self,tr('Vehicle upgrades'),f"{name}: upgrades can't be added ({st['why'] if st else 'not found'}).");return
        if not st['can_add']:
            QMessageBox.information(self,tr('Vehicle upgrades'),f"{name} already has {', '.join(vu.UPGRADES[k][0] for k in st['installed']) or 'every upgrade it can take'}.");return
        if keys is None:
            todo=', '.join(vu.UPGRADES[k][0] for k in st['can_add'])
            if QMessageBox.question(self,tr('Vehicle upgrades'),f'Fit {todo} to {name}?')!=QMessageBox.StandardButton.Yes:return
            keys=st['can_add']
        if self.edit_current('Vehicle upgrades',lambda s:vu.add(s,v['group'],v['uid'],keys)):
            self.refresh_mods();self.statusBar().showMessage(f'{name}: upgrades fitted.')
    def add_missing_mods(self):
        from PyQt6.QtWidgets import QDialog,QDialogButtonBox,QFormLayout
        if not self.missing_mods or not 0<=self.vehicle_index<len(self.vehicle_rows):
            return
        vehicle=self.vehicle_rows[self.vehicle_index]
        dialog=QDialog(self)
        dialog.setWindowTitle(tr('Add missing parts'))
        dialog.resize(600,430)
        layout=QVBoxLayout(dialog)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        content=QWidget()
        form=QFormLayout(content)
        scroll.setWidget(content)
        layout.addWidget(scroll)
        pickers={}
        for slot, category, choices in self.missing_mods:
            picker=SearchCombo(tr('Search part name or hash…'),exact_parts=True)
            picker.set_entries([(tr('Leave empty'),None,None)]+[(f'{name}  ·  0x{part:08X}',part,None) for part,name in choices])
            form.addRow(f'{category} · {slot:08X}',picker)
            pickers[slot]=picker
        def choose_defaults():
            used={picker.current_data() for picker in pickers.values()}
            for slot, _, choices in self.missing_mods:
                picker=pickers[slot]
                if picker.current_data() is not None:
                    continue
                part=next((part for part,_ in choices if part not in used),None)
                if part is not None:
                    picker.setCurrentIndex(picker.findData(part))
                    used.add(part)
        fill_button=self.button('Choose a part for each slot',choose_defaults,loaded=False)
        fill_button.setToolTip(tr('Select the first available part in each empty slot for review.'))
        layout.addWidget(fill_button)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:
            return
        try:
            choices={slot:picker.picked(tr('a part')) for slot,picker in pickers.items()}
        except ValueError as e:
            self.error(e)
            return
        selections={slot:part for slot,part in choices.items() if part is not None}
        if selections and self.edit_current('Add vehicle parts',
                                            lambda save:mod_tools.add_mods(save,vehicle['group'],vehicle['uid'],selections)):
            self.refresh_mods()
            self.statusBar().showMessage(tr('Vehicle parts added'))

    def item_kind_key(self):return {'Tools':'tool','Safehouse storage':'storage'}.get(self.item_kind.currentData(),'pocket')
    def refresh_items(self,*_):
        kind=self.item_kind_key();self.item_rows=item_add.catalogue(self.current(),kind) if self.saves else []
        self.item_rows=sorted(self.item_rows,key=lambda r:item_groups.sort_key(kind,r[0],r[1]))   # v0.65: grouped by category
        self.item_cats=[item_groups.category(kind,r[0],r[1]) for r in self.item_rows]
        present=[c for c in item_groups.ORDER.get(kind,[]) if c in self.item_cats]
        if self.item_group not in present:self.item_group=None
        self.item_chips.set_chips([(c,f'{c} ({self.item_cats.count(c)})') for c in present],self.item_group)
        cols=['Safehouse',''] if kind=='storage' else ['Lucia','Jason'];self.item_table.setHorizontalHeaderLabels([tr(label) for label in ['Item']+cols+['Stack limit']]);self.item_who.setEnabled(kind!='storage')
        self.fill(self.item_table,[(n,*[(own.get(c,0) or '—') if c else '' for c in cols],lim) for _,n,lim,own in self.item_rows])
        self.item_table.blockSignals(True)
        try:
            for row, (_, _, _, owned) in enumerate(self.item_rows):
                for column, owner in enumerate(('', *cols, '')):
                    cell = self.item_table.item(row, column)
                    if kind == 'storage' or owner not in owned:
                        cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
        finally:
            self.item_table.blockSignals(False)
        self.filter_items()
        self.item_selected(-1)

    def edit_item_quantity(self, cell):
        row, column = cell.row(), cell.column()
        kind = self.item_kind_key()
        if (not self.saves or self.job or kind == 'storage' or column not in (1, 2)
                or not 0 <= row < len(self.item_rows)):
            return
        item, name, _, owned = self.item_rows[row]
        owner = ('Lucia', 'Jason')[column - 1]
        if owner not in owned:
            return
        try:
            text = cell.text().replace(',', '').strip()
            if text == '—' and owned[owner] == 0:
                return
            amount = int(text)
            group, = [group for group, label in item_add.characters(self.current()) if label == owner]
        except ValueError:
            self.error('Enter a whole number for the selected character.')
        else:
            self.edit_current(f'{owner}: {name}', lambda save: item_add.add(
                save, kind, item, amount, [group], extended=self.extended_limits.isChecked()))
        self.refresh_items()
        self.item_table.setCurrentCell(row, column)
    def pick_item_group(self,key):
        self.item_group=key;self.filter_items()
    def filter_items(self,*_):
        q=self.item_filter.text().strip().lower();cats=getattr(self,'item_cats',[]);g=getattr(self,'item_group',None)
        for i,(_,n,_,_) in enumerate(self.item_rows):
            cat=cats[i] if i<len(cats) else None
            self.item_table.setRowHidden(i,(bool(q) and q not in n.lower()) or (g is not None and cat!=g))
            it=self.item_table.item(i,0)
            if it is not None and cat:it.setToolTip(f'{n} · {cat}')
    def item_selected(self,i,*_):
        ok=bool(self.saves) and 0<=i<len(self.item_rows);self.item_give.setEnabled(ok)
        if hasattr(self,'item_title'):   # v1.13 item panel
            t=self.item_table;cell=lambda c:(t.item(i,c).text() if ok and t.item(i,c) else '—')
            self.item_title.setText(cell(0) if ok else tr('Pick an item on the left'))
            self.item_sub.setText(f"{self.item_kind.currentText().upper()}   ·   STACK LIMIT {cell(3)}" if ok else '')
            for k,(who,c) in enumerate((('Lucia',1),('Jason',2))):self.item_counts[who].setText((cell(c) if cell(c)!='—' else '0') if ok else '—')
        self.item_amount.setPlaceholderText((f'1 to {item_add.EXTENDED_CAP:,}' if self.extended_limits.isChecked() else f'1 to {self.item_rows[i][2]}') if ok else 'Pick an item first');self.item_amount.setText(str(item_add.EXTENDED_CAP if self.extended_limits.isChecked() else self.item_rows[i][2]) if ok else '')
    def give_item(self,shown=False):
        if not self.saves or self.job:return
        kind=self.item_kind_key();who='the safehouse storage' if kind=='storage' else self.item_who.currentData();chars=dict((n,g) for g,n in item_add.characters(self.current()))
        groups_=None if kind=='storage' or who.startswith('Both') else [chars[who]] if who in chars else []
        if groups_==[]:self.error(ValueError(f'{who} not found in this save'));return
        extended=self.extended_limits.isChecked()
        if shown:
            todo=[(it,item_add.EXTENDED_CAP if extended else lim) for i,(it,n,lim,own) in enumerate(self.item_rows) if not self.item_table.isRowHidden(i)]
            if not todo:return
        else:
            i=self.item_table.currentRow()
            if not 0<=i<len(self.item_rows):self.error(ValueError('Pick an item first'));return
            try:q=int(self.item_amount.text().replace(',','').strip())
            except ValueError:self.error(ValueError('Enter a whole number'));return
            indices=[index.row() for index in self.item_table.selectionModel().selectedRows()
                     if not self.item_table.isRowHidden(index.row())]
            todo=[(self.item_rows[row][0],q) for row in sorted(indices or [i])]
        res=[0,0]
        def go(s):
            for it,q in todo:
                a,b=item_add.add(s,kind,it,q,groups_,extended=extended);res[0]+=a;res[1]+=b
        if self.edit_current('Give items',go):self.refresh_items();self.statusBar().showMessage(f'Added {res[0]} and updated {res[1]} item record(s)')
    def refresh_model(self):
        cur=None
        if self.saves:
            try:cur=char_tools.current_model(self.current());self.model_now.setText(char_tools.model_name(cur))
            except Exception as e:self.model_now.setText(str(e))
        else:self.model_now.setText('—')
        if not self.model_rows:
            self.model_rows=char_tools.models();self.model_chips.set_chips([(g,g) for g in dict.fromkeys(g for _,_,g in self.model_rows)])
            self.fill(self.model_table,[(n,g,f'{h:08X}') for h,n,g in self.model_rows])
            self.model_picker.set_entries([(f'{name}  ·  0x{model:08X}',model,group)
                                           for model,name,group in self.model_rows])
            self.model_picker.setCurrentIndex(-1)
        self.filter_models()
    def model_selected(self,i,*_):
        '''v1.15: show the picked personality in the panel.'''
        ok=type(i) is int and 0<=i<len(self.model_rows)
        if ok:h,n,g=self.model_rows[i]
        self.model_title.setText(n if ok else tr('Pick a personality on the left'));self.model_sub.setText(f'{str(g).upper()}   ·   0x{h:08X}' if ok else '')
        self.model_risk.setVisible(ok and h not in char_tools.CHARACTERS.values())
        if ok:self.model_hex.clear()   # the panel's button uses the picked row when the box is empty
    def pick_model_group(self,g):self.model_group=g;self.model_chips.select(g);self.filter_models()
    def filter_models(self,*_):
        q=self.model_filter.text().strip().lower()
        for i,(h,n,g) in enumerate(self.model_rows):self.model_table.setRowHidden(i,not((not self.model_group or g==self.model_group) and q in f'{n} {g} {h:08x}'.lower()))
    def apply_picked_model(self):
        try:
            model=self.model_picker.picked(tr('a personality'))
        except ValueError as error:
            self.error(error)
            return
        self.apply_model(model)

    def apply_model(self,model):
        if not self.saves or self.job:return
        story=model in char_tools.CHARACTERS.values()
        if model is None:
            t=self.model_hex.text().strip()
            if t:
                try:model=char_tools.parse_model(t)
                except ValueError as error:self.error(error);return
            else:
                i=self.model_table.currentRow()
                if not 0<=i<len(self.model_rows):self.error(ValueError('Pick a model or type a model id'));return
                model=self.model_rows[i][0]
            story=model in char_tools.CHARACTERS.values()
        name=char_tools.model_name(model)
        if not story and QMessageBox.question(self,tr('Player model test'),f'Write {name} into the player slot of this snapshot?\n\nThis is a test: the game may reset it, misbehave or refuse to load this save. Use a save you can lose.')!=QMessageBox.StandardButton.Yes:return
        if self.edit_current('Player model',lambda s:char_tools.set_model(s,model)):self.refresh_model();self.update_state();self.statusBar().showMessage(f'Player model set to {name}')
    def refresh_collectibles(self):
        self.coll2_rows=[]
        if self.saves:
            try:self.coll2_rows=collectible_tools.rows(self.current())
            except Exception as e:self.statusBar().showMessage(str(e))
        cats=list(dict.fromkeys(r[2] for r in self.coll2_rows));self.coll2_chips.set_chips([(c,c) for c in cats],self.coll2_cat)
        summ={}
        for r in self.coll2_rows:f,n=summ.get(r[2],(0,0));summ[r[2]]=(f+r[3],n+1)
        self.coll2_summary.setText('   ·   '.join(f'{tr(c)}: {f}/{n}' for c,(f,n) in summ.items()) if summ else 'Open a save to see your collectibles.')
        self.fill(self.coll2_table,[(lab,tr(cat),when or ('✓' if found else '—'),', '.join(f'{axis:.2f}' if axis is not None else '?' for axis in pos) if pos is not None else tr('Unavailable')) for _,lab,cat,found,when,pos in self.coll2_rows]);self.filter_coll2();self.coll2_selected(-1)
    def pick_coll2_cat(self,c):self.coll2_cat=c;self.coll2_chips.select(c);self.filter_coll2()
    def filter_coll2(self,*_):
        q=self.coll2_filter.text().strip().lower();miss=self.coll2_missing.isChecked();n=0
        for i,(h,lab,cat,found,when,pos) in enumerate(self.coll2_rows):
            show=(not self.coll2_cat or cat==self.coll2_cat) and (not miss or not found) and q in f'{lab} {cat} {tr(cat)} {h:08x}'.lower();self.coll2_table.setRowHidden(i,not show);n+=show
        self.coll2_count.setText(f'{sum(r[3] for r in self.coll2_rows)} of {len(self.coll2_rows)} found · {n} shown')
    def coll2_selected(self,i,*_):
        if hasattr(self,'coll2_title'):   # v1.14 collectible panel
            ok=0<=i<len(self.coll2_rows);t=self.coll2_table;cell=lambda c:(t.item(i,c).text() if ok and t.item(i,c) else '—')
            self.coll2_title.setText(cell(0) if ok else tr('Pick a collectible on the left'));self.coll2_title.setProperty('size','s' if ok and max(map(len,cell(0).split() or [''])) > 18 else 'm');self.coll2_title.style().unpolish(self.coll2_title);self.coll2_title.style().polish(self.coll2_title);self.coll2_sub.setText(cell(1).upper() if ok else '')
            found=ok and bool(self.coll2_rows[i][3]);self.coll2_state.setText(tr('FOUND') if found else tr('NOT FOUND YET') if ok else '');self.coll2_state.setVisible(ok)
            self.coll2_state.setProperty('found',found);self.coll2_state.style().unpolish(self.coll2_state);self.coll2_state.style().polish(self.coll2_state)
            self.coll2_facts['Found (UTC)'].setText((self.coll2_rows[i][4] or ('Yes' if found else 'Not yet')) if ok else '—');self.coll2_facts['Location'].setText(cell(3))
        self.coll2_go.setEnabled(bool(self.saves) and 0<=i<len(self.coll2_rows) and self.coll2_rows[i][5] is not None and self.coll2_rows[i][5][2] is not None)
    def go_to_collectible(self):
        i=self.coll2_table.currentRow()
        if not 0<=i<len(self.coll2_rows) or not self.coll2_rows[i][5] or self.coll2_rows[i][5][2] is None:self.error(ValueError('Pick a collectible with a known location'));return
        h,lab,_,_,_,pos=self.coll2_rows[i]
        if QMessageBox.question(self,tr('Go there'),f'Set where you load in to {lab} ({pos[0]:.0f}, {pos[1]:.0f})? The height is approximate: a spot on a roof, an upper floor or a bridge can load you underneath it (seen on a PS5). World › Game save spots are safer.')!=QMessageBox.StandardButton.Yes:return
        if self.edit_current('Position: '+lab,lambda s:set_coords(s,(pos[0],pos[1],pos[2]))):self.statusBar().showMessage(f'You will load in at {lab}')
    def mark_collectibles(self, all_entries):
        if not self.saves or self.job:return
        row=self.coll2_table.currentRow()
        if not all_entries and not 0<=row<len(self.coll2_rows):
            self.error('Pick a collectible first.');return
        if not all_entries and self.coll2_rows[row][0] in collectible_tools.HOOPS:
            self.error('Hoops use separate scoring records. Open Completion → Basketball hoop report to inspect them.')
            return
        selected=None if all_entries else row
        prompt='Mark all supported collectibles found?' if all_entries else f'Mark {self.coll2_rows[row][1]} found?'
        if all_entries or 'Trading cards' in map(str,self.coll2_rows[row]):   # v1.46 audit (Save Garage, PS5)
            prompt+=' Trading cards are only marked found: the game does not give you the cards or the card sets.'
        if QMessageBox.question(self,tr('Mark collectibles found'),prompt)!=QMessageBox.StandardButton.Yes:return
        result=[]
        if self.edit_current('Mark collectibles found',lambda save:result.extend(collectible_tools.mark_found(save,selected))):
            changed,skipped=result
            if self.stack.currentWidget() is self.pages[15]:self.refresh_collectibles()
            self.statusBar().showMessage(f'{changed} marked found · {skipped} unsupported tracker records skipped')

    def apply_reference_stats(self):
        if not self.saves or self.job:return
        from completion import apply_reference_stats, repair_reference_stats
        scope=None if self.stat2_hidden.isChecked() else {(r['table'],r['index']) for r in self.stat2_view}
        repair_scope='all rows with a matching named reference' if scope is None else 'currently shown rows'
        prompt=('Apply the mapped completion stats from La fin du chemin and replace legacy bulk '
                f'values in {repair_scope}? Matching values come from the reference save, with '
                'small random variation for shooting range bullseye counts.')
        if QMessageBox.question(self,tr('Realistic completion stats'),prompt)!=QMessageBox.StandardButton.Yes:return
        result=[]
        def apply(save):
            result.extend(apply_reference_stats(save))
            result.extend(repair_reference_stats(save,scope))
        if self.edit_current('Realistic completion stats',apply):
            self.refresh_stats2()
            self.statusBar().showMessage(f'{result[0]} checklist stats changed · {result[2]} legacy values repaired · {result[1]+result[3]} skipped')

    def bulk_stats(self,value):
        if not self.saves or self.job:return
        label=('Yes' if value else 'No') if type(value) is bool else '0'
        include_hidden=self.stat2_hidden.isChecked()
        selected=self.stat2_all if include_hidden else self.stat2_view
        if not selected:
            self.statusBar().showMessage(tr('No statistics match the current filters.'))
            return
        scope='all rows, including hidden rows' if include_hidden else 'shown rows only'
        prompt=f'Apply {label} to compatible stats? Scope: {len(selected):,} {scope}.'
        if QMessageBox.question(self,tr('Set stats in bulk'),prompt)!=QMessageBox.StandardButton.Yes:return
        keys=None if include_hidden else {(r['table'],r['index']) for r in selected}
        result=[]
        if self.edit_current(f'Set stats to {label}',lambda save:result.extend(statistics.set_bulk(save,value,keys))):
            changed,skipped=result
            self.refresh_stats2()
            self.statusBar().showMessage(f'{changed:,} stats changed · {skipped:,} outside the stored range')

    def refresh_stats2(self):
        i=self.stat2_table.currentRow() if hasattr(self,'stat2_table') else -1   # v1.23: keep the picked stat picked
        self._stat2_keep=(self.stat2_view[i]['table'],self.stat2_view[i]['index']) if 0<=i<len(getattr(self,'stat2_view',[])) else None
        self.stat2_all=[]
        if self.saves:
            try:self.stat2_all=statistics.all_rows(self.current())
            except Exception as e:self.statusBar().showMessage(str(e))
        cats=sorted({r['card'] for r in self.stat2_all if r['on_screen']},key=lambda c:(c in ('Other',),c))
        self.stat2_chips.set_chips([(c,c) for c in cats],self.stat2_cat);self.filter_stat2()
    def pick_stat2_cat(self,c):self.stat2_cat=c;self.stat2_chips.select(c);self.filter_stat2()
    def filter_stat2(self,*_):
        q=self.stat2_filter.text().strip().lower();screen=self.stat2_screen.isChecked()
        self.stat2_view=[r for r in self.stat2_all if (not screen or r['on_screen']) and (not self.stat2_cat or r['card']==self.stat2_cat) and (not q or q in f"{r['label']} {r['item_text']} {r['scope_text']} {r['stat']} {r['item']}".lower())]
        self.fill(self.stat2_table,[(r['label'],r['item_text'],r['scope_text'],self.format_stat2(r['value']),r['kind']) for r in self.stat2_view])
        keep=getattr(self,'_stat2_keep',None);self._stat2_keep=None
        k=next((n for n,r in enumerate(self.stat2_view) if (r['table'],r['index'])==keep),-1) if keep else -1
        if k>=0:self.stat2_table.setCurrentCell(k,0)
        self.stat2_selected(k)
        self.stat2_count.setText(f"{len(self.stat2_view):,} shown of {len(self.stat2_all):,}")

    @staticmethod
    def format_stat2(value):
        if type(value) is bool:
            return tr('Yes' if value else 'No')
        return f'{value:,}'

    def stat2_selected(self,i,*_):
        ok=bool(self.saves) and 0<=i<len(self.stat2_view);self.stat2_apply.setEnabled(ok)
        v=self.stat2_view[i]['value'] if ok else None
        self.stat2_value.setText(('yes' if v else 'no') if type(v) is bool else (str(v) if ok else ''))
        self.stat2_value.setPlaceholderText(tr(self.stat2_view[i]['kind'] if ok else 'Pick a statistic first'))
        if hasattr(self,'stat2_title'):   # v1.23 panel
            r=self.stat2_view[i] if 0<=i<len(self.stat2_view) else None
            self.stat2_title.setText(r['label'] if r else tr('Pick a statistic on the left'))
            self.stat2_title.setProperty('size','s' if r and any(len(x)>18 for x in str(r['label']).split()) else 'm');self.stat2_title.style().unpolish(self.stat2_title);self.stat2_title.style().polish(self.stat2_title)
            self.stat2_sub.setText(f"{r['card']} · {r['kind']}".upper() if r else '')
            self.stat2_big.setText(self.format_stat2(r['value']) if r else '')
            self.stat2_facts.setText(' · '.join(x for x in (r['item_text'],r['scope_text']) if x) if r else '')

    def apply_stat2(self):
        i=self.stat2_table.currentRow()
        if not 0<=i<len(self.stat2_view):self.error(ValueError('Pick a statistic first'));return
        model=self.stat2_table.rows_model
        model.setData(model.index(i,3),self.stat2_value.text())

    def edit_stat2_cell(self,i,text):
        if not 0<=i<len(self.stat2_view):return None
        row=self.stat2_view[i]
        kind=row['kind']
        raw=text.strip().replace(',','').casefold()
        try:
            if kind=='yes / no':
                yes={'yes','true','1',tr('Yes').casefold()}
                no={'no','false','0',tr('No').casefold()}
                if raw not in yes|no:raise ValueError(tr('Enter yes or no'))
                value=raw in yes
            elif kind=='decimal':value=float(raw)
            else:value=int(raw)
        except ValueError:
            self.error(ValueError(tr('Enter yes or no') if kind=='yes / no' else f"Enter a {kind}"))
            return None
        if value!=row['value']:
            if not self.edit_current('Statistic: '+row['label'],lambda save:statistics.set_any(
                    save,row['table'],row['index'],value,row['value'])):
                return None
            row['value']=value
            self.statusBar().showMessage(f"{row['label']} set to {value}")
        if self.stat2_table.currentRow()==i:self.stat2_selected(i)
        return self.format_stat2(value)

    def library_folder(self):
        d=self.settings.value('library','')
        if not d and getattr(self,'source',None):d=str(Path(self.source).parent/'Vice_Save_Library')
        return d
    def refresh_slots(self):
        '''v0.38: Save slots page.'''
        self.slot_names=list(self.saves) if self.saves else []
        rows=[]
        custom=self.custom_slot_names()
        for n,label in zip(self.slot_names,slot_labels(self.slot_names)):
            s=self.saves[n];d=slot_tools.describe(s);rows.append((f'{custom[n]} — {label}' if custom.get(n) else label,d['character'],d['in_game'],f"${d['bank']:,}",f"${d['cash']:,}",d['saved'],f'{len(s.edits)} block(s) staged' if s.edits else '—',self.companion_status.get(n,'—')))
        keep=self.slot_names[self.slot_table.currentRow()] if 0<=self.slot_table.currentRow()<len(self.slot_names) and self.slot_table.selectionModel().selectedRows() else None
        self.slot_rows=rows;self.fill(self.slot_table,rows)
        k=self.slot_names.index(keep) if keep in self.slot_names else (self.slot_names.index(self.slots.currentText()) if self.saves and self.slots.currentText() in self.slot_names else -1)
        if k>=0:self.slot_table.selectRow(k)
        self.slot_picked()
        folder=self.library_folder();self.lib_rows=slot_tools.library(folder)
        self.lib_label.setText(f'Library folder: {folder}' if folder else 'Open a save first, or choose a library folder.')
        self.fill(self.lib_table,[(i.get('label','?'),i.get('character','?'),i.get('in_game','?'),f"${i.get('bank',0):,}",f"${i.get('cash',0):,}",i.get('stored','')) for _,i in self.lib_rows])
    def slot_picked(self):
        '''v1.26: the panel shows the picked save: who, when, money, staged changes and companion checks.'''
        i=self.slot_table.currentRow();rows=getattr(self,'slot_rows',[])
        ok=bool(self.slot_table.selectionModel().selectedRows()) and 0<=i<len(rows)
        r=rows[i] if ok else None
        self.slot_title.setText(r[0] if r else tr('Pick a save on the left'))
        self.slot_sub.setText(f'{r[1]} · {r[2]}'.upper() if r else '')
        self.slot_money.setText(f'{tr("Bank")} {r[3]}  ·  {tr("Cash")} {r[4]}' if r else '')
        self.slot_facts.setText(chr(10).join((f'{tr("Saved")}: {r[5]}',f'{tr("Changes")}: {r[6]}',f'{tr("Companion files")}: {r[7]}')) if r else '')
        for b in self.slot_actions:b.setEnabled(bool(r))
    def _pick_slot(self,title,exclude=None):
        names=[n for n in self.slot_names if n!=exclude]
        if not names:self.error(ValueError('This file has no other save slot. Open a file with several slots (one decrypted ZIP holds every slot you exported).'));return None
        labels=slot_labels(names);t,ok=QInputDialog.getItem(self,title,'Slot:',labels,0,False)
        return names[labels.index(t)] if ok and t in labels else None
    def _slot_edit(self,label,names,fn,source=None):
        if self.job or not self.saves:return False
        try:self.require_staged(slots=(*names,source))
        except ValueError as exc:self.error(exc);return False
        before={n:dict(self.saves[n].edits) for n in names}
        try:fn()
        except Exception as e:
            for n in names:self.saves[n].edits.clear();self.saves[n].edits.update(before[n])
            self.error(e);return False
        for n in names:self.histories.setdefault(n,History()).record(label,before[n],self.saves[n].edits)
        self.after_edit();self.refresh_slots()
        return True
    def copy_slot(self):
        i=self.slot_table.currentRow()
        if not 0<=i<len(self.slot_names):self.error(ValueError('Pick the save to copy first'));return
        src=self.slot_names[i];dst=self._pick_slot('Copy into which slot?',src)
        if not dst:return
        if QMessageBox.question(self,tr('Copy save'),f'Put {friendly_slot(src)} into {friendly_slot(dst)}? Everything in {friendly_slot(dst)} is replaced when you export.')!=QMessageBox.StandardButton.Yes:return
        if self._slot_edit(f'Copy {friendly_slot(src)} into this slot',[dst],lambda:slot_tools.copy_into(self.saves[src],self.saves[dst]),source=src):
            self.statusBar().showMessage(f'{friendly_slot(dst)} now holds {friendly_slot(src)} (staged; export to keep it)')
    def write_multiple_slots(self):
        if not self.saves or self.job:return
        source=self.slots.currentText()
        targets=[name for name in self.saves if name!=source]
        if not targets:
            self.error('Open a save archive with multiple editable slots.')
            return
        dialog=QDialog(self)
        dialog.setWindowTitle(tr('Write to multiple slots'))
        layout=QVBoxLayout(dialog)
        description=self.label(f'Copy the full current snapshot ({friendly_slot(source)}) and its staged edits to the checked slots. Their gameplay state will be replaced. Destination slot metadata is preserved.')
        description.setWordWrap(True)
        layout.addWidget(description)
        choices={}
        for name,label in zip(targets,slot_labels(targets)):
            choice=QCheckBox(mnemonic(label),dialog)
            choice.setToolTip(name)
            choices[name]=choice
            layout.addWidget(choice)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        submit=buttons.button(QDialogButtonBox.StandardButton.Ok)
        submit.setText(tr('Stage copies'))
        submit.setEnabled(False)
        for choice in choices.values():
            choice.toggled.connect(lambda:submit.setEnabled(any(box.isChecked() for box in choices.values())))
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        names=[name for name,choice in choices.items() if choice.isChecked()]
        if names and self._slot_edit('Write to multiple slots',names,lambda:slot_tools.copy_many(
                self.saves[source],[self.saves[name] for name in names]),source=source):
            self.statusBar().showMessage(f'Staged copies in {len(names)} slots. Save or export the whole archive to write them together.')

    def save_slot_as_new(self):
        if self.job or not self.saves:
            return
        row = self.slot_table.currentRow()
        if not 0 <= row < len(self.slot_names):
            self.error('Pick the manual save to copy first.')
            return
        if not self.source_is_zip:
            self.error('Open the decrypted ZIP or folder with its slot metadata.')
            return
        source_member = self.slot_names[row]
        archive = self.source_bytes
        try:
            self.require_staged(slots=(source_member,))
            slot_tools.manual_slot_folder(source_member)
            with zipfile.ZipFile(io.BytesIO(archive)) as current:
                numbers = slot_tools.empty_manual_slots(current.namelist())
        except ValueError as exc:
            self.error(exc)
            return
        if not numbers:
            self.error('The archive has no available manual slot from SARC0000 through SARC0013.')
            return
        labels = [f'SARC{n:04d}' for n in numbers]
        label, ok = QInputDialog.getItem(self, 'Save to new slot', 'Empty manual slot in this archive',
                                         labels, 0, False)
        if not ok or label not in labels:
            return
        number = numbers[labels.index(label)]
        message = (f'Copy {friendly_slot(source_member)} and its staged edits to {label} in a new ZIP? '
                   'The opened save stays intact.')
        if QMessageBox.question(self, tr('Save to new slot'), message) != QMessageBox.StandardButton.Yes:
            return
        suggested = self.source.with_name(f'{self.source.stem}_{label}.zip')
        output, _ = QFileDialog.getSaveFileName(self, 'Save new slot ZIP', str(suggested), 'ZIP (*.zip)')
        if not output:
            return
        source_save = self.saves[source_member]
        self.run_job('Saving to a new slot',
                     lambda: slot_tools.export_new_slot(source_save, source_member, archive, number, output),
                     lambda _: self.statusBar().showMessage(f'Saved {label} to {output}'))

    def duplicate_slot_to_zip(self):
        if self.job or not self.saves:return
        index=self.slot_table.currentRow()
        if not 0<=index<len(self.slot_names):
            self.error('Pick the save to duplicate first.');return
        source_member=self.slot_names[index]
        try:self.require_staged(slots=(source_member,))
        except ValueError as exc:self.error(exc);return
        path,_=QFileDialog.getOpenFileName(self,'Open a ZIP with the destination placeholder slot',
                                          str(self.source.parent),'Decrypted save ZIP (*.zip)')
        if not path:return
        source=self.saves[source_member]

        def read_destination():
            data=capture_source(path)
            if not zipfile.is_zipfile(io.BytesIO(data)):
                raise ValueError('Choose a decrypted destination ZIP with its companion files.')
            return data,load(path,data)

        def choose_destination(result):
            data,snapshots=result
            names=slot_tools.manual_destinations(source_member,snapshots)
            if not names:
                self.error('The ZIP needs a game-created manual slot with a different slot number.');return
            labels=slot_labels(names)
            label,ok=QInputDialog.getItem(self,'Destination slot','Manual placeholder slot',labels,0,False)
            if not ok or label not in labels:return
            member=names[labels.index(label)]
            message=f'Export {friendly_slot(source_member)} as {label} using the destination ZIP’s companion files?'
            if QMessageBox.question(self,tr('Duplicate save slot'),message)!=QMessageBox.StandardButton.Yes:return
            output,_=QFileDialog.getSaveFileName(self,'Export duplicated slot',str(Path(path).parent/(slot_folder(member)+'_duplicate.zip')),'ZIP (*.zip)')
            if not output:return
            def export_duplicate():
                return slot_tools.duplicate_to_workspace(source,source_member,data,member,snapshots[member],output)
            self.run_job('Exporting duplicated slot',export_duplicate,
                         lambda _:self.statusBar().showMessage(f'Exported duplicated slot to {output}'))

        self.run_job('Loading destination ZIP',read_destination,choose_destination)

    def swap_slot(self):
        i=self.slot_table.currentRow()
        if not 0<=i<len(self.slot_names):self.error(ValueError('Pick a save first'));return
        a=self.slot_names[i];b=self._pick_slot('Swap with which slot?',a)
        if not b:return
        if QMessageBox.question(self,tr('Swap saves'),f'Swap {friendly_slot(a)} and {friendly_slot(b)}?')!=QMessageBox.StandardButton.Yes:return
        if self._slot_edit('Swap slots',[a,b],lambda:slot_tools.swap(self.saves[a],self.saves[b])):
            self.statusBar().showMessage(f'Swapped {friendly_slot(a)} and {friendly_slot(b)} (staged; export to keep it)')
    def restore_slot(self):
        i=self.slot_table.currentRow()
        if not 0<=i<len(self.slot_names):self.error(ValueError('Pick a save first'));return
        n=self.slot_names[i]
        if not self.saves[n].edits:self.statusBar().showMessage(tr('Nothing to restore: this slot has no staged changes.'));return
        if QMessageBox.question(self,tr('Restore original'),f'Drop every staged change in {friendly_slot(n)} and go back to the save as you opened it?')!=QMessageBox.StandardButton.Yes:return
        self._slot_edit('Restore original',[n],lambda:self.saves[n].edits.clear())
    def store_slot(self):
        i=self.slot_table.currentRow()
        if not 0<=i<len(self.slot_names):self.error(ValueError('Pick the save to store first'));return
        n=self.slot_names[i]
        try:self.require_staged(slots=(n,))
        except ValueError as exc:self.error(exc);return
        d=slot_tools.describe(self.saves[n])
        label,ok=QInputDialog.getText(self,'Store in library','Name for this save:',text=f"{d['character']} {d['in_game']}")
        if not ok:return
        try:p=slot_tools.store(self.saves[n],self.library_folder(),label);self.refresh_slots();self.statusBar().showMessage(f'Stored in the library: {p}')
        except Exception as e:self.error(e)
    def choose_library(self):
        d=QFileDialog.getExistingDirectory(self,'Save library folder',self.library_folder() or '')
        if d:self.settings.setValue('library',d);self.refresh_slots()
    def open_library(self):
        d=self.library_folder()
        if not d:self.error(ValueError('Open a save or choose a library folder first'));return
        os.makedirs(d,exist_ok=True);os.startfile(d) if hasattr(os,'startfile') else QDesktopServices.openUrl(QUrl.fromLocalFile(d))   # v1.20: Mac/Linux too
    def put_library(self):
        i=self.lib_table.currentRow()
        if not 0<=i<len(self.lib_rows):self.error(ValueError('Pick a save in the library first'));return
        if not self.saves:self.error(ValueError('Open the save file you want to put it into first'));return
        path,info=self.lib_rows[i];dst=self._pick_slot('Put into which slot?')
        if not dst:return
        if QMessageBox.question(self,tr('Put into slot'),f"Put \"{info.get('label','this save')}\" into {friendly_slot(dst)}? Everything in {friendly_slot(dst)} is replaced when you export.")!=QMessageBox.StandardButton.Yes:return
        if self._slot_edit(f"Library save {info.get('label','')}",[dst],lambda:slot_tools.put_into(path,self.saves[dst])):
            self.statusBar().showMessage(f'{friendly_slot(dst)} now holds the library save (staged; export to keep it)')
    def refresh_completion(self):
        from completion import report
        self.completion_rows=[]
        if not self.saves:
            self.fill(self.completion_table,[])
            self.completion_status.setText('Open a save to see completion.')
            self.completion_big.setText(tr('OPEN A SAVE TO SEE COMPLETION'));self.completion_bar.setValue(0);self.comp_picked()
            return
        try:progress=report(self.current())
        except (ValueError, KeyError, TypeError) as exc:
            self.fill(self.completion_table,[]);self.completion_status.setText(str(exc));return
        values=[]
        for label,key in (('Recorded','recorded_percent'),('Projected','projected_percent')):
            value=progress[key]
            values.append(f'{label} {value:.2f}%' if value is not None else f'{label} unavailable')
        if progress['missing']:
            values.append(f"{len(progress['missing'])} requirement(s) unavailable")
        self.completion_status.setText('  ·  '.join(values))
        self.completion_rows=progress['rows']
        self.fill(self.completion_table,[(r.group,r.label,
                  tr('Unavailable') if r.value is None else f"{'≈' if r.inferred else ''}{r.value:g}",
                  f'{r.target:g} {r.unit}'.strip(),
                  '—' if r.earned_weight is None else f'{100*r.earned_weight/r.weight:.2f}%',
                  '—' if r.earned_weight is None else f'{r.earned_weight:.2f} / {r.weight:g}%') for r in progress['rows']])

        self.mark_editable_cells(self.completion_table,2,[r.editable for r in self.completion_rows])
        rec=progress['recorded_percent'];self.completion_big.setText(f'{rec:.2f}% COMPLETE' if rec is not None else tr('COMPLETION UNAVAILABLE'));self.completion_bar.setValue(int(round((rec or 0)*100)))
        keep=getattr(self,'_comp_keep',None);self._comp_keep=None   # v1.24: keep the picked requirement picked
        k=next((n for n,r in enumerate(self.completion_rows) if r.key==keep),-1) if keep else -1
        if k>=0:self.completion_table.setCurrentCell(k,1)
        self.comp_picked()
    def comp_row(self):
        i=self.completion_table.currentRow();picked=self.completion_table.selectionModel().selectedIndexes()   # cells are editable: item selection
        return self.completion_rows[i] if picked and 0<=i<len(self.completion_rows) else None
    def comp_picked(self):
        '''v1.24: the panel shows the picked checklist requirement.'''
        r=self.comp_row()
        self.comp_title.setText(r.label if r else tr('Pick a requirement on the left'))
        self.comp_sub.setText(f'{r.group} · {r.weight:g}% OF THE TOTAL'.upper() if r else '')
        if r:
            cur='?' if r.value is None else f"{'≈' if r.inferred else ''}{r.value:g}"
            self.comp_big.setText(f'{cur} / {r.target:g}'+(' %' if r.unit=='percent' else ''))
            frac=0 if r.value is None or not r.target else min(1,r.value/r.target);self.comp_bar.setValue(int(frac*1000))
            done=r.value is not None and r.value>=r.target
            self.comp_state.setText(tr('DONE') if done else (tr('READ ONLY') if not r.editable else f'{frac*100:.0f}% THERE'));self.comp_state.setProperty('found',done)
            self.comp_value.setText('' if r.value is None else f'{r.value:g}')
        else:self.comp_big.setText('');self.comp_bar.setValue(0);self.comp_value.setText('')
        self.comp_bar.setVisible(bool(r));self.comp_state.setVisible(bool(r));self.comp_state.style().unpolish(self.comp_state);self.comp_state.style().polish(self.comp_state)
        ok=bool(r and r.editable and self.saves)
        for x in (self.comp_value,self.comp_set_btn):x.setEnabled(ok)
        self.comp_finish.setEnabled(ok and not (r.value is not None and r.value>=r.target))
    def comp_set(self):
        from completion import complete_activity
        r=self.comp_row()
        if not r or not r.editable:self.error(ValueError('Pick an editable requirement first'));return
        try:target=(float if r.unit=='percent' else int)(self.comp_value.text().strip().replace(',',''))
        except ValueError:self.error(ValueError('Enter a number'));return
        self._comp_keep=r.key
        if target!=r.value and self.edit_current(r.label,lambda save:complete_activity(save,r.key,target)):self.refresh_completion()
    def comp_finish_one(self):
        '''v1.24: finish the picked requirement (no pop-up: the new total shows in the banner, Undo takes it back).'''
        from completion import complete_activity
        r=self.comp_row()
        if not r or not r.editable:return
        self._comp_keep=r.key
        if self.edit_current(r.label,lambda save:complete_activity(save,r.key)):
            self.refresh_completion();self.statusBar().showMessage(f'{r.label}: finished. {self.completion_big.text().title()}.')

    def house_repairs(self):
        """v0.68: complete the five house repair tasks the way the game saves them (house_repairs.py)."""
        if not self.saves or self.job:
            return
        import house_repairs as hr
        st = hr.status(self.current())
        if st is None:
            QMessageBox.information(self, tr('Repair Jason’s house'), tr('This slot has no house repair tasks.'))
            return
        if all(d for _, d in st):
            QMessageBox.information(self, tr('Repair Jason’s house'), tr('All house repairs are already done in this slot.'))
            return
        todo = '\n'.join(f'• {label}' for label, d in st if not d)
        self.apply_activity('Repair Jason’s house', f'Complete these house repairs?\n\n{todo}', hr.complete)

    def stunts_dialog(self, choice=None):
        """v0.78: finish found stunts, or find and finish every stunt (stunts.py keeps every counter in step)."""
        if not self.saves or self.job:
            return
        import stunts
        try:
            sm = stunts.summary(self.current())
        except Exception:
            sm = {}
        if not sm or not any(r for _, _, r in sm.values()):
            QMessageBox.information(self, tr('Stunts'), tr('This slot has no stunt records.'))
            return
        names = {'jumps': 'Stunt jumps', 'base': 'Base jumps', 'bridges': 'Under the bridge + knife flights'}
        text = '\n'.join(f'{names[k]}: {d} done, {f} found, of {r}' for k, (d, f, r) in sm.items())
        if choice is None:   # tests pass choice='found' / 'all' instead of clicking
            pick = ask_choose(self, tr('Stunts'), text, [tr('Finish found stunts'), tr('Every stunt')])
            choice = {tr('Finish found stunts'): 'found', tr('Every stunt'): 'all'}.get(pick)
        if choice not in ('found', 'all'):
            return
        every = choice == 'all'
        changed = []
        if self.edit_current('Stunts', lambda save: changed.append(stunts.complete(save, everything=every))):
            self.refresh_completion()
            done = sum(d for d, _, _ in stunts.summary(self.current()).values())
            self.statusBar().showMessage(f'Stunts: {changed[0]} newly done, {done} done in total.')

    def win_vc_races(self):
        """v0.93: win the nine Hit 'n' Run VC races with the game's records (races_vc.py)."""
        if not self.saves or self.job:return
        import races_vc
        n=[0]
        if self.edit_current("Hit 'n' Run VC races",lambda s:n.__setitem__(0,races_vc.win_all(s))):
            self.refresh_completion();self.statusBar().showMessage(f"Hit 'n' Run VC: {n[0]} races newly won, 9 / 9 with the game's records")
    def robberies_dialog(self, choice=None):
        """v0.80: mark robbery locations fully hit (robberies.py keeps the checklist counters in step)."""
        if not self.saves or self.job:
            return
        import robberies
        try:
            sm = robberies.summary(self.current())
        except Exception as e:
            self.error(e); return
        text = chr(10).join(f'{label}: {done} of {total} fully hit' for _, label, done, total in sm)
        groups = {'banks': ['fleeca', 'lombank', 'shorefront', 'otherbank', 'payday'], 'smash': ['jewelry', 'pawn'],
                  'stickups': ['liquor', 'convenience'], 'all': None}
        if choice is None:   # tests pass a key of groups instead of clicking
            opts = {tr(t): k for k, t in (('banks', 'Banks + payday loans'), ('smash', "Smash 'n' grabs"), ('stickups', 'Stick-ups'), ('all', 'Everything'))}
            choice = opts.get(ask_choose(self, tr('Robberies'), text, list(opts)))
        if choice not in groups:
            return
        changed = []
        if self.edit_current('Robberies', lambda save: changed.append(robberies.fully_hit(save, groups[choice]))):
            self.refresh_completion()
            self.statusBar().showMessage(f'Robberies: {changed[0]} locations marked fully hit.')

    def apply_activity(self, title, prompt, operation):
        if not self.saves or self.job:
            return
        if QMessageBox.question(self, tr(title), tr(prompt)) != QMessageBox.StandardButton.Yes:
            return
        changed = []
        if self.edit_current(title, lambda save: changed.append(operation(save))):
            self.refresh_completion()
            self.statusBar().showMessage(f'{title}: {changed[0]} entries changed.')

    def complete_checklist(self):
        if not self.saves or self.job:return
        from completion import complete_checklist
        if QMessageBox.question(self,tr('Mark all complete'),
                'Set mapped Completion values to their targets and update story challenge flags? The game may recalculate progress on load.')!=QMessageBox.StandardButton.Yes:return
        result={}
        if self.edit_current('Complete checklist',lambda save:result.update(complete_checklist(save))):
            self.refresh_completion()
            pending=sum(row.earned_weight is None or row.earned_weight < row.weight for row in result['rows'])
            self.statusBar().showMessage(f'{pending} checklist requirements remain below target or unavailable.')

    def apply_completion_edit(self,item):
        from completion import complete_activity
        row,column=item.row(),item.column()
        if column!=2 or not 0<=row<len(self.completion_rows) or not self.completion_rows[row].editable:
            return
        requirement=self.completion_rows[row]
        try:target=(float if requirement.unit=='percent' else int)(item.text().strip().replace(',',''))
        except ValueError:
            self.error('Enter a value in the expected format and range.')
        else:
            if target!=requirement.value:
                self._comp_keep=requirement.key
                self.edit_current(requirement.label,lambda save:complete_activity(save,requirement.key,target))
        QTimer.singleShot(0,self.refresh_completion)

    def preview_requirement(self):
        from completion import complete_activity, preview_completion
        if not self.saves or self.job:return
        index=self.completion_table.currentRow()
        if not 0<=index<len(self.completion_rows):
            self.error('Pick a completion requirement first.');return
        requirement=self.completion_rows[index]
        if not requirement.editable:
            self.error('This requirement is read-only in Vice.');return
        try:
            self.require_staged()
            preview=preview_completion(self.current(),requirement.key)
        except (ValueError, KeyError, TypeError) as exc:self.error(exc);return
        changed=next(r for r in preview['rows'] if r.key==requirement.key)
        estimate=preview['projected_percent']
        current='Unavailable' if requirement.value is None else f'{requirement.value:g}'
        target='Unavailable' if changed.value is None else f'{changed.value:g}'
        message=f'{requirement.label}: {current} → {target}'
        if estimate is not None:message+=f'\nProjected completion: {estimate:.2f}%'
        message+='\n\nStage this change?'
        if QMessageBox.question(self,tr('Completion preview'),message)!=QMessageBox.StandardButton.Yes:return
        if self.edit_current(requirement.label,lambda save:complete_activity(save,requirement.key)):
            self.refresh_completion()

    def complete_achievement_flags(self, *, include_goals=False):
        if not self.saves or self.job:return
        names=tuple(challenge_tools.GROUP_NAMES.values()) if include_goals else ('Achievements',)
        title='Mark all achievements and goals done' if include_goals else 'Mark all achievements complete'
        try:
            self.require_staged()
            counts=challenge_tools.complete_tracker_flags(self.current(),names,preview=True)
        except (ValueError, KeyError, TypeError) as exc:self.error(exc);return
        changes=sum(pending for pending,_ in counts.values())
        if not changes:
            self.statusBar().showMessage('All selected tracker groups are complete.')
            return
        details='\n'.join(f'{tr(name)}: {pending} of {total} to mark done' for name,(pending,total) in counts.items())
        message=details+'\n\nStage these save flags? PlayStation trophy unlocks are unverified.'
        if self.edit_current(title,lambda save:challenge_tools.complete_tracker_flags(save,names)):
            if self.stack.currentWidget() is self.pages[17]:self.refresh_challenges()
            self.statusBar().showMessage(f'Staged {changes} completion flags.')

    def toggle_tracker_flag(self, row, column):
        if not self.saves or self.job or column!=2 or not 0<=row<len(self.track_rows):return
        group,key,done,_=self.track_rows[row]
        if group not in challenge_tools.GROUP_NAMES.values():return
        target=tr('In progress') if done else tr('Done')
        message=f'{tr(group)} · {key:08X}: {target}'
        if self.edit_current(message,lambda save:challenge_tools.set_tracker_flag(save,group,key,not done)):
            self.refresh_challenges()

    def refresh_character_condition(self):
        from character_condition import rows
        self.condition_rows=rows(self.current()) if self.saves else []
        self.fill(self.condition_table,[(r.character,tr(r.label),
                  tr('Unavailable') if r.value is None else str(r.value),
                  f'{r.minimum:g} to {r.maximum:g}' if r.editable else '—',tr(r.note))
                  for r in self.condition_rows])
        self.mark_editable_cells(self.condition_table,2,[row.editable for row in self.condition_rows])
        self.build_condition_form()
    def cond_set_tab(self,index):
        self.cond_idx=index if type(index) is int and index in (0,1,2) else 0
        self.build_condition_form()
    def build_condition_form(self):
        '''v0.65: every field of the selected character as an editable box with its normal range.'''
        while self.cond_grid.count():
            w_=self.cond_grid.takeAt(0).widget()
            if w_ is not None:w_.hide();w_.deleteLater()
        self.cond_edits={}
        name=('Lucia','Jason','Jason and Lucia')[getattr(self,'cond_idx',0)]
        rows=[r for r in self.condition_rows if r.character==name]
        for c,h in enumerate(('Field','Value','Normal range','Notes')):self.cond_grid.addWidget(self.label(h,'section'),0,c)
        if not rows:self.cond_grid.addWidget(self.label('Open a save to see this character.' if not self.saves else 'Nothing recorded for this character.','muted'),1,0,1,4)
        for i,r in enumerate(rows,1):
            self.cond_grid.addWidget(self.label(r.label),i,0)
            e=QLineEdit('' if r.value is None else (str(r.value) if type(r.value) is int else f'{r.value:g}'));e.setEnabled(bool(r.editable));e.setMaximumWidth(160)
            e.returnPressed.connect(self.cond_apply_changes);self.cond_grid.addWidget(e,i,1);self.cond_edits[r.key]=(r,e)
            self.cond_grid.addWidget(self.label(f'{r.minimum:g} to {r.maximum:g}' if r.editable and r.minimum is not None else '—','muted'),i,2)
            note=self.label(r.note,'hint');note.setWordWrap(True);self.cond_grid.addWidget(note,i,3)
        self.cond_grid.setColumnStretch(3,1);self.cond_grid.setRowStretch(len(rows)+1,1)
        self.cond_apply.setEnabled(bool(self.saves) and any(r.editable for r in rows))
    def cond_apply_changes(self):
        if not self.saves or self.job:return
        from character_condition import apply
        changes={};name=None;past=False
        try:
            for key,(r,e) in self.cond_edits.items():
                if not r.editable:continue
                text=e.text().strip().replace(',','')
                if not text:continue
                v=int(text) if type(r.value) is int else float(text)
                if v!=r.value:changes[key]=v;name=r.character
                if r.maximum is not None and v>r.maximum:past=True   # v1.48: past the normal limit (Extended limits)
        except ValueError:
            self.error('Enter numbers only.');return
        if not changes:self.statusBar().showMessage(tr('No changes to apply'));return
        if self.edit_current('Character condition past the normal maximum' if past else 'Character condition',lambda save:apply(save,name,allow_extended=self.extended_limits.isChecked(),**changes)):
            self.refresh_character_condition();self.statusBar().showMessage(f'{name}: updated {len(changes)} field(s)')
    def cond_repair_body(self):
        """v1.48: set the body value back to 4 x strength + weight where an older edit left it wrong (it stays stuck in the game)."""
        if not self.saves or self.job:return
        import character_condition as cc
        names=['Lucia','Jason'] if self.cond_both.isChecked() or getattr(self,'cond_idx',0)==2 else [('Lucia','Jason')[getattr(self,'cond_idx',0)]]
        found={n:p for n in names for p in [cc.body_problem(self.current(),n)] if p}
        if not found:
            self.statusBar().showMessage(tr('Body: ')+', '.join(names)+tr(' already match their strength and weight; nothing to repair.'));return
        if self.edit_current('Repair body',lambda s:[cc.repair_body(s,n) for n in found]):
            self.refresh_character_condition()
            self.statusBar().showMessage('; '.join(f'{n}: body value {b} → {w} (strength {st})' for n,(st,b,w) in found.items())+'. '+tr('The body can change in the game again (gym, eating).'))
    def cond_bulk(self,past):
        if not self.saves or self.job:return
        import condition_bulk
        names=['Lucia','Jason'] if self.cond_both.isChecked() or getattr(self,'cond_idx',0)==2 else [('Lucia','Jason')[getattr(self,'cond_idx',0)]]
        log=[]
        def go(save):
            for n in names:
                if past:ch,raised=condition_bulk.past_max(save,n);log.append(f'{n}: {len(ch)} fields, {raised} pocket items -> {condition_bulk.POCKET_PAST}')
                else:ch=condition_bulk.max_all(save,n);log.append(f'{n}: {len(ch)} fields at max')
                import skills;sk=skills.max_out(save,[n])   # v0.88: skills 99, special meter 100 (raise only)
                if sk:log.append(f'{n}: skills + special meter')
            if len(names)==2:   # Both: the couple's relationship to its normal maximum too
                from character_condition import max_relationship
                r=max_relationship(save)
                if r:log.append(f'relationship {r[0]}, level {r[1]}')
        if self.edit_current('Push past max' if past else 'Max all',go):
            # v1.46 audit (PS5 tests by Save Garage): say what the game does with two of these values
            if 'Lucia' in names:log.append(tr('Lucia’s criminal profile may stay as the story set it'))
            log.append(tr('armour shows in the game only while a vest is worn (Wear the vest)'))
            self.refresh_character_condition();self.statusBar().showMessage(' · '.join(log))

    def edit_character_condition(self,item):
        from character_condition import apply
        if item.column()!=2 or not self.saves or self.job:return
        field=self.condition_rows[item.row()]
        if not field.editable:return
        try:
            value=int(item.text()) if type(field.value) is int else float(item.text())
        except ValueError:
            self.error('Enter a number in the displayed range.')
        else:
            self.edit_current(field.label,lambda save:apply(
                save,field.character,allow_extended=self.extended_limits.isChecked(),**{field.key:value}))
        self.refresh_character_condition()

    def wd_char(self):
        return (0xD058819F,0x072B3FF4)[self.wd_char_idx]
    def wd_set_char(self,index):
        self.wd_char_idx=index if type(index) is int and index in (0,1) else 0
        self.refresh_outfits(keep=False)
    def wd_names_path(self):
        saved=self.settings.value('outfit_names','')
        return str(saved) if saved else str(user_data_dir()/'Vice Outfits'/'outfit_names.json')
    def wd_load_names(self):
        if self.wd_names is None:
            try:self.wd_names=wardrobe_tools.read_names(self.wd_names_path())
            except (OSError,ValueError) as exc:self.wd_names={};self.statusBar().showMessage(f'Outfit names not loaded: {exc}')
        return self.wd_names
    def refresh_outfits(self,keep=True):
        """v0.65 Wardrobe: one character at a time; rows carry 'title' (custom or automatic name)."""
        index=self.of_table.currentRow()
        previous=self.of_rows[index] if keep and type(index) is int and 0<=index<len(self.of_rows) else None
        self.of_rows=[];self.wd_info={}
        if self.saves:
            try:self.wd_info=wardrobe_tools.overview(self.current(),self.wd_load_names(),self.of_labels)
            except Exception as e:self.statusBar().showMessage(f'No outfits: {e}')
        info=self.wd_info.get(self.wd_char()) or {}
        self.of_rows=[dict(r,name=r['title']) for r in info.get('outfits',[])]
        active=info.get('active')
        self.fill(self.of_table,[(str(r['slot']),('●  ' if r['outfit']==active else '')+r['title'],str(len(r['pieces'])) if r['pieces'] else '—') for r in self.of_rows])
        for i,r in enumerate(self.of_rows):
            item=self.of_table.item(i,1)
            if item:item.setToolTip(f"Slot {r['slot']} · outfit {r['outfit']:08X} · "+('custom name' if r['custom'] else 'automatic name')+(' · wearing now' if r['outfit']==active else ''))
        if info:
            used=sum(bool(r['pieces']) for r in self.of_rows)
            self.of_summary.setText(f"{info['character']} · {used} outfits in use · {len(self.of_rows)-used} empty slots")
            act=next((r for r in self.of_rows if r['outfit']==active),None)
            self.wd_now.setText(f"●  {act['title']}   (slot {act['slot']}, {len(act['pieces'])} pieces)" if act else tr('No active outfit recorded.'))
            extra=[n.split(' · ')[0] for _,n in info['equipped']]
            self.wd_extra.setText(('Also equipped: '+', '.join(extra)) if extra else tr('No separately equipped items.'))
        else:
            self.of_summary.setText(tr('Open a save to see your outfits.') if not self.saves else tr('No saved outfits available.'))
            self.wd_now.setText('');self.wd_extra.setText('')
        if self.of_rows:
            selected=next((i for i,r in enumerate(self.of_rows) if previous and r['outfit']==previous['outfit']),
                          next((i for i,r in enumerate(self.of_rows) if r['outfit']==active),0))
            self.of_table.selectRow(selected)
        self.of_selected();self.wd_filter()
    def of_current(self):
        i=self.of_table.currentRow()
        if type(i) is not int or not 0<=i<len(self.of_rows):raise ValueError('Pick an outfit first')
        return self.of_rows[i]
    def of_label(self,item):
        return outfit_tools.display_label(item,self.of_labels)
    def of_import_wardrobe(self):
        if not self.saves or self.job:
            return
        try:
            row = self.of_current()
        except ValueError as exc:
            self.error(exc)
            return
        names = [name for name in self.saves if name != self.slots.currentText()]
        if not names:
            self.error('Open a ZIP with another slot to use as a wardrobe donor.')
            return
        labels = slot_labels(names)
        choice, accepted = QInputDialog.getItem(
            self, tr('Import wardrobe'), f'{row["character"]} · import from another slot', labels, 0, False)
        if not accepted or choice not in labels:
            return
        donor = self.saves[names[labels.index(choice)]]
        imported = []
        if self.edit_current('Import wardrobe clothes', lambda save: imported.append(
                outfit_tools.import_wardrobe(save, donor, row['char']))):
            self.refresh_outfits()
            self.statusBar().showMessage(f'Imported {imported[0]} wardrobe pieces for {row["character"]}.')

    def of_unlock_clothing(self):
        """v0.67 (experimental): every garment the game is known to write, for Jason and Lucia."""
        if not self.saves or self.job:
            return
        added = []
        if self.edit_current('Unlock all clothing', lambda save: added.extend(
                outfit_tools.unlock_all_clothing(save, char) for char in outfit_tools.CHARACTERS)):
            self.refresh_outfits()
            spare = sum(n for _, n in added)
            self.statusBar().showMessage(f'Unlocked {sum(a for a, _ in added):,} garments'
                                         + (f'; {spare:,} did not fit the inventory.' if spare else '.'))

    def of_story_hair(self,choice=None):
        """v0.97: give Lucia a story hairstyle (story_hair.py); choice=(style id, colour) skips the dialog (tests)."""
        if not self.saves or self.job:return
        import story_hair
        if choice is None:
            names=list(story_hair.STYLES.values())
            pick,ok=QInputDialog.getItem(self,tr("Lucia's story hair"),tr('Hairstyle:'),names,0,False)
            if not ok:return
            col,ok=QInputDialog.getItem(self,tr("Lucia's story hair"),tr('Hair colour:'),['Keep her colour','Story colour (dark)'],0,False)
            if not ok:return
            choice=(next(h for h,n in story_hair.STYLES.items() if n==pick),'story' if col.startswith('Story') else 'keep')
        n=[0]
        if self.edit_current("Lucia's story hair",lambda s:n.__setitem__(0,story_hair.set_style(s,*choice))):
            self.refresh_outfits();self.statusBar().showMessage(f"Lucia's hair: {story_hair.STYLES[choice[0]]}" if n[0] else "Lucia already has that hair")
    def of_take_off_extras(self):
        """v1.00: take off items worn outside the outfit (worn_extras.py), for the selected character."""
        if not self.saves or self.job:return
        import worn_extras, outfits as _o
        found=[(cid,i) for cid in _o.CHARACTERS for _,i in worn_extras.worn_outside(self.current(),cid)]
        if not found:self.statusBar().showMessage('Nothing is worn outside the outfits');return
        n=[0]
        def go(s):
            for cid in _o.CHARACTERS:n[0]+=worn_extras.take_off(s,cid)
        if self.edit_current('Take off items worn outside the outfit',go):
            self.refresh_outfits();self.statusBar().showMessage(f'Took off {n[0]}: '+', '.join(f"{_o.CHARACTERS[c]}: {worn_extras.label(i)}" for c,i in found)[:200])
    def of_wear_vest(self):
        """v0.67 (experimental): put on each character's owned vest (flag + worn outfit entry, as the game writes)."""
        if not self.saves or self.job:
            return
        done, notes = [], []
        def go(save):
            for char, name in outfit_tools.CHARACTERS.items():
                try:
                    if outfit_tools.wear_vest(save, char):
                        done.append(name)
                except ValueError as exc:
                    notes.append(str(exc))
        if self.edit_current('Wear the vest', go):
            self.refresh_outfits()
            msg = (f"Vest worn: {', '.join(done)}." if done else 'Vests already worn.') + (' ' + ' '.join(notes) if notes else '')
            self.statusBar().showMessage(msg)

    def of_copy_outfits(self, donor_name=None):
        """v0.66 (experimental): copy another open slot's saved outfits into this slot's empty outfit slots."""
        if not self.saves or self.job:
            return
        names = [name for name in self.saves if name != self.slots.currentText()]
        if not names:
            self.error('Open a ZIP with another slot to copy outfits from.')
            return
        if donor_name is None:
            labels = slot_labels(names)
            choice, accepted = QInputDialog.getItem(
                self, tr('Copy saved outfits'), tr("Copy that slot's outfits (both characters) into this slot's empty outfit slots. Outfits this slot already has are skipped."), labels, 0, False)
            if not accepted or choice not in labels:
                return
            donor_name = names[labels.index(choice)]
        donor = self.saves[donor_name]
        done = []
        if self.edit_current('Copy saved outfits', lambda save: done.extend(outfit_tools.copy_outfits_from(save, donor))):
            self.refresh_outfits()
            self.statusBar().showMessage(f'Copied {len(done)} outfit(s) into empty slots.')

    def of_edit_equipped(self):
        if not self.saves or self.job:
            return
        try:
            row = self.of_current()
            char = row['char']
            save = self.current()
            current = outfit_tools.equipped_records(save, char)
        except (ValueError, KeyError) as exc:
            self.error(exc)
            return
        donors = []
        for name, donor in self.saves.items():
            if donor is save:
                continue
            try:
                records = outfit_tools.equipped_records(donor, char, original=True)
            except (KeyError, ValueError):
                continue
            donors.append((name, donor, records))
        choices = {}
        catalogue = outfit_tools.catalogue()
        equipped = [outfit_tools.equipped_item(record) for _, _, record in current]
        for index, item in enumerate(equipped):
            if item not in catalogue:
                continue
            alternatives = {}
            for name, donor, records in donors:
                if len(records) != len(current):
                    continue
                new = outfit_tools.equipped_item(records[index][2])
                if new not in equipped and new in catalogue:
                    alternatives[f'{self.of_label(new)} · {Path(name).name}'] = donor
            if alternatives:
                choices[f'{self.of_label(item)} · position {index+1}'] = (index, alternatives)
        if not choices:
            self.error('No matching equipped donor pieces in the other slots. Open a ZIP with different outfits for this character.')
            return
        choice, ok = QInputDialog.getItem(self,tr('Edit equipped clothing'),row['character'],list(choices),0,False)
        if not ok or choice not in choices:
            return
        index, alternatives = choices[choice]
        replacement, ok = QInputDialog.getItem(self,tr('Replace equipped garment'),tr('Piece from another slot'),list(alternatives),0,False)
        if ok and replacement in alternatives:
            self.of_edit('Replace equipped garment',lambda save,row:outfit_tools.replace_equipped(
                save,alternatives[replacement],row['char'],index))
    def of_import_labels(self):
        path,_=QFileDialog.getOpenFileName(self,'Import clothing record labels','','TSV files (*.tsv);;All files (*)')
        if not path:return
        try:
            labels=outfit_tools.read_labels(path)
        except (OSError,ValueError) as exc:
            self.error(exc);return
        self.of_labels=labels
        self.refresh_outfits()
        self.of_selected()
        self.statusBar().showMessage(f'Loaded {len(labels):,} clothing labels for this session')
    def of_selected(self,*_):
        try:r=self.of_current()
        except ValueError:
            self.of_empty_hint.hide();self.wd_title.setText(tr('Pick an outfit'));self.wd_sub.setText('')
            self.fill(self.of_pieces,[]);return
        active=self.wd_info.get(r['char'],{}).get('active')
        self.wd_title.setText(str(r['title']));self.wd_sub.setText((f"OUTFIT SLOT {r['slot']}"+('   ·   WEARING NOW' if r['outfit']==active else '')))   # v1.11
        self.of_empty_hint.setText(tr('This slot is empty. Search clothing on the right to equip pieces, or load a saved outfit.'))
        self.of_empty_hint.setVisible(not r['pieces'])
        def slot(cid):
            row=garment_names.GARMENTS.get(cid)
            n=name_tools.NAMES.get(row[1]) if row and row[1] else None
            return n.replace('slotid_wardrobe_','').replace('_',' ').capitalize() if n else '—'
        who=' · '+r['character']
        self.fill(self.of_pieces,[(wardrobe_tools.piece_name(p,self.of_labels).replace(who,''),slot(p),'') for p,_ in r['pieces']])
        for index,(piece,kind) in enumerate(r['pieces']):
            item=self.of_pieces.item(index,0)
            if item:item.setToolTip(f'{piece:08X} · type {kind:08X} · double-click, then pick a replacement')
            b=QPushButton(tr('Unequip'));b.setMinimumHeight(30);b.setFixedWidth(96);b.clicked.connect(lambda _=False,c=piece:self.wd_unequip(c))
            self.of_pieces.setCellWidget(index,2,b)
        self.wd_mark_results()
    def wd_filter(self,*_):
        from PyQt6.QtWidgets import QListWidgetItem
        self.wd_results.clear()
        if not self.saves:self.wd_count.setText('');return
        text=self.wd_search.text();text=text if isinstance(text,str) else ''
        hits=wardrobe_tools.search(self.wd_char(),text,self.wd_unnamed.isChecked() is True)
        self.wd_hits=[(cid,name.replace(' · Lucia','').replace(' · Jason','')) for cid,name in hits]
        for cid,name in self.wd_hits:
            it=QListWidgetItem(name);it.setData(Qt.ItemDataRole.UserRole,cid)
            it.setToolTip(f'{cid:08X} · '+(garment_names.code(cid) or 'kit record'));self.wd_results.addItem(it)
        self.wd_count.setText(f"{len(hits):,} matching pieces for {('Lucia','Jason')[self.wd_char_idx]}")
        self.wd_mark_results()
    def wd_mark_results(self):
        try:have={p for p,_ in self.of_current()['pieces']}
        except ValueError:have=set()
        for i,(cid,label) in enumerate(getattr(self,'wd_hits',[])):
            it=self.wd_results.item(i)
            if it is not None:it.setText(('✓ ' if cid in have else '')+label)
    def wd_picked(self):
        it=self.wd_results.currentItem()
        if it is None:raise ValueError('Pick a clothing piece in the Quick equip list first')
        return it.data(Qt.ItemDataRole.UserRole)
    def wd_unequip(self,cid):
        self.of_edit('Unequip clothing',lambda s,r:wardrobe_tools.unequip(s,r['char'],r['outfit'],cid))
    def wd_wear(self):
        try:r=self.of_current()
        except ValueError as e:self.error(e);return
        if r['outfit']==self.wd_info.get(r['char'],{}).get('active'):
            self.statusBar().showMessage(f"{r['character']} already wears {r['title']}");return
        self.of_edit('Wear outfit',lambda s,r:wardrobe_tools.wear(s,r['char'],r['outfit']))
    def wd_rename(self):
        try:r=self.of_current()
        except ValueError as e:self.error(e);return
        name,ok=QInputDialog.getText(self,tr('Rename outfit'),tr('Name (leave empty for the automatic name)'),text=r['title'] if r['custom'] else '')
        if not ok:return
        path=self.wd_names_path()
        try:
            new=wardrobe_tools.rename(self.wd_load_names(),r['char'],r['outfit'],name)
            Path(path).parent.mkdir(parents=True,exist_ok=True);wardrobe_tools.write_names(path,new);self.wd_names=new
        except (OSError,ValueError) as exc:self.error(exc);return
        self.refresh_outfits();self.statusBar().showMessage(f'Saved outfit name to {path}')
    def wd_names_file(self):
        path,_=QFileDialog.getSaveFileName(self,tr('Outfit names file'),self.wd_names_path(),'Outfit names (*.json)',options=QFileDialog.Option.DontConfirmOverwrite)
        if not path:return
        self.settings.setValue('outfit_names',path);self.wd_names=None;self.refresh_outfits()
        self.statusBar().showMessage(f'Outfit names file: {path}')
    def wd_swap(self):
        try:r=self.of_current()
        except ValueError as e:self.error(e);return
        others=[x for x in self.of_rows if x['outfit']!=r['outfit']]
        labels=[f"Slot {x['slot']} · {x['title']}" for x in others]
        choice,ok=QInputDialog.getItem(self,tr('Swap outfits'),f"Swap slot {r['slot']} ({r['title']}) with:",labels,0,False)
        if not ok or choice not in labels:return
        other=others[labels.index(choice)]['outfit']
        self.of_edit('Swap outfits',lambda s,r:wardrobe_tools.swap(s,r['char'],r['outfit'],other))
    def of_edit(self,name,fn):
        try:r=self.of_current()
        except ValueError as e:self.error(e);return
        if self.edit_current(name,lambda s:fn(s,r)):self.refresh_outfits();self.statusBar().showMessage(f"{name}: {r['character']} · {r['name']}")
    def of_piece(self):
        try:r=self.of_current()
        except ValueError:return None
        j=self.of_pieces.currentRow()
        if not 0<=j<len(r['pieces']):raise ValueError('Pick a piece in the right-hand list first')
        return r['pieces'][j][0]
    def of_add(self):
        try:c=self.wd_picked()
        except ValueError as e:self.error(e);return
        self.of_edit('Equip clothing',lambda s,r:wardrobe_tools.equip(s,r['char'],r['outfit'],c))
    def edit_outfit_piece_cell(self,row,column):
        if column!=0 or not self.saves or self.job:return
        try:outfit=self.of_current()
        except ValueError:return
        if 0<=row<len(outfit['pieces']):
            self.wd_search.setFocus();self.statusBar().showMessage(tr('Pick a replacement in Quick equip, then press Replace selected.'))
    def of_replace(self):
        try:c=self.wd_picked();old=self.of_piece()
        except ValueError as e:self.error(e);return
        self.of_edit('Replace clothing piece',lambda s,r:outfit_tools.replace_piece(s,r['char'],r['outfit'],old,c))
    def of_load_kit(self):
        try:r=self.of_current()
        except ValueError as e:self.error(e);return
        kits=sorted(outfit_tools.kits().items())
        labels=[f'Kit {k:08X} · {len(p)} pieces' for k,p in kits]
        choice,ok=QInputDialog.getItem(self,tr('Load a game outfit kit'),tr('Kits come from the game data for every character and NPC'),labels,0,False)
        if not ok or choice not in labels:return
        k,pieces=kits[labels.index(choice)]
        lines='\n'.join(wardrobe_tools.piece_name(item,self.of_labels) for item,_ in pieces[:25])
        if QMessageBox.question(self,tr('Load outfit kit'),f"Replace the {len(r['pieces'])} pieces in slot {r['slot']} with kit {k:08X}?\n\n{lines}")!=QMessageBox.StandardButton.Yes:return
        self.of_edit('Load outfit kit',lambda s,r:outfit_tools.load_kit(s,r['char'],r['outfit'],k))
    def copy_outfit_code(self):
        """v0.66: the selected outfit as a VICEOUTFIT1: code (paste it in any save's Paste a code box)."""
        try:row=self.of_current();code=outfit_tools.outfit_code(row)
        except ValueError as e:self.error(e);return
        QApplication.clipboard().setText(code);self.statusBar().showMessage(f"Copied a share code for {row['character']}'s outfit ({len(code)} characters).")
    def of_save_preset(self):
        try:
            row=self.of_current()
            self.require_staged()
        except ValueError as exc:self.error(exc);return
        name,ok=QInputDialog.getText(self,'Save outfit preset','Preset name',text=row['name'])
        if not ok:return
        path,_=QFileDialog.getSaveFileName(self,'Save outfit preset',str(self.source.parent/'outfit.json'),'Outfit preset (*.json)')
        if not path:return
        try:outfit_tools.save_preset(path,row,name.strip())
        except (OSError,ValueError) as exc:self.error(exc);return
        self.statusBar().showMessage(f'Saved outfit preset to {path}')
    def of_load_preset(self):
        try:
            row=self.of_current()
            self.require_staged()
        except ValueError as exc:self.error(exc);return
        path,_=QFileDialog.getOpenFileName(self,'Load outfit preset',str(self.source.parent),'Outfit preset (*.json)')
        if not path:return
        try:
            preset=outfit_tools.read_preset(path)
            if preset['character']!=row['char']:
                raise ValueError(f"This preset belongs to {outfit_tools.CHARACTERS[preset['character']]}")
        except (OSError,ValueError,RecursionError) as exc:self.error(exc);return
        def describe(pieces):
            return '\n'.join(f'{self.of_label(item)}  ·  {kind:08X}' for item,kind in pieces) or 'Empty'
        message=(f"Replace {row['character']}’s {row['name']} with {preset['name']}?\n\n"
                 f"Current outfit\n{describe(row['pieces'])}\n\nPreset\n{describe(preset['pieces'])}")
        if QMessageBox.question(self,tr('Load outfit preset'),message)!=QMessageBox.StandardButton.Yes:return
        self.of_edit('Load outfit preset',lambda save,r:outfit_tools.apply_preset(save,r['char'],r['outfit'],preset))
    def of_copy(self):
        try:r=self.of_current()
        except ValueError as e:self.error(e);return
        others=[x for x in self.of_rows if x['char']==r['char'] and x['outfit']!=r['outfit']]
        if not others:self.error(ValueError('This character has no other saved outfit to copy into'));return
        labels=[x['name'] for x in others]
        choice,ok=QInputDialog.getItem(self,'Copy outfit',f"Copy {r['name']} over which {r['character']} outfit?",labels,0,False)
        if not ok or choice not in labels:return
        dst=others[labels.index(choice)]['outfit']
        self.of_edit('Copy outfit',lambda s,r:outfit_tools.copy_outfit(s,r['char'],r['outfit'],dst))
    def grant_garages(self, ids=None):
        """v0.69: give garages with the game's bought-garage records (property_grants.py)."""
        if not self.saves or self.job:return
        import property_grants as pg
        try:rows=[r for r in pg.status(self.current()) if r[2]!='owned']
        except Exception as e:self.error(e);return
        if not rows:QMessageBox.information(self,tr('Grant garages'),tr('This slot already owns every garage the editor can grant.'));return
        if ids is None:
            from PyQt6.QtWidgets import QDialog,QDialogButtonBox,QListWidget,QListWidgetItem,QVBoxLayout
            from PyQt6.QtCore import Qt
            d=QDialog(self);d.setWindowTitle(tr('Grant garages'));lay=QVBoxLayout(d)
            lay.addWidget(self.label('Tick the garages to give. "Unlocked only" garages show as unlocked but have no parking yet.','hint'))
            lst=QListWidget();lay.addWidget(lst)
            for pid,label,st in rows:
                it=QListWidgetItem(f'{label}  ({st})');it.setData(Qt.ItemDataRole.UserRole,pid);it.setCheckState(Qt.CheckState.Checked);lst.addItem(it)
            bb=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);bb.accepted.connect(d.accept);bb.rejected.connect(d.reject);lay.addWidget(bb)
            if d.exec()!=QDialog.DialogCode.Accepted:return
            ids=[lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(lst.count()) if lst.item(i).checkState()==Qt.CheckState.Checked]
        n=[]
        if self.edit_current('Grant garages',lambda s:n.append(pg.grant(s,ids))):
            self.refresh_scooter();self.statusBar().showMessage(f'{n[0]} garage(s) granted. Use Move to garage to park cars there.')
    def refresh_scooter(self):
        i=self.sb_table.currentRow();keep=(self.sb_rows[i]['group'],self.sb_rows[i]['uid']) if 0<=i<len(getattr(self,'sb_rows',[])) else None   # v1.25 keep the pick
        self.sb_rows=[]
        self.sb_garages=[]
        self.sb_sources=set()
        if self.saves:
            try:
                self.sb_rows=vehicle_tools.scooter_bros(self.current())
                self.sb_garages=vehicle_tools.garages(self.current())
                self.sb_sources=vehicle_tools.garage_move_sources(self.current())
            except Exception as e:
                self.statusBar().showMessage(str(e))
        if not self.sb_model.entries:
            self.sb_models=sorted(vehicle_tools.swap_models(),key=lambda m:m[1].lstrip("'0123456789 ").lower())
            self.sb_model.set_entries(vehicle_tools.model_picker_entries(self.sb_models))
        places=list(dict.fromkeys([r['where'] for r in self.sb_rows]+[g['name'] for g in self.sb_garages]))
        if self.sb_where not in places:
            self.sb_where=None
        self.sb_chips.set_chips([(w,w) for w in places],self.sb_where)
        self.sb_garage.set_entries([(f"{g['name']}  ·  {tr('Empty space')}  ·  0x{g['id']:08X}",g['id'],None)
                                    for g in self.sb_garages if g['empty_space']])
        self.fill(self.sb_table,[(r['model_name'],r['where'],r['plate'] or '—',r['driver'] or '—',r['slot']) for r in self.sb_rows])
        self.filter_sb()
        k=next((n for n,r in enumerate(self.sb_rows) if (r['group'],r['uid'])==keep),-1) if keep else -1
        if k>=0 and not self.sb_table.isRowHidden(k):self.sb_table.selectRow(k)
        inside=sum(r['where']!='Out in the world' for r in self.sb_rows)
        self.sb_big.setText(f"{len(self.sb_rows)} VEHICLES · {inside} IN GARAGES" if self.saves else tr('OPEN A SAVE TO SEE YOUR VEHICLES'))
        self.sb_picked()
    def sb_picked(self):
        '''v1.25: the panel shows the picked vehicle: model, plate badge, where, slot and last driver.'''
        i=self.sb_table.currentRow();ok=bool(self.sb_table.selectionModel().selectedRows()) and 0<=i<len(self.sb_rows) and not self.sb_table.isRowHidden(i)
        r=self.sb_rows[i] if ok else None
        self.sb_title.setText(r['model_name'] if r else tr('Pick a vehicle on the left'))
        sp=friendly_space(r['slot']) if r else '';self.sb_sub.setText((r['where']+(f' · {sp}' if sp.startswith('Space') else '')).upper() if r else '')   # unnamed slot hashes stay out
        self.sb_plate.setText((r['plate'] or '').strip() if r else '');self.sb_plate.setVisible(bool(r and (r['plate'] or '').strip()))
        self.sb_facts.setText(f"{tr('Last driver')}: {r['driver'] or '—'}" if r else '')
        for x in (self.sb_swap_btn,self.sb_edit_btn):x.setEnabled(bool(r) and bool(self.saves))
        self.update_sb_move()

    def pick_sb_where(self,where):
        self.sb_where=where
        self.sb_chips.select(where)
        self.filter_sb()

    def filter_sb(self):
        for i,row in enumerate(self.sb_rows):
            self.sb_table.setRowHidden(i,bool(self.sb_where) and row['where']!=self.sb_where)
        self.update_sb_move()
        if self.sb_where:
            garage=next((g for g in self.sb_garages if g['name']==self.sb_where),None)
            if garage and not garage['count']:
                summary=tr('Owned garage · Empty space') if garage['empty_space'] else tr('Owned garage · Storage unavailable')
            else:
                summary=f"{self.sb_where} · {sum(r['where']==self.sb_where for r in self.sb_rows)}"
        elif self.saves:
            inside=sum(r['where']!='Out in the world' for r in self.sb_rows)
            summary=f"{len(self.sb_rows)} {tr('vehicles')} · {inside} {tr('in garages')} · {len(self.sb_garages)} {tr('owned garages')}"
        else:
            summary=tr('Open a save to see your vehicles.')
        self.sb_summary.setText(summary)

    def update_sb_move(self,*_):
        index=self.sb_table.currentRow()
        if not isinstance(index,int) or not 0<=index<len(self.sb_rows) or self.sb_table.isRowHidden(index):
            self.sb_move.setEnabled(False)
            return
        vehicle=self.sb_rows[index]
        try:
            destination=self.sb_garage.picked(tr('an empty garage'))
        except ValueError:
            destination=None
        valid=(vehicle['group'],vehicle['uid']) in self.sb_sources and any(
            g['id']==destination and g['empty_space'] and g['container'].group==vehicle['group'] for g in self.sb_garages)
        self.sb_move.setEnabled(valid)

    def apply_sb_garage(self):
        index=self.sb_table.currentRow()
        if not 0<=index<len(self.sb_rows) or self.sb_table.isRowHidden(index):
            return
        vehicle=self.sb_rows[index]
        try:
            destination=self.sb_garage.picked(tr('an empty garage'))
        except ValueError as e:
            self.error(e)
            return
        if self.edit_current('Move vehicle to garage',
                             lambda save:vehicle_tools.move_to_garage(save,vehicle['group'],vehicle['uid'],destination)):
            self.sb_where=vehicle_tools.garage_name(destination)
            self.refresh_scooter()
            self.statusBar().showMessage(tr('Vehicle moved to garage'))

    def apply_sb_swap(self):
        i=self.sb_table.currentRow()
        if not 0<=i<len(self.sb_rows):self.error(ValueError('Pick a vehicle first'));return
        try:k=self.sb_model.picked('a model')
        except ValueError as e:self.error(e);return
        v=self.sb_rows[i];m,n,_=self.sb_models[k]
        # v1.25: no confirm pop-up; Undo takes it back
        if self.edit_current('Vehicle model',lambda s:vehicle_tools.swap_model(s,v['group'],v['uid'],m)):self.refresh_scooter();self.statusBar().showMessage(f'Vehicle changed to {n}')
    def sb_open_vehicles(self):
        index=self.sb_table.currentRow()
        if not 0<=index<len(self.sb_rows) or self.sb_table.isRowHidden(index):
            self.error('Pick a vehicle first.')
            return
        source=self.sb_rows[index]
        self.nav_pick(9,None)
        self.vehicle_filter.clear()
        row=next((i for i,vehicle in enumerate(self.vehicle_rows)
                  if (vehicle['group'],vehicle['uid'])==(source['group'],source['uid'])),-1)
        if row<0:
            self.error('This vehicle record is unavailable in Vehicles.')
            return
        self.vehicle_table.selectRow(row)
        self.vehicle_table.scrollToItem(self.vehicle_table.item(row,0))
    def refresh_gamedb(self):
        '''v0.38: Game data page. Works without an open save (the tables are part of the editor).'''
        import gamedb
        if not self.gdb_tables:
            self.gdb_tables=gamedb.tables();self.gdb_usage=gamedb.usage()
            self.gdb_pick.set_entries([(f'{lab}  ({len(rows):,})',k,lab.split(' · ')[0]) for k,(_,lab,_,_,_,rows) in enumerate(self.gdb_tables)])
        self.show_gamedb()
    def show_gamedb(self,*_):
        i=self.gdb_pick.current_data();i=i if isinstance(i,int) else 0   # stub Qt returns placeholders
        if not 0<=i<len(self.gdb_tables):return
        tid,lab,m,name,cols,rows=self.gdb_tables[i];q=self.gdb_filter.text().strip().lower()
        view=[r for r in rows if not q or q in ' '.join(r).lower()]
        from theme import FastTable
        if isinstance(self.gdb_table,FastTable):self.gdb_table.rows_model.headers=list(cols)
        self.fill(self.gdb_table,view)
        users=', '.join(self.gdb_usage.get((m,name),[])) or 'not used'
        self.gdb_info.setText(f'{len(view):,} of {len(rows):,} rows  ·  table {tid}  ·  used by: {users}')
    def export_gamedb(self):
        import gamedb
        d=QFileDialog.getExistingDirectory(self,'Export game data (SQLite + CSV) to folder',self.settings.value('folder',''))
        if not d:return
        try:n,rows=gamedb.export(str(Path(d)/'Vice_Database'));QMessageBox.information(self,tr('Game data'),f'Exported {n} tables ({rows:,} rows) to {Path(d)/"Vice_Database"}')
        except Exception as e:self.error(e)
    def refresh_challenges(self):
        keep={self.chal_rows[ix.row()][0] for ix in self.chal_table.selectionModel().selectedRows() if ix.row()<len(self.chal_rows)} if getattr(self,'chal_rows',None) else set()   # v1.22 keep picks
        self.chal_rows=[]
        if self.saves:
            try:self.chal_rows=[r for r in challenge_tools.rows(self.current()) if r[5]]
            except Exception as e:self.statusBar().showMessage(str(e))
        groups=list(dict.fromkeys(r[1] for r in self.chal_rows));self.chal_chips.set_chips([(g,g) for g in groups],self.chal_cat)
        self.fill(self.chal_table,[(t,g,d,'✓' if done else '—') for _,g,t,d,done,_ in self.chal_rows]);self.filter_chal()
        self.track_rows=[]
        if self.saves:
            try:self.track_rows=challenge_tools.trackers(self.current())
            except (ValueError, KeyError, TypeError) as exc:self.statusBar().showMessage(str(exc))
        self.fill(self.track_table,[(tr(g),f'{h:08X}',tr('Done') if d else tr('In progress'),t or '—')
                                    for g,h,d,t in self.track_rows])
        counts={}
        for group,_,done,_ in self.track_rows:
            completed,total=counts.get(group,(0,0))
            counts[group]=(completed+done,total+1)
        self.track_summary.setText(' · '.join(f'{tr(group)} {done}/{total}' for group,(done,total) in counts.items()))
        done=sum(bool(r[4]) for r in self.chal_rows);self.chal_summary.setText(f'{done} of {len(self.chal_rows)} challenges completed' if self.chal_rows else 'Open a save to see your challenges.')
        self.chal_big.setText(f'{done} / {len(self.chal_rows)} CHALLENGES DONE' if self.chal_rows else tr('OPEN A SAVE TO SEE YOUR CHALLENGES'));self.chal_bar.setMaximum(max(1,len(self.chal_rows)));self.chal_bar.setValue(done)
        if keep:
            from PyQt6.QtCore import QItemSelectionModel
            sm=self.chal_table.selectionModel();sm.clearSelection()
            for k,r in enumerate(self.chal_rows):
                if r[0] in keep:sm.select(self.chal_table.model().index(k,0),QItemSelectionModel.SelectionFlag.Select|QItemSelectionModel.SelectionFlag.Rows)
        self.chal_picked()
    def chal_picked(self):
        '''v1.22: the panel shows the one picked challenge (with what to do), or how many are picked.'''
        rows=[r for r in sorted({ix.row() for ix in self.chal_table.selectionModel().selectedRows() if not self.chal_table.isRowHidden(ix.row())}) if r<len(self.chal_rows)]
        if len(rows)==1:
            _,g,t,d,done,_=self.chal_rows[rows[0]];self.chal_title.setText(t);self.chal_sub.setText(str(g).upper());self.chal_goal.setText(d or '')
            self.chal_state.setText(tr('DONE') if done else tr('NOT DONE YET'));self.chal_state.setProperty('found',bool(done))
        elif rows:
            on=sum(bool(self.chal_rows[r][4]) for r in rows);self.chal_title.setText(f'{len(rows)} SELECTED');self.chal_goal.setText('')
            self.chal_sub.setText(', '.join(sorted({self.chal_rows[r][1] for r in rows}))[:80].upper())
            self.chal_state.setText(f'{on} DONE · {len(rows)-on} NOT DONE');self.chal_state.setProperty('found',on==len(rows))
        else:self.chal_title.setText(tr('Pick one or more on the left'));self.chal_sub.setText('');self.chal_goal.setText('')
        self.chal_state.setVisible(bool(rows));self.chal_state.style().unpolish(self.chal_state);self.chal_state.style().polish(self.chal_state)
        self.chal_do.setEnabled(bool(self.saves) and bool(rows))
    def pick_chal_cat(self,g):self.chal_cat=g;self.chal_chips.select(g);self.filter_chal()
    def filter_chal(self,*_):
        n=0
        for i,r in enumerate(self.chal_rows):show=not self.chal_cat or r[1]==self.chal_cat;self.chal_table.setRowHidden(i,not show);n+=show
        self.chal_count.setText(f'{n} shown')
        if hasattr(self,'chal_title'):self.chal_picked()
    def complete_challenges(self,shown):
        if shown:idx=[i for i in range(len(self.chal_rows)) if not self.chal_table.isRowHidden(i)]
        else:idx=sorted({ix.row() for ix in self.chal_table.selectionModel().selectedRows()})
        records=[self.chal_rows[i] for i in idx if 0<=i<len(self.chal_rows)]
        if not records:self.statusBar().showMessage(tr('Pick challenges to complete.'));return
        ids=[entry[0] for entry in records]   # v1.22: no confirm pop-up; Undo takes it back
        n=[0]
        def go(s):n[0]=challenge_tools.complete(s,ids)
        if self.edit_current('Complete challenges',go):
            self.refresh_challenges()
            self.statusBar().showMessage(f'Completed {n[0]} challenge(s) and synced the challenge counts.' if n[0] else 'Challenge counts synced.')
    def refresh_vehicles(self):
        keep=None   # v1.10: keep the picked car picked after an edit
        i=self.vehicle_table.currentRow() if hasattr(self,'vehicle_table') else -1
        if type(i) is int and 0<=i<len(getattr(self,'vehicle_rows',[])):keep=(self.vehicle_rows[i]['group'],self.vehicle_rows[i]['uid'])
        self.vehicle_rows=[]
        if self.saves:
            try:self.vehicle_rows=vehicle_tools.vehicles(self.current())
            except Exception as e:self.statusBar().showMessage(str(e))
        specials={(d['group'],d['uid']):d for d in (vehicle_share.details(self.current()) if self.saves else [])}
        self.fill(self.vehicle_table,[((v['model_name'] or v['model'])+(f" → {v['calls_in']}" if v.get('calls_in') else ''),v['plate'].strip() if v['plate'] else 'no plate',friendly_storage(v['storage']),friendly_space(v['slot']),(specials.get((v['group'],v['uid'])) or {}).get('preset_name') or '—',v['payload'] or '—') for v in self.vehicle_rows])
        self.filter_vehicles()
        self.vehicle_selected(-1)
        if keep:
            j=next((k for k,v in enumerate(self.vehicle_rows) if (v['group'],v['uid'])==keep),-1)
            if j>=0 and not self.vehicle_table.isRowHidden(j):self.vehicle_table.selectRow(j)
    def vehicle_current(self):
        i=self.vehicle_table.currentRow()
        if type(i) is not int or not 0<=i<len(self.vehicle_rows):raise ValueError('Pick a vehicle first')
        return self.vehicle_rows[i]
    def apply_space(self):
        try:v=self.vehicle_current();n=int(self.space_box.currentText())
        except ValueError as e:self.error(e);return
        if self.edit_current('Vehicle space',lambda s:vehicle_share.set_space(s,v['group'],v['uid'],n)):
            self.refresh_vehicles();self.statusBar().showMessage(f"{v['model_name']} moved to space {n}")
    def copy_vehicle_code(self):
        try:v=self.vehicle_current();code=vehicle_share.share_code(self.current(),v['group'],v['uid'])
        except ValueError as e:self.error(e);return
        QApplication.clipboard().setText(code)
        self.statusBar().showMessage(f"Copied a share code for {vehicle_share.describe_code(code)} ({len(code):,} characters)")
    def insert_vehicle_code(self):
        if not self.saves or self.job:return
        code,ok=QInputDialog.getMultiLineText(self,tr('Insert vehicle from code'),tr('Paste a VICECAR1: code (copied with Copy share code):'),QApplication.clipboard().text() if QApplication.clipboard().text().startswith(vehicle_share.PREFIX) else '')
        if not ok or not code.strip():return
        self.insert_vehicle_into_storage(code)

    def insert_vehicle_model(self):
        if not self.saves or self.job:
            return
        entries = []
        for member, save in self.saves.items():
            if vehicle_tools.PAYLOAD_BLOCK not in save.entries:
                continue
            for car in vehicle_tools.vehicles(save):
                label = f'{car["model_name"] or car["model"]} · {car["model"]} · {car["plate"] or "No plate"}'
                entries.append((label, (member, car['group'], car['uid']), friendly_slot(member)))
        if not entries:
            self.error('No vehicle templates in the opened archive.')
            return
        choice = self.choose_catalog_entry('Add vehicle by model', entries)
        if choice is None:
            return
        member, group, uid = choice
        try:
            code = vehicle_share.share_code(self.saves[member], group, uid)
        except ValueError as exc:
            self.error(exc)
            return
        self.insert_vehicle_into_storage(code)

    def insert_vehicle_into_storage(self, code):
        try:
            what=vehicle_share.describe_code(code);places=vehicle_share.storages(self.current())
            if not places:raise ValueError('This save has no vehicle storage to insert into')
        except ValueError as e:self.error(e);return
        labels=[f'{friendly_storage(label)} ({p & 0xffffffff:08X})' for _,p,label in places]
        choice=ask_choose(self,tr('Insert vehicle'),what+'\n\nPut it in:',labels)   # v1.45: in-window question
        if choice not in labels:return
        g,p,_=places[labels.index(choice)];n=int(self.space_box.currentText())
        if self.edit_current('Insert vehicle',lambda s:vehicle_share.insert_code(s,code,g,p,n)):
            self.refresh_vehicles();self.statusBar().showMessage(f'Inserted {what}. Its plate is NEW1; change it on the Vehicles page.')
    def filter_vehicles(self,*_):
        query=self.vehicle_filter.text()
        words=query.casefold().split() if isinstance(query,str) else []
        for row, vehicle in enumerate(self.vehicle_rows):
            text=" ".join(str(vehicle[k] or '') for k in ('model_name','model','plate','storage','slot','payload','preset')).casefold()
            self.vehicle_table.setRowHidden(row,not all(word in text for word in words))
        index=self.vehicle_table.currentRow()
        if isinstance(index,int) and 0<=index<len(self.vehicle_rows) and self.vehicle_table.isRowHidden(index):
            self.vehicle_table.setCurrentCell(-1,-1)
        self.show_vehicle_detail(self.vehicle_table.currentRow())
    def vehicle_selected(self,i,*_):
        valid=bool(self.saves) and 0<=i<len(self.vehicle_rows) and self.vehicle_rows[i]['plate'] is not None
        self.vehicle_index=i if 0<=i<len(self.vehicle_rows) else -1;self.refresh_mods()
        if type(i) is int and 0<=i<len(self.vehicle_rows):
            n=vehicle_share.space_number(self.vehicle_rows[i]['slot'])
            if n in vehicle_share.SPACES and hasattr(self,'space_box'):self.space_box.setCurrentIndex(vehicle_share.SPACES.index(n))
        self.plate_apply.setEnabled(valid);self.plate_value.setEnabled(any(v['plate'] is not None for v in self.vehicle_rows));self.plate_value.setText(self.vehicle_rows[i]['plate'].rstrip() if valid else '')
        self.show_vehicle_detail(i)
    def show_vehicle_detail(self,i):
        '''v1.10: fill the right-hand panel for the picked car (name, plate badge, where it is kept).'''
        if not hasattr(self,'vehicle_title'):return
        t=self.vehicle_table;ok=type(i) is int and 0<=i<len(self.vehicle_rows)
        cell=lambda c:(t.item(i,c).text() if ok and t.item(i,c) else '—')
        self.vehicle_title.setText(cell(0) if ok else tr('Pick a vehicle on the left'))
        plate=self.vehicle_rows[i]['plate'] if ok else None
        self.vehicle_plate_badge.setText(plate.rstrip() if plate and plate.strip() else '');self.vehicle_plate_badge.setVisible(bool(plate and plate.strip()))
        for k,c in (('Stored at',2),('Space',3),('Special version',4),('Payload ID',5)):self.vehicle_facts[k].setText(cell(c))
        why=self.vehicle_rows[i].get('plate_why') if ok else None   # v1.45: say why a plate edit would not show in the game
        if hasattr(self,'plate_note'):
            self.plate_note.setText(tr('Plate can’t be changed here: ')+vehicle_tools.PLATE_WHY.get(why,'') if why else tr('A new plate shows in the game for this car (it is parked in a garage spot).') if ok else '')
            self.plate_apply.setEnabled(ok and not why);self.plate_value.setEnabled(ok and not why)
        n=sum(not t.isRowHidden(r) for r in range(len(self.vehicle_rows)))
        self.vehicle_count.setText(f'{n} of {len(self.vehicle_rows)} vehicles' if self.vehicle_rows else tr('No stored vehicles in this save'))
    def remove_trackers(self):
        """v0.96: take the tracker out of the selected cars so a mod shop services them (vehicle_trackers.py)."""
        if not self.saves or self.job or not self.vehicle_rows:return
        import vehicle_trackers
        rows=[i.row() for i in self.vehicle_table.selectionModel().selectedRows() if not self.vehicle_table.isRowHidden(i.row())] or [self.vehicle_table.currentRow()]
        uids=[self.vehicle_rows[r]['uid'] for r in rows if 0<=r<len(self.vehicle_rows)]
        n=[0]
        def go(s):
            for u in uids:n[0]+=vehicle_trackers.remove(s,u)
        if self.edit_current('Remove tracker',go):
            self.refresh_vehicles();self.statusBar().showMessage(f'Trackers removed from {n[0]} of {len(uids)} vehicle(s)' if n[0] else 'No tracker on the selected vehicle(s)')
    def fix_raul_call(self):
        """v0.95: re-arm Raul's call in a save stuck after Heavy Lifting (storyfix.py)."""
        if not self.saves or self.job:return
        import storyfix
        state=storyfix.raul_state(self.current())
        if state!='stuck':
            self.statusBar().showMessage({'armed':'Raul’s call is already waiting in this save.','done':'Raul has already called in this save.',
                        'not_reached':'This save is not between Heavy Lifting and Making Gainz in Chapter 4.',
                        'no_sign':'This save does not show the stuck-call sign, so there is nothing to fix.'}[state]);return
        if self.edit_current("Fix: Raul won't call Lucia",storyfix.fix_raul):
            self.refresh_missions();self.statusBar().showMessage('Raul’s call re-armed: load the save, switch to Lucia and walk around for 2-3 minutes.')
    def apply_plate(self, all_vehicles=False):
        if not self.saves or self.job:return
        if all_vehicles:
            rows=range(len(self.vehicle_rows))
        else:
            rows=[index.row() for index in self.vehicle_table.selectionModel().selectedRows()
                  if not self.vehicle_table.isRowHidden(index.row())]
            if not rows:rows=[self.vehicle_table.currentRow()]
        picked=[self.vehicle_rows[row] for row in rows if 0<=row<len(self.vehicle_rows)]
        payloads={int(v['payload'],16) for v in picked if not v.get('plate_why')}   # v1.45: only plates the game keeps
        skipped=[v for v in picked if v.get('plate_why')]
        if not payloads:
            why=vehicle_tools.PLATE_WHY.get(skipped[0]['plate_why'],'') if skipped and not all_vehicles else ''
            self.statusBar().showMessage(tr('The game would ignore a new plate on this car. ')+why if why else tr('No car here has a plate the game keeps: only cars parked in a garage spot with a real plate.'))
            return
        plate=self.plate_value.text()
        if all_vehicles and QMessageBox.question(self,tr('Apply to all plates'),
                f'Set all {len(payloads)} editable plates to {plate!r}, including filtered vehicles?')!=QMessageBox.StandardButton.Yes:return
        def apply(save):
            for payload in sorted(payloads):
                vehicle_tools.set_plate(save,payload,plate)
        if self.edit_current('Licence plates',apply):
            self.refresh_vehicles()
            self.statusBar().showMessage(f'Updated {len(payloads)} plate(s).'+(f' Skipped {len(skipped)} the game would ignore (not parked in a garage spot, or a stand-in plate).' if skipped else ''))

    def refresh_stats(self):
        self.stat_rows=[]
        if self.saves:
            try:self.stat_rows=statistics.rows(self.current())
            except Exception as e:self.statusBar().showMessage(str(e))
        self.fill(self.stat_table,[(r['index'],r['id'],r['key'],f"{r['character']} {r['who']}".strip(),r['value'],r['readable'],r['label']) for r in self.stat_rows]);self.filter_stats();self.stat_selected(-1)
    def filter_stats(self,*_):
        q=self.stat_filter.text().strip().lower()
        for i,r in enumerate(self.stat_rows):self.stat_table.setRowHidden(i,bool(q) and q not in f"{r['index']} {r['id']} {r['key']} {r['character']} {r['who']} {r['value']} {r['readable']} {r['label']}".lower())
    def stat_selected(self,i,*_):
        valid=bool(self.saves) and 0<=i<len(self.stat_rows)
        self.stat_apply.setEnabled(valid);self.stat_value.setEnabled(valid);self.stat_value.setText(str(self.stat_rows[i]['value']) if valid else '')
    def apply_stat(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits);i=self.stat_table.currentRow()
        if not 0<=i<len(self.stat_rows):return
        try:
            self.require_staged();r=self.stat_rows[i]
            statistics.set_value(self.current(),r['index'],int(self.stat_value.text().replace(',','').strip()),r['value'])
            self.after_edit();self.refresh_stats()
        except Exception as e:self.error(e)
        self.record_change('Statistic',before)
    def refresh_ammo(self):
        self.ammunition_rows=[]
        if self.saves:
            try:self.ammunition_rows=ammo_rows(self.current())
            except Exception as e:self.statusBar().showMessage(str(e))
        self.fill(self.ammo_table,[(money.LIKELY_CHARACTER.get(r.group+1,r.group),game_text(r.item) or AMMO[r.item&0xffffffff][0].replace('ammo_','').title(),r.quantity,AMMO[r.item&0xffffffff][1] or 'Unknown',r.uid) for r in self.ammunition_rows]);self.ammo_selected(-1)
        self.mark_editable_cells(self.ammo_table,2,[True]*len(self.ammunition_rows))
    def edit_ammo_cell(self,item):
        if not self.saves or self.job or item.column()!=2:return
        row=self.ammunition_rows[item.row()]
        try:
            amount=int(item.text().replace(',','').strip())
        except ValueError:
            self.error('Enter a whole number.')
        else:
            self.edit_current('Ammunition',lambda save:set_ammo(
                save,row,amount,extended=self.extended_limits.isChecked()))
        self.refresh_ammo()

    def ammo_selected(self,i,*_):
        valid=bool(self.saves) and 0<=i<len(self.ammunition_rows);self.ammo_apply.setEnabled(valid);self.ammo_value.setEnabled(valid);self.ammo_value.setText(str(self.ammunition_rows[i].quantity) if valid else '')
    def apply_ammo(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._apply_ammo()
        self.record_change('Ammunition',before)
    def _apply_ammo(self):
        i=self.ammo_table.currentRow()
        if not 0<=i<len(self.ammunition_rows):return
        try:self.require_staged();set_ammo(self.current(),self.ammunition_rows[i],int(self.ammo_value.text()),extended=self.extended_limits.isChecked());self.after_edit();self.refresh_ammo()
        except Exception as e:self.error(e)
    def set_high_ammo(self):
        if not self.saves or self.job:return
        from research import set_all_ammo
        amount=9_999_999
        if QMessageBox.question(self,tr('Set all ammo'),f'Stage {amount:,} rounds in each existing ammo record in this slot? The game may clamp this value on load.')!=QMessageBox.StandardButton.Yes:return
        if self.edit_current('Set all ammo to 9,999,999',lambda save:set_all_ammo(save,amount)):
            self.refresh_ammo()

    def apply_refill(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._apply_refill()
        self.record_change('Refill ammunition',before)
    def _apply_refill(self):
        if not self.saves:return
        if QMessageBox.question(self,tr('Refill ammunition?'),tr('Stage all existing ammunition to observed maxima?'))!=QMessageBox.StandardButton.Yes:return
        try:self.require_staged();refill(self.current());self.after_edit();self.refresh_ammo()
        except Exception as e:self.error(e)
    def group_name(self,group):
        try:
            from inventory import groups
            char=(groups(self.current().block(BLOCK))[group]['$0x3e226822']&0xffffffff)-0xC0000001
            who=money.LIKELY_CHARACTER.get(char)
            return f'group {group} ({who}?)' if who else f'group {group}'
        except Exception:return f'group {group}'
    def add_all_ammo(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        try:self.require_staged();n=ammo_tools.add_all(self.current());self.after_edit();self.refresh_ammo();self.statusBar().showMessage(f'Added {n} ammunition types')
        except Exception as e:self.error(e)
        self.record_change('Add every ammo type',before)
    def add_ammo_type(self):
        if not self.saves or self.job:return
        try:self.require_staged();options=ammo_tools.candidates(self.current())
        except Exception as e:self.error(e);return
        if not options:
            QMessageBox.information(self,tr('Add ammunition'),tr('Every character already carries each ammunition type with a known cap.'));return
        labels=[f"{self.group_name(g)} — {name.replace('ammo_','')} (up to {cap})" for g,h,name,cap in options]
        choice,ok=QInputDialog.getItem(self,'Add ammunition','Ammunition type to add:',labels,0,False)
        if not ok or choice not in labels:return
        g,h,name,cap=options[labels.index(choice)]
        qty,ok=QInputDialog.getInt(self,'Add ammunition',f'{name} quantity (1–{cap}):',cap,1,cap)
        if not ok:return
        before=dict(self.current().edits)
        try:msg=ammo_tools.add(self.current(),g,h,qty);self.after_edit();self.refresh_ammo();self.statusBar().showMessage(msg)
        except Exception as e:self.error(e)
        self.record_change('Add ammunition',before)
    def refresh_map(self):
        if not self.saves:self.map_label.setText('Open a save to see how much of Leonida you have uncovered.');self.map_regions.setText('');self.world_big.setText(tr('OPEN A SAVE TO SEE YOUR WORLD'));self.world_bar.setValue(0);return
        try:a,at,r,rt,regs=map_reveal.status(self.current())
        except Exception as e:self.map_label.setText(f'Map data not readable: {e}');self.map_regions.setText('');return
        self.map_label.setText(f'Areas uncovered: {a} of {at} ({100*a//at}%)   ·   Regions: {r} of {rt}')
        self.world_big.setText(f'LEONIDA {100*a//at}% UNCOVERED · {r} / {rt} REGIONS');self.world_bar.setMaximum(at+rt);self.world_bar.setValue(a+r)
        miss=[n for n,f in regs if not f];self.map_regions.setText(('Regions still hidden: '+', '.join(miss)) if miss else 'Every region uncovered.')
        self.map_all.setEnabled(a<at or r<rt)
    def discover_places(self):
        """v0.89: finish the 28 shop/place map categories the way the game does (places.py)."""
        if not self.saves or self.job:return
        import places
        n=[0]
        if self.edit_current('Discover shops and places',lambda s:n.__setitem__(0,places.discover(s))):
            self.refresh_map();self.statusBar().showMessage(f'Shops and places: {n[0]} categories discovered')
    def reveal_map(self,areas,regions,leave_one=False):
        if not self.saves or self.job:return
        leave=None;left=''
        if leave_one:   # v0.84: keep one region (not on the map yet) for the game to uncover, so the trophy pops in game
            opts=map_reveal.leave_choices(self.current())
            if not opts:self.error(ValueError('Every region is already on the map; there is none left to keep.'));return
            leave,left=opts[0]
        n=[0]
        def go(s):n[0]=map_reveal.reveal(s,areas,regions,leave=leave)
        if self.edit_current('Reveal map',go):
            self.refresh_map()
            self.statusBar().showMessage(f'Uncovered {n[0]} map areas'+(f'; drive into {left} to finish the map' if left else ''))
    def refresh_world(self):
        self.refresh_map()
        for w in self.xyz:w.clear()
        self.date_value.clear()
        if not self.saves:return
        try:
            for w,v in zip(self.xyz,coords(self.current())):w.setText(str(v))
        except Exception as e:self.statusBar().showMessage(str(e))
        try:self.date_value.setText(str(clock(self.current())))
        except Exception as e:self.statusBar().showMessage(str(e))
        try:self.world_sub.setText(f"{tr('Loading in at')} {', '.join(w.text() for w in self.xyz)}  ·  {self.date_value.text()}")
        except Exception:pass
        try:
            import upkeep
            now=upkeep.season(self.current());self.season_label.setText(tr('Current season: ')+tr(now))
            if now in upkeep.SEASONS:self.season_box.setCurrentIndex(list(upkeep.SEASONS).index(now))
        except Exception as e:self.season_label.setText(str(e))
    def _set_xyz(self,xyz):
        for w,v in zip(self.xyz,xyz):w.setText(str(v))
        self.statusBar().showMessage(tr('Position filled in. Press Stage position to apply it.'))
    def position_from_snapshot(self):
        if not self.saves:return
        others={}
        for n,v in self.saves.items():
            if v is self.current():continue
            try:others[f'{n}  {coords(v)}']=coords(v)
            except Exception:pass
        if not others:QMessageBox.information(self,tr('Positions'),tr('No other snapshot with a readable position is open.'));return
        choice,ok=QInputDialog.getItem(self,'Copy position','Position saved in another snapshot:',list(others),0,False)
        if ok and choice in others:self._set_xyz(others[choice])
    def bookmarks(self):
        try:data=json.loads(self.settings.value('bookmarks','{}') or '{}')
        except (TypeError,ValueError):data={}
        return {k:v for k,v in data.items() if isinstance(v,list) and len(v)==3} if isinstance(data,dict) else {}
    def bookmark_position(self):
        if not self.saves:return
        try:xyz=[float(w.text()) for w in self.xyz]
        except ValueError:self.error(ValueError('Enter X, Y and Z first'));return
        name,ok=QInputDialog.getText(self,'Bookmark position','Name for this position:')
        if not ok or not name.strip():return
        data=self.bookmarks();data[name.strip()[:60]]=xyz;self.settings.setValue('bookmarks',json.dumps(data));self.statusBar().showMessage(tr('Bookmark saved.'))
    def load_bookmark(self):
        data=self.bookmarks()
        if not data:QMessageBox.information(self,tr('Bookmarks'),tr('No bookmarks yet. Fill in a position and choose Bookmark…'));return
        labels=[f'{k}  ({v[0]:.1f}, {v[1]:.1f}, {v[2]:.1f})' for k,v in data.items()]
        choice,ok=QInputDialog.getItem(self,'Bookmarks','Fill in a bookmarked position:',labels,0,False)
        if ok and choice in labels:self._set_xyz(list(data.values())[labels.index(choice)])
    def upkeep_action(self,title,prompt,name):
        '''v0.58: confirm, run one upkeep.py action on the current slot, record it for undo, report the count.'''
        if not self.saves or self.job:return
        if QMessageBox.question(self,tr(title),tr(prompt))!=QMessageBox.StandardButton.Yes:return
        import upkeep
        result=[]
        if self.edit_current(title,lambda save:result.append(getattr(upkeep,name)(save))):
            value=result[0];count=sum(value) if isinstance(value,tuple) else value
            self.statusBar().showMessage(f'{tr(title)}: {count} change(s).' if count else f'{tr(title)}: nothing to change.')
            self.refresh_character_condition();self.refresh_scooter()
    def clean_appearance(self):
        if not self.saves or self.job:return
        if QMessageBox.question(self,tr('Clean up'),tr('Clear dirt, sweat and wet clothes/hair for Jason and Lucia in this slot?'))!=QMessageBox.StandardButton.Yes:return
        from character_condition import clean_appearance
        done=[]
        if self.edit_current('Clean up appearance',lambda save:done.extend(clean_appearance(save,n) for n in ('Jason','Lucia'))):
            self.statusBar().showMessage(f'Clean up: {sum(done)} value(s) cleared.');self.refresh_character_condition()
    def heal_decals(self):
        if not self.saves or self.job:return
        from character_condition import clear_decals
        done=[]
        if self.edit_current('Heal wounds & blood',lambda save:done.extend(clear_decals(save,n) for n in ('Jason','Lucia'))):
            self.statusBar().showMessage(f'Heal: {sum(done)} mark(s) removed.');self.refresh_character_condition()
    def paste_code(self,code=None):
        """One box for shared codes: VICEOUTFIT1 (into an empty outfit slot) and VICECAR1."""
        if code is None:
            clip=QApplication.clipboard().text() if QApplication.clipboard() else ''
            code,ok=QInputDialog.getMultiLineText(self,tr('Paste a code'),tr('Paste a VICEOUTFIT1: or VICECAR1: code:'),clip if clip.strip().startswith('VICE') else '')
            if not ok or not code.strip():return
        code=''.join(code.split())
        try:
            if code.startswith(outfit_tools.OUTFIT_CODE):
                if not self.saves:raise ValueError('Open a save first to add an outfit.')
                used=[]
                if self.edit_current('Add shared outfit',lambda s:used.append(outfit_tools.add_outfit_code(s,code))):
                    self.refresh_outfits();self.statusBar().showMessage('Shared outfit added to an empty outfit slot.')
            elif code.startswith('VICECAR1:'):
                QApplication.clipboard().setText(code);self.nav_pick(9,None);self.insert_vehicle_code()
            else:raise ValueError('That is not a Vice code. Codes start with VICEOUTFIT1: or VICECAR1:.')
        except ValueError as e:self.error(e)
    def apply_season(self):
        if not self.saves or self.job:return
        import upkeep
        name=list(upkeep.SEASONS)[self.season_box.currentIndex()]
        if name not in upkeep.SEEN_SEASONS and QMessageBox.question(self,tr('Season'),
                tr('Summer has not been seen in a save yet (it is the fourth season of the same scheme). Apply it anyway?'))!=QMessageBox.StandardButton.Yes:return
        if self.edit_current('Season',lambda save:upkeep.set_season(save,name)):
            self.statusBar().showMessage(tr('Season set to ')+tr(name));self.refresh_world()
    def apply_launch(self,label,metres):
        if not self.saves or self.job:return
        import upkeep
        if QMessageBox.question(self,tr(label),f'Load in {metres:,.0f} m above your current position?')!=QMessageBox.StandardButton.Yes:return
        if self.edit_current(label,lambda save:upkeep.launch(save,metres)):
            self.statusBar().showMessage(f'{tr(label)}: you will load in {metres:,.0f} m higher.');self.refresh_world()
    def teleport_spot(self,label=None):
        """v0.98: load in at a spot where the game itself loaded a player in (teleport_spots_data.py)."""
        if not self.saves or self.job:return
        from teleport_spots_data import SPOTS
        names=[s[0] for s in SPOTS]
        if label is None:
            label,ok=QInputDialog.getItem(self,tr('Game save spots'),tr('Load in at (places where the game itself saved a player):'),names,0,False)
            if not ok:return
        _,x,y,z=SPOTS[names.index(label)]
        if self.edit_current('Position: '+label,lambda s:set_coords(s,(x,y,z))):
            self.refresh_world();self.statusBar().showMessage(f'You will load in at {label}')
    def apply_coords(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._apply_coords()
        self.record_change('Location',before)
    def _apply_coords(self):
        try:self.require_staged();set_coords(self.current(),tuple(float(w.text()) for w in self.xyz));self.after_edit();self.refresh_world()
        except Exception as e:self.error(e)
    def apply_clock(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._apply_clock()
        self.record_change('World clock',before)
    def _apply_clock(self):
        try:self.require_staged();set_clock(self.current(),datetime.fromisoformat(self.date_value.text()));self.after_edit();self.refresh_world()
        except Exception as e:self.error(e)
    def inventory(self):
        if not self.saves:return
        try:
            obj_=self.current().block(BLOCK);self.inv_rows=list(records(obj_));self.inv_containers=parent_uids(obj_);self.inv_slot=self.slots.currentText();self.fill(self.inv,[(money.LIKELY_CHARACTER.get(r.group+1,r.group),section_label(r.section),r.uid,r.container,f'{r.item&0xffffffff:08X}',display_name(r.item,'' if game_text(r.item) else 'Unknown'),game_text(r.item,''),slot_label(r.secondary),r.quantity) for r in self.inv_rows]);self.filter_inventory();self.tabs.setCurrentIndex(0);self.stack.setCurrentWidget(self.tabs)
        except Exception as e:self.error(e)
    def filter_inventory(self,*_):
        q=self.inv_filter.text().strip().lower();visible=0
        extended=self.extended_limits.isChecked()
        for i,r in enumerate(self.inv_rows):
            sec=self.inv_section.currentData();show=(not self.inv_editable.isChecked() or quantity_editable(r,self.inv_containers,extended=extended)[0]) and (sec in ('','Everything') or section_label(r.section)==sec) and q in f'{r.group} {r.section} {section_label(r.section)} {r.uid} {r.item&0xffffffff:08x} {r.label} {game_text(r.item,"")} {slot_label(r.secondary)} {r.quantity}'.lower();self.inv.setRowHidden(i,not show);visible+=show
        self.inv.setCurrentCell(-1,-1);self.inv_count.setText(f'{visible:,} of {len(self.inv_rows):,} records')
    def cash(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._cash()
        self.record_change('Currency record',before)
    def _cash(self):
        # v0.20: records that belong to a known account are edited on the Money page, which enforces
        # box capacity and keeps statistics/ledger mirrors in sync. Raw editing stays for the rest.
        if self.saves and self.inv_slot==self.slots.currentText() and 0<=self.inv.currentRow()<len(self.inv_rows):
            r=self.inv_rows[self.inv.currentRow()]
            try:accts=money.scan(self.current().block(BLOCK))
            except Exception:accts=[]
            for n,a in enumerate(accts):
                if a.group==r.group and r.section==money.MAIN and any(b.money_row==r.index for b in a.boxes):
                    QMessageBox.information(self,tr('Use Money & banking'),'This cash record belongs to '+a.label+'. Balances are edited on the Money & banking page so box capacity and the statistics/ledger copies stay consistent.')
                    self.nav.setCurrentRow(1);self.money_table.setCurrentCell(n,0);return
        super().cash();self.update_state()
    def review_changes(self):
        if not self.saves:return
        if QApplication.platformName()!='offscreen' or getattr(self,'_cards_in_tests',False):   # v1.31: before/after cards
            import review_cards
            if getattr(self,'tour',None) is None:review_cards.show(self,review_cards.sections(self.saves,change_review,LABELS,self.histories))
            return
        lines=[]
        for name,s in self.saves.items():
            lines.append(f'{name} — {len(s.edits)} staged')
            if s.edits:
                try:lines.extend('  • '+x for x in change_review(s,LABELS))
                except Exception as exc:lines.append(f'  (summary unavailable: {exc})')
        QMessageBox.information(self,tr('Change review'),'\n'.join(lines)+'\n\nThe source file is unchanged.')
    def reset_snapshot(self):
        if not self.saves or self.job:return
        before=dict(self.current().edits)
        self._reset_snapshot()
        self.record_change('Reset snapshot',before)
    def _reset_snapshot(self):
        if not self.saves:return
        if QMessageBox.question(self,tr('Reset snapshot?'),tr('Discard staged changes for this snapshot? You can undo the reset.'))!=QMessageBox.StandardButton.Yes:return
        self.current().edits.clear();self.slot();self.statusBar().showMessage(tr('Current snapshot restored to original data.'))
    def save_report(self):
        p,_=QFileDialog.getSaveFileName(self,'Save report','vice_report.txt','Text (*.txt);;All files (*)')
        if p:
            try:
                with open(p,'x',encoding='utf-8') as f:f.write(self.results.toPlainText())
                self.statusBar().showMessage(tr('Report saved.'))
            except Exception as e:self.error(e)
def update_check_ready():
    import update_check;return bool(update_check.UPDATE_URL)
def install_error_dialog():
    """v0.67: PyQt6 aborts the whole app on an exception inside a slot. Show it in a dialog instead (the windowless
    start has no console), so the user can report the message and keep working."""
    import traceback
    def hook(kind, value, tb):
        text = ''.join(traceback.format_exception(kind, value, tb))
        try: sys.__stderr__ and sys.__stderr__.write(text)
        except Exception: pass
        try:
            box = QMessageBox(QMessageBox.Icon.Critical, 'Vice Save Editor', f'Something went wrong: {value}')
            box.setDetailedText(text[-6000:]); box.exec()
        except Exception: pass
    sys.excepthook = hook
    return hook


def install_hang_watchdog(seconds=20):
    '''v0.38: if the window stops responding for `seconds`, print every thread's stack to the console (start.bat
    window) so a freeze can be diagnosed. Writes nothing to disk; does nothing without a console (pythonw).'''
    import faulthandler
    if sys.stderr is None:return None
    try:faulthandler.enable()
    except Exception:return None
    from PyQt6.QtCore import QTimer
    def beat():
        faulthandler.cancel_dump_traceback_later()
        faulthandler.dump_traceback_later(seconds,repeat=False,exit=False)
    t=QTimer();t.timeout.connect(beat);t.start(2000);beat();return t


def install_qt_message_filter():
    '''v0.62: Qt 6.12 on Windows prints "Failed to create a precise timer ... downgrading to a coarse one" a few
    times at startup (QComboBox sizing inside Qt; harmless, Qt falls back to a normal timer). Drop only that
    line; every other Qt message is printed as before.'''
    from PyQt6.QtCore import qInstallMessageHandler,QtMsgType
    def handler(mode,context,message):
        if 'Failed to create a precise timer' in message:return
        prefix={QtMsgType.QtWarningMsg:'Warning: ',QtMsgType.QtCriticalMsg:'Critical: ',QtMsgType.QtFatalMsg:'Fatal: '}.get(mode,'')
        try:sys.stderr.write(prefix+message+chr(10))
        except Exception:pass
    qInstallMessageHandler(handler)
    return handler


def apply_color_scheme(app,background):
    '''v0.62: tell Qt (6.8+) whether the theme is dark or light, so the native title bar and system dialogs match.'''
    try:
        from PyQt6.QtGui import QColor
        dark=QColor(background).lightness()<128
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    except Exception:
        pass   # older Qt: the frame keeps the system colours


def run_selftest(app, window, save_path, report_path):
    '''v0.61: `--selftest SAVE REPORT` opens SAVE in the real window, writes REPORT and exits 0 (ok) or 1.
    For checking a packaged build on a PC: the windowed executable has no console to print to.'''
    import platform, traceback
    from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
    lines = [f'Vice Save Editor {VERSION} self-test', f'Qt {QT_VERSION_STR}, PyQt {PYQT_VERSION_STR}, Python {platform.python_version()}',
             f'frozen: {bool(getattr(sys, "frozen", False))}', f'save: {save_path}']
    state = {'ok': False}
    def finish():
        try:
            if window.job is not None:
                QTimer.singleShot(100, finish); return
            names = list(window.saves or {})
            lines.append(f'slots opened: {len(names)}')
            for n in names:
                s = window.saves[n]; lines.append(f'  {Path(n).name}: {len(s.entries)} blocks, {s.source_format}')
            for i in range(window.stack.count()):   # visit every page once, as a user clicking through would
                window.nav.setCurrentRow(i); app.processEvents()
            lines.append(f'pages visited: {window.stack.count()}')
            state['ok'] = bool(names)
        except Exception:
            lines.append(traceback.format_exc())
        lines.append('RESULT: ' + ('PASS' if state['ok'] else 'FAIL'))
        Path(report_path).write_text('\n'.join(lines) + '\n', encoding='utf-8')
        app.exit(0 if state['ok'] else 1)
    def start():
        try:
            window.open_path(save_path)
        except Exception:
            lines.append(traceback.format_exc())
        QTimer.singleShot(200, finish)
    QTimer.singleShot(0, start)
    QTimer.singleShot(120000, lambda: (lines.append('RESULT: FAIL (timed out)'),
                                      Path(report_path).write_text('\n'.join(lines) + '\n', encoding='utf-8'), app.exit(1)))


def startup_style():
    '''v0.65: the stylesheet of the theme the user last chose, so the window does not restyle everything again.'''
    try:
        st=QSettings('iforgottosave','ViceSaveEditor');name=st.value('theme',menu_shell.MENU_THEME) if st.value('menu_look_v1') is not None else menu_shell.MENU_THEME
        return themes.use(name if name in themes.THEMES else menu_shell.MENU_THEME,None)
    except Exception:
        return STYLE


def user_data_dir():
    '''v1.20: where slot and outfit names live. Next to the editor when run from source; in a packaged build (PyInstaller
    unpacks to a temporary folder that is deleted on exit) a "Vice Save Editor" folder in the user's home.'''
    if getattr(sys,'frozen',False):return Path.home()/'Vice Save Editor'
    return Path(__file__).resolve().parent


def set_windows_app_id():
    '''v0.65: give the process its own taskbar identity so Windows shows the Vice icon, not python.exe's.'''
    if sys.platform=='win32':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('iforgottosave.ViceSaveEditor')
        except Exception:pass


def hide_own_console():
    '''v0.66: started by double-clicking app.py (py.exe), Windows opens a console just for the editor. Hide it when
    only Python processes share that console; from a terminal or start_debug.bat (cmd.exe attached) it stays.'''
    if sys.platform!='win32':return False
    try:
        import ctypes,os
        k=ctypes.windll.kernel32;hwnd=k.GetConsoleWindow()
        if not hwnd:return False
        pids=(ctypes.c_uint*32)();n=k.GetConsoleProcessList(pids,32)
        names=[]
        for pid in pids[:min(n,32)]:
            h=k.OpenProcess(0x1000,False,pid)   # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:return False
            buf=ctypes.create_unicode_buffer(520);size=ctypes.c_uint(520)
            ok=k.QueryFullProcessImageNameW(h,0,buf,ctypes.byref(size));k.CloseHandle(h)
            if not ok:return False
            names.append(os.path.basename(buf.value).lower())
        if names and all(x in ('python.exe','py.exe','python3.exe') for x in names):
            ctypes.windll.user32.ShowWindow(hwnd,0);return True
    except Exception:
        pass
    return False


if __name__=='__main__':
    if '--keep-console' not in sys.argv:hide_own_console()
    install_qt_message_filter();set_windows_app_id()
    app=QApplication(sys.argv);app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent/'assets'/('vice.ico' if sys.platform=='win32' else 'vice.png'))));app.setApplicationName('Vice Save Editor');app.setApplicationVersion(VERSION);app.setOrganizationName('iforgottosave');app.setStyle('Fusion');app.setStyleSheet(startup_style());window=Window();window.show()
    if len(sys.argv)>=4 and sys.argv[1]=='--selftest':run_selftest(app,window,sys.argv[2],sys.argv[3])
    else:watchdog=install_hang_watchdog();install_error_dialog()
    sys.exit(app.exec())
