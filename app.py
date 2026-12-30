"""SecurePass desktop UI. All session state lives in memory."""
import ctypes
import math
import os
import sys
import tkinter as tk

from password_generator import CHARACTER_GROUPS, MAX_LENGTH, MIN_LENGTH, generate_password

VERSION = "3.0.0"
DARK = ("#0d0e15", "#171922", "#242634", "#343646", "#f6f6ff", "#a8acbf",
        "#bda5ff", "#291857", "#65e5bd")
LIGHT = ("#f1f2fa", "#ffffff", "#eeeef8", "#dcddec", "#1b1930", "#585c74",
         "#6236c6", "#ffffff", "#047956")
PRESETS = {"Standard": (15, "1111"), "Letters + digits": (15, "1110"),
           "Digits only": (10, "0010")}


def mix(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}"
                         for i in (1, 3, 5))


class SecurePassApp(tk.Tk):
    def __init__(self):
        if sys.platform == "win32":
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "Samieian.SecurePass.Desktop")
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except AttributeError:
                pass
        super().__init__()
        self.title(f"SecurePass  {VERSION}")
        self._set_app_icon()
        self.after_idle(self._apply_native_window_icons)
        dpi = min(self.winfo_fpixels("1i") / 96, self.winfo_screenheight() / 805,
                  self.winfo_screenwidth() / 1040)
        self.geometry(f"{int(960*dpi)}x{int(684*dpi)}")
        self.minsize(680, 490)
        self.canvas = tk.Canvas(self, bg=DARK[0], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.length = MAX_LENGTH
        self.groups = dict.fromkeys(CHARACTER_GROUPS, True)
        self.light = self.hidden = False
        self.motion = True
        self.clip_timer = self.notice_timer = self.frame = None
        self.clip_seq = None
        self.seconds = 0
        self.notice = ""
        self.hover = self.focus_index = -1
        self.targets = []
        self.canvas.bind("<Configure>", self.draw)
        self.canvas.bind("<Motion>", self.point)
        self.canvas.bind("<Leave>", self.point)
        self.canvas.bind("<Button-1>", self.click)
        self.bind("<Control-g>", lambda e: self.generate())
        self.bind("<Control-c>", lambda e: self.copy())
        self.bind("<Control-h>", lambda e: self.toggle("hidden"))
        self.bind("<Escape>", lambda e: self.conceal())
        self.bind("<Tab>", self.navigate)
        self.bind("<Shift-Tab>", self.navigate)
        for key in ("<Return>", "<space>"):
            self.bind(key, self.activate)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.generate(animate=False)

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
    def _apply_native_window_icons(self):
        """Set ICON_SMALL and ICON_BIG on actual Windows HWNDs.

        Keep the bundled icon on both the Tk child and Windows wrapper.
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
            user32.GetParent.restype = wintypes.HWND
            wrapper = user32.GetParent(child)
            for hwnd in (child, wrapper):
                if hwnd:
                    if small:
                        user32.SendMessageW(hwnd, WM_SETICON, 0, small)
                    if big:
                        user32.SendMessageW(hwnd, WM_SETICON, 1, big)
        except (OSError, AttributeError, ValueError):
            pass

    def navigate(self, event):
        reverse = event.state & 1
        self.focus_index = ((self.focus_index - 1 if self.focus_index >= 0 else -1)
                            if reverse else self.focus_index + 1) % len(self.targets)
        self.draw()
        return "break"

    def activate(self, event):
        if self.focus_index >= 0:
            self.targets[self.focus_index][-1]()

    def hit(self, event):
        x, y = (event.x-self.ox)/self.scale, (event.y-self.oy)/self.scale
        return next((i for i, (a,b,w,h,_) in enumerate(self.targets)
                     if a <= x <= a+w and b <= y <= b+h), -1)

    def point(self, event):
        index = -1 if event.type == tk.EventType.Leave else self.hit(event)
        if index != self.hover:
            self.hover = index
            self.canvas.configure(cursor="hand2" if index >= 0 else "")
            self.draw()

    def click(self, event):
        self.focus_index = -1
        index = self.hit(event)
        if index >= 0:
            self.targets[index][-1]()
        else:
            self.draw()

    def toggle(self, name):
        setattr(self, name, not getattr(self, name))
        if not self.motion:
            self.stop_frame()
        self.draw()

    def conceal(self):
        self.hidden = True
        self.draw()

    def preset(self, label):
        self.length, flags = PRESETS[label]
        self.groups = dict(zip(CHARACTER_GROUPS, (c == "1" for c in flags)))
        self.generate()

    def set_length(self, n):
        if n != self.length:
            self.length = n
            self.generate()

    def flip(self, key):
        if self.groups[key] and sum(self.groups.values()) == 1:
            self.message("Keep at least one character type.")
            return
        self.groups[key] = not self.groups[key]
        self.generate()

    def stop_frame(self):
        if self.frame:
            self.after_cancel(self.frame)
            self.frame = None
        self.progress = 1

    def generate(self, animate=True):
        self.password = generate_password(self.length, **self.groups)
        self.stop_frame()
        if animate and self.motion:
            self.progress = 0
            self.tick()
        else:
            self.draw()
        if animate:
            self.message("New password ready")

    def tick(self):
        self.progress = min(1, self.progress + 0.125)
        self.draw()
        self.frame = self.after(20, self.tick) if self.progress < 1 else None

    def message(self, text):
        if self.notice_timer:
            self.after_cancel(self.notice_timer)
        self.notice = text
        self.notice_timer = self.after(2000, self.message, "") if text else None
        self.draw()

    @staticmethod
    def sequence():
        if sys.platform == "win32":
            return ctypes.windll.user32.GetClipboardSequenceNumber()
        return None

    def copy(self):
        try:
            self.clipboard_clear()
            self.clipboard_append(self.password)
        except tk.TclError:
            self.message("Clipboard busy. Try again.")
            return
        if self.clip_timer:
            self.after_cancel(self.clip_timer)
        self.copied = self.password
        self.clip_seq = self.sequence()
        self.seconds = 30
        self.clip_timer = self.after(1000, self.countdown)
        self.message("Copied to clipboard")

    def countdown(self):
        self.clip_timer = None
        self.seconds -= 1
        if self.clip_seq != self.sequence():
            self.seconds = 0
            self.copied = None
        elif self.seconds:
            self.clip_timer = self.after(1000, self.countdown)
        else:
            self.clear_owned()
        self.draw()

    def clear_owned(self):
        try:
            if self.clip_seq == self.sequence() and self.clipboard_get() == self.copied:
                self.clipboard_clear()
                self.message("Clipboard cleared")
        except tk.TclError:
            self.message("Check your clipboard")
        finally:
            self.copied = None

    def close(self):
        if self.seconds:
            self.clear_owned()
        self.destroy()

    def xy(self, *values):
        return [v*self.scale + (self.oy if i%2 else self.ox)
                for i,v in enumerate(values)]

    def box(self, x, y, w, h, color, r=12):
        points = (x+r,y, x+w-r,y, x+w,y, x+w,y+r, x+w,y+h-r, x+w,y+h,
                  x+w-r,y+h, x+r,y+h, x,y+h, x,y+h-r, x,y+r, x,y)
        self.canvas.create_polygon(*self.xy(*points), smooth=True, fill=color)

    def label(self, x, y, text, size, color, bold=False, center=False, mono=False):
        font = ("Consolas" if mono else "Segoe UI", -round(size*self.scale),
                "bold" if bold else "normal")
        self.canvas.create_text(*self.xy(x,y), text=text, font=font, fill=color,
                                anchor="center" if center else "w")

    def button(self, x, y, w, h, text, action, selected=False, size=15,
               fill=None, ink=None):
        i = len(self.targets)
        self.targets.append((x,y,w,h,action))
        base = fill or (self.accent if selected else self.tile)
        color = ink or (self.on if selected else self.text)
        if i == self.focus_index:
            self.box(x-3,y-3,w+6,h+6,self.accent,15)
        if i == self.hover:
            base = mix(base,color,0.14)
        self.box(x,y,w,h,base)
        self.label(x+w/2,y+h/2,text,size,color,True,True)

    def draw(self, event=None):
        c = self.canvas
        w,h = c.winfo_width(), c.winfo_height()
        if w < 10:
            return
        self.scale = min(w/960,h/684)
        self.ox,self.oy = (w-960*self.scale)/2, (h-684*self.scale)/2
        bg,card,self.tile,line,self.text,muted,self.accent,self.on,green = (
            LIGHT if self.light else DARK)
        c.configure(bg=bg)
        c.delete("all")
        self.targets = []
        label,box,button = self.label,self.box,self.button
        white = "#ffffff"
        box(32,22,42,42,"#8153ed",14)
        c.create_arc(*self.xy(46,31,60,49),start=0,extent=180,style="arc",
                     outline=white,width=3*self.scale)
        box(42,39,22,16,white,5)
        box(51,44,4,7,"#8153ed",2)
        label(86,41,"SecurePass",24,self.text,True)
        label(235,44,"●   Offline",14,green,True)
        button(660,24,132,38,"Motion   " + ("On" if self.motion else "Off"),
               lambda: self.toggle("motion"),size=14)
        button(804,24,124,38,"Dark mode" if self.light else "Light mode",
               lambda: self.toggle("light"),size=14)

        # Curves are confined to the right edge of the preview.
        box(32,86,896,214,"#241b45",24)
        for i in range(23):
            points = []
            for j in range(36):
                x = 559+j*10
                y = 169 + i*2 + (18+1.45*i)*math.sin(j/7+i*.095)
                points.extend((x,y))
            c.create_line(*self.xy(*points),smooth=True,width=self.scale*1.4,
                          fill=mix("#342454","#8252cf",i/26))
        label(62,122,"YOUR PASSWORD",14,"#c6b5ee",True)
        button(796,106,102,36,"Show" if self.hidden else "Hide",
               lambda: self.toggle("hidden"),fill="#48376e",ink=white)
        for i,ch in enumerate(self.password):
            color = white
            if not self.hidden:
                if ch.isdigit():
                    color = "#65e5cf"
                elif not ch.isalpha():
                    color = "#ffc791"
            label(76+i*29,181, "•" if self.hidden else ch,44,color,True,True,True)

        pool = sum(len(CHARACTER_GROUPS[k]) for k,v in self.groups.items() if v)
        bits = math.log2(pool)*self.length
        tone = "#76ebc8" if bits >= 80 else "#ffce85" if bits >= 60 else "#ff98b2"
        for i in range(10):
            box(62+i*22,246,18,7,tone if i < bits*self.progress/10 else "#50446c",3)
        label(62,271,f"Strength estimate   ·   ~{bits:.0f} bits",14,"#d5c9ef")
        button(512,228,182,50,"↻   Generate",self.generate,
               size=17,fill="#49376e",ink=white)
        button(706,228,192,50,"Copy password",self.copy,size=17,
               fill="#c9afff",ink="#251441")

        box(32,320,436,277,card,22)
        box(484,320,444,277,card,22)
        label(56,356,"Quick presets",19,self.text,True)
        flags = "".join(str(int(v)) for v in self.groups.values())
        x = 56
        for (name,config),width in zip(PRESETS.items(),(105,153,114)):
            button(x,383,width,43,name,lambda n=name: self.preset(n),
                   config == (self.length,flags),14)
            x += width+8
        box(56,451,388,1,line,0)
        label(56,486,"Password length",19,self.text,True)
        label(344,486,f"{self.length} characters",14,muted)
        for n in range(MIN_LENGTH,MAX_LENGTH+1):
            button(56+(n-MIN_LENGTH)*66,515,58,53,str(n),
                   lambda value=n: self.set_length(value),self.length==n,18)

        label(508,356,"Character types",19,self.text,True)
        label(790,357,f"{sum(self.groups.values())} of 4 enabled",14,muted)
        for i,(key,sample,name) in enumerate(zip(self.groups,("a z","A Z","0 9","# !"),
                                         ("Lowercase","Uppercase","Numbers","Symbols"))):
            x,y = 508+(i%2)*206,383+(i//2)*98
            active = self.groups[key]
            button(x,y,190,86,"",lambda k=key: self.flip(k),
                   fill=mix(card,self.accent,.13) if active else self.tile)
            label(x+16,y+24,sample,19,self.accent if active else muted,True,mono=True)
            label(x+16,y+58,name,16,self.text,True)
            box(x+137,y+17,37,21,self.accent if active else muted,10)
            box(x+(155 if active else 140),y+20,15,15,self.on if active else card,7)

        label(34,623,self.notice or "Ctrl+G   Generate      Ctrl+C   Copy      Ctrl+H   Hide / show",
              14,self.accent if self.notice else muted,True)
        label(690,623,f"Clipboard clears in {self.seconds}s" if self.seconds
              else "Clipboard auto-clear   ·   30s",14,green if self.seconds else muted)
        box(32,646,896,1,line,0)
        label(34,665,"Developed By Samieian",13,muted,True)
        label(825,665,f"Version {VERSION}",13,muted)


if __name__ == "__main__":
    SecurePassApp().mainloop()
