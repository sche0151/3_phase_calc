import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from scipy.optimize import least_squares
import math, cmath
import numpy as np
from simulator_app import simulator

class browser(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.name = "Config. Browser"
        self.controller = controller

        self.sim_app = self.controller.frames[simulator]

    def save_config(self):
        output = [
            self.sim_app.entries,
            self.sim_app.radio_vars,
            self.sim_app.enabled
        ]



        with open()