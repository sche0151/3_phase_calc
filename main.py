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

        # --- Top Menu Bar ---
        self.top_frame = tk.Frame(self, bg="white", pady=5)
        self.top_frame.pack(fill="x")

        logo = tk.Label(self.top_frame, text="⚡", font=("Arial", 18))
        logo.pack(side="left", padx=10)

        self.screen_title = tk.Label(self.top_frame, font=("Arial", 18, "bold"), bg="white")
        self.screen_title.pack(side="right", padx=15)

        # Container to hold all frames
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}           # store references to frames
        self.frames_buttons = {}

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
                height=1
            )
            btn.pack(side="left", padx=(0, 10))
            self.frames_buttons[frame.name] = btn
        
        # save & load buttons
        tk.Button(
            self.top_frame,
            text="Load Settings",
            command=lambda: self.load_file(),
            height=1,
            width=10
        ).pack(side="left", padx=(0,10))

        tk.Button(
            self.top_frame,
            text="Save Settings",
            command=lambda: self.save_file(),
            height=1,
            width=10
        ).pack(side="left", padx=(0,10))

        tk.Button(
            self.top_frame,
            text="Update Constants",
            command=lambda: self.load_file(),
            height=1,
            width=10
        ).pack(side="left", padx=(0,10))
        # Show the Calculator screen first
        self.show_frame(calculator)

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
                    


if __name__ == "__main__":
    app = App()
    app.mainloop()