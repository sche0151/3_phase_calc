import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from scipy.optimize import least_squares
import math, cmath
import numpy as np
from simulator_app import simulator

class informer(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.name = "Info Page"
        self.controller = controller

        try:
            self.sim_app = self.controller.frames[simulator]
        except:
            print("Starting in testing mode")

        self.info_frame = tk.Frame(self)
        self.info_frame.pack(
            side="top",
            ipadx=20,
            ipady=20
        )
        self.info_frame.rowconfigure((0, 1), weight=1)
        self.info_frame.columnconfigure(0, weight=1)



# ------------------------
# Run Locally (for testing this file directly)
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Refactored Simulator")
    temp = tk.Tk()
    app = informer(root, temp)
    app.pack(fill="both", expand=True)
    root.mainloop()