import sys
import traceback

# Error Handling if crashed
def _crash_handler(exc_type, exc_value, exc_tb):
    import tkinter.messagebox as mb
    msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        mb.showerror("UKUns Downloader - Error", msg)
    except Exception:
        print(msg)
sys.excepthook = _crash_handler

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import subprocess
import os
import json
import re
from datetime import datetime

# Theme 
BG_TOP    = "#744577"
BG_BOT    = "#92487A"
BG_MID    = "#7D4B78"
TEXT      = "#F0E9B6"
TEXT_DIM  = "#C8B98C"
LINK_BOX  = "#A376A2"
ACCENT    = "#F0E9B6"
BTN_BG    = "#5A3360"
BTN_HOV   = "#6B3E74"
TAB_ACT   = "#8C4882"
CARD_BG   = "#6B3A68"
PROG_FG   = "#F0E9B6"
PROG_BG   = "#5A3360"

HISTORY_FILE = os.path.join(os.path.expanduser("~"), ".ukuns_history.json")

def load_history():
    try:
        with open(HISTORY_FILE) as f:
            return json.load(f)
    except Exception:
        return []

def save_history(hist):
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(hist[-100:], f, indent=2)
    except Exception:
        pass

# Canvas background 
class GradientFrame(tk.Canvas):
    def __init__(self, master, color1, color2, **kw):
        super().__init__(master, bd=0, highlightthickness=0, **kw)
        self._c1 = color1
        self._c2 = color2
        self.bind("<Configure>", self._draw)

    def _draw(self, e=None):
        self.delete("gradient")
        w = self.winfo_width()
        h = self.winfo_height()
        r1,g1,b1 = self.winfo_rgb(self._c1)
        r2,g2,b2 = self.winfo_rgb(self._c2)
        steps = max(h, 1)
        for i in range(steps):
            t = i / steps
            r = int((r1 + (r2-r1)*t) / 256)
            g = int((g1 + (g2-g1)*t) / 256)
            b = int((b1 + (b2-b1)*t) / 256)
            color = f"#{r:02x}{g:02x}{b:02x}"
            self.create_line(0, i, w, i, fill=color, tags="gradient")
        self.tag_lower("gradient")

# Rounded button 
class FlatButton(tk.Label):
    def __init__(self, master, text, command=None, primary=False, width=None, **kw):
        bg = ACCENT if primary else BTN_BG
        fg = BG_TOP if primary else TEXT
        super().__init__(master,
            text=text,
            bg=bg, fg=fg,
            font=("Segoe UI", 10, "bold" if primary else "normal"),
            padx=14, pady=7,
            cursor="hand2",
            relief="flat",
            **kw
        )
        if width:
            self.config(width=width)
        self._primary = primary
        self._command = command
        self._bg = bg
        self._hover = BTN_HOV if not primary else "#DDD8A0"
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))

    def _click(self, e):
        if self._command:
            self._command()

# Styled Entry 
def styled_entry(master, **kw):
    e = tk.Entry(master,
        bg=LINK_BOX, fg=TEXT,
        insertbackground=TEXT,
        relief="flat",
        font=("Segoe UI", 10),
        **kw
    )
    return e

#  Main App 
class UKUnsApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UKUns Downloader")
        self.geometry("660x580")
        self.minsize(600, 520)
        self.resizable(True, True)
        self.configure(bg=BG_TOP)
        self._set_icon()

        self.history = load_history()
        self._dl_thread = None
        self._cancel_flag = threading.Event()

        self._build_ui()

    def _set_icon(self):
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(default=icon_path)
        except Exception:
            pass

    #  UI 
    def _build_ui(self):
        # Title bar
        title_frame = tk.Frame(self, bg="#5A2F5A", pady=10)
        title_frame.pack(fill="x")
        tk.Label(title_frame, text="▶  UKUns Downloader",
            bg="#5A2F5A", fg=TEXT,
            font=("Segoe UI", 13, "bold")).pack(side="left", padx=18)
        tk.Label(title_frame, text="Made by Stoicc._.Shimanto",
            bg="#5A2F5A", fg=TEXT_DIM,
            font=("Segoe UI", 9)).pack(side="left")

        # Tabs
        self._tab_var = tk.StringVar(value="video")
        tab_bar = tk.Frame(self, bg="#4A2450")
        tab_bar.pack(fill="x")
        self._tab_btns = {}
        for name, label in [("video","  Video / Audio  "), ("playlist","  Playlist  "), ("history","  History  ")]:
            btn = tk.Label(tab_bar, text=label,
                font=("Segoe UI", 10),
                padx=8, pady=9,
                cursor="hand2",
                bg="#4A2450", fg=TEXT_DIM)
            btn.pack(side="left")
            btn.bind("<Button-1>", lambda e, n=name: self._switch_tab(n))
            self._tab_btns[name] = btn
        self._tab_indicator = tk.Frame(tab_bar, height=2, bg=ACCENT)
        self._tab_indicator.place(x=0, y=38, width=120)

        # Content area — gradient
        self._content = GradientFrame(self, BG_TOP, BG_BOT)
        self._content.pack(fill="both", expand=True)

        # Panels
        self._panels = {}
        self._panels["video"]    = self._build_video_panel()
        self._panels["playlist"] = self._build_playlist_panel()
        self._panels["history"]  = self._build_history_panel()

        self._switch_tab("video")

    def _switch_tab(self, name):
        self._tab_var.set(name)
        for n, btn in self._tab_btns.items():
            btn.config(bg="#4A2450" if n != name else TAB_ACT,
                       fg=TEXT if n == name else TEXT_DIM)
        for n, panel in self._panels.items():
            if n == name:
                panel.place(x=0, y=0, relwidth=1, relheight=1)
            else:
                panel.place_forget()

    # Video / Audio Panel 
    def _build_video_panel(self):
        f = tk.Frame(self._content, bg=BG_MID, bd=0)

        # URL
        self._section_label(f, "YouTube URL", row=0)
        url_row = tk.Frame(f, bg=BG_MID)
        url_row.grid(row=1, column=0, sticky="ew", padx=18, pady=(0,10))
        f.columnconfigure(0, weight=1)
        self._video_url = styled_entry(url_row, width=50)
        self._video_url.pack(side="left", fill="x", expand=True, ipady=6)
        url_row.columnconfigure(0, weight=1)
        FlatButton(url_row, "📋 Paste", command=self._paste_video_url).pack(side="left", padx=(8,0))

        # Format
        self._section_label(f, "Format", row=2)
        fmt_row = tk.Frame(f, bg=BG_MID)
        fmt_row.grid(row=3, column=0, sticky="ew", padx=18, pady=(0,10))
        self._fmt_var = tk.StringVar(value="Video (MP4)")
        formats = ["Video (MP4)", "Audio (MP3)", "Audio (M4A)"]
        self._fmt_btns = {}
        for i, fmt in enumerate(formats):
            btn = tk.Label(fmt_row, text=fmt,
                bg=BTN_BG, fg=TEXT,
                font=("Segoe UI", 10),
                padx=14, pady=6,
                cursor="hand2",
                relief="flat")
            btn.pack(side="left", padx=(0,8))
            btn.bind("<Button-1>", lambda e, fv=fmt: self._set_fmt(fv))
            self._fmt_btns[fmt] = btn

        # Quality built BEFORE _set_fmt call
        self._quality_frame = tk.Frame(f, bg=BG_MID)
        self._quality_frame.grid(row=4, column=0, sticky="ew", padx=18, pady=(0,10))
        self._section_label_inline(self._quality_frame, "Quality")
        self._qual_var = tk.StringVar(value="Best")
        qualities = ["Best", "4K", "1080p", "720p", "480p", "360p"]
        q_row = tk.Frame(self._quality_frame, bg=BG_MID)
        q_row.pack(fill="x")
        self._qual_btns = {}
        for q in qualities:
            btn = tk.Label(q_row, text=q,
                bg=BTN_BG, fg=TEXT_DIM,
                font=("Segoe UI", 9),
                padx=10, pady=4,
                cursor="hand2",
                relief="flat")
            btn.pack(side="left", padx=(0,6))
            btn.bind("<Button-1>", lambda e, qv=q: self._set_qual(qv))
            self._qual_btns[q] = btn
        self._set_qual("Best")
        self._set_fmt("Video (MP4)")

        # Save location
        self._section_label(f, "Save Location", row=5)
        save_row = tk.Frame(f, bg=BG_MID)
        save_row.grid(row=6, column=0, sticky="ew", padx=18, pady=(0,10))
        self._video_save_var = tk.StringVar(value="No folder selected...")
        save_lbl = tk.Label(save_row,
            textvariable=self._video_save_var,
            bg=CARD_BG, fg=TEXT_DIM,
            font=("Consolas", 9),
            anchor="w", padx=10, pady=7, relief="flat")
        save_lbl.pack(side="left", fill="x", expand=True)
        FlatButton(save_row, "📁 Browse", command=self._browse_video_save).pack(side="left", padx=(8,0))

        # Divider
        tk.Frame(f, bg=TEXT_DIM, height=1).grid(row=7, column=0, sticky="ew", padx=18, pady=8)

        # Progress
        prog_frame = tk.Frame(f, bg=BG_MID)
        prog_frame.grid(row=8, column=0, sticky="ew", padx=18, pady=(0,6))
        self._status_var = tk.StringVar(value="Ready.")
        tk.Label(prog_frame, textvariable=self._status_var,
            bg=BG_MID, fg=TEXT_DIM, font=("Segoe UI", 9), anchor="w").pack(fill="x")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("UK.Horizontal.TProgressbar",
            troughcolor=PROG_BG, background=PROG_FG, thickness=8)
        self._progress = ttk.Progressbar(prog_frame, style="UK.Horizontal.TProgressbar",
            mode="determinate", length=580)
        self._progress.pack(fill="x", pady=(4,0))
        self._speed_var = tk.StringVar(value="")
        tk.Label(prog_frame, textvariable=self._speed_var,
            bg=BG_MID, fg=TEXT_DIM, font=("Segoe UI", 8), anchor="w").pack(fill="x")

        # Buttons
        btn_row = tk.Frame(f, bg=BG_MID)
        btn_row.grid(row=9, column=0, sticky="e", padx=18, pady=(4,14))
        FlatButton(btn_row, "✕ Cancel", command=self._cancel_dl).pack(side="left", padx=(0,10))
        FlatButton(btn_row, "⬇ Download", command=self._start_video_dl, primary=True).pack(side="left")

        return f

    # Playlist Panel 
    def _build_playlist_panel(self):
        f = tk.Frame(self._content, bg=BG_MID, bd=0)
        f.columnconfigure(0, weight=1)

        self._section_label(f, "Playlist URL", row=0)
        url_row = tk.Frame(f, bg=BG_MID)
        url_row.grid(row=1, column=0, sticky="ew", padx=18, pady=(0,10))
        self._playlist_url = styled_entry(url_row, width=50)
        self._playlist_url.pack(side="left", fill="x", expand=True, ipady=6)
        FlatButton(url_row, "📋 Paste", command=self._paste_playlist_url).pack(side="left", padx=(8,0))

        self._section_label(f, "Folder Name (will be created inside save location)", row=2)
        folder_row = tk.Frame(f, bg=BG_MID)
        folder_row.grid(row=3, column=0, sticky="ew", padx=18, pady=(0,10))
        self._playlist_folder = styled_entry(folder_row, width=40)
        self._playlist_folder.insert(0, "My Playlist")
        self._playlist_folder.pack(fill="x", expand=True, ipady=6)

        self._section_label(f, "Save Location", row=4)
        save_row = tk.Frame(f, bg=BG_MID)
        save_row.grid(row=5, column=0, sticky="ew", padx=18, pady=(0,10))
        self._playlist_save_var = tk.StringVar(value="No folder selected...")
        save_lbl = tk.Label(save_row,
            textvariable=self._playlist_save_var,
            bg=CARD_BG, fg=TEXT_DIM,
            font=("Consolas", 9),
            anchor="w", padx=10, pady=7, relief="flat")
        save_lbl.pack(side="left", fill="x", expand=True)
        FlatButton(save_row, "📁 Browse", command=self._browse_playlist_save).pack(side="left", padx=(8,0))

        # Info box
        info = tk.Label(f,
            text="ℹ  Playlist downloads are audio-only (MP3, best quality).\n   A subfolder named as above will be created at your chosen location.",
            bg=CARD_BG, fg=TEXT_DIM,
            font=("Segoe UI", 9),
            anchor="w", justify="left",
            padx=14, pady=10, relief="flat")
        info.grid(row=6, column=0, sticky="ew", padx=18, pady=(4,10))

        tk.Frame(f, bg=TEXT_DIM, height=1).grid(row=7, column=0, sticky="ew", padx=18, pady=8)

        prog_frame = tk.Frame(f, bg=BG_MID)
        prog_frame.grid(row=8, column=0, sticky="ew", padx=18, pady=(0,6))
        self._pl_status_var = tk.StringVar(value="Ready.")
        tk.Label(prog_frame, textvariable=self._pl_status_var,
            bg=BG_MID, fg=TEXT_DIM, font=("Segoe UI", 9), anchor="w").pack(fill="x")
        self._pl_progress = ttk.Progressbar(prog_frame, style="UK.Horizontal.TProgressbar",
            mode="indeterminate", length=580)
        self._pl_progress.pack(fill="x", pady=(4,0))

        btn_row = tk.Frame(f, bg=BG_MID)
        btn_row.grid(row=9, column=0, sticky="e", padx=18, pady=(4,14))
        FlatButton(btn_row, "✕ Cancel", command=self._cancel_dl).pack(side="left", padx=(0,10))
        FlatButton(btn_row, "⬇ Download Playlist", command=self._start_playlist_dl, primary=True).pack(side="left")

        return f

    # History Panel 
    def _build_history_panel(self):
        f = tk.Frame(self._content, bg=BG_MID, bd=0)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        hdr_row = tk.Frame(f, bg=BG_MID)
        hdr_row.grid(row=0, column=0, sticky="ew", padx=18, pady=(14,6))
        tk.Label(hdr_row, text="Download History",
            bg=BG_MID, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(side="left")
        FlatButton(hdr_row, "🗑 Clear All", command=self._clear_history).pack(side="right")

        # Scrollable list
        container = tk.Frame(f, bg=CARD_BG, relief="flat")
        container.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0,14))
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        canvas = tk.Canvas(container, bg=CARD_BG, highlightthickness=0)
        scroll = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self._hist_inner = tk.Frame(canvas, bg=CARD_BG)
        self._hist_win = canvas.create_window((0,0), window=self._hist_inner, anchor="nw")
        self._hist_inner.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(
            self._hist_win, width=e.width))

        self._hist_canvas = canvas
        self._refresh_history()
        return f

    def _refresh_history(self):
        for w in self._hist_inner.winfo_children():
            w.destroy()
        if not self.history:
            tk.Label(self._hist_inner,
                text="No downloads yet.",
                bg=CARD_BG, fg=TEXT_DIM,
                font=("Segoe UI", 10),
                pady=30).pack()
            return
        for item in reversed(self.history):
            row = tk.Frame(self._hist_inner, bg=BTN_BG, pady=6, padx=12, relief="flat")
            row.pack(fill="x", padx=8, pady=3)
            row.columnconfigure(1, weight=1)
            tk.Label(row, text=item.get("type","?").upper(),
                bg=BTN_HOV, fg=ACCENT,
                font=("Segoe UI", 8, "bold"),
                padx=6, pady=2).grid(row=0, column=0, sticky="w", padx=(0,10))
            tk.Label(row, text=item.get("title", item.get("url","?")),
                bg=BTN_BG, fg=TEXT,
                font=("Segoe UI", 9),
                anchor="w").grid(row=0, column=1, sticky="w")
            tk.Label(row, text=item.get("date",""),
                bg=BTN_BG, fg=TEXT_DIM,
                font=("Segoe UI", 8)).grid(row=1, column=1, sticky="w")
            tk.Label(row, text=item.get("path",""),
                bg=BTN_BG, fg=TEXT_DIM,
                font=("Consolas", 8),
                anchor="w").grid(row=2, column=1, sticky="w")

    def _clear_history(self):
        if messagebox.askyesno("Clear History", "Clear all download history?"):
            self.history = []
            save_history(self.history)
            self._refresh_history()

    #Helpers 
    def _section_label(self, parent, text, row):
        tk.Label(parent, text=text.upper(),
            bg=BG_MID, fg=TEXT_DIM,
            font=("Segoe UI", 8, "bold"),
            anchor="w").grid(row=row, column=0, sticky="w", padx=18, pady=(14,3))

    def _section_label_inline(self, parent, text):
        tk.Label(parent, text=text.upper(),
            bg=BG_MID, fg=TEXT_DIM,
            font=("Segoe UI", 8, "bold"),
            anchor="w").pack(anchor="w", pady=(0,4))

    def _set_fmt(self, fmt):
        self._fmt_var.set(fmt)
        for f, btn in self._fmt_btns.items():
            active = f == fmt
            btn.config(
                bg=ACCENT if active else BTN_BG,
                fg=BG_TOP if active else TEXT)
        # Hide quality for audio-only
        if "Audio" in fmt:
            self._quality_frame.grid_remove()
        else:
            self._quality_frame.grid()

    def _set_qual(self, q):
        self._qual_var.set(q)
        for qv, btn in self._qual_btns.items():
            active = qv == q
            btn.config(
                bg=ACCENT if active else BTN_BG,
                fg=BG_TOP if active else TEXT_DIM)

    def _paste_video_url(self):
        try:
            txt = self.clipboard_get()
            self._video_url.delete(0, tk.END)
            self._video_url.insert(0, txt.strip())
        except Exception:
            pass

    def _paste_playlist_url(self):
        try:
            txt = self.clipboard_get()
            self._playlist_url.delete(0, tk.END)
            self._playlist_url.insert(0, txt.strip())
        except Exception:
            pass

    def _browse_video_save(self):
        path = filedialog.askdirectory(title="Choose save folder")
        if path:
            self._video_save_var.set(path)

    def _browse_playlist_save(self):
        path = filedialog.askdirectory(title="Choose save folder")
        if path:
            self._playlist_save_var.set(path)

    #Download logic 
    def _cancel_dl(self):
        self._cancel_flag.set()
        self._status_var.set("Cancelled.")
        self._pl_status_var.set("Cancelled.")
        self._progress["value"] = 0
        self._pl_progress.stop()

    def _start_video_dl(self):
        url = self._video_url.get().strip()
        save_path = self._video_save_var.get()
        fmt = self._fmt_var.get()
        qual = self._qual_var.get()

        if not url:
            messagebox.showwarning("Missing URL", "Please paste a YouTube URL.")
            return
        if save_path == "No folder selected...":
            save_path = filedialog.askdirectory(title="Choose save folder")
            if not save_path:
                return
            self._video_save_var.set(save_path)

        self._cancel_flag.clear()
        self._progress["value"] = 0
        self._status_var.set("Starting download...")
        self._speed_var.set("")

        def run():
            cmd = self._build_video_cmd(url, save_path, fmt, qual)
            self._run_ytdlp(cmd, url, fmt, save_path, self._status_var, self._speed_var, self._progress)

        self._dl_thread = threading.Thread(target=run, daemon=True)
        self._dl_thread.start()

    def _start_playlist_dl(self):
        url = self._playlist_url.get().strip()
        folder_name = self._playlist_folder.get().strip() or "Playlist"
        save_base = self._playlist_save_var.get()

        if not url:
            messagebox.showwarning("Missing URL", "Please paste a YouTube playlist URL.")
            return
        if save_base == "No folder selected...":
            save_base = filedialog.askdirectory(title="Choose save folder")
            if not save_base:
                return
            self._playlist_save_var.set(save_base)

        # Sanitize folder name
        folder_name = re.sub(r'[<>:"/\\|?*]', '_', folder_name)
        save_path = os.path.join(save_base, folder_name)
        os.makedirs(save_path, exist_ok=True)

        self._cancel_flag.clear()
        self._pl_status_var.set("Starting playlist download...")
        self._pl_progress.config(mode="indeterminate")
        self._pl_progress.start(12)

        def run():
            cmd = [
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "mp3",
                "--audio-quality", "0",
                "--output", os.path.join(save_path, "%(playlist_index)s - %(title)s.%(ext)s"),
                "--no-playlist-reverse",
                "--ignore-errors",
                "--newline",
                url
            ]
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                )
                current_title = ""
                for line in proc.stdout:
                    if self._cancel_flag.is_set():
                        proc.terminate()
                        break
                    line = line.strip()
                    if "[download]" in line and "Destination:" in line:
                        current_title = os.path.basename(line.split("Destination:")[-1].strip())
                        self._pl_status_var.set(f"Downloading: {current_title}")
                    elif "ERROR" in line:
                        self._pl_status_var.set(f"⚠ {line[:80]}")
                proc.wait()
                if not self._cancel_flag.is_set():
                    self._pl_progress.stop()
                    self._pl_progress.config(mode="determinate")
                    self._pl_status_var.set(f"✓ Playlist saved to: {save_path}")
                    self.history.append({
                        "type": "playlist", "url": url,
                        "title": folder_name, "path": save_path,
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
                    })
                    save_history(self.history)
                    self._refresh_history()
                    messagebox.showinfo("Done!", f"Playlist downloaded to:\n{save_path}")
            except FileNotFoundError:
                self._pl_progress.stop()
                messagebox.showerror("yt-dlp not found",
                    "yt-dlp is not installed or not in PATH.\nRun the installer (install.bat) first.")
            except Exception as ex:
                self._pl_progress.stop()
                messagebox.showerror("Error", str(ex))

        self._dl_thread = threading.Thread(target=run, daemon=True)
        self._dl_thread.start()

    def _build_video_cmd(self, url, save_path, fmt, qual):
        out_tmpl = os.path.join(save_path, "%(title)s.%(ext)s")
        cmd = ["yt-dlp", "--newline", "--output", out_tmpl]

        if "Audio" in fmt:
            audio_fmt = "mp3" if "MP3" in fmt else "m4a"
            cmd += ["--extract-audio", "--audio-format", audio_fmt, "--audio-quality", "0"]
        else:
            # Video quality
            qual_map = {
                "Best":  "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
                "4K":    "bestvideo[height<=2160][ext=mp4]+bestaudio[ext=m4a]/best",
                "1080p": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best",
                "720p":  "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best",
                "480p":  "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best",
                "360p":  "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best",
            }
            fmt_str = qual_map.get(qual, qual_map["Best"])
            cmd += ["-f", fmt_str, "--merge-output-format", "mp4"]

        cmd.append(url)
        return cmd

    def _run_ytdlp(self, cmd, url, fmt_label, save_path, status_var, speed_var, progress_bar):
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            )
            title = url
            for line in proc.stdout:
                if self._cancel_flag.is_set():
                    proc.terminate()
                    return
                line = line.strip()
                # Parse title
                if "[download]" in line and "Destination:" in line:
                    title = os.path.basename(line.split("Destination:")[-1].strip())
                    status_var.set(f"Downloading: {title}")
                # Parse progress  e.g.  [download]  62.3% of 12.34MiB at 3.21MiB/s ETA 00:04
                elif "[download]" in line and "%" in line:
                    m = re.search(r"(\d+\.?\d*)%", line)
                    if m:
                        pct = float(m.group(1))
                        progress_bar["value"] = pct
                        status_var.set(f"Downloading: {title} — {pct:.0f}%")
                    s = re.search(r"at\s+([\d.]+\w+/s)", line)
                    eta = re.search(r"ETA\s+(\S+)", line)
                    parts = []
                    if s: parts.append(f"Speed: {s.group(1)}")
                    if eta: parts.append(f"ETA: {eta.group(1)}")
                    speed_var.set("  ".join(parts))
                elif "Merging" in line:
                    status_var.set("Merging video + audio...")
                elif "ERROR" in line:
                    status_var.set(f"⚠ {line[:80]}")

            proc.wait()
            if not self._cancel_flag.is_set():
                progress_bar["value"] = 100
                status_var.set(f"✓ Done! Saved to: {save_path}")
                speed_var.set("")
                self.history.append({
                    "type": fmt_label, "url": url,
                    "title": title, "path": save_path,
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M")
                })
                save_history(self.history)
                self._refresh_history()
                messagebox.showinfo("Done!", f"Download complete!\nSaved to: {save_path}")
        except FileNotFoundError:
            messagebox.showerror("yt-dlp not found",
                "yt-dlp is not installed or not in PATH.\nRun install.bat first.")
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
            status_var.set("Error occurred.")

if __name__ == "__main__":
    app = UKUnsApp()
    app.mainloop()
