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
        self.bg = ImageTk.PhotoImage(self.img)

        # main frame
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(side="top", padx=10, pady=10)

        # 50kA frame
        self.RL50kA_frame = tk.Frame(self.main_frame)
        self.RL50kA_frame.pack(side="top", padx=10, pady=10, expand=True)

        self.bg_label = tk.Label(self.RL50kA_frame, image=self.bg)
        self.bg_label.pack()

        # Frames for each phase
        self.frames = {}
        for phase in ("R", "W", "B"):
            frame = tk.Frame(self.bg_label, bg="", highlightthickness=0)
            frame.place(x=0, y=0, relwidth=1, relheight=1)
            self.frames[phase] = frame

        # Example: sliders for Red phase
        self.sliders = {}
        positions = [(100, 200, 200, 220),
                     (100, 250, 200, 270),
                     (100, 300, 200, 320),
                     (100, 350, 200, 370)]

        for i, pos in enumerate(positions, start=1):
            name = f"R{i}"
            self.sliders[name] = tk.Canvas(self.frames["R"], width=pos[2]-pos[0], height=pos[3]-pos[1], bg="grey", highlightthickness=0)
            self.sliders[name].place(x=pos[0], y=pos[1])
            self.sliders[name].bind("<Button-1>", lambda e, n=name: self.toggle_slider(n))

        # Add White + Blue frames in same way (copy logic with color change)
        for i, pos in enumerate(positions, start=1):
            name = f"W{i}"
            self.sliders[name] = tk.Canvas(self.frames["W"], width=pos[2]-pos[0], height=pos[3]-pos[1], bg="grey", highlightthickness=0)
            self.sliders[name].place(x=pos[0], y=pos[1])
            self.sliders[name].bind("<Button-1>", lambda e, n=name: self.toggle_slider(n))

        for i, pos in enumerate(positions, start=1):
            name = f"B{i}"
            self.sliders[name] = tk.Canvas(self.frames["B"], width=pos[2]-pos[0], height=pos[3]-pos[1], bg="grey", highlightthickness=0)
            self.sliders[name].place(x=pos[0], y=pos[1])
            self.sliders[name].bind("<Button-1>", lambda e, n=name: self.toggle_slider(n))

        # Control buttons
        button_frame = tk.Frame(self.main_frame)
        button_frame.pack(pady=10)
        tk.Button(button_frame, text="Show Red", command=lambda: self.show_phase("R")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Show White", command=lambda: self.show_phase("W")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Show Blue", command=lambda: self.show_phase("B")).pack(side="left", padx=5)

        # Start with Red visible
        self.show_phase("R")

    def toggle_slider(self, name):
        widget = self.sliders[name]
        current = widget.cget("bg")
        widget.config(bg="red" if current == "grey" else "grey")

    def show_phase(self, phase):
        self.frames[phase].tkraise()
