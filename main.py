import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
from calculator_app import calculator
from simulator_app import simulator
from calibration_app import calibrator
from information_app import informer
import json
import pandas as pd
import openpyxl
import os, tempfile, shutil
from pathlib import Path
import math

DEFAULTS = {
            "constant_dir": "/",
            "save_dir": "/",
            "load_dir": "/",
            "import_dir": "/data",
            "export_dir": "/data"
        }

def get_config_path():
    cfg_dir = Path("data")
    cfg_dir.mkdir(parents=True, exist_ok=True)
    return cfg_dir / "settings.json"

def load_settings() -> dict:
    path = get_config_path()
    if not path.exists():
        with open(path, "w") as f:
            json.dump(DEFAULTS, f, indent=4)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # shallow merge defaults (keeps new keys)
        merged = DEFAULTS | data
        return merged
    except Exception:
        # if corrupt, fall back to defaults
        return DEFAULTS.copy()

def atomic_write_json(path: Path, data: dict):
    tmp = Path(tempfile.mkstemp(prefix=path.name, dir=str(path.parent))[1])
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        shutil.move(str(tmp), str(path))  # atomic on same filesystem
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)

def validate_constants(data: dict) -> tuple[bool, str]:
    try:
        # Basic required groups (adapt to your needs)
        for k in ["RL50kA", "RL20kA", "RL8kA", "RLRedInduct", "RBank", "RL78MC", "RLTower", "RLWheel"]:
            if k not in data:
                return False, f"Missing top-level key: {k}"

        # RL50kA: materials with float R/X
        for material, vals in data["RL50kA"].items():
            for key in ("R", "X"):
                if key not in vals or not isinstance(vals[key], (int, float)):
                    return False, f"RL50kA.{material}.{key} must be a number"

        # RL20kA: R/W/B each with arrays of same length
        for phase in ("R", "W", "B"):
            grp = data["RL20kA"][phase]
            for required in ("turns", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RL20kA.{phase}.{required} must be a list"
            n = len(grp["turns"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RL20kA.{phase} lists must be equal length"
            # numbers only
            for arrname in ("turns", "R", "X"):
                if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in grp[arrname]):
                    return False, f"RL20kA.{phase}.{arrname} must be finite numbers"

        # check RL8kA
        for phase in ("R", "W", "B"):
            grp = data["RL8kA"][phase]
            for required in ("turns", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RL8kA.{phase}.{required} must be a list"
            n = len(grp["turns"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RL8kA.{phase} lists must be equal length"
            
        # check Red inductance
        for phase in ("R", "W", "B"):
            grp = data["RLRedInduct"][phase]
            for required in ("taps", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RLRedInduct.{phase}.{required} must be a list"
            n = len(grp["taps"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RLRedInduct.{phase} lists must be equal length"
            
        # check Resistor Bank
        for phase in ("R", "W", "B"):
            grp = data["RBank"][phase]
            for required in ("switch", "R", "G"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RBank.{phase}.{required} must be a list"
            n = len(grp["switch"])
            if len(grp["R"]) != n or len(grp["G"]) != n:
                return False, f"RBank.{phase} lists must be equal length"
            
        # check RL78MC
        for phase in ("R", "W", "B"):
            for required in ("copper", "monel78"):
                for key in ("R", "X"):
                    grp = data["RL78MC"][phase][required]
                    if key not in grp or not isinstance(grp[key], (int, float)):
                        return False, f"RL78MC.{phase}{required}.{key} must be a number"
                        
        # check RLTower
        for phase in ("R", "W", "B"):
            for key in ("R", "X"):
                grp = data["RLTower"][phase]
                if key not in grp or not isinstance(grp[key], (int, float)):
                    return False, f"RL50kA.{phase}{required}.{key} must be a number"
                
        # check Wheel
        for phase in ("R", "W", "B"):
            grp = data["RLWheel"][phase]
            for required in ("turns", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RLWheel.{phase}.{required} must be a list"
            n = len(grp["turns"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RLWheel.{phase} lists must be equal length"

        # Example: ensure numbers elsewhere are finite if present
        def _walk(o):
            if isinstance(o, dict):
                for v in o.values(): _walk(v)
            elif isinstance(o, list):
                for v in o: _walk(v)
            elif isinstance(o, (int, float)):
                if not math.isfinite(o): raise ValueError("Non-finite number found")
        _walk(data)

        return True, "OK"
    except Exception as e:
        return False, f"Validation error: {e}"

def center_on_screen(win, w, h, xd=0, yd=0):
    win.update_idletasks()  # ensure correct reqsize on some platforms
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x  = (sw - w) // 2
    y  = (sh - h) // 3     # a bit above exact center feels nicer
    win.geometry(f"{w}x{h}+{x+xd}+{y+yd}")

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HP Lab Toolbox")
        self.configure(bg="lightgray")
        self.resizable(False, False)

        # Base palette for classic Tk widgets
        self.tk_setPalette(
            background="lightgray",
            foreground="black",
            activeBackground="#ececec",
            activeForeground="black",
            highlightBackground="lightgray",
            highlightColor="black",
            insertBackground="black",
            selectBackground="#c3c3c3",
            selectForeground="black"
        )

        # Classic tk.Entry defaults:
        self.option_add('*Entry.background', 'white')             # enabled entries
        self.option_add('*Entry.foreground', 'black')
        self.option_add('*Entry.insertBackground', 'black')

        # State-specific backgrounds (supported in many Tk 8.6+ builds)
        self.option_add('*Entry.readonlyBackground', 'lightgray') # readonly entries
        self.option_add('*Entry.disabledBackground', 'lightgray') # disabled entries
        self.option_add('*Entry.disabledForeground', '#444444')

        # --- Storing references to useful variable things you know ---
        self.frames = {}
        self.frames_buttons = {}
        self.total_Z = {
            "R": {
                "resistance": tk.DoubleVar(),
                "reactance": tk.DoubleVar()
            },
            "W": {
                "resistance": tk.DoubleVar(),
                "reactance": tk.DoubleVar()
            },
            "B": {
                "resistance": tk.DoubleVar(),
                "reactance": tk.DoubleVar()
            }
        }
        self.target_entries = {}
        self.difference_entries = {}
        self.default_constants = {
            "RL50kA": {
                "copper": {
                    "R": 0.015,
                    "X": 0.5
                },
                "monel38": {
                    "R": 0.87,
                    "X": 0.26
                },
                "monel52": {
                    "R": 0.48,
                    "X": 0.38
                }
            },
            "RL20kA": {
                "R": {
                    "turns": [0, 0.75, 1.75, 2.75, 3.75, 4.75, 5.75, 6.75, 7.75, 8.75, 9.75, 10.75, 11.75, 12.75],
                    "R":     [0, 0.1275, 0.2975, 0.4675, 0.6375, 0.8075, 0.9775, 1.1475, 1.3175, 1.4875, 1.6575, 1.8275, 1.9975, 2.1675],
                    "X":     [0, 0.79,   1.51,   2.82,   4.47,   6.35,   8.36,   10.51,  12.72,  14.92,  17.31,  19.70,  22.21,  24.72],
                },
                "W": {
                    "turns": [0, 0.75, 1.75, 2.75, 3.75, 4.75, 5.75, 6.75, 7.75, 8.75, 9.75, 10.75, 11.75, 12.75],
                    "R":     [0, 0.1275, 0.2975, 0.4675, 0.6375, 0.8075, 0.9775, 1.1475, 1.3175, 1.4875, 1.6575, 1.8275, 1.9975, 2.1675],
                    "X":     [0, 0.94,   1.91,   3.28,   4.96,   6.83,   8.70,   10.71,  12.95,  15.26,  17.62,  20.12,  22.62,  25.13],
                },
                "B": {
                    "turns": [0, 0.75, 1.75, 2.75, 3.75, 4.75, 5.75, 6.75, 7.75, 8.75, 9.75, 10.75, 11.75, 12.75],
                    "R":     [0, 0.1275, 0.2975, 0.4675, 0.6375, 0.8075, 0.9775, 1.1475, 1.3175, 1.4875, 1.6575, 1.8275, 1.9975, 2.1675],
                    "X":     [0, 0.94,   1.91,   3.28,   4.96,   6.83,   8.70,   10.71,  12.95,  15.26,  17.62,  20.12,  22.62,  25.13],
                },
            },
            "RL8kA": {
                "R": {
                    "turns": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47],
                    "R":     [0.000, 0.485, 0.970, 1.455, 1.940, 2.425, 2.910, 3.395, 3.880, 4.365, 4.850, 5.335, 5.820, 6.305, 6.790, 7.275, 7.760, 8.245, 8.730, 9.215, 9.700, 10.185, 10.670, 11.155, 11.640, 12.125, 12.610, 13.095, 13.580, 14.065, 14.550, 15.035, 15.520, 16.005, 16.490, 16.975, 17.460, 17.945, 18.430, 18.915, 19.400, 19.885, 20.370, 20.855, 21.340, 21.825, 22.310, 22.795],
                    "X":     [0, 0.75, 2.21, 4.12, 6.70, 9.57, 13.01, 16.60, 20.68, 24.76, 29.44, 33.04, 37.67, 42.55, 47.73, 53.10, 58.60, 64.21, 69.92, 75.64, 81.38, 87.25, 93.25, 99.34, 105.49, 111.94, 116.10, 122.30, 129.04, 136.30, 143.60, 150.91, 158.22, 165.39, 172.56, 179.94, 187.31, 193.91, 201.11, 201.11, 201.11, 201.11, 201.11, 201.11, 201.11, 201.11, 201.11, 201.11],
                },
                "W": {
                    "turns": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49],
                    "R":     [0.00, 0.49, 0.97, 1.46, 1.94, 2.43, 2.91, 3.40, 3.88, 4.37, 4.85, 5.34, 5.82, 6.31, 6.79, 7.28, 7.76, 8.25, 8.73, 9.22, 9.70, 10.19, 10.67, 11.16, 11.64, 12.13, 12.61, 13.10, 13.58, 14.07, 14.55, 15.04, 15.52, 16.01, 16.49, 16.98, 17.46, 17.95, 18.43, 18.92, 19.40, 19.89, 20.37, 20.86, 21.34, 21.83, 22.31, 22.80, 23.28, 23.77],
                    "X":     [0.00, 0.76, 2.01, 3.71, 5.80, 8.40, 11.48, 14.76, 18.42, 22.33, 26.84, 31.40, 36.08, 40.80, 45.92, 51.40, 56.91, 62.45, 68.05, 73.85, 79.86, 86.10, 92.44, 98.59, 106.17, 112.32, 112.32, 124.61, 131.43, 137.91, 144.39, 151.44, 158.48, 165.13, 171.77, 176.88, 185.99, 193.00, 200.00, 207.16, 214.32, 221.47, 228.61, 235.64, 242.67, 249.54, 256.40, 262.48, 262.48, 262.48],
                },
                "B": {
                    "turns": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47],
                    "R":     [0.00, 0.49, 0.99, 1.48, 1.97, 2.47, 2.96, 3.45, 3.94, 4.44, 4.93, 5.42, 5.92, 6.41, 6.90, 7.40, 7.89, 8.38, 8.87, 9.37, 9.86, 10.35, 10.85, 11.34, 11.83, 12.33, 12.82, 13.31, 13.80, 14.30, 14.79, 15.28, 15.76, 16.27, 16.76, 17.26, 17.75, 18.24, 18.73, 19.23, 19.72, 20.21, 20.71, 21.20, 21.69, 22.19, 22.68, 23.17],
                    "X":     [0.00, 0.88, 2.17, 4.11, 6.25, 9.02, 12.02, 15.59, 19.28, 23.20, 27.52, 32.10, 36.76, 41.70, 46.82, 52.10, 57.50, 63.03, 68.62, 74.50, 80.58, 86.70, 92.95, 99.40, 105.15, 111.60, 118.14, 124.94, 131.76, 138.60, 145.48, 152.40, 159.32, 166.21, 173.09, 180.20, 187.30, 194.22, 194.22, 208.75, 215.82, 222.38, 228.93, 236.19, 243.44, 250.07, 256.70, 263.37],
                },
            },
            "RLRedInduct": {
                "R": {
                    "R": [0, 0.028089888, 0.046067416, 0.064044944, 0.1],
                    "X": [0, 88.20224719, 144.6516854, 201.1011236, 314],
                    "taps": [0, 25, 41, 57, 89]
                },
                "W": {
                    "R": [0, 0.028089888, 0.046067416, 0.064044944, 0.071910112, 0.1],
                    "X": [0, 88.20224719, 144.6516854, 201.1011236, 225.7977528, 314],
                    "taps": [0, 25, 41, 57, 64, 89]
                },
                "B": {
                    "R": [0, 0.028089888, 0.046067416, 0.064044944, 0.1],
                    "X": [0, 88.20224719, 144.6516854, 201.1011236, 314],
                    "taps": [0, 25, 41, 57, 89]
                },
            },
            "RBank": {
                "R": {
                    "switch": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
                    "R": [10.903, 6.726, 3.245, 1.62, 0.974, 0.5066, 0.236, 0.115, 0.0521, 0.0308, 0.0165],
                    "G": [0.09172, 0.14868, 0.30817, 0.61728, 1.02669, 1.97394, 4.23729, 8.69565, 19.1939, 32.4675, 60.6061]
                },
                "W": {
                    "switch": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
                    "R": [7.72, 4.827, 2.858, 1.504, 0.949, 0.487, 0.232, 0.112, 0.0552, 0.0284, 0.0141, 0.0141, 0.0141, 0.0141, 0.0141],
                    "G": [0.12953, 0.20717, 0.3499, 0.66489, 1.05374, 2.05339, 4.31034, 8.92857, 18.1159, 35.2113, 70.922, 70.922, 70.922, 70.922, 70.922]
                },
                "B": {
                    "switch": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
                    "R": [7.72, 4.827, 3.04, 1.56, 0.974, 0.506, 0.232, 0.119, 0.055, 0.03, 0.0142, 0.0141, 0.0141, 0.0141, 0.0141],
                    "G": [0.12953, 0.20717, 0.32895, 0.64103, 1.02669, 1.97628, 4.31034, 8.40336, 18.1818, 33.3333, 70.4225, 70.922, 70.922, 70.922, 70.922]
                },
            },
            "RL78MC": {
                "R": {
                    "copper": {
                        "R": 0,
                        "X": 0
                    },
                    "monel78": {
                        "R": 0.135,
                        "X": 0
                    }
                },
                "W": {
                    "copper": {
                        "R": 0,
                        "X": 0
                    },
                    "monel78": {
                        "R": 0.135,
                        "X": 0
                    }
                },
                "B": {
                    "copper": {
                        "R": 0,
                        "X": 0
                    },
                    "monel78": {
                        "R": 0.135,
                        "X": 0
                    }
                }
            },
            "RLTower": {
                "R": {
                    "R": 0.0152,
                    "X": 0.2656
                },
                "W": {
                    "R": 0.0152,
                    "X": 0.220
                },
                "B": {
                    "R": 0.0152,
                    "X": 0.281
                }
            },
            "RLWheel": {
                "R": {
                    "turns": [0, 1, 2, 3],
                    "R":     [0, 0.045, 0.091, 0.134],
                    "X":     [0, 0.134, 0.519, 1.140],
                },
                "W": {
                    "turns": [0, 1, 2, 3],
                    "R":     [0, 0.045, 0.091, 0.134],
                    "X":     [0, 0.134, 0.519, 1.140],
                },
                "B": {
                    "turns": [0, 1, 2, 3],
                    "R":     [0, 0.045, 0.091, 0.134],
                    "X":     [0, 0.134, 0.519, 1.140],
                }
            }
        }
        self.constants = {}

        # --- try to load default values ---
        self.settings = load_settings()
        try:
            with open(self.settings["constant_dir"], "r", encoding="utf-8") as f:
                candidate = json.load(f)
            ok, msg = validate_constants(candidate)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            self.constants = candidate
        except:
            self.constants = self.default_constants

        # --- Floating Impedance Display ---
        self.impedance_window = self.open_secondary_window()

        # --- Top Menu Bar ---
        self.top_frame = tk.Frame(self, bg="lightgray", relief="raised", bd=2, pady=5)
        self.top_frame.pack(fill="x")

        logo = tk.Label(self.top_frame, text="⚡", font=("Arial", 18))
        logo.pack(side="left", padx=10)

        self.screen_title = tk.Label(self.top_frame, font=("Arial", 18, "bold"), bg="lightgray")
        self.screen_title.pack(side="right", padx=15)

        # Container to hold all frames
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Initialize all screens
        for F in (calculator, simulator, calibrator, informer):
            frame = F(container, controller=self)
            self.frames[F] = frame
            # Grid once so Tk remembers row/col/sticky, then hide it.
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_remove()

            # Navigation button
            btn = tk.Button(
                self.top_frame,
                text=frame.name,
                command=lambda n=F: self.show_frame(n),
                wraplength=70,
                height=2,
                width=10
            )
            btn.pack(side="left", padx=2)
            self.frames_buttons[frame.name] = btn
        
        # Save & load buttons
        tk.Button(
            self.top_frame,
            text="Save Settings",
            command=lambda: self.save_file(),
            wraplength=60,
            height=2,
            width=10
        ).pack(side="left", padx=2)

        tk.Button(
            self.top_frame,
            text="Load Settings",
            command=lambda: self.load_file(),
            wraplength=60,
            height=2,
            width=10
        ).pack(side="left", padx=2)

        # Show the Calculator screen first
        self.show_frame(calculator)

        self.protocol("WM_DELETE_WINDOW", self.destroy)

        center_on_screen(
            self,
            self.winfo_width(),
            self.winfo_height(),
            xd=-420,
            yd=0
        )

        center_on_screen(
            self.impedance_window,
            self.impedance_window.winfo_reqwidth(),
            self.impedance_window.winfo_reqheight(),
            xd=420,
            yd=0
        )

# ------------------------
# Functions
# ------------------------
    def show_frame(self, screen):
        # Hide everything so only the active page contributes to requested size
        for f in self.frames.values():
            f.grid_remove()

        frame = self.frames[screen]
        # Show selected (restores previous grid options because we used grid_remove)
        frame.grid()
        frame.tkraise()
        self.screen_title.config(text=f"{frame.name}")

        # Resize the actual toplevel window, not the frame:
        toplevel = self.winfo_toplevel()
        toplevel.update_idletasks()
        toplevel.geometry("")  # shrink/expand to fit visible page

        # Update nav button appearance
        for n, btn in self.frames_buttons.items():
            if n == frame.name:
                btn.config(relief="sunken", state="disabled")
            else:
                btn.config(relief="raised", state="normal")
        
    def save_file(self):
        file_path = filedialog.asksaveasfilename(
            title="Save Configuration",
            defaultextension=".json",
            initialdir="./",
            filetypes=[("JSON files", "*.json")]
        )

        if not file_path:
            return
        
        sim = self.frames[simulator]
        calc = self.frames[calculator]

        output = [
            # self.extract_values(sim.sliders),
            self.extract_values(sim.entries),
            self.extract_values(sim.radio_vars),
            self.extract_values(sim.enabled),
            self.extract_values(calc.measured_entries)
        ]

        with open(file_path, "w") as f:
            json.dump(output, f, indent=4)

    def load_file(self):
        file_path = filedialog.askopenfilename(
            title="Load Configuration",
            defaultextension=".json",
            initialdir="./",
            filetypes=[("JSON files", "*.json")]
        )

        if not file_path:
            return
        
        sim = self.frames[simulator]
        calc = self.frames[calculator]

        try:
            with open(file_path, "r") as f:
                loaded = json.load(f)
            self.restore_values(sim.entries, loaded[0])
            self.restore_values(sim.radio_vars, loaded[1])
            self.restore_values(sim.enabled, loaded[2])
            self.restore_values(calc.measured_entries, loaded[3])
            self.refresh_all_graphics()
            messagebox.showinfo("Success", f"Loaded config from:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config:\n{e}")

    def load_constants(self):
        file_path = filedialog.askopenfilename(
            title="Load Configuration",
            defaultextension=".xlsx",
            initialdir="./",
            filetypes=[("Excel Spreadsheets", "*.xlsx")]
        )

        if not file_path:
            return
        
        sim = self.frames[simulator]

        try:
            loaded_vals = pd.read_excel(file_path)
            self.restore_values(self.material_vals, loaded_vals)
            self.refresh_all_graphics()
            messagebox.showinfo("Success", f"Loaded material values from:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load material values:\n{e}")

    def extract_values(self, d):
        result = {}
        for key, val in d.items():
            if isinstance(val, dict):
                result[key] = self.extract_values(val)  # recursion for nested dicts
            elif hasattr(val, "get"):
                result[key] = val.get()            # handles tk.StringVar, IntVar, etc.
            else:
                result[key] = val
        print(result)
        return result

    def restore_values(self, d, data):
        for key, val in data.items():
            if key in d:
                if isinstance(val, dict) and isinstance(d[key], dict):
                    self.restore_values(d[key], val)
                elif hasattr(d[key], "set"):
                    d[key].set(val)
                elif hasattr(d[key], "insert"):
                    d[key].delete(0, tk.END)
                    d[key].insert(0, val)

    def refresh_all_graphics(self):
        sim = self.frames[simulator]
        for i, phase in enumerate(("R", "W", "B")):
            for name in sim.sliders["RL50kA"][f"{phase}"]:
                sim.components["RL50kA"].controller_update_slider_from_entry("RL50kA", phase, name)
                sim.components["RL50kA"].controller_select_combo("RL50kA", phase)
            
            for name in sim.sliders["RLTower"][f"{phase}"]:
                sim.components["RLTower"].controller_update_slider_from_entry("RLTower", phase, name)
            
            for name in sim.sliders["RL78MC"][f"{phase}"]:
                sim.components["RL78MC"].controller_update_slider_from_entry("RL78MC", phase, name)

            sim.components["RL20kA"].update_value_from_scale(
                sim.entries["RL20kA"][phase]["scalepos"].get(),
                phase
            )

            sim.components["RL8kA"].update_value_from_scale(
                sim.entries["RL8kA"][phase]["scalepos"].get(),
                phase
            )

            sim.components["RLRedInduct"].update_value_from_scale(
                sim.entries["RLRedInduct"][phase]["scalepos"].get(),
                phase
            )

            sim.components["RLWheel"].update_value_from_scale(
                sim.entries["RLWheel"][phase]["scalepos"].get(),
                phase
            )

            sim.components["RBank"].calc_impedance(phase)

    def open_secondary_window(self):
        win = tk.Toplevel(self)
        win.title = "Impedance Values"
        win.transient(self)

        # “Disable” the Close button: ignore WM_DELETE_WINDOW
        win.protocol("WM_DELETE_WINDOW", self.destroy)

        # Disable maximize by removing resizing
        win.resizable(False, False)

        win.body_frame = tk.Frame(win)
        win.body_frame.grid_rowconfigure(0, weight=5)
        win.body_frame.grid_columnconfigure(0, weight=5)
        win.body_frame.pack(ipadx=5, ipady=5)

        win.impedance_frame = tk.Frame(win.body_frame)
        win.impedance_frame.grid(row=0, column=0, ipadx=10, ipady=10)
        win.impedance_frame.grid_rowconfigure((0,1,2), weight=1)
        win.impedance_frame.grid_columnconfigure((0,1,2), weight=1)

        win.check_frame = tk.LabelFrame(win.body_frame, text="Enable Components")
        win.check_frame.grid(row=0, column=1, rowspan=2, padx=5, pady=5)

        win.button_frame = tk.Frame(win.body_frame)
        win.button_frame.grid(row=1, column=0, pady=(0,20))

        tk.Button(
            win.button_frame, 
            text="Calculate Target",
            command=lambda: self.calculate_target(),
            width=16,
            height=2
        ).pack()

        # --- impedance values right now ---
        for i, phase in enumerate(("R", "W", "B")):
            phase_frame = tk.LabelFrame(win.impedance_frame, text=f"{phase} phase")
            phase_frame.grid(row=0, column=i, ipadx=5, ipady=1)
            phase_frame.grid_rowconfigure((0,1,2,3), weight=1)
            phase_frame.grid_columnconfigure((0,1,2,3), weight=1)

            tk.Label(phase_frame, text="R (mΩ)").grid(row=0, column=0)
            win.resistance_display = tk.Entry(
                phase_frame,
                textvariable=self.total_Z[f"{phase}"]["resistance"],
                width=8,
                state="readonly"
            )
            win.resistance_display.grid(row=0, column=1)

            tk.Label(phase_frame, text="    X (mΩ)").grid(row=0, column=2)
            win.reactance_display = tk.Entry(
                phase_frame,
                textvariable=self.total_Z[f"{phase}"]["reactance"],
                width=8,
                state="readonly"
            )
            win.reactance_display.grid(row=0, column=3)

        # --- difference in impedance values ---
        for i, phase in enumerate(("R", "W", "B")):
            self.difference_entries[f"{phase}"] = {}
            self.difference_entries[f"{phase}"]["R"] = tk.StringVar()
            self.difference_entries[f"{phase}"]["X"] = tk.StringVar()
        
            phase_frame = tk.LabelFrame(win.impedance_frame, text=f"{phase} phase diff")
            phase_frame.grid(row=1, column=i, ipadx=5, ipady=1)
            phase_frame.grid_rowconfigure((0,1,2,3), weight=1)
            phase_frame.grid_columnconfigure((0,1,2,3), weight=1)

            tk.Label(phase_frame, text="R (mΩ)").grid(row=0, column=0)
            win.resistance_display = tk.Entry(
                phase_frame,
                textvariable=self.difference_entries[f"{phase}"]["R"],
                width=8,
                state="readonly"
            )
            win.resistance_display.grid(row=0, column=1)

            tk.Label(phase_frame, text="    X (mΩ)").grid(row=0, column=2)
            win.reactance_display = tk.Entry(
                phase_frame,
                textvariable=self.difference_entries[f"{phase}"]["X"],
                width=8,
                state="readonly"
            )
            win.reactance_display.grid(row=0, column=3)

        # --- target impedance values ---
        for i, phase in enumerate(("R", "W", "B")):
            self.target_entries[f"{phase}"] = {}
            self.target_entries[f"{phase}"]["R"] = tk.StringVar()
            self.target_entries[f"{phase}"]["X"] = tk.StringVar()
        
            phase_frame = tk.LabelFrame(win.impedance_frame, text=f"{phase} phase target")
            phase_frame.grid(row=2, column=i, ipadx=5, ipady=1)
            phase_frame.grid_rowconfigure((0,1,2,3), weight=1)
            phase_frame.grid_columnconfigure((0,1,2,3), weight=1)

            tk.Label(phase_frame, text="R (mΩ)").grid(row=0, column=0)
            win.resistance_display = tk.Entry(
                phase_frame,
                textvariable=self.target_entries[f"{phase}"]["R"],
                width=8,
                state="readonly"
            )
            win.resistance_display.grid(row=0, column=1)

            tk.Label(phase_frame, text="    X (mΩ)").grid(row=0, column=2)
            win.reactance_display = tk.Entry(
                phase_frame,
                textvariable=self.target_entries[f"{phase}"]["X"],
                width=8,
                state="readonly"
            )
            win.reactance_display.grid(row=0, column=3)
        
        return win

    def calculate_target(self):
        # calculate target
        diff = self.frames[calculator].difference_entries
        try:
            for i, phase in enumerate(("R", "W", "B")):
                R_old = self.total_Z[f"{phase}"]["resistance"].get()
                R_diff = float(diff[0][f"{phase}"]["R"].get())
                R_new = R_old + R_diff
                self.target_entries[f"{phase}"]["R"].set(round(R_new, 4))

                X_old = self.total_Z[f"{phase}"]["reactance"].get()
                X_diff = float(diff[0][f"{phase}"]["X"].get())
                X_new = X_old + X_diff
                self.target_entries[f"{phase}"]["X"].set(round(X_new, 4))

                self.frames[simulator].update_difference(phase, R_old, X_old)
        except:
            messagebox.showerror("Error", "Please perform prerequisite calculations")

    def save_settings(self, settings: dict):
        path = get_config_path()
        with open(path, "w") as f:
            json.dump(settings, f, indent=4)

if __name__ == "__main__":
    app = App()
    app.mainloop()