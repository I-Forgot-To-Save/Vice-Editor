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
    'Vice Menu': dict(
        desc='Game pause menu: tabs across the top, solid pink selection, italic caps headings, key prompts (v1.01).', dark=True,
        bg0='#08080c', bg1='#08080c', rail='#0e0e16', header='#08080c', card='#101018', card2='#1a1a26', input='#0b0b11', alt='#12121b',
        line='#262634', line2='#3a3a4c', text='#ffffff', text2='#e8e8f2', muted='#b9b9cc', dim='#8a8aa0',
        a1='#fb75a4', a2='#ff9e5e', a3='#ffc2d9', focus='#3fd4c8', on_accent='#08080c', sel='#2a1622',
        notice='#101018', warn='#1a1016', warn_line='#4a2236', danger='#220a12', danger_line='#7a1f3a',
        body='Segoe UI', head='Impact', head_size='34px', radius='0px', rs='0px', chip='0px', spacing='1px', upper='uppercase',
        bands=('#7a2440', '#561a36', '#3d1430', '#2b0f2a'), menu=True),
}
THEMES.update({
    'Beach Day': dict(
        desc='Light theme: sand, sea blue and a coral accent, sharp and sunny.', dark=False,
        bg0='#f6efe2', bg1='#efe5d2', rail='#f2e8d6', header='#f8f2e7', card='#fffaf1', card2='#f5ecdc', input='#ffffff', alt='#f7efe1',
        line='#e2d3b8', line2='#cdb894', text='#1d2a33', text2='#2e3f4a', muted='#5f6f78', dim='#93a0a6',
        a1='#ff6f4e', a2='#ffa64d', a3='#1f9fd0', focus='#1f9fd0', on_accent='#ffffff', sel='#fde0d2',
        notice='#eef7fb', warn='#fff1e8', warn_line='#ffc4ad', danger='#ffe9e6', danger_line='#f09a8c',
        body='Segoe UI', head='Bahnschrift', head_size='30px', radius='4px', rs='3px', chip='3px', spacing='1px', upper='uppercase', fixed_accent=True),
    'Concrete': dict(
        desc='Light theme: cool concrete grey, black type and one safety-orange accent.', dark=False,
        bg0='#e4e5e7', bg1='#dadbde', rail='#dfe0e3', header='#e9eaec', card='#f4f4f5', card2='#e9e9eb', input='#ffffff', alt='#eeeef0',
        line='#c9cbcf', line2='#aeb1b6', text='#111214', text2='#26282b', muted='#55585e', dim='#8a8d93',
        a1='#ff6a00', a2='#ff6a00', a3='#111214', focus='#111214', on_accent='#ffffff', sel='#ffd9bf',
        notice='#eeeeef', warn='#fff0e5', warn_line='#ffbf91', danger='#ffe6e6', danger_line='#e08a8a',
        body='Segoe UI', head='Bahnschrift', head_size='30px', radius='0px', rs='0px', chip='0px', spacing='2px', upper='uppercase', fixed_accent=True),
})
_MENU = THEMES['Vice Menu']
for _name, _desc, _over in (
        ('Vice Menu: Ocean', 'Menu look in Jason blue over a night sea.',
         dict(a1='#4fb3ff', a2='#7de0ff', a3='#bfe6ff', sel='#12263a', on_accent='#06101a', bands=('#123a5c', '#0f2e4a', '#0c2238', '#0a1828'))),
        ('Vice Menu: Sunset', 'Menu look in orange and gold, like the last light on Ocean Drive.',
         dict(a1='#ff9a3d', a2='#ffd166', a3='#ffe1a8', sel='#2e1d0e', on_accent='#120a02', bands=('#7a3a14', '#5c2c12', '#3e1e0e', '#2a150c'))),
        ('Vice Menu: Mint', 'Menu look in mint green on deep teal.',
         dict(a1='#3fe0b8', a2='#a6f0d8', a3='#c9f7e7', sel='#0f2a24', on_accent='#04130f', bands=('#14524a', '#103f3a', '#0c2e2b', '#09201e'))),
        ('Vice Menu: Noir', 'Menu look in black, white and one hard red.',
         dict(a1='#ff3b4e', a2='#ffffff', a3='#ff9aa4', sel='#2a0c10', on_accent='#ffffff', bands=('#3a3a40', '#2a2a30', '#1c1c22', '#121216')))):
    THEMES[_name] = dict(_MENU, desc=_desc, fixed_accent=True, **_over)   # a picked colour wins over the character accent


# v1.06: many more menu colours. Bands, selection tint and button-text colour are worked out from the accent so every
# variant keeps the same look (hard bands, no gradients, readable text on the accent).
def _mix(a, b, t):
    a, b = a.lstrip('#'), b.lstrip('#')
    return '#' + ''.join('%02x' % round(int(a[i:i + 2], 16) * t + int(b[i:i + 2], 16) * (1 - t)) for i in (0, 2, 4))


def _ink(c):
    c = c.lstrip('#'); r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return '#08080c' if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.45 else '#ffffff'


def _menu(a1, a2, bg0='#08080c', card=None, card2=None, rail=None):
    o = dict(a1=a1, a2=a2, a3=_mix(a1, '#ffffff', 0.55), sel=_mix(a1, bg0, 0.18), on_accent=_ink(a1),
             bands=tuple(_mix(a1, bg0, t) for t in (0.42, 0.30, 0.20, 0.13)), bg0=bg0, bg1=bg0, header=bg0)
    if card: o.update(card=card, card2=card2 or _mix('#ffffff', card, 0.05), rail=rail or card, input=_mix('#000000', card, 0.3), alt=_mix('#ffffff', card, 0.02))
    return o


_GROUP = {'Vice Menu': 'Neon', 'Vice Menu: Ocean': 'Night', 'Vice Menu: Sunset': 'Heat', 'Vice Menu: Mint': 'Nature', 'Vice Menu: Noir': 'Night'}
for _name, _group, _desc, _over in (
        ('Retro Wave', 'Neon', 'Magenta with a cyan stripe, straight off an old synth cover.', _menu('#ff2bd6', '#00f0ff')),
        ('Bubblegum', 'Neon', 'Candy pink with a sky-blue stripe.', _menu('#ff9ad5', '#9ae8ff')),
        ('Arcade', 'Neon', 'Cabinet yellow with a magenta stripe.', _menu('#ffe600', '#ff2bd6')),
        ('Toxic', 'Neon', 'Glow-stick green on black.', _menu('#39ff14', '#d4ff00')),
        ('Neon Coast', 'Neon', 'Beach-club teal with a pink stripe.', _menu('#2de2d0', '#fb75a4')),
        ('Electric Blue', 'Neon', 'Hard electric blue with a cyan stripe.', _menu('#3d6bff', '#00e0ff')),
        ('Aqua', 'Neon', 'Pool-light cyan.', _menu('#2fe6ff', '#a8f6ff')),
        ('Lava', 'Heat', 'Molten orange-red on near black.', _menu('#ff5a1f', '#ffb000', '#0a0605', '#160d0a')),
        ('Citrus', 'Heat', 'Orange with a lemon stripe.', _menu('#ffa31a', '#fff04d')),
        ('Gold', 'Heat', 'Gold chains and a fat wallet.', _menu('#ffc83d', '#ffe39a', '#0a0805', '#15110a')),
        ('Coral', 'Heat', 'Warm coral, like a reef at noon.', _menu('#ff7a59', '#ffc2a8')),
        ('Cherry', 'Heat', 'Cherry red with a soft pink stripe.', _menu('#ff4d6d', '#ffb3c1')),
        ('Rose Gold', 'Heat', 'Soft rose with a champagne stripe.', _menu('#f4a7b9', '#e8c39e')),
        ('Police Lights', 'Night', 'Red and blue, lights on.', _menu('#ff2a2a', '#2a6bff')),
        ('Monochrome', 'Night', 'Black, white and grey only.', _menu('#ffffff', '#9a9a9a', '#060606', '#111111')),
        ('Ice', 'Night', 'Frosted blue-white on cold slate.', _menu('#cfe8ff', '#ffffff', '#070a0e', '#0f141b')),
        ('Midnight Teal', 'Night', 'Deep teal for late sessions.', _menu('#1fb5a8', '#7de3d8', '#05090a', '#0c1416')),
        ('Lime', 'Nature', 'Fresh lime green.', _menu('#b6f03c', '#e6ff8a')),
        ('Swamp', 'Nature', 'Everglades green on mossy black.', _menu('#8fd14f', '#d9c65a', '#070b07', '#0e140e')),
        ('Palm Night', 'Nature', 'Palm green with a sunset-orange stripe.', _menu('#22d39a', '#ffb347'))):
    THEMES['Vice Menu: ' + _name] = dict(_MENU, desc=_desc, fixed_accent=True, group=_group, **_over)
for _n, _g in _GROUP.items(): THEMES[_n]['group'] = _g

# v1.08 style families: the same tabs-and-list layout, but each with its own shapes, type and surfaces.
_LIGHT = dict(dark=False, text='#17171c', text2='#2c2c34', muted='#5d5d6b', dim='#8e8e9c', line='#d8d0c0', line2='#b9ae98',
              notice='#fffdf6', warn='#fff1e2', warn_line='#f0b58a', danger='#ffe6e6', danger_line='#e08a8a')
STYLE_DESC = {'pause': 'Pause menu: slanted stripes, italic headings, solid highlight bars',
              'phone': 'Phone: rounded app screens, pill tabs, roomy rows',
              'cartoon': 'Cartoon: thick black outlines, pastel tiles, pill buttons that press into a hard shadow',
              'poster': 'Poster: huge type, outlined blocks, no fills until you pick something',
              'pixel': 'Pixel: monospace everything, chunky square edges, stepped highlights',
              'outline': 'Outline: hollow neon outlines that fill in when you pick something'}
_STYLE_BASE = {
    'phone':   dict(head='Segoe UI Semibold', head_size='30px', radius='18px', rs='12px', chip='16px', upper='none', card='#14161c', card2='#1d2029', rail='#111318', bg0='#0b0c10'),
    'cartoon': dict(_LIGHT, head='Segoe UI Black', head_size='32px', radius='16px', rs='14px', chip='18px', upper='none'),
    'poster':  dict(head='Impact', head_size='46px', radius='0px', rs='0px', chip='0px', upper='uppercase', card='#08080c', card2='#08080c', rail='#08080c'),
    'pixel':   dict(head='Consolas', body='Consolas', head_size='30px', radius='0px', rs='0px', chip='0px', upper='uppercase', card='#0d0f12', card2='#161a1f', rail='#0d0f12'),
    'outline': dict(head='Bahnschrift', head_size='32px', radius='4px', rs='4px', chip='4px', upper='uppercase', card='#08080c', card2='#08080c', rail='#08080c'),
}
for _style, _cols in (
        ('phone', (('Lagoon', '#3fc8ff', '#7cf0d0'), ('Blush', '#ff7eb6', '#ffc0dc'), ('Lime Soda', '#9be15d', '#e6ff8a'), ('Tangerine', '#ff9f43', '#ffd166'), ('Graphite', '#e8e8ee', '#9aa0ad'))),
        ('cartoon', (('Bubblegum', '#ff7eb6', '#7ad7ff'), ('Sunny', '#ffcf3d', '#ff8a5b'), ('Mint', '#4fd6a8', '#ffcf3d'), ('Sky', '#5aa8ff', '#ff7eb6'), ('Peach', '#ff9a76', '#7ad7ff'))),
        ('poster', (('Red Alert', '#ff2e3c', '#ffffff'), ('Yellow Tape', '#ffd400', '#ffffff'), ('Ice White', '#ffffff', '#ff2e3c'), ('Cyan Print', '#00d5ff', '#ffffff'), ('Hot Pink', '#ff3fa4', '#ffd400'))),
        ('pixel', (('Green Screen', '#4dff7a', '#c6ff4d'), ('Amber', '#ffb000', '#ffe066'), ('Cyan', '#3fe9ff', '#b2f7ff'), ('Game Boy', '#9bbc0f', '#c4e86b'), ('Magenta', '#ff4fd8', '#ffb3f0'))),
        ('outline', (('Neon Pink', '#ff4fa3', '#2de2d0'), ('Laser Blue', '#4f8bff', '#2de2d0'), ('Volt', '#c8ff00', '#00f0ff'), ('Flare', '#ff6a2b', '#ffd400'), ('Ultra White', '#ffffff', '#ff4fa3')))):
    _base = _STYLE_BASE[_style]
    for _cname, _a1, _a2 in _cols:
        _bg = '#fff6e6' if _style == 'cartoon' else _base.get('bg0', '#08080c')
        _over = _menu(_a1, _a2, _bg)
        if _style == 'cartoon':
            _over.update(card='#ffffff', card2='#fff0d6', rail='#fff0d6', input='#ffffff', alt='#fffaf0', sel=_mix(_a1, '#ffffff', 0.25),
                         on_accent='#17171c', bands=tuple(_mix(_a1, _bg, t) for t in (0.85, 0.6, 0.4, 0.22)))
        else:
            _over.update({k: v for k, v in _base.items() if k in ('card', 'card2', 'rail')})
        if _style == 'pixel':
            _over.update(text=_mix(_a1, '#ffffff', 0.35), text2=_mix(_a1, '#ffffff', 0.5), muted=_mix(_a1, _bg, 0.6), dim=_mix(_a1, _bg, 0.4))
        THEMES[f'{_style.title()}: {_cname}'] = dict(_MENU, **{k: v for k, v in _base.items() if k not in ('card', 'card2', 'rail', 'bg0')}, **_over,
                                                       desc=STYLE_DESC[_style].split(':')[1].strip().capitalize() + '.', fixed_accent=True,
                                                       group=_style.title(), style=_style)
for _n, _t in THEMES.items():
    if _t.get('menu') and 'style' not in _t: _t['style'] = 'pause'

GROUPS = (('Neon', 'Pause menu look: bright neon colours'), ('Heat', 'Pause menu look: sunset, fire and gold'),
          ('Night', 'Pause menu look: cool and dark'), ('Nature', 'Pause menu look: greens of the swamp and the palms'),
          ('Phone', STYLE_DESC['phone']), ('Cartoon', STYLE_DESC['cartoon']), ('Poster', STYLE_DESC['poster']),
          ('Pixel', STYLE_DESC['pixel']), ('Outline', STYLE_DESC['outline']),
          ('Classic', 'Sidebar layout: the older full themes'))


def groups():
    """[(group, description, [theme names])] in menu order (v1.06)."""
    return [(g, d, [n for n, t in THEMES.items() if t.get('group', 'Classic') == g]) for g, d in GROUPS]


def short_name(name):
    """'Vice Menu: Lava' -> 'Lava'; 'Vice Menu' -> 'Pink'; 'Cartoon: Sunny' -> 'Sunny'."""
    if name == 'Vice Menu': return 'Pink'
    return name.split(': ', 1)[1] if ': ' in name else name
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
QLabel#crumb {color:$text2;font-family:"$head";font-size:12px;letter-spacing:1px;}
QPushButton#navsection {background:transparent;border:none;padding:8px 8px 2px 12px;text-align:left;color:$dim;font-family:"$head";font-size:11px;font-weight:700;letter-spacing:3px;}
QPushButton#navsection:hover {color:$focus;background:transparent;}
QPushButton#navbtn {background:transparent;border:none;border-left:3px solid transparent;border-radius:0px;padding:4px 12px;text-align:left;color:$text2;font-size:13px;}
QPushButton#navbtn:hover {background:$card2;color:$text;border-left-color:$line2;}
QPushButton#navbtn:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 $sel,stop:1 transparent);color:$text;font-weight:600;border-left:3px solid $a1;}
QPushButton#navsub {background:transparent;border:none;padding:3px 10px 3px 42px;text-align:left;color:$muted;font-size:12px;}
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
$extra
""")

# v1.01: the Vice Menu look's own rules (flat solid colours, hard edges, pink selection, white active tab)
MENU_EXTRA = Template("""
QWidget#root {background:$bg0;}
QFrame#rail {background:$card;border:none;border-top:3px solid $a1;}
QFrame#header {background:$bg0;}
QFrame#sunsetline {background:$a1;}
QFrame#menutabs, QFrame#menuprompts {background:$bg0;}
QPushButton#menutab {background:$card;color:$text;border:none;padding:10px 20px;font-size:13px;font-weight:700;letter-spacing:1px;}
QPushButton#menutab:hover {background:$card2;}
QPushButton#menutab:checked {background:#ffffff;color:$bg0;}
QLabel#keychip {background:#ffffff;color:$bg0;font-family:Consolas;font-size:11px;font-weight:700;padding:2px 6px;border-radius:3px;min-width:14px;}
QLabel#prompttext {color:$text;font-size:12px;font-weight:700;letter-spacing:1px;}
QPushButton#navbtn {border:none;padding:9px 18px;color:$text;font-size:14px;}
QPushButton#navbtn:hover {background:$card2;color:$text;border:none;}
QPushButton#navbtn:checked {background:$a1;color:$on_accent;font-weight:700;border:none;}
QPushButton#navbtn:focus {background:#ffffff;color:$bg0;font-weight:700;}
QPushButton#navsub {padding:5px 10px 5px 46px;color:$muted;font-size:13px;}
QPushButton#navsub[active="true"] {color:$a1;font-weight:700;}
QLabel#heading {font-style:italic;color:$text;}
QLabel#section {font-family:"$body";font-weight:800;letter-spacing:2px;color:$text;font-size:12px;border-left:4px solid $a1;padding-left:10px;}
QLabel#stat_title {font-family:"$body";font-size:11px;font-weight:700;letter-spacing:2px;}
QHeaderView::section {font-family:"$body";font-weight:700;}
QPushButton#navsection {font-family:"$body";}
QLabel#crumb {color:$text;font-family:"$body";}
QFrame#card {background:$card;border:none;border-top:3px solid $a1;}
QFrame#stat {background:$card;border:none;border-top:3px solid $a1;}
QFrame#stat:hover {border-top-color:$a2;}
QFrame#welcome {background:$card;border:3px dashed $line2;}
QPushButton {background:$card2;border:none;border-bottom:2px solid $line2;padding:8px 16px;}
QPushButton:hover {background:$sel;border-bottom-color:$a1;}
QPushButton#primary {background:$a1;color:$on_accent;border:none;font-weight:800;letter-spacing:1px;}
QPushButton#primary:hover {background:#ffffff;color:$bg0;}
QPushButton#chip:checked {background:$a1;color:$on_accent;}
QCheckBox::indicator:checked {background:$a1;border-color:$a1;}
QLabel#badge_dirty {background:$a1;color:$on_accent;border-radius:0px;}
QTabBar::tab:selected {background:#ffffff;color:$bg0;border-color:#ffffff;}
QListWidget::item:selected, QTableView::item:selected {background:$a1;color:$on_accent;}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {background:$a1;}
QStatusBar {background:$bg0;border-top:1px solid $line;}
QLabel#devicetext {color:$muted;font-size:11px;font-weight:700;letter-spacing:2px;}
QPushButton#tile {background:$card2;color:$text;border:none;border-left:4px solid $line2;padding:10px 20px;text-align:left;font-weight:700;letter-spacing:0.5px;}
QPushButton#tile:hover {background:$sel;border-left-color:$a1;}
QPushButton#tile:focus {background:#ffffff;color:$bg0;border-left-color:$a1;}
QPushButton#tile:disabled {color:$dim;border-left-color:$line;background:$card;}
QFrame#fieldrow {background:$card;border:none;border-left:4px solid $a1;}
QFrame#detailpanel {background:$card;border:none;border-top:4px solid $a1;}
QFrame#detailpanel QFrame#fieldrow {background:$card2;}
QFrame#detailpanel QLabel {background:transparent;}
QWidget#actiontiles {background:transparent;}
QFrame#detailpanel QLabel#section {margin-top:8px;}
QLabel#detailtitle {font-family:Impact;font-size:40px;color:$text;text-transform:uppercase;background:transparent;}
QLabel#detailtitle[size="m"] {font-size:30px;}
QLabel#detailtitle[size="s"] {font-size:20px;}
QFrame#countbox {background:$card2;border:none;border-left:4px solid $a2;}
QLabel#bignumber {font-family:Impact;font-size:34px;color:$text;background:transparent;}
QFrame#detailpanel QLabel#statechip, QLabel#statechip {background:$card2;color:$muted;font-weight:900;letter-spacing:2px;padding:6px 14px;}
QFrame#detailpanel QLabel#statechip[found="true"], QLabel#statechip[found="true"] {background:$a1;color:$on_accent;}
QProgressBar#bigbar {background:$card2;border:none;}
QProgressBar#bigbar::chunk {background:$a1;}
QLabel#stat_value {font-family:Impact;font-size:36px;font-weight:400;color:$a1;}
QLabel#moneybig {font-family:Impact;font-size:44px;color:$a1;background:transparent;}
QPushButton#quickadd {background:$card2;color:$text;border:none;border-left:3px solid $a2;padding:4px 12px;font-weight:800;}
QPushButton#quickadd:hover, QPushButton#quickadd:focus {background:#ffffff;color:$bg0;}
QLabel#detailvalue {font-size:15px;font-weight:700;color:$text;background:transparent;}
QFrame#detailpanel QLabel#platebadge, QLabel#platebadge {background:#f4f1e8;color:#16244a;border:3px solid #16244a;font-family:Consolas;font-size:22px;font-weight:900;letter-spacing:3px;padding:6px 16px;min-width:150px;}
QTableView#bigrows, QListWidget#bigrows {font-size:16px;font-weight:600;}
QListWidget#bigrows::item {padding:8px 10px;}
QListWidget#sectionlist {background:$card;border:none;font-family:Impact;font-size:22px;text-transform:uppercase;outline:none;}
QListWidget#sectionlist::item {padding:12px 18px;color:$muted;border-left:4px solid transparent;}
QListWidget#sectionlist::item:hover {color:$text;}
QListWidget#sectionlist::item:selected {background:$a1;color:$on_accent;border-left:4px solid #ffffff;}
QTableView#bigrows::item {padding-left:10px;}
QLabel#fieldlabel {color:$muted;font-size:11px;font-weight:800;letter-spacing:2px;background:transparent;}
QLabel#muted {color:$muted;}
QLabel#notice, QLabel#warning, QLabel#danger {border-radius:0px;border:none;padding:10px 14px;}
QLabel#notice {background:$card;border-left:4px solid $focus;}
QLabel#warning {background:$warn;border-left:4px solid $a1;}
QLabel#danger {background:$danger;border-left:4px solid $danger_line;}
QLineEdit, QComboBox, QPlainTextEdit, QAbstractSpinBox {background:$card2;border:none;border-bottom:2px solid $line2;border-radius:0px;padding:8px 12px;font-weight:600;}
QLineEdit:hover, QComboBox:hover {background:$sel;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QAbstractSpinBox:focus {border:2px solid $a1;background:$sel;}
QComboBox QAbstractItemView {background:$card;border:2px solid $a1;outline:0;}
QComboBox QAbstractItemView::item {padding:8px 12px;min-height:22px;}
QComboBox QAbstractItemView::item:selected {background:$a1;color:$on_accent;}
QPushButton:focus {background:#ffffff;color:$bg0;border-bottom:2px solid $a1;}
QPushButton#primary:focus {background:#ffffff;color:$bg0;}
QCheckBox {color:$text;font-weight:600;}
QCheckBox:focus {color:$a1;}
QCheckBox::indicator {width:18px;height:18px;border-radius:0px;border:2px solid $line2;background:$card2;}
QCheckBox::indicator:checked {background:$a1;border-color:$a1;}
QTabBar::tab {background:$card;color:$text;border:none;padding:9px 22px;margin-right:4px;font-weight:700;letter-spacing:1px;}
QTabBar::tab:first, QTabBar::tab:last {border-radius:0px;border:none;}
QTabBar::tab:hover {background:$card2;}
QTabBar::tab:selected {background:#ffffff;color:$bg0;border:none;}
QTabWidget::pane {border:none;border-top:3px solid $a1;}
QTableView, QListWidget, QTreeView {background:$card;border:none;border-top:3px solid $a1;border-radius:0px;alternate-background-color:$alt;selection-background-color:$a1;selection-color:$on_accent;outline:0;}
QTableView:focus, QListWidget:focus, QTreeView:focus {border:2px solid $a1;}
QTableView::item {padding:8px 10px;border:none;}
QTableView::item:hover, QListWidget::item:hover {background:$sel;}
QTableView::item:selected, QListWidget::item:selected {background:$a1;color:$on_accent;}
QHeaderView::section {background:$bg0;color:$muted;border:none;border-bottom:2px solid $line2;padding:9px 10px;font-size:11px;letter-spacing:2px;}
QScrollBar:vertical {width:8px;}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {background:$line2;border-radius:0px;}
QMenu {background:$card;border:2px solid $a1;border-radius:0px;padding:4px;}
QMenu::item {padding:9px 22px;border-radius:0px;}
QMenu::item:selected {background:$a1;color:$on_accent;}
QToolTip {background:#ffffff;color:$bg0;border:none;padding:6px 8px;}
QFrame#palette {background:$card;border:3px solid $a1;border-radius:0px;}
QDialog {background:$bg0;}
QSplitter::handle {background:$bg0;}
""")


def tokens(name='Leonida Dusk', accent=None):
    t = dict(THEMES.get(name, THEMES['Leonida Dusk'])); t['name'] = name if name in THEMES else 'Leonida Dusk'
    if accent in CHARACTER_ACCENTS and not t.get('fixed_accent'):
        t['a1'], t['a2'], t['a3'] = CHARACTER_ACCENTS[accent]; t['accent'] = accent
    return t


def _sheet(t):
    extra = MENU_EXTRA.substitute(t) if t.get('menu') else ''
    if t.get('style') not in (None, 'pause'):
        from style_sheets import STYLE_EXTRA
        extra += STYLE_EXTRA[t['style']].substitute(t)
    return TEMPLATE.substitute(t, combo_arrow=_ARROW, extra=extra)


TEXT_SIZES = {'Normal': 0, 'Large': 2, 'Extra large': 4}


def size_css(choice):
    """v1.09: extra rules that raise every text size by 0 / 2 / 4 px (Themes page > Text size)."""
    d = TEXT_SIZES.get(choice, 2)
    if not d: return ''
    return chr(10).join(('',
        f'QWidget {{font-size:{13 + d}px;}}',
        f'QPushButton, QLineEdit, QComboBox, QCheckBox, QTabBar::tab {{font-size:{13 + d}px;}}',
        f'QTableView, QTreeView, QListWidget {{font-size:{13 + d}px;}}',
        f'QHeaderView::section {{font-size:{11 + d // 2}px;}}',
        f'QLabel#muted, QLabel#hint, QLabel#notice, QLabel#warning {{font-size:{12 + d}px;}}',
        f'QPushButton#navbtn {{font-size:{14 + d}px;}}', ''))


def build_style(name='Leonida Dusk', accent=None):
    return _sheet(tokens(name, accent))


def use(name='Leonida Dusk', accent=None):
    """Make `name` the current theme for painted widgets; returns its style sheet."""
    CURRENT.clear(); CURRENT.update(tokens(name, accent))
    return _sheet(CURRENT)
