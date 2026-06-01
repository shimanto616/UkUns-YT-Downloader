import sys, traceback

def _crash_handler(exc_type, exc_value, exc_tb):
    import tkinter.messagebox as mb
    msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try: mb.showerror("UKUns Downloader - Error", msg)
    except: print(msg)
sys.excepthook = _crash_handler

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, subprocess, os, json, re
from datetime import datetime

if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except: pass

# ── Mockup Accurate Color Palette ───────────────────────────────────────────
C_BG          = "#5b3562"  # Main Deep Purple Background
C_BG_DARK     = "#44234a"  # Darker Accent Panels
C_SEP         = "#3d1f43"  # Deep Borders/Separators
C_BORDER      = "#9973a0"  # Subtle Card Outlines
C_BTN_PRI     = "#eadd91"  # Mustard/Yellow Accent Button
C_BTN_PRI_FG  = "#311836"  # Dark Text for Primary Button
C_TEXT        = "#ffffff"  # Crisp White Text
C_TEXT_DIM    = "#bfa3c6"  # Dim Muted Secondary Text
C_TEXT_LBL    = "#f2e6f5"  # Clean White-Lilac Input Header Labels

C_GLASS_PANEL  = "#6f4377" # Standard Card Backgrounds
C_GLASS_HOVER  = "#84538d" # Hover Card State
C_GLASS_DARKER = "#4c2952" # Deep Background Elements

def F(size, weight="normal"): return ("Segoe UI", size, weight)
FT = F(14, "bold"); FB = F(11); FS = F(10); FL = F(9, "bold")

HISTORY_FILE = os.path.join(os.path.expanduser("~"), ".ukuns_history.json")
def load_history():
    try:
        with open(HISTORY_FILE) as f: return json.load(f)
    except: return []
def save_history(hist):
    try:
        with open(HISTORY_FILE,"w") as f: json.dump(hist[-100:], f, indent=2)
    except: pass


# ── High-Fidelity Anti-Aliased Custom UI Widget ─────────────────────────────
class SmoothGlassWidget(tk.Canvas):
    """Accurately draws fluid round-corner cards matching the graphic mockups."""
    def __init__(self, master, text="", is_btn=False, primary=False, is_input=False, placeholder="", height=36, command=None, **kw):
        self._text_str = text
        self._is_btn = is_btn
        self._primary = primary
        self._is_input = is_input
        self._placeholder = placeholder
        self._selected = False
        self.cmd = command
        
        if primary:
            self._bg, self._fg, self._hov = C_BTN_PRI, C_BTN_PRI_FG, "#f6e9ab"
            self._font = F(11, "bold")
            self._bd_color = C_BTN_PRI
        else:
            self._bg, self._fg, self._hov = C_GLASS_PANEL, C_TEXT, C_GLASS_HOVER
            self._font = FB
            self._bd_color = C_BORDER
            
        super().__init__(master, height=height, bg=master["bg"], highlightthickness=0, borderwidth=0, **kw)
        
        if is_btn:
            self.config(cursor="hand2")
            self.bind("<Enter>", lambda e: self._change_color(self._hov))
            self.bind("<Leave>", lambda e: self._change_color(self._bg))
            if command:
                self.bind("<ButtonRelease-1>", lambda e: command())
            
        self.bind("<Configure>", lambda e: self._draw())

        if self._is_input:
            self.entry = tk.Entry(self, bg=C_GLASS_PANEL, fg=C_TEXT, insertbackground=C_TEXT, relief="flat", font=FB, bd=0)
            if placeholder:
                self.entry.insert(0, placeholder)
                self.entry.config(fg=C_TEXT_DIM)
            self.entry.bind("<FocusIn>", self._focus_in)
            self.entry.bind("<FocusOut>", self._focus_out)

    def _draw_round_rect(self, x1, y1, x2, y2, r, fill, outline, width):
        # Precise coordinates matching smooth layout corners
        points = [
            x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y1+r,
            x2, y2-r, x2, y2-r, x2, y2, x2-r, y2, x2-r, y2, x1+r, y2, x1+r, y2,
            x1, y2, x1, y2-r, x1, y2-r, x1, y1+r, x1, y1+r, x1, y1
        ]
        return self.create_polygon(points, fill=fill, outline=outline, width=width, smooth=True)

    def _draw(self, fill_color=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 0 or h <= 0: return
        
        color = fill_color or self._bg
        bd = "#ffffff" if self._selected else self._bd_color
        bd_width = 2 if self._selected else 1
        
        # Draw perfect geometric boundaries matching the target panel curves
        radius = min(w, h) // 2
        self._draw_round_rect(2, 2, w-2, h-2, radius, fill=color, outline=bd, width=bd_width)
        
        if self._is_input:
            self.entry.config(bg=color)
            self.create_window((w / 2, h / 2), window=self.entry, width=w - radius - 8, height=h - 10)
        elif self._text_str:
            lines = self._text_str.split("\n")
            if len(lines) > 1:
                # Format card drawing styles split between graphic icons and subtext
                self.create_text(w / 2, h / 2 - 12, text=lines[0], fill=self._fg, font=F(16), justify="center")
                self.create_text(w / 2, h / 2 + 14, text="".join(lines[1:]), fill=self._fg, font=F(10, "bold"), justify="center")
            else:
                self.create_text(w / 2, h / 2, text=self._text_str, fill=self._fg, font=self._font, justify="center")

    def _change_color(self, color):
        if not self._selected:
            self._bg = color
            self._draw(color)

    def set_selected(self, state):
        self._selected = state
        self._bg = C_GLASS_DARKER if state and not self._primary else (C_BTN_PRI if self._primary else C_GLASS_PANEL)
        self._draw()

    def set_text(self, new_text):
        self._text_str = new_text
        self._draw()

    def _focus_in(self, e):
        if self.entry.get() == self._placeholder:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=C_TEXT)
        self.set_selected(True)

    def _focus_out(self, e):
        if not self.entry.get().strip():
            self.entry.insert(0, self._placeholder)
            self.entry.config(fg=C_TEXT_DIM)
        self.set_selected(False)


# ── Custom Scrollable Layout Wrapper ──────────────────────────────────────────
class ScrollablePanel(tk.Frame):
    def __init__(self, parent, app_instance, **kwargs):
        super().__init__(parent, bg=C_BG, **kwargs)
        self.app = app_instance
        self.canvas = tk.Canvas(self, bg=C_BG, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll_content = tk.Frame(self.canvas, bg=C_BG)
        self.win = self.canvas.create_window((0, 0), window=self.scroll_content, anchor="nw")
        
        self.scroll_content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.win, width=e.width))
        
        for w in (self, self.canvas, self.scroll_content):
            w.bind("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def update_scroll_bindings(self):
        self.app._bind_mousewheel_recursive(self.scroll_content, self.canvas)


def SecLabel(parent, text):
    lbl = tk.Label(parent, text=text.upper(), bg=C_BG, fg=C_TEXT_LBL, font=FL, anchor="w")
    lbl.pack(fill="x", padx=24, pady=(14,4))
    return lbl

def Sep(parent):
    tk.Frame(parent, bg=C_SEP, height=1).pack(fill="x", padx=24, pady=(10,4))


# ═════════════════════════════════════════════════════════════════════════
class UKUnsApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UKUns Downloader")
        self.geometry("680x730")
        self.minsize(580, 640)
        self.configure(bg=C_BG)
        
        self.option_add("*TCombobox*Listbox.background", C_GLASS_PANEL)
        self.option_add("*TCombobox*Listbox.foreground", C_TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", C_BG_DARK)
        self.option_add("*TCombobox*Listbox.selectForeground", C_TEXT)
        self.option_add("*TCombobox*Listbox.font", ("Segoe UI", 11))
        self.option_add("*TCombobox*Listbox.relief", "flat")
        self.option_add("*TCombobox*Listbox.borderwidth", "0")

        self._setup_style()
        self.history      = load_history()
        self._cancel_flag = threading.Event()
        self._build()

    def _setup_style(self):
        s = ttk.Style(); s.theme_use("clam")
        s.configure("UK.Horizontal.TProgressbar", troughcolor=C_SEP, background=C_BTN_PRI, thickness=6)
        s.configure("UK.TCombobox",
            fieldbackground=C_GLASS_PANEL, background=C_GLASS_PANEL, foreground=C_TEXT, 
            selectbackground=C_BG_DARK, selectforeground=C_TEXT, arrowcolor=C_TEXT,
            bordercolor=C_BORDER, lightcolor=C_GLASS_PANEL, darkcolor=C_GLASS_PANEL, relief="flat")
        s.map("UK.TCombobox", fieldbackground=[("readonly", C_GLASS_PANEL)], foreground=[("readonly", C_TEXT)])

    def _build(self):
        tb = tk.Frame(self, bg=C_BG)
        tb.pack(fill="x", ipady=4)
        tk.Label(tb, text="▶", bg=C_BG, fg=C_BTN_PRI, font=F(13,"bold")).pack(side="left", padx=(18,6), pady=10)
        tk.Label(tb, text="UKUns Downloader", bg=C_BG, fg=C_TEXT, font=FT).pack(side="left", pady=10)
        tk.Label(tb, text="Made by Stoice__Shimanto", bg=C_BG, fg=C_TEXT_DIM, font=FS).pack(side="right", padx=18, pady=10)

        tab_bar = tk.Frame(self, bg=C_GLASS_DARKER)
        tab_bar.pack(fill="x", padx=16, pady=4)
        self._tab_btns = {}
        for name, lbl in [("video","🎬  Video / Audio"),("playlist","≡  Playlist"),("history","⊙  History")]:
            f = tk.Frame(tab_bar, bg=C_GLASS_DARKER)
            f.pack(side="left", fill="x", expand=True)
            b = tk.Label(f, text=lbl, bg=C_GLASS_DARKER, fg=C_TEXT_DIM, font=FB, pady=10, cursor="hand2", anchor="center")
            b.pack(fill="x")
            line = tk.Frame(f, bg=C_GLASS_DARKER, height=3)
            line.pack(fill="x")
            b.bind("<Button-1>", lambda e, n=name: self._switch(n))
            self._tab_btns[name] = (b, line, f)

        self._body = tk.Frame(self, bg=C_BG)
        self._body.pack(fill="both", expand=True)

        self._panels = {
            "video":    self._mk_video(),
            "playlist": self._mk_playlist(),
            "history":  self._mk_history(),
        }
        self._switch("video")

    def _switch(self, name):
        for n,(b,line,f) in self._tab_btns.items():
            active = n == name
            b.config(bg=C_BG if active else C_GLASS_DARKER, fg=C_TEXT if active else C_TEXT_DIM)
            line.config(bg=C_BTN_PRI if active else C_GLASS_DARKER)
            f.config(bg=C_BG if active else C_GLASS_DARKER)
        for n,p in self._panels.items():
            if n == name: 
                p.pack(fill="both", expand=True)
                if hasattr(p, "update_scroll_bindings"): p.update_scroll_bindings()
            else: 
                p.pack_forget()

    def _bind_mousewheel_recursive(self, widget, target_canvas):
        widget.bind("<MouseWheel>", lambda e: target_canvas.yview_scroll(int(-1*(e.delta/120)), "units"), add="+")
        for child in widget.winfo_children():
            if not isinstance(child, tk.Canvas): 
                self._bind_mousewheel_recursive(child, target_canvas)

    # ══════════════════════════════════════════════════════════════════════════
    # VIDEO / AUDIO MAIN PANEL
    # ══════════════════════════════════════════════════════════════════════════
    def _mk_video(self):
        panel = tk.Frame(self._body, bg=C_BG)
        
        # LOCKED HEADER Outside Canvas Viewport Frame
        SecLabel(panel, "YouTube URL Link")
        
        footer = tk.Frame(panel, bg=C_BG)
        footer.pack(fill="x", side="bottom")
        
        Sep(footer)
        str_ = tk.Frame(footer, bg=C_BG)
        str_.pack(fill="x", padx=24, pady=(4,2))
        self._v_status = tk.StringVar(value="Ready")
        tk.Label(str_, textvariable=self._v_status, bg=C_BG, fg=C_TEXT_DIM, font=FS, anchor="w").pack(side="left")
        
        self._v_prog = ttk.Progressbar(footer, style="UK.Horizontal.TProgressbar", mode="determinate")
        self._v_prog.pack(fill="x", padx=24, pady=(0,8))

        br = tk.Frame(footer, bg=C_BG)
        br.pack(fill="x", padx=24, pady=(4,16))
        
        c_btn = SmoothGlassWidget(br, "✕  Cancel", is_btn=True, command=self._cancel, width=110, height=36)
        c_btn.pack(side="right", padx=(8,0))
        
        d_btn = SmoothGlassWidget(br, "⬇  Download", is_btn=True, command=self._start_video, primary=True, width=120, height=36)
        d_btn.pack(side="right")

        scroll_area = ScrollablePanel(panel, self)
        scroll_area.pack(fill="both", expand=True)
        f = scroll_area.scroll_content

        ur = tk.Frame(f, bg=C_BG)
        ur.pack(fill="x", padx=24, pady=(4,6))
        
        self._v_url_box = SmoothGlassWidget(ur, is_input=True, placeholder="https://www.youtube.com/watch?v=...", height=38)
        self._v_url_box.pack(side="left", fill="x", expand=True)
        self._v_url = self._v_url_box.entry
        
        p_btn = SmoothGlassWidget(ur, "⧉  Paste", is_btn=True, command=self._paste_v, width=90, height=38)
        p_btn.pack(side="left", padx=(8,0))

        SecLabel(f, "Format")
        frow = tk.Frame(f, bg=C_BG)
        frow.pack(fill="x", padx=24, pady=(0,6))
        frow.columnconfigure((0,1,2), weight=1)
        
        self._fmt_var = tk.StringVar(value="Video (MP4)")
        self._fmt_cards = {}
        
        for i,(fmt,ico) in enumerate([("Video (MP4)","🎬"),("Audio (MP3)","🎵"),("Audio (M4A)","🎵")]):
            def make_cmd(target_fmt=fmt):
                self._set_fmt(target_fmt)
                
            card = SmoothGlassWidget(frow, text=f"{ico}\n{fmt}", is_btn=True, command=make_cmd, height=76)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i==0 else 8, 0))
            self._fmt_cards[fmt] = card

        self._qual_outer = tk.Frame(f, bg=C_BG)
        SecLabel(self._qual_outer, "Quality")
        self._qual_var = tk.StringVar(value="Best")
        cb = ttk.Combobox(self._qual_outer, textvariable=self._qual_var,
            values=["Best","4K","1080p","720p","480p","360p"], state="readonly", style="UK.TCombobox", font=("Segoe UI",11))
        cb.pack(fill="x", padx=24, ipady=4)

        self._save_label_f = tk.Frame(f, bg=C_BG)
        SecLabel(self._save_label_f, "Save Location")
        sr = tk.Frame(self._save_label_f, bg=C_BG)
        sr.pack(fill="x", padx=24, pady=(0,6))
        
        self._v_save_var = tk.StringVar(value="No folder selected...")
        self._v_path_display = SmoothGlassWidget(sr, text=self._v_save_var.get(), height=38)
        self._v_path_display.pack(side="left", fill="x", expand=True)
        
        b_btn = SmoothGlassWidget(sr, "⊞  Browse", is_btn=True, command=self._browse_v, width=100, height=38)
        b_btn.pack(side="left", padx=(8,0))

        self._qual_outer.pack(fill="x", pady=(0,6))
        self._save_label_f.pack(fill="x")
        self._set_fmt("Video (MP4)")
        
        return panel

    def _set_fmt(self, fmt):
        self._fmt_var.set(fmt)
        for fv, card in self._fmt_cards.items():
            card.set_selected(fv == fmt)
        if "Audio" in fmt:
            self._qual_outer.pack_forget()
        else:
            self._qual_outer.pack(fill="x", pady=(0,6), before=self._save_label_f)

    def _paste_v(self):
        try:
            t = self.clipboard_get().strip()
            self._v_url.delete(0, tk.END)
            self._v_url.insert(0, t)
        except: pass

    def _browse_v(self):
        p = filedialog.askdirectory(title="Choose save folder")
        if p:
            self._v_save_var.set(p)
            self._v_path_display.set_text(p)

    # ══════════════════════════════════════════════════════════════════════════
    # PLAYLIST PANEL
    # ══════════════════════════════════════════════════════════════════════════
    def _mk_playlist(self):
        panel = tk.Frame(self._body, bg=C_BG)
        
        # LOCKED HEADER Outside Canvas Viewport Frame
        SecLabel(panel, "Playlist URL")
        
        footer = tk.Frame(panel, bg=C_BG)
        footer.pack(fill="x", side="bottom")

        Sep(footer)
        str_ = tk.Frame(footer, bg=C_BG)
        str_.pack(fill="x", padx=24, pady=(4,2))
        self._pl_status = tk.StringVar(value="Ready")
        tk.Label(str_, textvariable=self._pl_status, bg=C_BG, fg=C_TEXT_DIM, font=FS, anchor="w").pack(side="left")

        self._pl_prog = ttk.Progressbar(footer, style="UK.Horizontal.TProgressbar", mode="indeterminate")
        self._pl_prog.pack(fill="x", padx=24, pady=(0,8))

        br = tk.Frame(footer, bg=C_BG)
        br.pack(fill="x", padx=24, pady=(4,16))
        
        c_btn = SmoothGlassWidget(br, "✕  Cancel", is_btn=True, command=self._cancel, width=110, height=36)
        c_btn.pack(side="right", padx=(8,0))
        
        d_btn = SmoothGlassWidget(br, "⬇  Download Playlist", is_btn=True, command=self._start_playlist, primary=True, width=180, height=36)
        d_btn.pack(side="right")

        scroll_area = ScrollablePanel(panel, self)
        scroll_area.pack(fill="both", expand=True)
        f = scroll_area.scroll_content

        ur = tk.Frame(f, bg=C_BG)
        ur.pack(fill="x", padx=24, pady=(4,6))
        
        self._pl_url_box = SmoothGlassWidget(ur, is_input=True, placeholder="https://www.youtube.com/playlist?list=...", height=38)
        self._pl_url_box.pack(side="left", fill="x", expand=True)
        self._pl_url = self._pl_url_box.entry
        
        p_btn = SmoothGlassWidget(ur, "⧉  Paste", is_btn=True, command=self._paste_pl, width=90, height=38)
        p_btn.pack(side="left", padx=(8,0))

        SecLabel(f, "Folder Name (Will Be Created Inside Save Location)")
        self._pl_folder_box = SmoothGlassWidget(f, is_input=True, placeholder="My Playlist Collection", height=38)
        self._pl_folder_box.pack(fill="x", padx=24, pady=(0,6))
        self._pl_folder = self._pl_folder_box.entry

        SecLabel(f, "Save Location")
        sr = tk.Frame(f, bg=C_BG)
        sr.pack(fill="x", padx=24, pady=(0,10))
        
        self._pl_save_var = tk.StringVar(value="No folder selected...")
        self._pl_path_display = SmoothGlassWidget(sr, text=self._pl_save_var.get(), height=38)
        self._pl_path_display.pack(side="left", fill="x", expand=True)
        
        b_btn = SmoothGlassWidget(sr, "⊞  Browse", is_btn=True, command=self._browse_pl, width=100, height=38)
        b_btn.pack(side="left", padx=(8,0))

        ib = tk.Frame(f, bg=C_GLASS_DARKER, highlightthickness=1, highlightbackground=C_SEP)
        ib.pack(fill="x", padx=24, pady=(14,10))
        tk.Label(ib, text="ℹ  Playlist downloads are audio-only (MP3, best quality).\n    A subfolder named as above will be created at your chosen location.",
            bg=C_GLASS_DARKER, fg=C_TEXT_DIM, font=FS, justify="left", anchor="w", padx=14, pady=10).pack(fill="x")
        
        return panel

    def _paste_pl(self):
        try:
            t = self.clipboard_get().strip()
            self._pl_url.delete(0, tk.END)
            self._pl_url.insert(0, t)
        except: pass

    def _browse_pl(self):
        p = filedialog.askdirectory(title="Choose save folder")
        if p:
            self._pl_save_var.set(p)
            self._pl_path_display.set_text(p)

    # ══════════════════════════════════════════════════════════════════════════
    # HISTORY PANEL
    # ══════════════════════════════════════════════════════════════════════════
    def _mk_history(self):
        panel = tk.Frame(self._body, bg=C_BG)
        
        hdr = tk.Frame(panel, bg=C_BG)
        hdr.pack(fill="x", padx=24, pady=(16,6))
        tk.Label(hdr, text="Download History", bg=C_BG, fg=C_TEXT_LBL, font=F(12, "bold"), anchor="w").pack(side="left")
        
        cl_btn = SmoothGlassWidget(hdr, "🗑  Clear All", is_btn=True, command=self._clear_hist, width=110, height=28)
        cl_btn.pack(side="right")

        self._history_panel = ScrollablePanel(panel, self)
        self._history_panel.pack(fill="both", expand=True)
        f = self._history_panel.scroll_content

        self._hist_inner = tk.Frame(f, bg=C_BG)
        self._hist_inner.pack(fill="both", expand=True, padx=24, pady=(4,16))

        self._refresh_hist()
        return panel

    def _refresh_hist(self):
        for w in self._hist_inner.winfo_children(): w.destroy()
        if not self.history:
            tk.Label(self._hist_inner, text="No download histories stored.", bg=C_BG, fg=C_TEXT_DIM, font=FB, pady=30).pack()
            return
        for item in reversed(self.history):
            row = SmoothGlassWidget(self._hist_inner, bg=C_GLASS_DARKER, height=56)
            row.pack(fill="x", pady=(0,6))
            
            row.update()
            w, h = row.winfo_width(), row.winfo_height()
            
            title = item.get("title", item.get("url","?"))
            if len(title)>52: title=title[:49]+"..."
            row.create_text(16, 16, text=title, fill=C_TEXT, font=F(10, "bold"), anchor="w")
            
            path=item.get("path","")
            if len(path)>55: path="..."+path[-52:]
            row.create_text(16, 38, text=f"{item.get('date','')}  •  {path}", fill=C_TEXT_DIM, font=FS, anchor="w")
            
            # Format label badge overlay inside dashboard tracking logs
            row.create_text(w - 18, 28, text=item.get("type","?"), fill=C_BTN_PRI, font=FS, anchor="e")
            
        if hasattr(self, "_history_panel"): self._history_panel.update_scroll_bindings()

    def _clear_hist(self):
        if messagebox.askyesno("Clear History","Wipe all saved entries from pipeline link history logs?"):
            self.history=[]; save_history(self.history); self._refresh_hist()

    # ── Media Process Downloader Engines ──────────────────────────────────────
    def _cancel(self):
        self._cancel_flag.set()
        self._v_status.set("Download Process Aborted Safely.")
        self._pl_status.set("Download Process Aborted Safely.")
        self._v_prog["value"]=0
        try: self._pl_prog.stop()
        except: pass

    def _start_video(self):
        url=self._v_url.get().strip()
        if not url or url=="https://www.youtube.com/watch?v=...":
            messagebox.showwarning("Missing URL","Please enter a valid video link."); return
        save=self._v_save_var.get()
        if save=="No folder selected...":
            save=filedialog.askdirectory(title="Choose save folder")
            if not save: return
            self._v_save_var.set(save)
            self._v_path_display.set_text(save)
        self._cancel_flag.clear(); self._v_prog["value"]=0; self._v_status.set("Connecting to stream pipelines...")
        cmd=self._build_cmd(url,save,self._fmt_var.get(),self._qual_var.get())
        threading.Thread(target=self._run, args=(cmd,url,self._fmt_var.get(),save,self._v_status,self._v_prog), daemon=True).start()

    def _start_playlist(self):
        url = self._pl_url.get().strip()
        folder = self._pl_folder.get().strip() or "Playlist"
        save = self._pl_save_var.get()
        if not url or url == "https://www.youtube.com/playlist?list=...":
            messagebox.showwarning("Missing URL", "Please verify your selection link.")
            return
        if save == "No folder selected...":
            save = filedialog.askdirectory(title="Choose save folder")
            if not save: return
            self._pl_save_var.set(save)
            self._pl_path_display.set_text(save)
        folder = re.sub(r'[<>:"/\\|?*]', '_', folder)
        dest = os.path.join(save, folder)
        os.makedirs(dest, exist_ok=True)
        self._cancel_flag.clear()
        self._pl_status.set("Indexing source entries...")
        self._pl_prog.config(mode="indeterminate")
        self._pl_prog.start(12)

        def run():
            cmd = [
                "yt-dlp", "--extract-audio", "--audio-format", "mp3", "--audio-quality", "0",
                "--output", os.path.join(dest, "%(playlist_index)s - %(title)s.%(ext)s"),
                "--no-playlist-reverse", "--ignore-errors", "--newline", url
            ]
            try:
                cf = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=cf)
                for line in proc.stdout:
                    if self._cancel_flag.is_set():
                        proc.terminate()
                        break
                    if "[download]" in line and "Destination:" in line:
                        t = os.path.basename(line.split("Destination:")[-1].strip())
                        self._pl_status.set(f"Extracting: {t[:52]}")
                proc.wait()
                if not self._cancel_flag.is_set():
                    self._pl_prog.stop()
                    self._pl_status.set(f"✓ Complete → {dest}")
                    self.history.append({"type": "Playlist", "url": url, "title": folder, "path": dest, "date": datetime.now().strftime("%Y-%m-%d %H:%M")})
                    save_history(self.history); self._refresh_hist()
                    messagebox.showinfo("Done!", f"Playlist output saved inside directory:\n{dest}")
            except Exception as ex:
                self._pl_prog.stop()
                messagebox.showerror("Execution Error", str(ex))

        threading.Thread(target=run, daemon=True).start()

    def _build_cmd(self,url,save,fmt,qual):
        out=os.path.join(save,"%(title)s.%(ext)s")
        cmd=["yt-dlp","--newline","--output",out]
        if "Audio" in fmt:
            af="mp3" if "MP3" in fmt else "m4a"
            cmd+=["--extract-audio","--audio-format",af,"--audio-quality","0"]
        else:
            qmap={"Best":"bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
                "4K":"bestvideo[height<=2160][ext=mp4]+bestaudio[ext=m4a]/best",
                "1080p":"bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best",
                "720p":"bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best",
                "480p":"bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best",
                "360p":"bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best"}
            cmd+=["-f",qmap.get(qual,qmap["Best"]),"--merge-output-format","mp4"]
        cmd.append(url); return cmd

    def _run(self,cmd,url,fmt_lbl,save,status_var,prog):
        try:
            cf=subprocess.CREATE_NO_WINDOW if sys.platform=="win32" else 0
            proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT, text=True,encoding="utf-8",errors="replace",creationflags=cf)
            title=url
            for line in proc.stdout:
                if self._cancel_flag.is_set(): proc.terminate(); return
                line=line.strip()
                if "[download]" in line and "Destination:" in line:
                    title=os.path.basename(line.split("Destination:")[-1].strip())
                    status_var.set(f"Buffering stream: {title[:50]}")
                elif "[download]" in line and "%" in line:
                    m=re.search(r"(\d+\.?\d*)%",line)
                    if m:
                        pct=float(m.group(1)); prog["value"]=pct
                        status_var.set(f"{title[:35]} — {pct:.0f}%")
                elif "Merging" in line: status_var.set("Wrapping stream variables...")
            proc.wait()
            if not self._cancel_flag.is_set():
                prog["value"]=100; status_var.set(f"✓ Complete → {save}")
                self.history.append({"type":fmt_lbl,"url":url,"title":title, "path":save,"date":datetime.now().strftime("%Y-%m-%d %H:%M")})
                save_history(self.history); self._refresh_hist()
                messagebox.showinfo("Done!",f"Media saved safely to destination:\n{save}")
        except Exception as ex:
            messagebox.showerror("Process Interrupted",str(ex)); status_var.set("Error flag raised.")

if __name__ == "__main__":
    app = UKUnsApp()
    app.mainloop()