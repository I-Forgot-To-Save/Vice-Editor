"""v1.02 controller support: reads a game controller through SDL (pygame) and emits menu buttons.

Works with PlayStation (DualSense / DualShock), Xbox, Switch Pro and other SDL-mapped pads. Buttons are reported by
position (south = A / Cross), so one mapping fits every pad; `kind` picks the icons. Input is read only while one of
the editor's windows is active, so playing a game with the editor open behind it does nothing here. Without pygame
the editor runs as before (keyboard and mouse only).
"""
import os
import time
import warnings
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtWidgets import QApplication

KINDS = ('playstation', 'xbox', 'switch', 'generic')


def kind_of(name):
    n = (name or '').lower()
    if any(k in n for k in ('xbox', 'xinput', 'x-box')): return 'xbox'      # first: "Xbox Wireless Controller"
    if any(k in n for k in ('dualsense', 'dualshock', 'ps5', 'ps4', 'ps3', 'playstation', 'sony')) or n == 'wireless controller': return 'playstation'
    if any(k in n for k in ('nintendo', 'pro controller', 'joy-con', 'switch')): return 'switch'
    return 'generic'


def _load_sdl():
    os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')                 # no SDL window; Qt owns the screen
    os.environ['SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS'] = '1'          # read the pad although SDL has no focused window
    os.environ['SDL_GAMECONTROLLER_USE_BUTTON_LABELS'] = '0'          # Nintendo pads by position too: south = select
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        import pygame
        from pygame._sdl2 import controller
    pygame.display.init(); pygame.joystick.init(); controller.init()
    return pygame, controller


class Gamepad(QObject):
    """Polls every 16 ms. pressed(name) for: a b x y lb rb lt rt start back up down left right; scroll(dy) from the
    right stick; device(kind, name) when a pad connects ('keyboard', '' when none is left)."""
    pressed = pyqtSignal(str)
    scroll = pyqtSignal(float)
    device = pyqtSignal(str, str)
    FIRST, REPEAT, DEAD = 0.35, 0.09, 0.5

    def __init__(self, parent=None, defer=False):
        super().__init__(parent)
        self.pad = None; self.pads = {}; self.kind = 'keyboard'; self.name = ''; self.held = {}; self.next_scan = 0
        self.pygame = None
        if not defer: self.start()                     # v1.43: deferred: the window calls start() once it has drawn

    def start(self):
        if self.pygame is not None: return
        try:
            self.pygame, self.ctl = _load_sdl()
        except Exception:
            self.pygame = None; return
        P = self.pygame
        self.buttons = {'a': P.CONTROLLER_BUTTON_A, 'b': P.CONTROLLER_BUTTON_B, 'x': P.CONTROLLER_BUTTON_X,
                        'y': P.CONTROLLER_BUTTON_Y, 'lb': P.CONTROLLER_BUTTON_LEFTSHOULDER,
                        'rb': P.CONTROLLER_BUTTON_RIGHTSHOULDER, 'start': P.CONTROLLER_BUTTON_START,
                        'back': P.CONTROLLER_BUTTON_BACK, 'up': P.CONTROLLER_BUTTON_DPAD_UP,
                        'down': P.CONTROLLER_BUTTON_DPAD_DOWN, 'left': P.CONTROLLER_BUTTON_DPAD_LEFT,
                        'right': P.CONTROLLER_BUTTON_DPAD_RIGHT}
        self.timer = QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(16)

    @property
    def available(self):
        return self.pygame is not None

    def _scan(self):
        """v1.02.1: keep every connected pad open (plugged in later too); drop unplugged ones."""
        P = self.pygame
        for key, (g, name) in list(self.pads.items()):
            try: ok = g.attached()
            except Exception: ok = False
            if not ok:
                del self.pads[key]
                if self.pad is g: self.pad = None
        for i in range(P.joystick.get_count()):
            if not self.ctl.is_controller(i): continue
            guid = P.joystick.Joystick(i).get_instance_id()            # stays the same while the pad is plugged in
            if guid in self.pads: continue
            g = self.ctl.Controller(i); self.pads[guid] = (g, self.ctl.name_forindex(i) or 'Controller')
            if self.pad is None: self._use(g, self.pads[guid][1])
        if self.pad is None and not self.pads and self.kind != 'keyboard':
            self.kind, self.name = 'keyboard', ''; self.device.emit('keyboard', '')
        elif self.pad is None and self.pads:
            g, name = next(iter(self.pads.values())); self._use(g, name)

    def _use(self, g, name):
        """Make pad `g` the active one: its icons go in the prompts."""
        if g is self.pad: return
        self.pad = g; self.name = name; self.kind = kind_of(name); self.held.clear(); self.device.emit(self.kind, self.name)

    def _state(self, g=None):
        g = g or self.pad; P = self.pygame
        on = {k: bool(g.get_button(b)) for k, b in self.buttons.items()}
        lx, ly = g.get_axis(P.CONTROLLER_AXIS_LEFTX) / 32767, g.get_axis(P.CONTROLLER_AXIS_LEFTY) / 32767
        on['up'] |= ly < -self.DEAD; on['down'] |= ly > self.DEAD; on['left'] |= lx < -self.DEAD; on['right'] |= lx > self.DEAD
        on['lt'] = g.get_axis(P.CONTROLLER_AXIS_TRIGGERLEFT) > 16000; on['rt'] = g.get_axis(P.CONTROLLER_AXIS_TRIGGERRIGHT) > 16000
        return on, g.get_axis(P.CONTROLLER_AXIS_RIGHTY) / 32767

    def poll(self):
        try:
            self.pygame.event.pump()
            now = time.monotonic()
            if now >= self.next_scan:
                self.next_scan = now + 1.0; self._scan()
            if self.pad is None: return
            for g, name in list(self.pads.values()):            # another pad pressed something: it takes over
                if g is not self.pad and any(self._state(g)[0].values()): self._use(g, name); break
            on, ry = self._state()
        except Exception:
            self.pad = None; return
        if QApplication.activeWindow() is None:                       # editor not in front: ignore, forget holds
            self.held.clear(); return
        for k, down in on.items():
            if not down: self.held.pop(k, None); continue
            t = self.held.get(k)
            if t is None:
                self.held[k] = now + self.FIRST; self.pressed.emit(k)
            elif k in ('up', 'down', 'left', 'right') and now >= t:   # directions repeat while held
                self.held[k] = now + self.REPEAT; self.pressed.emit(k)
        if abs(ry) > 0.25: self.scroll.emit(ry)


class KeyWatch(QObject):
    """App-wide filter: a real key press, mouse click or wheel turn (not one pad_nav made) switches the prompts back to
    keyboard & mouse."""
    def __init__(self, on_key):
        super().__init__(); self.on_key = on_key

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        if event.type() in (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress, QEvent.Type.Wheel) and event.spontaneous(): self.on_key()
        return False
