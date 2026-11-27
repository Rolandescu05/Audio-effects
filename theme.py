"""Dark theme and custom Canvas widgets (plain Tkinter, no extra dependencies)."""

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# ---------- colors ----------

BG = "#0f1117"
SURFACE = "#171a23"
SURFACE_2 = "#1f2330"
SURFACE_3 = "#2a2f3e"
SURFACE_4 = "#353b4d"
BORDER = "#2a2f3e"

TEXT = "#e6e8ef"
TEXT_MUTED = "#8b91a3"
TEXT_DISABLED = "#555b6c"

ACCENT = "#7c6cff"
ACCENT_HOVER = "#8f81ff"
ACCENT_PRESS = "#6a59f0"
ACCENT_MUTED = "#4a4f63"   # sliders of a disabled effect

DANGER = "#e5484d"
DANGER_HOVER = "#ef5f63"
DANGER_PRESS = "#cc3b40"

FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "Helvetica"
FONT = (FONT_FAMILY, 10)
FONT_SMALL = (FONT_FAMILY, 9)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_TITLE = (FONT_FAMILY, 16, "bold")
FONT_SECTION = (FONT_FAMILY, 11, "bold")


def apply_theme(root: tk.Tk) -> None:
    root.configure(bg=BG)
    root.option_add("*Font", FONT)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=TEXT, font=FONT)
    style.configure(
        "Dark.TSpinbox",
        fieldbackground=SURFACE_2, background=SURFACE_3, foreground=TEXT,
        arrowcolor=TEXT_MUTED, bordercolor=BORDER, lightcolor=SURFACE_2,
        darkcolor=SURFACE_2, insertcolor=TEXT, padding=(6, 4),
        selectbackground=ACCENT, selectforeground="#ffffff",
    )
    style.map(
        "Dark.TSpinbox",
        bordercolor=[("focus", ACCENT)],
        arrowcolor=[("pressed", ACCENT), ("active", TEXT)],
        background=[("active", SURFACE_4)],
    )
    _dark_title_bar(root)


def _dark_title_bar(root: tk.Tk) -> None:
    """Dark title bar on Windows 10/11."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new / old)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
    except Exception:
        pass


def _round_rect(canvas, x1, y1, x2, y2, r, **kwargs):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
        x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
        x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=16, **kwargs)


def _bg_of(widget) -> str:
    try:
        return widget.cget("bg")
    except tk.TclError:
        return BG


# ---------- Section / Divider ----------

class Section(tk.Frame):
    """Small uppercase title (`header`) with content below (`body`)."""

    def __init__(self, master, title: str, **kwargs):
        super().__init__(master, bg=BG, **kwargs)
        self.header = tk.Frame(self, bg=BG)
        self.header.pack(fill="x")
        tk.Label(self.header, text=title.upper(), bg=BG, fg=TEXT_MUTED,
                 font=(FONT_FAMILY, 9, "bold")).pack(side="left")
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="x", pady=(10, 0))


def divider(master) -> tk.Frame:
    return tk.Frame(master, bg=BORDER, height=1)


# ---------- RoundedButton ----------

class RoundedButton(tk.Canvas):
    """Rounded button with a ttk-compatible `state([...])` method."""

    VARIANTS = {
        # (normal, hover, pressed, text color)
        "primary": (ACCENT, ACCENT_HOVER, ACCENT_PRESS, "#ffffff"),
        "secondary": (SURFACE_3, SURFACE_4, SURFACE_2, TEXT),
        "danger": (DANGER, DANGER_HOVER, DANGER_PRESS, "#ffffff"),
        "ghost": (BG, SURFACE_3, SURFACE_2, TEXT_MUTED),
    }

    def __init__(self, master, text: str, command=None, variant: str = "secondary",
                 width: int | None = None, height: int = 36, radius: int = 8):
        self._font = tkfont.Font(font=FONT if variant == "ghost" else FONT_BOLD)
        width = width or self._font.measure(text) + (20 if variant == "ghost" else 36)
        super().__init__(master, width=width, height=height, bg=_bg_of(master),
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self.command = command
        self._colors = self.VARIANTS[variant]
        self._disabled = False
        self._hover = False
        self._pressed = False

        self._focus_ring = _round_rect(self, 1, 1, width - 1, height - 1, radius + 1,
                                       fill="", outline="", width=2)
        self._shape = _round_rect(self, 3, 3, width - 3, height - 3, radius, outline="")
        self._label = self.create_text(width / 2, height / 2, text=text, font=self._font)
        self._redraw()

        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False, pressed=False))
        self.bind("<ButtonPress-1>", lambda e: self._set(pressed=True))
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", lambda e: self.itemconfigure(self._focus_ring, outline=ACCENT))
        self.bind("<FocusOut>", lambda e: self.itemconfigure(self._focus_ring, outline=""))
        self.bind("<Return>", lambda e: self._invoke())
        self.bind("<space>", lambda e: self._invoke())

    def _set(self, hover=None, pressed=None):
        if hover is not None:
            self._hover = hover
        if pressed is not None:
            self._pressed = pressed
        self._redraw()

    def _redraw(self):
        normal, hover, pressed, fg = self._colors
        if self._disabled:
            fill, fg = SURFACE_2, TEXT_DISABLED
        elif self._pressed:
            fill = pressed
        elif self._hover:
            fill = hover
        else:
            fill = normal
        self.itemconfigure(self._shape, fill=fill)
        self.itemconfigure(self._label, fill=fg)
        self.configure(cursor="arrow" if self._disabled else "hand2")

    def _on_release(self, event):
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        was_pressed = self._pressed
        self._set(pressed=False)
        if was_pressed and inside:
            self._invoke()

    def _invoke(self):
        if not self._disabled and self.command:
            self.command()

    def configure_text(self, text: str):
        self.itemconfigure(self._label, text=text)

    def state(self, spec=None):
        if spec:
            for flag in spec:
                if flag == "disabled":
                    self._disabled = True
                elif flag == "!disabled":
                    self._disabled = False
            self._redraw()
        return ("disabled",) if self._disabled else ()


# ---------- Slider ----------

class Slider(tk.Canvas):
    """Horizontal slider with a label and the current value."""

    HEIGHT = 50
    TRACK_Y = 36
    PAD = 10        # keeps the thumb from being clipped at the ends
    THUMB_R = 7

    def __init__(self, master, label: str, minimum: float, maximum: float,
                 resolution: float, value: float, command=None, width: int = 230):
        super().__init__(master, width=width, height=self.HEIGHT, bg=_bg_of(master),
                         highlightthickness=0, bd=0, takefocus=1, cursor="hand2")
        self.minimum, self.maximum, self.resolution = minimum, maximum, resolution
        self.command = command
        self._width = width
        self._active = True
        self._hover = False
        self._dragging = False
        self._decimals = self._count_decimals(resolution)

        x1, x2, y = self.PAD, width - self.PAD, self.TRACK_Y
        self._label = self.create_text(2, 12, text=label, anchor="w", fill=TEXT_MUTED, font=FONT_SMALL)
        self._value_text = self.create_text(width - 2, 12, anchor="e", fill=TEXT, font=FONT_BOLD)
        self._track = self.create_polygon(self._bar_points(x1, x2), smooth=True,
                                          splinesteps=16, fill=SURFACE_3, outline="")
        self._fill = self.create_polygon(self._bar_points(x1, x1 + 6), smooth=True,
                                         splinesteps=16, fill=ACCENT, outline="")
        self._halo = self.create_oval(0, 0, 0, 0, fill="", outline="", width=0)
        self._thumb = self.create_oval(0, 0, 0, 0, fill="#ffffff", outline=ACCENT, width=3)

        self.value = None
        self.set(value, notify=False)

        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<MouseWheel>", self._on_wheel)
        self.bind("<Button-4>", lambda e: self.step(+1))   # Linux
        self.bind("<Button-5>", lambda e: self.step(-1))
        self.bind("<Left>", lambda e: self.step(-1))
        self.bind("<Right>", lambda e: self.step(+1))
        self.bind("<FocusIn>", lambda e: self._redraw())
        self.bind("<FocusOut>", lambda e: self._redraw())
        self.bind("<Configure>", self._on_resize)

    @staticmethod
    def _count_decimals(resolution: float) -> int:
        text = f"{resolution:.10f}".rstrip("0")
        return len(text.split(".")[1]) if "." in text else 0

    def _snap(self, value: float) -> float:
        value = max(self.minimum, min(self.maximum, value))
        steps = round((value - self.minimum) / self.resolution)
        value = self.minimum + steps * self.resolution
        return round(min(self.maximum, value), self._decimals)

    def _x_for(self, value: float) -> float:
        span = self.maximum - self.minimum or 1
        return self.PAD + (value - self.minimum) / span * (self._width - 2 * self.PAD)

    def _value_for(self, x: float) -> float:
        frac = (x - self.PAD) / (self._width - 2 * self.PAD)
        return self.minimum + frac * (self.maximum - self.minimum)

    def set(self, value: float, notify: bool = True):
        value = self._snap(float(value))
        changed = value != self.value
        self.value = value
        self._redraw()
        if changed and notify and self.command:
            self.command(value)

    def get(self) -> float:
        return self.value

    def step(self, direction: int):
        self.set(self.value + direction * self.resolution)

    def set_active(self, active: bool):
        self._active = active
        self._redraw()

    def _redraw(self):
        x = self._x_for(self.value)
        y = self.TRACK_Y
        accent = ACCENT if self._active else ACCENT_MUTED
        emphasized = self._hover or self._dragging or self.focus_get() is self
        r = self.THUMB_R + (1 if emphasized else 0)

        self.coords(self._fill, *self._fill_points(x))
        self.itemconfigure(self._fill, fill=accent)
        self.coords(self._thumb, x - r, y - r, x + r, y + r)
        self.itemconfigure(self._thumb, outline=accent,
                           fill="#ffffff" if self._active else TEXT_MUTED)
        if emphasized and self._active:
            h = r + 5
            self.coords(self._halo, x - h, y - h, x + h, y + h)
            self.itemconfigure(self._halo, fill="#2c2850")
        else:
            self.coords(self._halo, 0, 0, 0, 0)
            self.itemconfigure(self._halo, fill="")

        text = f"{self.value:.{self._decimals}f}" if self._decimals else f"{int(round(self.value))}"
        self.itemconfigure(self._value_text, text=text, fill=TEXT if self._active else TEXT_MUTED)

    def _on_resize(self, event):
        if event.width == self._width or event.width < 4 * self.PAD:
            return
        self._width = event.width
        self.coords(self._track, *self._bar_points(self.PAD, self._width - self.PAD))
        self.coords(self._value_text, self._width - 2, 12)
        self._redraw()

    def _fill_points(self, x):
        # Bipolar ranges (e.g. Pan, Semitones) fill from 0 instead of from the left.
        start = self._x_for(0) if self.minimum < 0 < self.maximum else self.PAD
        x1, x2 = min(start, x), max(start, x)
        if x2 - x1 < 6:
            x1, x2 = x1 - 3, x1 + 3
        return self._bar_points(x1, x2)

    def _bar_points(self, x1, x2):
        y = self.TRACK_Y
        r = 3
        return [
            x1 + r, y - 3, x1 + r, y - 3, x2 - r, y - 3, x2 - r, y - 3, x2, y - 3, x2, y - 3 + r,
            x2, y - 3 + r, x2, y + 3 - r, x2, y + 3 - r, x2, y + 3, x2 - r, y + 3, x2 - r, y + 3,
            x1 + r, y + 3, x1 + r, y + 3, x1, y + 3, x1, y + 3 - r, x1, y + 3 - r, x1, y - 3 + r,
            x1, y - 3 + r, x1, y - 3,
        ]

    def _set_hover(self, hover: bool):
        self._hover = hover
        self._redraw()

    def _on_press(self, event):
        self.focus_set()
        self._dragging = True
        self.set(self._value_for(event.x))

    def _on_drag(self, event):
        self.set(self._value_for(event.x))

    def _on_release(self, event):
        self._dragging = False
        self._redraw()

    def _on_wheel(self, event):
        self.step(1 if event.delta > 0 else -1)


# ---------- ToggleSwitch ----------

class ToggleSwitch(tk.Canvas):
    """On/off switch bound to a `tk.BooleanVar`."""

    W, H = 40, 22

    def __init__(self, master, variable: tk.BooleanVar, command=None):
        super().__init__(master, width=self.W, height=self.H, bg=_bg_of(master),
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self.variable = variable
        self.command = command
        self._track = _round_rect(self, 1, 1, self.W - 1, self.H - 1, self.H / 2, outline="")
        self._knob = self.create_oval(0, 0, 0, 0, fill="#ffffff", outline="")
        self._redraw()

        self.bind("<ButtonRelease-1>", lambda e: self.toggle())
        self.bind("<space>", lambda e: self.toggle())
        self.bind("<Return>", lambda e: self.toggle())
        variable.trace_add("write", lambda *args: self._redraw())

    def toggle(self):
        self.variable.set(not self.variable.get())
        if self.command:
            self.command()

    def _redraw(self):
        on = self.variable.get()
        self.itemconfigure(self._track, fill=ACCENT if on else SURFACE_4)
        pad = 3
        d = self.H - 2 * pad
        x = self.W - pad - d if on else pad
        self.coords(self._knob, x, pad, x + d, pad + d)
        self.itemconfigure(self._knob, fill="#ffffff" if on else "#c9ccd6")
