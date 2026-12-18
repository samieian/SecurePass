"""SecurePass 2.6.5 — motion-rich floating-island password studio."""
from __future__ import annotations

import math
import os
import sys
import tkinter as tk

from PIL import Image, ImageDraw

import customtkinter as ctk

from password_generator import CHARACTER_GROUPS, MAX_LENGTH, MIN_LENGTH, generate_password

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

P = {
    "bg": "#090A16", "surface": "#111126", "island": "#1B1936",
    "inner": "#242142", "stroke": "#3A315A", "title": "#17142F",
    "text": "#FAF7FF", "muted": "#ABA2C6", "purple": "#B89AFF",
    "purple_hover": "#D2B9FF", "green": "#54E5BA",
    "yellow": "#FFD48A", "red": "#FF8DAB",
}

class SecurePassApp(ctk.CTk):
    """Self-contained desktop UI. Passwords are never stored or transmitted."""

    def __init__(self):
        # Give Windows one stable application identity before the first window
        # is created, so the taskbar icon is not repeatedly regrouped.
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                    "Samieian.SecurePass.Desktop")
            except (OSError, AttributeError):
                pass
        super().__init__()
        self._app_hicons = []
        self._icon_path = None
        self._set_app_icon()
        self.title("SecurePass 2.6.5 | Password Studio")
        self.geometry("1020x790")
        self.minsize(890, 720)
        self.configure(fg_color=P["bg"])
        self.length = tk.IntVar(value=15)
        self.options = {name: tk.BooleanVar(value=True) for name in CHARACTER_GROUPS}
        self.password = tk.StringVar()
        self.status = tk.StringVar(value="Private mode active · No passwords are saved.")
        self.visible = True
        self._drag_offset = None
        self._restore_geometry = None
        self._maximized = False
        self._clear_clipboard_id = None
        self._meter_animation_id = None
        self._intro_animation_id = None
        self._glow_animation_id = None
        self._indicator_animation_id = None
        self._password_animation_id = None
        self._scroll_animation_id = None
        self._scroll_target = 0.0
        self._scroll_position = 0.0
        self._tweens = {}
        self._titlebar_images = []
        self._meter_current = 0.0
        self._meter_target = 0.0
        self._generated_value = ""
        self._reveal_step = 0
        self._animations_enabled = True
        self._frameless = sys.platform == "win32"
        self._rounding_job = None
        self._last_region_size = None
        self._last_region_maximized = None
        self._last_configured_size = None
        if self._frameless:
            self.overrideredirect(True)
            self.after(100, self._show_on_taskbar)
            self.after(140, self._apply_native_window_icons)
            self.after(160, self._round_window)
            self.bind("<Configure>", self._schedule_round_window, add="+")
        self._build()
        self._setup_smooth_scroll()
        self._generate()
        self.after(120, self._intro)
        self.after(850, self._pulse_indicator)
        self.protocol("WM_DELETE_WINDOW", self._quit)
        self.bind("<Control-g>", lambda _event: self._generate())
        self.bind("<Control-c>", lambda _event: self._copy())

    def _schedule_round_window(self, event=None):
        """Debounce native corner updates during window resizing."""
        if event is not None and event.widget is not self:
            return
        if not self._frameless:
            return
        # Moving the window raises Configure too; only a changed size needs
        # the relatively expensive GDI region and a Windows redraw.
        dimensions = (self.winfo_width(), self.winfo_height(), self._maximized)
        if dimensions == self._last_configured_size:
            return
        self._last_configured_size = dimensions
        if self._rounding_job is not None:
            self.after_cancel(self._rounding_job)
        self._rounding_job = self.after(110, self._round_window)

    def _round_window(self):
        """Round the entire Windows top-level HWND, not just its inner panels.

        SetWindowRgn clips the outer borderless Tk window; its OS-owned region
        gets replaced on size changes and cleared while maximized.
        """
        self._rounding_job = None
        if not self._frameless or not self.winfo_exists():
            return
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            gdi32 = ctypes.windll.gdi32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            user32.GetWindowRect.restype = wintypes.BOOL
            user32.SetWindowRgn.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.BOOL]
            user32.SetWindowRgn.restype = ctypes.c_int
            gdi32.CreateRoundRectRgn.argtypes = [
                ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                ctypes.c_int, ctypes.c_int]
            gdi32.CreateRoundRectRgn.restype = ctypes.c_void_p
            gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
            gdi32.DeleteObject.restype = wintypes.BOOL
            hwnd = user32.GetParent(self.winfo_id()) or self.winfo_id()
            rect = wintypes.RECT()
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            if width < 100 or height < 100:
                return
            if ((width, height) == self._last_region_size
                    and self._maximized == self._last_region_maximized):
                return
            if self._maximized:
                user32.SetWindowRgn(hwnd, None, True)
                self._last_region_size = (width, height)
                self._last_region_maximized = True
                return
            region = gdi32.CreateRoundRectRgn(
                0, 0, width + 1, height + 1, 50, 50)
            if region:
                if user32.SetWindowRgn(hwnd, region, True):
                    self._last_region_size = (width, height)
                    self._last_region_maximized = False
                else:
                    gdi32.DeleteObject(region)
        except (OSError, AttributeError, ValueError):
            # Keep the existing rounded interior UI if the OS call fails.
            pass

    def _set_app_icon(self):
        """Set a real branded icon on the Tk window and taskbar."""
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base, "SecurePass.ico")
        self._icon_path = icon_path if os.path.isfile(icon_path) else None
        if not self._icon_path:
            return
        if sys.platform == "win32":
            try:
                self.iconbitmap(default=self._icon_path)
            except tk.TclError:
                pass
        try:
            from PIL import ImageTk
            with Image.open(self._icon_path) as source:
                source.load()
                bitmap = source.convert("RGBA")
            # Hold a strong reference: Tk will otherwise show its fallback icon.
            self._icon_photo = ImageTk.PhotoImage(bitmap, master=self)
            self.iconphoto(True, self._icon_photo)
        except (OSError, tk.TclError, ValueError):
            pass

    def _apply_native_window_icons(self):
        """Set ICON_SMALL and ICON_BIG on actual Windows HWNDs.

        A frameless Tk window has a wrapper HWND in addition to the child
        widget HWND. WM_SETICON is applied to both to prevent the Windows
        taskbar reverting to the generic Python/Tk icon after pinning.
        """
        if sys.platform != "win32" or not self._icon_path:
            return
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            user32.LoadImageW.argtypes = (
                wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                ctypes.c_int, ctypes.c_int, wintypes.UINT)
            user32.LoadImageW.restype = wintypes.HANDLE
            user32.SendMessageW.argtypes = (
                wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
            user32.SendMessageW.restype = wintypes.LPARAM
            IMAGE_ICON = 1
            LR_LOADFROMFILE = 0x0010
            LR_DEFAULTSIZE = 0x0040
            WM_SETICON = 0x0080
            self.update_idletasks()
            small = user32.LoadImageW(None, self._icon_path, IMAGE_ICON,
                                      16, 16, LR_LOADFROMFILE)
            big = user32.LoadImageW(None, self._icon_path, IMAGE_ICON,
                                    48, 48, LR_LOADFROMFILE)
            # Handles are owned by this app until exit.
            self._app_hicons = [icon for icon in (small, big) if icon]
            child = wintypes.HWND(self.winfo_id())
            wrapper = user32.GetParent(child)
            for hwnd in (child, wrapper):
                if hwnd:
                    if small:
                        user32.SendMessageW(hwnd, WM_SETICON, 0, small)
                    if big:
                        user32.SendMessageW(hwnd, WM_SETICON, 1, big)
        except (OSError, AttributeError, ValueError):
            pass

    def _lbl(self, parent, text, size=12, color="text", weight="normal", **kwargs):
        return ctk.CTkLabel(parent, text=text, text_color=P.get(color, color),
                            font=ctk.CTkFont(family="Segoe UI", size=size,
                                             weight=weight), **kwargs)

    def _build(self):
        self.chrome = ctk.CTkFrame(self, fg_color="transparent")
        self.chrome.pack(fill="both", expand=True, padx=13, pady=12)
        if self._frameless:
            self._titlebar(self.chrome)

        self.layout = ctk.CTkFrame(self.chrome, fg_color="transparent")
        self.layout.pack(fill="both", expand=True, pady=(12, 0))

        sidebar = ctk.CTkFrame(self.layout, width=212, corner_radius=25,
                               fg_color=P["surface"], border_width=1,
                               border_color=P["stroke"])
        sidebar.pack(side="left", fill="y", padx=(0, 15))
        sidebar.pack_propagate(False)

        self._lbl(sidebar, "◈  SECUREPASS", 17, weight="bold").pack(
            anchor="w", padx=23, pady=(31, 4))
        self._lbl(sidebar, "PASSWORD STUDIO", 9, "purple", "bold").pack(
            anchor="w", padx=25)
        ctk.CTkFrame(sidebar, height=2, fg_color=P["stroke"]).pack(
            fill="x", padx=22, pady=(27, 24))
        self._nav(sidebar, "◉   Generator", selected=True)
        self._nav(sidebar, "◇   Privacy by design", selected=False)
        ctk.CTkFrame(sidebar, fg_color="transparent").pack(expand=True)
        ctk.CTkFrame(sidebar, width=166, height=1,
                     fg_color=P["stroke"]).pack(pady=(0, 19))
        self._lbl(sidebar, "●   OFFLINE & SECURE", 10, "green", "bold").pack(
            anchor="w", padx=23)
        self._lbl(sidebar, "No account · No tracking", 9, "muted").pack(
            anchor="w", padx=23, pady=(8, 13))
        credit = ctk.CTkFrame(sidebar, corner_radius=15,
                              fg_color=P["inner"], border_width=1,
                              border_color=P["stroke"])
        credit.pack(fill="x", padx=15, pady=(0, 23))
        self._lbl(credit, "Developed By Samieian", 10,
                  "purple", "bold").pack(padx=8, pady=11)

        main = ctk.CTkScrollableFrame(self.layout, corner_radius=29,
                                      fg_color=P["surface"],
                                      border_width=1, border_color=P["stroke"],
                                      scrollbar_button_color=P["stroke"],
                                      scrollbar_button_hover_color=P["purple"])
        main.pack(fill="both", expand=True)
        self.scroll_panel = main
        content = ctk.CTkFrame(main, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=27, pady=25)

        top = ctk.CTkFrame(content, fg_color="transparent")
        top.pack(fill="x")
        self._lbl(top, "SECURITY  /  GENERATOR", 10, "purple", "bold").pack(
            side="left")
        badge = ctk.CTkFrame(top, fg_color=P["inner"], corner_radius=50)
        badge.pack(side="right")
        self.indicator = self._lbl(badge, "●  PRIVATE SESSION", 10, "green", "bold")
        self.indicator.pack(padx=14, pady=7)
        self._lbl(content, "Your password. Your control.", 26,
                  weight="bold").pack(anchor="w", pady=(13, 4))
        self._lbl(content, "Generate strong passwords locally — no cloud, no history.",
                  11, "muted").pack(anchor="w", pady=(0, 21))

        card = self._island(content)
        self._lbl(card, "GENERATED PASSWORD", 10, "muted", "bold").pack(
            anchor="w", padx=21, pady=(19, 7))
        password_row = ctk.CTkFrame(card, fg_color="transparent")
        password_row.pack(fill="x", padx=18, pady=(0, 12))
        self.output = ctk.CTkEntry(password_row, textvariable=self.password,
                                    height=55, corner_radius=15,
                                    fg_color=P["inner"], border_width=0,
                                    text_color=P["text"], show="",
                                    font=ctk.CTkFont(family="Consolas", size=22,
                                                     weight="bold"))
        self.output.pack(side="left", fill="x", expand=True)
        self.output.configure(state="readonly")
        self.eye = ctk.CTkButton(password_row, text="HIDE", width=70, height=48,
                                  corner_radius=14, command=self._toggle_visibility,
                                  fg_color=P["inner"], hover_color=P["stroke"],
                                  text_color=P["text"])
        self.eye.pack(side="left", padx=(10, 0))
        self._bind_button_motion(self.eye, P["inner"], "#4C3D70")
        strength = ctk.CTkFrame(card, fg_color="transparent")
        strength.pack(fill="x", padx=21, pady=(0, 6))
        self._lbl(strength, "Estimated strength", 11, "muted").pack(side="left")
        self.strength = self._lbl(strength, "...", 11, "green", "bold")
        self.strength.pack(side="right")
        self.password_card = card
        self.meter = ctk.CTkProgressBar(card, height=8, corner_radius=6,
                                        progress_color=P["green"],
                                        fg_color=P["stroke"])
        self.meter.pack(fill="x", padx=21, pady=(0, 21))
        self.meter.set(0)

        settings = self._island(content, pady=(16, 0))
        head = ctk.CTkFrame(settings, fg_color="transparent")
        head.pack(fill="x", padx=21, pady=(18, 8))
        self._lbl(head, "Password length", 13, weight="bold").pack(side="left")
        chip = ctk.CTkFrame(head, fg_color=P["inner"], corner_radius=12)
        chip.pack(side="right")
        self._lbl(chip, "", 15, "purple", "bold",
                  textvariable=self.length).pack(padx=17, pady=7)
        self.slider = ctk.CTkSlider(settings, from_=MIN_LENGTH, to=MAX_LENGTH,
                                     number_of_steps=5,
                                     command=self._on_length,
                                     button_color=P["purple"],
                                     button_hover_color=P["purple_hover"],
                                     progress_color=P["purple"],
                                     fg_color=P["stroke"], height=20)
        self.slider.set(15)
        self.slider.pack(fill="x", padx=24, pady=10)
        limits = ctk.CTkFrame(settings, fg_color="transparent")
        limits.pack(fill="x", padx=24)
        self._lbl(limits, "10 characters", 10, "muted").pack(side="left")
        self._lbl(limits, "15 characters", 10, "muted").pack(side="right")
        ctk.CTkFrame(settings, height=1, fg_color=P["stroke"]).pack(
            fill="x", padx=21, pady=(19, 13))
        self._lbl(settings, "Include characters", 13, weight="bold").pack(
            anchor="w", padx=21, pady=(0, 9))

        grid = ctk.CTkFrame(settings, fg_color="transparent")
        grid.pack(fill="x", padx=17, pady=(0, 18))
        groups = (
            ("lowercase", "Lowercase letters", "a–z"),
            ("uppercase", "Uppercase letters", "A–Z"),
            ("digits", "Numbers", "0–9"),
            ("symbols", "Special symbols", "! @ #"),
        )
        for n, (key, title, detail) in enumerate(groups):
            box = ctk.CTkFrame(grid, corner_radius=15, fg_color=P["inner"])
            box.grid(row=n // 2, column=n % 2, sticky="ew", padx=4, pady=4)
            toggle = ctk.CTkCheckBox(
                box, text=title, variable=self.options[key],
                command=self._update_meter, checkbox_width=20,
                checkbox_height=20, corner_radius=6,
                fg_color=P["purple"], hover_color=P["purple_hover"],
                border_color=P["stroke"], text_color=P["text"],
                font=ctk.CTkFont("Segoe UI", 11))
            toggle.pack(side="left", padx=12, pady=14)
            self._bind_option_hover(box)
            self._lbl(box, detail, 10, "muted").pack(side="right", padx=12)
        grid.columnconfigure(0, weight=1, uniform="cols")
        grid.columnconfigure(1, weight=1, uniform="cols")

        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(fill="x", pady=(17, 0))
        self.generate_button = ctk.CTkButton(actions, text="✦   GENERATE PASSWORD",
                      height=53, corner_radius=17, command=self._generate,
                      fg_color=P["purple"], hover_color=P["purple_hover"],
                      text_color="#1E1535",
                      font=ctk.CTkFont("Segoe UI", 12, "bold"))
        self.generate_button.pack(side="left", fill="x", expand=True)
        self._bind_button_motion(self.generate_button, P["purple"], "#DBC6FF")
        self.copy_button = ctk.CTkButton(actions, text="COPY", width=115, height=53,
                      corner_radius=17, command=self._copy,
                      fg_color=P["inner"], hover_color=P["stroke"],
                      text_color=P["text"],
                      font=ctk.CTkFont("Segoe UI", 12, "bold"))
        self.copy_button.pack(side="left", padx=(10, 0))
        self._bind_button_motion(self.copy_button, P["inner"], "#4C3D70")
        self._lbl(content, "", 10, "muted", textvariable=self.status,
                  wraplength=600).pack(anchor="w", pady=(13, 0))
        footer = ctk.CTkFrame(content, fg_color="transparent")
        footer.pack(fill="x", pady=(8, 8))
        self._lbl(footer, "Ctrl+G: Generate    ·    Ctrl+C: Copy",
                  10, "muted").pack(side="left")
        self.motion_switch = ctk.CTkSwitch(
            footer, text="Motion", width=42, height=20, switch_width=34,
            switch_height=18, font=ctk.CTkFont("Segoe UI", 10),
            text_color=P["muted"], fg_color=P["stroke"],
            progress_color=P["purple"], button_color=P["text"],
            command=self._toggle_motion)
        self.motion_switch.select()
        self.motion_switch.pack(side="right")

    def _island(self, parent, pady=0):
        island = ctk.CTkFrame(parent, corner_radius=29,
                              fg_color=P["island"], border_width=1,
                              border_color=P["stroke"])
        island.pack(fill="x", pady=pady)
        self._bind_card_hover(island)
        return island

    def _nav(self, parent, title, selected=False):
        frame = ctk.CTkFrame(parent, corner_radius=18,
                             fg_color=P["inner"] if selected else "transparent")
        frame.pack(fill="x", padx=15, pady=4)
        self._lbl(frame, title, 11, "purple" if selected else "muted",
                  "bold" if selected else "normal").pack(
                      anchor="w", padx=13, pady=14)

    def _titlebar(self, parent):
        bar = ctk.CTkFrame(parent, height=59, corner_radius=23,
                            fg_color=P["title"], border_width=1,
                            border_color=P["stroke"])
        bar.pack(fill="x")
        bar.pack_propagate(False)
        icon = ctk.CTkFrame(bar, width=36, height=36, corner_radius=12,
                             fg_color=P["inner"])
        icon.pack(side="left", padx=(15, 11))
        icon.pack_propagate(False)
        # Crisp, rounded vector lock — stays sharp at high DPI.
        brand_image = Image.new("RGBA", (112, 112))
        draw = ImageDraw.Draw(brand_image)
        draw.arc((31, 12, 81, 77), 180, 360, fill="#C5A5FF", width=11)
        draw.line((31, 44, 31, 69), fill="#C5A5FF", width=11)
        draw.line((81, 44, 81, 69), fill="#C5A5FF", width=11)
        draw.rounded_rectangle((20, 56, 92, 99), radius=13,
                               fill="#3D2B68", outline="#C5A5FF", width=6)
        draw.ellipse((50, 70, 62, 82), fill="#EDE3FF")
        draw.rounded_rectangle((54, 80, 58, 90), radius=2,
                               fill="#EDE3FF")
        self._brand_image = ctk.CTkImage(
            light_image=brand_image, dark_image=brand_image, size=(29, 29))
        lock = ctk.CTkLabel(icon, text="", image=self._brand_image)
        lock.pack(expand=True)
        logo = self._lbl(bar, "SecurePass", 14, weight="bold")
        logo.pack(side="left")
        version = self._lbl(bar, "  2.6.5", 14, "purple", "bold")
        version.pack(side="left")
        name = self._lbl(bar, "   │   Password Studio", 11, "muted")
        name.pack(side="left")
        controls = ctk.CTkFrame(bar, fg_color="transparent")
        controls.pack(side="right", padx=11)
        # Native-like vector window controls avoid the inconsistent font glyphs.
        for kind, action in (
            ("minimize", self._minimize),
            ("maximize", self._toggle_maximize),
            ("close", self._quit),
        ):
            self._window_control(controls, kind, action)
        for widget in (bar, icon, lock, logo, version, name):
            widget.bind("<ButtonPress-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._drag)
            widget.bind("<Double-Button-1>", lambda _e: self._toggle_maximize())

    def _window_icon(self, kind):
        """Generate antialiased vector controls instead of font-dependent symbols."""
        factor = 4
        size = 23
        image = Image.new("RGBA", (size * factor, size * factor))
        draw = ImageDraw.Draw(image)
        xy = lambda a: round(a * factor)
        white = (241, 230, 255, 255)
        thick = 2 * factor
        if kind == "minimize":
            draw.line((xy(6), xy(12), xy(17), xy(12)), fill=white, width=thick)
        elif kind == "maximize":
            draw.rounded_rectangle((xy(6), xy(6), xy(17), xy(17)),
                                   radius=xy(2), outline=white, width=thick)
        else:
            draw.line((xy(7), xy(7), xy(16), xy(16)), fill=white, width=thick)
            draw.line((xy(16), xy(7), xy(7), xy(16)), fill=white, width=thick)
        return ctk.CTkImage(light_image=image, dark_image=image,
                            size=(size, size))

    def _window_control(self, parent, kind, command):
        """Completely rounded, minimal window controls with eased hover."""
        glyph = self._window_icon(kind)
        self._titlebar_images.append(glyph)
        control = ctk.CTkButton(
            parent, text="", image=glyph, width=40, height=40,
            corner_radius=20, fg_color=P["title"], hover=False,
            command=command, border_width=0)
        control.pack(side="left", padx=3)
        # Restore the original titlebar control hover animations;
        # the user's issue is the app/taskbar icon, not these controls.
        shade = "#973D69" if kind == "close" else "#493765"
        control.bind("<Enter>", lambda _event, widget=control, target=shade:
                     self._tween_widget(widget, "fg_color", target))
        control.bind("<Leave>", lambda _event, widget=control:
                     self._tween_widget(widget, "fg_color", P["title"]))
        return control

    def _tween_widget(self, widget, option, target):
        if not widget.winfo_exists():
            return
        key = (id(widget), option)
        pending = self._tweens.pop(key, None)
        if pending is not None:
            self.after_cancel(pending)
        source = widget.cget(option)
        # CustomTkinter allows transparent foreground colors; tween actual
        # shades and restore the transparent endpoint when done.
        source_hex = P["surface"] if source == "transparent" else source
        target_hex = P["surface"] if target == "transparent" else target
        if not self._animations_enabled:
            widget.configure(**{option: target})
            return
        def frame(i):
            self._tweens.pop(key, None)
            if not widget.winfo_exists():
                return
            easing = 1 - (1 - i / 6) ** 3
            color = self._mix_color(source_hex, target_hex, easing)
            widget.configure(**{option: color})
            if i < 6:
                self._tweens[key] = self.after(25, lambda: frame(i + 1))
            else:
                widget.configure(**{option: target})
        frame(0)

    def _bind_button_motion(self, widget, base, bright):
        """Continuous rounded-button color easing on pointer hover."""
        widget.configure(hover=False)
        widget.bind("<Enter>", lambda _event:
                    self._tween_widget(widget, "fg_color", bright))
        widget.bind("<Leave>", lambda _event:
                    self._tween_widget(widget, "fg_color", base))

    def _bind_option_hover(self, box):
        box.bind("<Enter>", lambda _event:
                 self._tween_widget(box, "fg_color", "#383052"))
        box.bind("<Leave>", lambda _event:
                 self._tween_widget(box, "fg_color", P["inner"]))

    def _bind_card_hover(self, card):
        card.bind("<Enter>", lambda _event, w=card:
                  self._tween_widget(w, "border_color", "#7362A2"))
        card.bind("<Leave>", lambda _event, w=card:
                  self._tween_widget(w, "border_color", P["stroke"]))

    def _setup_smooth_scroll(self):
        """Animated wheel scrolling over the content panel, 60fps easing."""
        self._scroll_canvas = self.scroll_panel._parent_canvas
        self.bind_all("<MouseWheel>", self._mousewheel)
        self.bind_all("<Button-4>", self._mousewheel)
        self.bind_all("<Button-5>", self._mousewheel)
        self._scroll_canvas.bind("<Configure>", self._sync_scroll, add="+")

    def _scroll_metrics(self):
        canvas = self._scroll_canvas
        bounds = canvas.bbox("all")
        if not bounds:
            return 1.0, 0.0
        total = max(1.0, float(bounds[3] - bounds[1]))
        available = max(0.0, total - canvas.winfo_height())
        return total, available

    def _sync_scroll(self, _event=None):
        total, available = self._scroll_metrics()
        self._scroll_position = min(available, self._scroll_canvas.yview()[0] * total)
        # Do not destroy the in-flight destination whenever a canvas
        # configure event is emitted by a scrollbar or geometry update.
        if self._scroll_animation_id is None:
            self._scroll_target = self._scroll_position

    def _jump_scroll(self, pixels):
        total, available = self._scroll_metrics()
        self._scroll_position = min(available, max(0.0, pixels))
        self._scroll_target = self._scroll_position
        self._scroll_canvas.yview_moveto(self._scroll_position / total)

    def _mousewheel(self, event):
        canvas = self._scroll_canvas
        x, y = event.x_root, event.y_root
        if not (canvas.winfo_rootx() <= x < canvas.winfo_rootx() + canvas.winfo_width()
                and canvas.winfo_rooty() <= y < canvas.winfo_rooty() + canvas.winfo_height()):
            return
        _total, available = self._scroll_metrics()
        if available < 1:
            return "break"
        if getattr(event, "num", None) in (4, 5):
            units = -1 if event.num == 4 else 1
        else:
            units = -event.delta / 120.0
        if not units:
            return "break"
        # Preserve small trackpad deltas and accumulate wheel impulses.
        if not self._animations_enabled:
            self._jump_scroll(self._scroll_position + units * 82)
            return "break"
        self._scroll_target = min(available, max(0.0, self._scroll_target + units * 82))
        if self._scroll_animation_id is None:
            self._scroll_tick()
        return "break"

    def _scroll_tick(self):
        self._scroll_animation_id = None
        if not self.winfo_exists() or not self._animations_enabled:
            return
        total, available = self._scroll_metrics()
        target = min(available, max(0.0, self._scroll_target))
        delta = target - self._scroll_position
        if abs(delta) < 0.65:
            self._jump_scroll(target)
            return
        self._scroll_position += delta * 0.22
        self._scroll_canvas.yview_moveto(self._scroll_position / total)
        self._scroll_animation_id = self.after(24, self._scroll_tick)

    def _start_drag(self, event):
        if not self._maximized:
            self._drag_offset = (event.x_root - self.winfo_x(),
                                 event.y_root - self.winfo_y())

    def _drag(self, event):
        if self._maximized or self._drag_offset is None:
            return
        self.geometry(f"+{event.x_root - self._drag_offset[0]}+"
                      f"{event.y_root - self._drag_offset[1]}")

    def _toggle_maximize(self):
        if self._maximized:
            self.geometry(self._restore_geometry)
            self._maximized = False
        else:
            self._restore_geometry = self.geometry()
            self.geometry(f"{self.winfo_screenwidth()}x"
                          f"{self.winfo_screenheight()}+0+0")
            self._maximized = True
        self._last_configured_size = None
        self.after(110, self._round_window)

    def _minimize(self):
        self.overrideredirect(False)
        self.iconify()
        self.bind("<Map>", self._restore_after_map, add="+")

    def _restore_after_map(self, _event):
        if self.state() == "normal" and self._frameless:
            self.after(10, lambda: self.overrideredirect(True))
            self.after(30, self._apply_native_window_icons)
            self.after(60, self._round_window)
            self.unbind("<Map>")

    def _show_on_taskbar(self):
        if sys.platform != "win32":
            return
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetParent(self.winfo_id())
            exstyle = user32.GetWindowLongW(hwnd, -20)
            user32.SetWindowLongW(hwnd, -20,
                                 (exstyle & ~0x00000080) | 0x00040000)
            self._apply_native_window_icons()
        except (OSError, AttributeError):
            pass

    def _on_length(self, value):
        self.length.set(int(round(float(value))))
        self._update_meter()

    def _toggle_visibility(self):
        self.visible = not self.visible
        if self._password_animation_id is not None:
            self.after_cancel(self._password_animation_id)
            self._password_animation_id = None
        self.password.set(self._generated_value)
        self.output.configure(state="normal", show="" if self.visible else "●")
        self.output.configure(state="readonly")
        self.eye.configure(text="HIDE" if self.visible else "SHOW")

    def _update_meter(self):
        chars = [group for name, group in CHARACTER_GROUPS.items()
                 if self.options[name].get()]
        pool = sum(map(len, chars))
        bits = self.length.get() * math.log2(pool) if pool > 1 else 0
        if bits >= 80:
            strength, color = "EXCELLENT", P["green"]
        elif bits >= 60:
            strength, color = "STRONG", P["purple"]
        elif bits >= 40:
            strength, color = "MODERATE", P["yellow"]
        else:
            strength, color = "WEAK", P["red"]
        self.strength.configure(text=f"{strength}   ·   ~{bits:.0f} bits",
                                 text_color=color)
        self.meter.configure(progress_color=color)
        self._meter_target = min(1.0, bits / 95)
        if not self._animations_enabled:
            self._meter_current = self._meter_target
            self.meter.set(self._meter_current)
        elif self._meter_animation_id is None:
            self._animate_meter()

    def _generate(self):
        try:
            self._generated_value = generate_password(
                self.length.get(),
                **{name: value.get() for name, value in self.options.items()})
            if self._password_animation_id is not None:
                self.after_cancel(self._password_animation_id)
                self._password_animation_id = None
            if self._animations_enabled and self.visible:
                self._animate_password(0)
            else:
                self.password.set(self._generated_value)
        except (ValueError, TypeError) as err:
            self.status.set(str(err))
            return
        self._update_meter()
        self._animate_glow()
        self.generate_button.configure(text="✓   PASSWORD GENERATED")
        self.after(1050, self._reset_generate_label)
        self.status.set("✓  Cryptographically generated locally. Nothing saved.")

    def _copy(self):
        value = self._generated_value
        if not value:
            self.status.set("Generate a password first.")
            return
        self.clipboard_clear()
        self.clipboard_append(value)
        self.update_idletasks()
        if self._clear_clipboard_id:
            self.after_cancel(self._clear_clipboard_id)
        self._clear_clipboard_id = self.after(
            30000, lambda: self._clear_clipboard(value))
        self.status.set("Copied. Clipboard clears in 30 seconds if unchanged.")
        self.copy_button.configure(text="✓ COPIED", fg_color="#245C53",
                                   hover_color="#2F7467")
        self.after(1250, self._reset_copy_label)

    @staticmethod
    def _mix_color(start, end, amount):
        def rgb(h):
            return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
        a, b = rgb(start), rgb(end)
        t = max(0.0, min(1.0, amount))
        return "#" + "".join(f"{round(x + (y - x) * t):02X}"
                           for x, y in zip(a, b))

    def _animate_password(self, step):
        """Animated left-to-right reveal; clipboard always uses the real value."""
        self._password_animation_id = None
        if not self.winfo_exists():
            return
        value = self._generated_value
        count = min(step, len(value))
        self.password.set(value[:count] + "•" * (len(value) - count))
        if count < len(value) and self._animations_enabled and self.visible:
            self._password_animation_id = self.after(
                37, lambda: self._animate_password(step + 1))
        else:
            self.password.set(value)

    def _animate_meter(self):
        self._meter_animation_id = None
        if not self.winfo_exists():
            return
        delta = self._meter_target - self._meter_current
        self._meter_current += delta * 0.23
        if abs(delta) < 0.003:
            self._meter_current = self._meter_target
        self.meter.set(self._meter_current)
        if self._meter_current != self._meter_target:
            self._meter_animation_id = self.after(28, self._animate_meter)

    def _animate_glow(self):
        if self._glow_animation_id is not None:
            self.after_cancel(self._glow_animation_id)
            self._glow_animation_id = None
        if not self._animations_enabled:
            self.password_card.configure(border_color=P["stroke"])
            return
        def frame(step):
            if not self.winfo_exists():
                return
            t = math.sin(math.pi * step / 28)
            self.password_card.configure(
                border_color=self._mix_color(P["stroke"], P["purple"], t))
            if step < 28:
                self._glow_animation_id = self.after(33, lambda: frame(step + 1))
            else:
                self._glow_animation_id = None
        frame(0)

    def _intro(self):
        if not self._animations_enabled:
            return
        self._intro_tick(0)

    def _intro_tick(self, step):
        self._intro_animation_id = None
        if not self.winfo_exists() or not self._animations_enabled:
            return
        # Gentle welcome highlight; no forced window opacity or flashing.
        t = math.sin(math.pi * step / 32)
        self.layout.configure(
            border_width=0)
        self.password_card.configure(
            border_color=self._mix_color(P["stroke"], "#8263C5", t * 0.55))
        if step < 32:
            self._intro_animation_id = self.after(
                35, lambda: self._intro_tick(step + 1))
        else:
            self.password_card.configure(border_color=P["stroke"])

    def _pulse_indicator(self):
        self._indicator_animation_id = None
        if not self.winfo_exists() or not self._animations_enabled:
            return
        # Soft two-second glow: animate only the security indicator color.
        self._pulse_step = (getattr(self, "_pulse_step", 0) + 1) % 20
        t = 0.5 + 0.5 * math.sin(2 * math.pi * self._pulse_step / 20)
        color = self._mix_color("#448B79", P["green"], t)
        self.indicator.configure(text_color=color)
        self._indicator_animation_id = self.after(120, self._pulse_indicator)

    def _toggle_motion(self):
        self._animations_enabled = bool(self.motion_switch.get())
        if not self._animations_enabled:
            for name in ("_meter_animation_id", "_intro_animation_id",
                         "_glow_animation_id", "_indicator_animation_id"):
                current = getattr(self, name)
                if current is not None:
                    self.after_cancel(current)
                    setattr(self, name, None)
            self._meter_current = self._meter_target
            self.meter.set(self._meter_current)
            self.password_card.configure(border_color=P["stroke"])
            self.indicator.configure(text_color=P["green"])
            if self._scroll_animation_id is not None:
                self.after_cancel(self._scroll_animation_id)
                self._scroll_animation_id = None
            self._jump_scroll(self._scroll_position)
            if self._password_animation_id is not None:
                self.after_cancel(self._password_animation_id)
                self._password_animation_id = None
                self.password.set(self._generated_value)
            for tween in self._tweens.values():
                self.after_cancel(tween)
            self._tweens.clear()
        else:
            self._pulse_indicator()
            self._animate_meter()

    def _reset_copy_label(self):
        if self.winfo_exists():
            self.copy_button.configure(text="COPY", fg_color=P["inner"],
                                       hover_color=P["stroke"])

    def _reset_generate_label(self):
        if self.winfo_exists():
            self.generate_button.configure(text="✦   GENERATE PASSWORD")

    def _quit(self):
        if self._rounding_job is not None:
            self.after_cancel(self._rounding_job)
            self._rounding_job = None
        for tween in list(self._tweens.values()):
            self.after_cancel(tween)
        self._tweens.clear()
        for name in ("_scroll_animation_id", "_password_animation_id",
                     "_meter_animation_id", "_intro_animation_id",
                     "_glow_animation_id", "_indicator_animation_id",
                     "_clear_clipboard_id"):
            current = getattr(self, name, None)
            if current is not None:
                self.after_cancel(current)
        self.destroy()

    def _clear_clipboard(self, expected):
        self._clear_clipboard_id = None
        try:
            if self.clipboard_get() == expected:
                self.clipboard_clear()
                self.status.set("Clipboard cleared.")
        except tk.TclError:
            pass


if __name__ == "__main__":
    SecurePassApp().mainloop()
