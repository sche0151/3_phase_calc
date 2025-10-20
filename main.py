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

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HP Lab Toolbox")
        self.configure(bg="lightgray")
        self.resizable(False, False)

        self.tk_setPalette(background="lightgray",
            foreground="black",
            activeBackground="#ececec",
            activeForeground="black",
            highlightBackground="lightgray",
            highlightColor="black",
            insertBackground="black",
            selectBackground="#c3c3c3",
            selectForeground="black")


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

        # --- Floating Impedance Display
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
        for F in (calculator, simulator, informer):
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
            text="Load Settings",
            command=lambda: self.load_file(),
            wraplength=60,
            height=2,
            width=10
        ).pack(side="left", padx=2)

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
            text="Update Constants",
            command=lambda: self.load_file(),
            wraplength=60,
            height=2,
            width=10
        ).pack(side="left", padx=2)
        # Show the Calculator screen first
        self.show_frame(calculator)

        self.protocol("WM_DELETE_WINDOW", self.destroy)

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

        output = [
            # self.extract_values(sim.sliders),
            self.extract_values(sim.entries),
            self.extract_values(sim.radio_vars),
            self.extract_values(sim.enabled)
        ]

        with open(file_path, "w") as f:
            json.dump(output, f, indent=4)
    
    def load_file(self):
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
            self.restore_values(sim.material_vals, loaded_vals)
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
        return result

    def restore_values(self, d, data):
        for key, val in data.items():
            if key in d:
                if isinstance(val, dict) and isinstance(d[key], dict):
                    self.restore_values(d[key], val)
                elif hasattr(d[key], "set"):
                    d[key].set(val)

    def refresh_all_graphics(self):
        sim = self.frames[simulator]
        for i, phase in enumerate(("R", "W", "B")):
            for name in sim.sliders["RL50kA"][f"{phase}"]:
                sim.components["RL50kA"].controller_update_slider_from_entry("RL50kA", phase, name)
                sim.components["RL50kA"].controller_select_combo("RL50kA", phase)
            
            for name in sim.sliders["RLTower"][f"{phase}"]:
                sim.components["RLTower"].controller_update_slider_from_entry("RLTower", phase, name)
            
            for name in sim.sliders["RL76MC"][f"{phase}"]:
                sim.components["RL76MC"].controller_update_slider_from_entry("RL76MC", phase, name)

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

        win.impedance_frame = tk.Frame(win)
        win.impedance_frame.pack(side="top", ipadx=20, ipady=20)
        win.impedance_frame.grid_rowconfigure((0,1,2), weight=1)
        win.impedance_frame.grid_columnconfigure((0,1,2), weight=1)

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


if __name__ == "__main__":
    app = App()
    app.mainloop()