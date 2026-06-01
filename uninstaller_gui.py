"""
UKUns Downloader - GUI Uninstaller
Registered in Add/Remove Programs. Removes all files, shortcuts, registry keys.
"""
import sys, os, shutil, ctypes, winreg, threading
import tkinter as tk
from tkinter import messagebox

def is_admin():
    try: return ctypes.windll.shell32.IsUserAnAdmin()
    except: return False

def elevate():
    params = " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None,"runas",sys.executable,params,None,1)
    sys.exit(0)

if not is_admin():
    elevate()

C_BG   = "#7a4a7e"; C_DARK = "#5c3464"; C_TEXT = "#f0e8d0"
C_DIM  = "#c0a8c8"; C_GOLD = "#d4c878"; C_RED  = "#c05050"
C_GREEN= "#70d4a0"

INSTALL_DIR = os.path.join(os.path.expanduser("~"), "UKUns_Downloader")
DESK_SC     = os.path.join(os.path.expanduser("~"), "Desktop", "UKUns Downloader.lnk")
START_SC    = os.path.join(os.environ.get("APPDATA",""),
              "Microsoft","Windows","Start Menu","Programs","UKUns Downloader.lnk")
REG_KEY     = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\UKUnsDownloader"

class UninstallerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UKUns Downloader — Uninstaller")
        self.geometry("420x260")
        self.resizable(False, False)
        self.configure(bg=C_BG)
        self._set_icon()

        x = (self.winfo_screenwidth()  - 420) // 2
        y = (self.winfo_screenheight() - 260) // 2
        self.geometry(f"420x260+{x}+{y}")
        self._build()

    def _set_icon(self):
        try:
            ico = os.path.join(INSTALL_DIR, "icon.ico")
            if os.path.exists(ico): self.iconbitmap(default=ico)
        except: pass

    def _build(self):
        hdr = tk.Frame(self, bg=C_DARK, pady=14)
        hdr.pack(fill="x")
        tk.Label(hdr, text="▶  UKUns Downloader",
            bg=C_DARK, fg=C_TEXT,
            font=("Trebuchet MS",13,"bold")).pack(side="left", padx=18)
        tk.Label(hdr, text="Uninstaller",
            bg=C_DARK, fg=C_DIM,
            font=("Trebuchet MS",10)).pack(side="left")

        tk.Label(self,
            text="This will remove UKUns Downloader,\ndesktop & Start Menu shortcuts, and registry entries.\n\nyt-dlp and Python will NOT be uninstalled.",
            bg=C_BG, fg=C_TEXT,
            font=("Trebuchet MS",10),
            justify="center").pack(pady=(20,10))

        self._status_var = tk.StringVar(value="")
        tk.Label(self, textvariable=self._status_var,
            bg=C_BG, fg=C_DIM, font=("Trebuchet MS",9)).pack()

        # Progress bar
        pb_frame = tk.Frame(self, bg=C_DARK, height=8)
        pb_frame.pack(fill="x", padx=30, pady=(8,14))
        pb_frame.pack_propagate(False)
        self._pb = tk.Frame(pb_frame, bg=C_GOLD, height=8, width=0)
        self._pb.place(x=0, y=0, height=8)
        self._pb_frame = pb_frame

        btn_row = tk.Frame(self, bg=C_BG)
        btn_row.pack()
        self._uninst_btn = tk.Label(btn_row, text="  Uninstall  ",
            bg=C_RED, fg=C_TEXT,
            font=("Trebuchet MS",10,"bold"),
            padx=16, pady=8, cursor="hand2", relief="flat")
        self._uninst_btn.pack(side="left", padx=(0,10))
        self._uninst_btn.bind("<Button-1>", lambda e: self._confirm())
        tk.Label(btn_row, text="  Cancel  ",
            bg=C_DARK, fg=C_TEXT,
            font=("Trebuchet MS",10),
            padx=16, pady=8, cursor="hand2", relief="flat").pack(side="left").bind(
            "<Button-1>", lambda e: self.destroy())

    def _set_progress(self, pct):
        self.update_idletasks()
        w = int(self._pb_frame.winfo_width() * pct / 100)
        self._pb.place(x=0, y=0, height=8, width=max(0,w))

    def _confirm(self):
        if not messagebox.askyesno("Confirm Uninstall",
                "Are you sure you want to uninstall UKUns Downloader?"):
            return
        self._uninst_btn.config(bg="#6a3030", cursor="arrow")
        self._uninst_btn.unbind("<Button-1>")
        threading.Thread(target=self._uninstall, daemon=True).start()

    def _uninstall(self):
        steps = [
            (20,  "Removing shortcuts...",        self._remove_shortcuts),
            (50,  "Removing registry entries...", self._remove_registry),
            (80,  "Removing app files...",         self._remove_files),
            (100, "Done.",                          None),
        ]
        for pct, msg, fn in steps:
            self._status_var.set(msg)
            self._set_progress(pct)
            if fn: fn()

        self._pb.config(bg=C_GREEN)
        self._status_var.set("✓ Uninstall complete.")
        self.after(1500, self.destroy)

    def _remove_shortcuts(self):
        for sc in [DESK_SC, START_SC]:
            try:
                if os.path.exists(sc): os.remove(sc)
            except: pass

    def _remove_registry(self):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG_KEY)
        except: pass

    def _remove_files(self):
        # Must delay self-deletion — copy logic: remove everything except
        # the running uninstaller script, schedule folder deletion on reboot
        if os.path.isdir(INSTALL_DIR):
            try:
                shutil.rmtree(INSTALL_DIR, ignore_errors=True)
            except Exception as e:
                # Schedule delete on next reboot via MoveFileEx
                try:
                    import ctypes
                    MOVEFILE_DELAY_UNTIL_REBOOT = 4
                    ctypes.windll.kernel32.MoveFileExW(INSTALL_DIR, None,
                        MOVEFILE_DELAY_UNTIL_REBOOT)
                except: pass

if __name__ == "__main__":
    app = UninstallerApp()
    app.mainloop()
