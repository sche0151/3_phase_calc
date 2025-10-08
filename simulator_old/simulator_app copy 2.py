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

        # State tracking
        self.slider_states = {}
        self.sliders = {}
        self.active_phase = None  # "R", "W", "B"

        # Slider positions (x1,y1,x2,y2) → you’ll adjust these to match your diagram
        slider_positions = {
            "R1": (100, 200, 200, 220),
            "R2": (100, 250, 200, 270),
            "R3": (100, 300, 200, 320),
            "R4": (100, 350, 200, 370),
            "W1": (100, 200, 200, 220),
            "W2": (100, 250, 200, 270),
            "W3": (100, 300, 200, 320),
            "W4": (100, 350, 200, 370),
            "B1": (100, 200, 200, 220),
            "B2": (100, 250, 200, 270),
            "B3": (100, 300, 200, 320),
            "B4": (100, 350, 200, 370),
        }

        # Create sliders
        for name, pos in slider_positions.items():
            self.slider_states[name] = False
            self.sliders[name] = self.canvas.create_rectangle(
                *pos, fill="grey", tags=name
            )
            self.canvas.tag_bind(name, "<Button-1>", lambda e, n=name: self.toggle_slider(n))

        # Buttons for phase selection
        button_frame = tk.Frame(self.main_frame)
        button_frame.pack(pady=10)
        tk.Button(button_frame, text="Show Red", command=lambda: self.set_active_phase("R")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Show White", command=lambda: self.set_active_phase("W")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Show Blue", command=lambda: self.set_active_phase("B")).pack(side="left", padx=5)

    def toggle_slider(self, name):
        self.slider_states[name] = not self.slider_states[name]
        self.update_slider_colors()

    def set_active_phase(self, phase):
        self.active_phase = phase
        self.update_slider_colors()

    def update_slider_colors(self):
        for name, slider in self.sliders.items():
            phase = name[0]  # "R", "W", or "B"
            active = self.slider_states[name]

            # Bright colors for ON state, dull colors for OFF
            if phase == "R":
                color_on, color_off, faded = "red", "grey", "pink"
            elif phase == "W":
                color_on, color_off, faded = "white", "grey", "lightgrey"
            else:
                color_on, color_off, faded = "blue", "grey", "lightblue"

            # Decide actual color
            if self.active_phase and phase != self.active_phase:
                # Not the selected phase → translucent
                fill = faded
            else:
                # Selected phase or no filter
                fill = color_on if active else color_off
                self.tkraise

            self.canvas.itemconfig(slider, fill=fill)