import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from scipy.optimize import least_squares
import math, cmath
import numpy as np
from simulator_app import simulator

class calibrator(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.name = "Calibration Page"
        self.controller = controller

        try:
            self.sim_app = self.controller.frames[simulator]
        except:
            print("Starting in testing mode")

        self.button_frame = tk.Frame(self)
        self.button_frame.pack(
            side="top",
            ipadx=20,
            ipady=20
        )
        self.button_frame.rowconfigure((0, 1), weight=1)
        self.button_frame.columnconfigure(0, weight=1)

        # ------------
        #   Buttons
        # ------------
        self.save_button = tk.Button(
            self.button_frame,
            text="Save Component Values",
            width=20
        )
        self.save_button.grid(
            row=0,
            column=0,
        )

        self.load_button = tk.Button(
            self.button_frame,
            text="Load Component Values",
            width=20
        )
        self.load_button.grid(
            row=1,
            column=0,
        )

    def save_config(self):
        output = [
            self.sim_app.entries,
            self.sim_app.radio_vars,
            self.sim_app.enabled
        ]

# ------------------------
# Run Locally (for testing this file directly)
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Refactored Simulator")
    temp = tk.Tk()
    app = calibrator(root, temp)
    app.pack(fill="both", expand=True)
    root.mainloop()