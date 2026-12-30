"""SecurePass desktop UI. All session state lives in memory."""
import ctypes
import math
import os
import sys
import tkinter as tk

from password_generator import CHARACTER_GROUPS, MAX_LENGTH, MIN_LENGTH, generate_password

VERSION = "3.1.0"
# Surface, sidebar, panel, raised, footer, foreground, muted, accent,
# on-accent, banner base, ribbon shadow, ribbon highlight.
THEMES = {
    "Midnight": ("#0e0e14","#121219","#19191f","#292532","#17171f","#faf9ff",
                 "#a19caf","#bd9cff","#211533","#211436","#573094","#daaaff"),
    "Purple": ("#130b21","#1c102d","#271737","#36204b","#23142f","#fff5ff",
               "#c5acd6","#f1abf3","#30113a","#30123e","#902ba7","#ffb3e9"),
    "Arctic": ("#f7faff","#e9eff7","#ffffff","#e0eaf5","#f1f5fb","#182a42",
               "#536881","#1965ad","#ffffff","#102d4a","#236eb3","#98edff"),
    "Black": ("#000000","#070707","#111111","#202020","#080808","#f5f5f5",
              "#a6a6a6","#ededed","#101010","#101010","#484848","#eeeeee"),
}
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
        self.canvas = tk.Canvas(self, bg=THEMES["Midnight"][0], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.length = MAX_LENGTH
        self.groups = dict.fromkeys(CHARACTER_GROUPS, True)
        self.hidden = False
        self.theme = "Midnight"
        self.page = "Generator"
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
        self.switch_page("Generator")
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
        self.canvas.create_polygon(*self.xy(*points), smooth=True, outline="", fill=color)

    def label(self, x, y, text, size, color, bold=False, center=False, mono=False):
        font = ("Consolas" if mono else "Segoe UI", -round(size*self.scale),
                "bold" if bold else "normal")
        self.canvas.create_text(*self.xy(x,y), text=text, font=font, fill=color,
                                anchor="center" if center else "w")

    def button(self, x, y, w, h, text, action, selected=False, size=15,
               fill=None, ink=None, radius=12):
        i = len(self.targets)
        self.targets.append((x,y,w,h,action))
        base = fill or (self.accent if selected else self.tile)
        color = ink or (self.on if selected else self.text)
        if i == self.focus_index:
            self.box(x-3,y-3,w+6,h+6,self.accent,15)
        if i == self.hover:
            base = mix(base,color,0.14)
        self.box(x,y,w,h,base,radius)
        self.label(x+w/2,y+h/2,text,size,color,True,True)

    def switch_page(self, page):
        self.page = page
        self.focus_index = self.hover = -1
        self.draw()

    def set_theme(self, theme):
        self.theme = theme
        self.draw()

    def banner(self, base, shadow, highlight):
        # Cache the static artwork across hover events and strength transitions.
        key = (self.theme, self.scale, self.ox, self.oy)
        c = self.canvas
        if getattr(self, "art_key", None) == key:
            return
        self.art_key = key
        c.delete("art")
        self.box(221,78,714,224,base,28)
        for layer in range(2):
            for i in range(50):
                t = i/49
                blend = (.12+.88*math.sin(math.pi*t/2)**4)*(1-.35*layer)
                tint = mix(shadow,highlight,blend)
                points = []
                for j in range(56):
                    u = j/55
                    x = 602 + u*325
                    phase = 5.2*u - 1.25*t + layer*1.34
                    y = 191 + (72-12*layer)*math.sin(phase) + (t-.5)*47
                    points.extend((x,y))
                    if 0 < j <= 14:
                        c.create_line(*self.xy(*points[-4:]),fill=mix(base,tint,j/14),
                                      width=self.scale*3,capstyle="round")
                c.create_line(*self.xy(*points[28:]),fill=tint,width=self.scale*3,
                              smooth=True,splinesteps=2,capstyle="round")
        c.addtag_all("art")

    def draw(self, event=None):
        c = self.canvas
        w,h = c.winfo_width(),c.winfo_height()
        if w < 10 or h < 10:
            return
        self.scale = min(w/960,h/684)
        self.ox,self.oy = (w-960*self.scale)/2,(h-684*self.scale)/2
        (bg,side,card,self.tile,foot,self.text,muted,self.accent,self.on,
         base,shadow,highlight) = THEMES[self.theme]
        c.configure(bg=bg)
        c.delete("!art")
        self.targets = []
        label,box,button = self.label,self.box,self.button
        accent,fg = self.accent,self.text
        active = mix(side,accent,.14)
        line = mix(bg,fg,.12)
        self.banner(base,shadow,highlight)
        box(0,0,196,598,side,0)
        box(195,0,1,598,line,0)
        box(20,23,34,34,accent,11)
        c.create_arc(*self.xy(31,30,43,45),start=0,extent=180,style="arc",
                     outline=self.on,width=2*self.scale)
        box(28,37,18,13,self.on,4)
        box(36,40,2,6,accent,1)
        label(63,39,"SecurePass",20,fg,True)
        label(24,95,"B R O W S E",11,muted,True)
        for i,(name,symbol) in enumerate((("Generator","⌂"),("Appearance","◐"),
                                          ("Shortcuts","⌨"))):
            y = 116+46*i
            current = self.page == name
            color = accent if current else muted
            button(12,y,172,41,"",lambda n=name:self.switch_page(n),
                   fill=active if current else side)
            label(35,y+20,symbol,21,color,False,True)
            label(57,y+20,name,15,color,True)
        box(21,271,154,1,line,0)
        label(24,302,"P R E S E T S",11,muted,True)
        flags = "".join(str(int(v)) for v in self.groups.values())
        for i,(name,config) in enumerate(PRESETS.items()):
            y = 325+48*i
            selected = config == (self.length,flags)
            button(12,y,172,43,"",lambda n=name:self.preset(n),fill=side)
            box(22,y+5,33,33,active if selected else self.tile,9)
            label(38,y+21,("✦","Aa","09")[i],15,accent,True,True)
            label(65,y+21,name,14,accent if selected else muted,True)
        label(24,548,"On this PC",15,fg,True)
        label(24,571,"●  Offline generation",13,muted)
        label(223,39,self.page,23,fg,True)
        button(667,20,132,38,"Motion  " + ("On" if self.motion else "Off"),
               lambda:self.toggle("motion"),size=14,fill=card, radius=19)
        button(810,20,125,38,"●   "+self.theme,
               lambda:self.switch_page("Appearance"),size=14,fill=active,ink=accent,radius=19)
        label(250,117,"Y O U R   P A S S W O R D",12,"#eee3ff",True)
        label(250,166,"•"*self.length if self.hidden else self.password,
              38,mix("#bcadd0","#ffffff",self.progress),True,mono=True)
        pool = sum(len(CHARACTER_GROUPS[k]) for k,v in self.groups.items() if v)
        bits = math.log2(pool)*self.length
        label(250,207,f"{self.length} characters   ·   ~{bits:.0f} bits estimated",15,"#eee4f9")
        button(250,236,158,43,"Copy password",self.copy,size=15,
               fill="#f8f6ff",ink="#24163a",radius=22)
        button(419,236,89,43,"Show" if self.hidden else "Hide",
               lambda:self.toggle("hidden"),fill=mix(base,"#ffffff",.16),
               ink="#ffffff",radius=22)
        if self.page == "Generator":
            label(222,343,"Password length",19,fg,True)
            label(838,343,f"{self.length} characters",14,muted)
            for n in range(MIN_LENGTH,MAX_LENGTH+1):
                button(222+(n-MIN_LENGTH)*120,372,111,47,str(n),
                       lambda value=n:self.set_length(value),self.length==n,17,radius=15)
            label(222,461,"Character types",19,fg,True)
            for i,(key,sample,name) in enumerate(zip(self.groups,("a z","A Z","0 9","# !"),
                                              ("Lowercase","Uppercase","Numbers","Symbols"))):
                x = 222+i*181
                enabled = self.groups[key]
                button(x,488,169,85,"",lambda k=key:self.flip(k),
                       fill=mix(card,accent,.08) if enabled else card,radius=17)
                label(x+16,514,sample,20,accent if enabled else muted,True,mono=True)
                label(x+16,549,name,15,fg,True)
                box(x+116,504,36,21,accent if enabled else muted,11)
                box(x+(134 if enabled else 119),507,15,15,self.on if enabled else card,8)
        elif self.page == "Appearance":
            label(222,343,"Choose a theme",19,fg,True)
            for i,(name,palette) in enumerate(THEMES.items()):
                x = 222+i*181
                button(x,375,169,170,"",lambda n=name:self.set_theme(n),
                       fill=accent if name==self.theme else self.tile,radius=18)
                box(x+3,378,163,164,palette[1],16)
                box(x+14,390,141,88,palette[9],14)
                for j in range(3):
                    box(x+29+32*j,432-9*j,23,31+9*j,palette[(7,10,11)[j]],9)
                label(x+16,509,name,16,palette[5],True)
                if name==self.theme:
                    label(x+133,509,"✓",18,palette[7],True)
        else:
            for i,(key,action) in enumerate((("Ctrl + G","Generate password"),
                    ("Ctrl + C","Copy password"),("Ctrl + H","Show or hide"),
                    ("Esc","Hide password"),("Tab","Next control"),("Enter","Activate control"))):
                x,y = 222+(i%2)*361,333+(i//2)*82
                box(x,y,350,69,card,15)
                box(x+14,y+15,98,39,self.tile,11)
                label(x+63,y+34,key,14,accent,True,True)
                label(x+128,y+34,action,15,fg,True)

        box(0,598,960,86,foot,0)
        box(0,598,960,1,line,0)
        label(24,630,self.notice or "SecurePass  "+VERSION,15,fg,True)
        label(24,654,"Developed By Samieian",13,muted)
        button(393,616,174,50,"↻    Generate",self.generate,True,17,radius=25)
        label(684,630,f"Clipboard clears in {self.seconds}s" if self.seconds
              else "Clipboard auto-clear   ·   30s",14,muted)
        box(684,650,249,6,self.tile,3)
        if self.seconds:
            box(684,650,max(6,249*self.seconds/30),6,accent,3)


if __name__ == "__main__":
    SecurePassApp().mainloop()
