import tkinter as tk
from tkinter import messagebox
from scipy.optimize import least_squares
import math, cmath
import numpy as np
from PIL import Image, ImageTk

class simulator(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.name = "3 Phase Impedance Simulator"

        # frame for phase selection
        self.phase_toggle_frame = tk.Frame(self)
        self.phase_toggle_frame.pack(side="top", padx=10, pady=10)

        # Load background image
        self.img = Image.open("Internship/3_phase_calc/50kA.png").resize([300,500])

        # main frame
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(side="top", padx=10, pady=10)

        # 50kA frame
        self.RL50kA_frame = tk.Frame(self.main_frame)
        self.RL50kA_frame.pack(side="top", padx=10, pady=10)

        self.bg = ImageTk.PhotoImage(self.img)

        self.canvas = tk.Canvas(self.RL50kA_frame, width=self.bg.width(), height=self.bg.height())
        self.canvas.pack()
        self.canvas.create_image(0, 0, image=self.bg, anchor="nw")

        # States for sliders
        self.slider_states = {"R": False, "W": False, "B": False, "N": False}

        # Example: overlay a red rectangle as a slider
        self.sliders = {}
        self.sliders["R"] = self.canvas.create_rectangle(
            100, 200, 200, 220, fill="grey", tags="sliderR"
        )
        self.canvas.tag_bind("sliderR", "<Button-1>", lambda e: self.toggle_slider("R"))

    def toggle_slider(self, phase):
        self.slider_states[phase] = not self.slider_states[phase]
        color = "red" if self.slider_states[phase] else "grey"
        self.canvas.itemconfig(self.sliders[phase], fill=color)