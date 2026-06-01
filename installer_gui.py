"""
UKUns Downloader - GUI Installer
Runs silently, shows a progress bar, auto-closes when done.
"""
import sys, os, subprocess, threading, winreg, shutil, ctypes, tempfile
import tkinter as tk
from tkinter import messagebox
import tkinter.font as tkfont

# ── UAC self-elevation ─────────────────────────────────────────────────────────
def is_admin():
    try: return ctypes.windll.shell32.IsUserAnAdmin()
    except: return False

def elevate():
    params = " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None,"runas",sys.executable,params,None,1)
    sys.exit(0)

if not is_admin():
    elevate()

# ── Theme ──────────────────────────────────────────────────────────────────────
C_BG     = "#7a4a7e"
C_DARK   = "#5c3464"
C_TEXT   = "#f0e8d0"
C_DIM    = "#c0a8c8"
C_GOLD   = "#d4c878"
C_GREEN  = "#70d4a0"
C_RED    = "#e07070"
C_PROG   = "#d4c878"
C_TROUGH = "#5c3464"

INSTALL_DIR = os.path.join(os.path.expanduser("~"), "UKUns_Downloader")
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))

# ── GUI ────────────────────────────────────────────────────────────────────────
class InstallerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UKUns Downloader — Installer")
        self.geometry("460x300")
        self.resizable(False, False)
        self.configure(bg=C_BG)
        self.overrideredirect(False)
        self._set_icon()

        # Center on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - 460) // 2
        y = (self.winfo_screenheight() - 300) // 2
        self.geometry(f"460x300+{x}+{y}")

        self._build()
        self.after(300, self._start_install)

    def _set_icon(self):
        try:
            ico = os.path.join(SCRIPT_DIR, "icon.ico")
            if os.path.exists(ico):
                self.iconbitmap(default=ico)
        except: pass

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C_DARK, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text="▶  UKUns Downloader",
            bg=C_DARK, fg=C_TEXT,
            font=("Trebuchet MS",14,"bold")).pack(side="left", padx=20)
        tk.Label(hdr, text="Installer",
            bg=C_DARK, fg=C_DIM,
            font=("Trebuchet MS",10)).pack(side="left")

        # Status label
        self._status_var = tk.StringVar(value="Preparing installation...")
        tk.Label(self, textvariable=self._status_var,
            bg=C_BG, fg=C_TEXT,
            font=("Trebuchet MS",10),
            anchor="w", wraplength=420).pack(fill="x", padx=24, pady=(20,6))

        # Sub-status
        self._sub_var = tk.StringVar(value="")
        tk.Label(self, textvariable=self._sub_var,
            bg=C_BG, fg=C_DIM,
            font=("Trebuchet MS",9),
            anchor="w").pack(fill="x", padx=24, pady=(0,10))

        # Progress bar (custom drawn — no ttk theming issues)
        pb_frame = tk.Frame(self, bg=C_TROUGH, height=10)
        pb_frame.pack(fill="x", padx=24, pady=(0,10))
        pb_frame.pack_propagate(False)
        self._pb_fill = tk.Frame(pb_frame, bg=C_PROG, height=10, width=0)
        self._pb_fill.place(x=0, y=0, height=10)
        self._pb_frame = pb_frame

        # Step indicator
        self._step_var = tk.StringVar(value="")
        tk.Label(self, textvariable=self._step_var,
            bg=C_BG, fg=C_DIM,
            font=("Trebuchet MS",8)).pack(pady=(0,6))

        # Log box
        log_frame = tk.Frame(self, bg=C_DARK)
        log_frame.pack(fill="both", expand=True, padx=24, pady=(0,20))
        self._log = tk.Text(log_frame,
            bg=C_DARK, fg=C_DIM,
            font=("Courier New",8),
            relief="flat", wrap="word",
            state="disabled", height=6)
        self._log.pack(fill="both", expand=True, padx=6, pady=6)

    def _set_progress(self, pct):
        self.update_idletasks()
        w = max(0, int((self._pb_frame.winfo_width()) * pct / 100))
        self._pb_fill.place(x=0, y=0, height=10, width=w)

    def _log_line(self, text):
        self._log.config(state="normal")
        self._log.insert("end", text + "\n")
        self._log.see("end")
        self._log.config(state="disabled")
        self.update_idletasks()

    def _run_cmd(self, cmd, desc):
        self._sub_var.set(desc)
        self._log_line(f"> {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW)
            if result.stdout.strip():
                self._log_line(result.stdout.strip()[-200:])
            if result.returncode != 0:
                self._log_line(f"[WARN] exit {result.returncode}: {result.stderr.strip()[-100:]}")
            return result.returncode == 0
        except FileNotFoundError as e:
            self._log_line(f"[ERROR] {e}")
            return False

    def _start_install(self):
        threading.Thread(target=self._install, daemon=True).start()

    def _install(self):
        steps = [
            (5,  "Checking Python...",        self._check_python),
            (25, "Installing pip...",          self._install_pip),
            (50, "Installing yt-dlp...",       self._install_ytdlp),
            (65, "Checking ffmpeg...",         self._install_ffmpeg),
            (80, "Copying app files...",       self._copy_files),
            (90, "Creating shortcuts...",      self._create_shortcuts),
            (95, "Registering uninstaller...", self._register_uninstaller),
            (100,"Done!",                      None),
        ]
        for pct, msg, fn in steps:
            self._status_var.set(msg)
            self._step_var.set(f"Step {steps.index((pct,msg,fn))+1} of {len(steps)}")
            self._set_progress(pct)
            if fn:
                ok = fn()
                if not ok and pct <= 50:
                    self._status_var.set(f"❌ Failed: {msg}")
                    self._sub_var.set("Installation failed. Check log above.")
                    self._pb_fill.config(bg=C_RED)
                    return

        self._pb_fill.config(bg=C_GREEN)
        self._status_var.set("✓ Installation complete!")
        self._sub_var.set("UKUns Downloader is ready. Launching now...")
        self._step_var.set("")
        self._log_line("Installation successful.")
        self.after(1200, self._launch_and_exit)

    def _launch_and_exit(self):
        try:
            py = shutil.which("pythonw") or shutil.which("python") or "pythonw"
            subprocess.Popen([py, os.path.join(INSTALL_DIR, "UKUns_Downloader.py")],
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS)
        except Exception as e:
            self._log_line(f"[WARN] Could not launch: {e}")
        self.after(800, self.destroy)

    # ── Install steps ──────────────────────────────────────────────────────────
    def _check_python(self):
        self._log_line("Checking Python installation...")
        py = shutil.which("python")
        if py:
            self._log_line(f"Found Python at {py}")
            return True
        # Download Python installer silently
        self._log_line("Python not found. Downloading Python 3.11...")
        url  = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
        dest = os.path.join(tempfile.gettempdir(), "python_setup.exe")
        ok = self._run_cmd([
            "powershell","-Command",
            f"[Net.ServicePointManager]::SecurityProtocol='Tls12';"
            f"Invoke-WebRequest -Uri '{url}' -OutFile '{dest}'"
        ], "Downloading Python 3.11...")
        if not ok or not os.path.exists(dest):
            return False
        self._log_line("Installing Python silently...")
        ok = self._run_cmd([dest, "/quiet", "InstallAllUsers=0",
            "PrependPath=1","Include_pip=1"], "Installing Python...")
        try: os.remove(dest)
        except: pass
        return shutil.which("python") is not None

    def _install_pip(self):
        return self._run_cmd(
            ["python","-m","pip","install","--upgrade","pip","--quiet"],
            "Upgrading pip...")

    def _install_ytdlp(self):
        return self._run_cmd(
            ["python","-m","pip","install","yt-dlp","--upgrade","--quiet"],
            "Installing yt-dlp...")

    def _install_ffmpeg(self):
        if shutil.which("ffmpeg"):
            self._log_line("ffmpeg already installed.")
            return True
        self._log_line("Trying winget install ffmpeg...")
        ok = self._run_cmd(
            ["winget","install","--id","Gyan.FFmpeg","-e","--silent"],
            "Installing ffmpeg via winget...")
        if ok and shutil.which("ffmpeg"):
            return True
        # Manual fallback download
        self._log_line("Downloading ffmpeg manually...")
        url  = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
        dest = os.path.join(tempfile.gettempdir(), "ffmpeg.zip")
        ffdir= os.path.join(os.path.expanduser("~"), "ffmpeg")
        self._run_cmd([
            "powershell","-Command",
            f"[Net.ServicePointManager]::SecurityProtocol='Tls12';"
            f"Invoke-WebRequest -Uri '{url}' -OutFile '{dest}'"
        ], "Downloading ffmpeg...")
        if os.path.exists(dest):
            self._run_cmd([
                "powershell","-Command",
                f"Expand-Archive -Path '{dest}' -DestinationPath '{ffdir}' -Force"
            ], "Extracting ffmpeg...")
            try: os.remove(dest)
            except: pass
            # Find bin folder and add to PATH
            for d in os.listdir(ffdir):
                binpath = os.path.join(ffdir, d, "bin")
                if os.path.isdir(binpath):
                    try:
                        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Environment", 0, winreg.KEY_ALL_ACCESS)
                        old, _ = winreg.QueryValueEx(key, "PATH")
                        if binpath not in old:
                            winreg.SetValueEx(key, "PATH", 0, winreg.REG_EXPAND_SZ,
                                old + ";" + binpath)
                        winreg.CloseKey(key)
                        self._log_line(f"Added ffmpeg to PATH: {binpath}")
                    except Exception as e:
                        self._log_line(f"[WARN] Could not set PATH: {e}")
                    break
        # ffmpeg optional — don't fail install
        return True

    def _copy_files(self):
        os.makedirs(INSTALL_DIR, exist_ok=True)
        files = ["UKUns_Downloader.py", "icon.ico", "LICENSE.md", "README.md", "uninstall.bat"]
        for fn in files:
            src = os.path.join(SCRIPT_DIR, fn)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(INSTALL_DIR, fn))
                self._log_line(f"Copied {fn}")
        # Copy uninstaller gui
        uninst_src = os.path.join(SCRIPT_DIR, "uninstaller_gui.py")
        if os.path.exists(uninst_src):
            shutil.copy2(uninst_src, os.path.join(INSTALL_DIR, "uninstaller_gui.py"))
        return True

    def _create_shortcuts(self):
        py_w = shutil.which("pythonw") or "pythonw.exe"
        app  = os.path.join(INSTALL_DIR, "UKUns_Downloader.py")
        ico  = os.path.join(INSTALL_DIR, "icon.ico")
        desk = os.path.join(os.path.expanduser("~"), "Desktop",
                            "UKUns Downloader.lnk")
        start= os.path.join(os.environ.get("APPDATA",""),
                "Microsoft","Windows","Start Menu","Programs",
                "UKUns Downloader.lnk")
        for sc_path in [desk, start]:
            ps = (
                f"$ws=New-Object -ComObject WScript.Shell;"
                f"$sc=$ws.CreateShortcut('{sc_path}');"
                f"$sc.TargetPath='{py_w}';"
                f"$sc.Arguments='\"{app}\"';"
                f"$sc.WorkingDirectory='{INSTALL_DIR}';"
                f"$sc.IconLocation='{ico},0';"
                f"$sc.Description='UKUns Downloader';"
                f"$sc.Save()"
            )
            self._run_cmd(["powershell","-Command", ps],
                f"Creating shortcut: {os.path.basename(sc_path)}")
        # Refresh icon cache
        self._run_cmd(["ie4uinit.exe","-show"], "Refreshing icon cache...")
        return True

    def _register_uninstaller(self):
        """Register in Add/Remove Programs — uses uninstall.bat via cmd."""
        uninst_bat  = os.path.join(INSTALL_DIR, "uninstall.bat")
        # Windows Add/Remove Programs needs a direct executable command.
        # cmd /c is the standard way to call a .bat from registry.
        uninst_cmd  = f'cmd /c ""{uninst_bat}" --silent"'
        ico         = os.path.join(INSTALL_DIR, "icon.ico")
        reg_key     = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\UKUnsDownloader"
        try:
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, reg_key)
            winreg.SetValueEx(key, "DisplayName",        0, winreg.REG_SZ, "UKUns Downloader")
            winreg.SetValueEx(key, "DisplayVersion",     0, winreg.REG_SZ, "1.0.0")
            winreg.SetValueEx(key, "Publisher",          0, winreg.REG_SZ, "Stoice__Shimanto")
            winreg.SetValueEx(key, "UninstallString",    0, winreg.REG_SZ, uninst_cmd)
            winreg.SetValueEx(key, "QuietUninstallString",0,winreg.REG_SZ, uninst_cmd)
            winreg.SetValueEx(key, "DisplayIcon",        0, winreg.REG_SZ, ico)
            winreg.SetValueEx(key, "InstallLocation",    0, winreg.REG_SZ, INSTALL_DIR)
            winreg.SetValueEx(key, "NoModify",           0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "NoRepair",           0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
            self._log_line("Registered in Add/Remove Programs.")
        except Exception as e:
            self._log_line(f"[WARN] Registry: {e}")
        return True

if __name__ == "__main__":
    app = InstallerApp()
    app.mainloop()
