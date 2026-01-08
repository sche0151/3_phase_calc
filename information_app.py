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

        self.infotext = "Author: Shang Chen\nPhone: 0404 605 578\nEmail: shangchen.inbox@gmail.com"

        self.info_frame = tk.LabelFrame(self, text="Information")
        self.info_frame.pack(
            side="top",
            pady=20
        )
        self.info_frame.rowconfigure((0, 1), weight=1)
        self.info_frame.columnconfigure(0, weight=1)

        self.infotextbox = tk.Text(self.info_frame, wrap="word", width=40, height=6, borderwidth=0)
        self.infotextbox.insert("1.0", self.infotext)
        self.infotextbox.config(state=tk.DISABLED)
        self.infotextbox.pack(
            padx=10,
            pady=10
        )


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