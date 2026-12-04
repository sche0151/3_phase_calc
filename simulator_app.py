import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import sys
import os
import numpy as np
from dataclasses import dataclass
from typing import Sequence, Optional, List, Tuple

from calculator_app import calculator

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS  # type: ignore
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ------------------------
# Main Simulator (Controller + Page Manager)
# ------------------------
class simulator(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.name = "Impedance Simulator"
        self.controller = controller

        # Shared storage
        self.sliders = {}
        self.entries = {}
        self.output = {}
        self.frames = {}
        self.components = {}
        self.radio_vars = {}
        self.enabled = {}

        # Simulation constants
        self.copper = 0.015 + 0.5j
        self.monel38 = 0.87 + 0.26j
        self.monel52 = 0.48 + 0.38j

        self.linked_sliders = {
            "R1": "R2", "R2": "R1",
            "R3": "R4", "R4": "R3",
            "W1": "W2", "W2": "W1",
            "W3": "W4", "W4": "W3",
            "B1": "B2", "B2": "B1",
            "B3": "B4", "B4": "B3",
        }

        # ---- NAVIGATION BAR ----
        nav_frame = tk.Frame(self, bd=2, relief="raised")
        nav_frame.pack(side="top", fill="x", ipady=5)

        self.pages = {}
        self.page_buttons = {}

        # Add navigation buttons dynamically when adding pages
        self.nav_frame = nav_frame
        tk.Button(self.nav_frame, text=" ", relief="ridge", state="disabled").pack(side="left", padx=5)

        # Container for page frames
        self.page_container = tk.Frame(self)
        self.page_container.pack(fill="both", expand=True)

        # Register pages
        # self.add_page("Component Selection", SelectionFrame)
        self.add_page("78MC", RL78MCFrame)
        self.add_page("50kA", RL50kAFrame)
        # self.add_page("Inductor Cores", ComboFrame)
        self.add_page("20kA", RL20kAFrame)
        self.add_page("8kA", RL8kAFrame)
        self.add_page("Wheel", RLWheelFrame)
        self.add_page("Red Inductance", RLRedInductFrame)
        self.add_page("Tower", RLTowerFrame)
        self.add_page("Resistor Bank", RBankFrame)

        # Show first page
        self.show_page("78MC")

    def add_page(self, name, page_class):
        """Add a new simulation page and navigation button"""
        page = page_class(self.page_container, self)
        self.pages[name] = page
        page.grid(row=0, column=0, sticky="nsew", ipadx=2, ipady=2)
        page.grid_remove()  # Hide page initially so it doesn’t affect size

        # Navigation button
        btn = tk.Button(
            self.nav_frame,
            text=name,
            command=lambda n=name: self.show_page(n),
            width=10,
            height=2,
            wraplength=70
        )
        btn.pack(side="left", padx=2)
        self.page_buttons[name] = btn

    def show_page(self, name):
        """Show one page at a time and resize window accordingly"""
        # Hide all pages so only the visible one affects layout
        for p in self.pages.values():
            p.grid_remove()

        page = self.pages.get(name)
        if page:
            page.grid()       # Restore layout
            page.tkraise()    # Bring to front
            page.grid_columnconfigure(0, weight=1)
            page.grid_rowconfigure(0, weight=1)

            # 👇 Resize to fit visible content
            toplevel = self.winfo_toplevel()
            toplevel.update_idletasks()
            toplevel.geometry("")

        # Update nav button highlights
        for n, btn in self.page_buttons.items():
            if n == name:
                btn.config(relief="sunken", state="disabled")
            else:
                btn.config(relief="raised", state="normal")

    # ------------------------
    # Shared function
    # ------------------------
    def create_enable(self, comp):
        sel_page = self.controller.impedance_container
        self.enabled.setdefault(comp, {})
        enable_Var = tk.BooleanVar()
        enable_Var.set(True)
        self.enabled[comp] = enable_Var

        tk.Checkbutton(
            sel_page.check_frame,
            variable=enable_Var,
            text=f"{comp}",
            onvalue=True,
            offvalue=False,
            command=lambda: self.update_impedance_from_button()
        ).grid(row=sel_page.check_frame.grid_size()[1], column=0, sticky="w")

    def calc_total_impedance(self, phase):
        total_R = 0
        total_X = 0

        for i, comp in enumerate(self.output):
            if self.enabled[comp].get() == True:
                try:
                    total_R = total_R + float(self.output[comp][phase]["resistance"].get())
                except:
                    pass

                try:
                    total_X = total_X + float(self.output[comp][phase]["reactance"].get())
                except:
                    pass
        
            self.controller.total_Z[f"{phase}"]["resistance"].set(round(total_R, 4))
            self.controller.total_Z[f"{phase}"]["reactance"].set(round(total_X, 4))

            try:
                self.update_difference(phase, total_R, total_X)
            except:
                pass

    def update_difference(self, phase, total_R, total_X):
        R_diff = float(self.controller.target_entries[f"{phase}"]["R"].get()) - total_R
        X_diff = float(self.controller.target_entries[f"{phase}"]["X"].get()) - total_X

        self.controller.difference_entries[f"{phase}"]["R"].set(round(-R_diff, 4))
        self.controller.difference_entries[f"{phase}"]["X"].set(round(-X_diff, 4))

    def update_impedance_from_button(self):
        for phase in ("R", "W", "B"):
            self.calc_total_impedance(phase)

    # Utility conversions
    def get_positions(self, comp):
        out = {}
        for phase in ("R", "W", "B"):
            out[phase] = {}
            for name, slider in self.sliders.get(comp, {}).get(phase, {}).items():
                coords = slider["canvas"].coords(slider["id"])
                out[phase][name] = {
                    "coords": coords,
                    "active": slider["active"]
                }
        return out

# ------------------------
# Component Selection Page
# ------------------------
class SelectionFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent, padx=150, pady=50)
        self.parent = parent
        self.controller = controller

        tips_path = resource_path("textdata/tips.txt")  # Replace with your file's path

        try:
            with open(tips_path, 'r') as file:
                tips = file.read()
        except FileNotFoundError:
            print(f"Error: The file '{tips_path}' was not found.")
        except Exception as e:
            print(f"An error occurred: {e}")

        self.tips_frame = tk.LabelFrame(self, text="How to use")
        self.tips_frame.grid(row=0, column=0, rowspan=2, padx=(5,5))
        tk.Label(
            self.tips_frame,
            text=tips,
            wraplength=300,
            justify="left",
            anchor="w"
        ).grid(row=0, column=0, padx=(5,5))

        self.check_frame = tk.LabelFrame(self, text="Enable components") # this is populated by component classes
        self.check_frame.grid(row=0, column=1, padx=(5,5))

        self.target_frame = tk.LabelFrame(self, text="Target output")
        self.target_frame.grid(row=1, column=1, padx=(5,5))
        
        tk.Label(self.target_frame, text="Red phase").grid(row=0, column=1, padx=2, pady=2)
        tk.Label(self.target_frame, text="White phase").grid(row=0, column=2, padx=2, pady=2)
        tk.Label(self.target_frame, text="Blue phase").grid(row=0, column=3, padx=2, pady=2)

        row_idx=1

        for i, phase in enumerate(("R", "W", "B"), 1):
            tk.Label(self.target_frame, text="R (mΩ)").grid(row=row_idx, column=0, padx=5, pady=2)
            tk.Label(self.target_frame, text="X (mΩ)").grid(row=row_idx+1, column=0, padx=5, pady=2)

            out_red_resistance = tk.Entry(
                self.target_frame,
                width=10,
                textvariable=controller.controller.target_entries[f"{phase}"]["R"],
                state="readonly"
            )
            out_red_resistance.grid(row=row_idx, column=i, padx=5, pady=2)

            out_red_reactance = tk.Entry(
                self.target_frame,
                width=10,
                textvariable=controller.controller.target_entries[f"{phase}"]["X"],
                state="readonly"
            )
            out_red_reactance.grid(row=row_idx+1, column=i, padx=5, pady=2)

# ------------------------
# 20kA/10kA/8kA/Red Inductance Page
# ------------------------
class ComboFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        # Container for page frames
        self.container20kA = tk.LabelFrame(self, text="20kA")
        self.container20kA.grid(row=0, column=0, padx=10, pady=0)
        RL20kA = RL20kAFrame(self.container20kA, controller)
        RL20kA.grid(row=0, column=0)

        self.container8kA = tk.LabelFrame(self, text="8kA")
        self.container8kA.grid(row=0, column=1, padx=10, pady=0)
        RL8kA = RL8kAFrame(self.container8kA, controller)
        RL8kA.grid(row=0, column=0)

        self.containerWheel = tk.LabelFrame(self, text="Wheel")
        self.containerWheel.grid(row=1, column=0, padx=10, pady=(0,5))
        RLWheel = RLWheelFrame(self.containerWheel, controller)
        RLWheel.grid(row=0, column=0)

        self.containerRedInduct = tk.LabelFrame(self, text="Red Inductance")
        self.containerRedInduct.grid(row=1, column=1, padx=10, pady=(0,5))
        RLRedInduct = RLRedInductFrame(self.containerRedInduct, controller)
        RLRedInduct.grid(row=0, column=0)

# ------------------------
# RBank, Tower, 78MC Page
# ------------------------
class ComboFrame2(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        # Container for page frames
        self.containerRBank = tk.LabelFrame(self, text="RBank")
        self.containerRBank.grid(row=0, column=0, rowspan=2, padx=5, pady=0)
        RBank = RBankFrame(self.containerRBank, controller)
        RBank.grid(row=0, column=0)

        self.containerRLTower = tk.LabelFrame(self, text="Tower")
        self.containerRLTower.grid(row=0, column=1, padx=5, pady=0)
        RLTower = RLTowerFrame(self.containerRLTower, controller)
        RLTower.grid(row=0, column=0)

        self.containerRL78MC = tk.LabelFrame(self, text="76MC")
        self.containerRL78MC.grid(row=1, column=1, padx=5, pady=(0,5))
        RL78MC = RL78MCFrame(self.containerRL78MC, controller)
        RL78MC.grid(row=0, column=0)

# ------------------------
# 50kA Simulation Page
# ------------------------
class RL50kAFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RL50kA"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        enable_frame = tk.Frame(self)
        enable_frame.pack(side="top", pady=(20,0))
        controller.create_enable(comp)

        # Load background image
        img = Image.open(resource_path("backgrounds/50kA.png")).resize([300, 400])
        self.bg = ImageTk.PhotoImage(img)

        self.RL50kA_combos = {
            "38 M-C": ["1", "2"],
            "52 M-C": ["3", "4"],
            "38 M-M": ["5"],
            "52 M-M": ["6"],
            "Bridge": ["1", "2", "3", "4", "5"]
        }

        colours = {
            "R": ("pink", ""),
            "W": ("white", ""),
            "B": ("lightblue", "")
        }

        positions = [
            (40, 200, 115, 205, 100, 250),
            (185, 200, 260, 205, 100, 250),
            (40, 300, 95, 305, 250, 400),
            (205, 300, 260, 305, 250, 400),
            (90, 230, 210, 235, 100, 250),
            (65, 300, 235, 305, 250, 400)
        ]
        
        self.body_frame = tk.Frame(self)
        self.body_frame.pack(side="top", ipadx=5, ipady=5)
        self.body_frame.grid_columnconfigure(0, weight=1)
        self.body_frame.grid_rowconfigure(0, weight=1)

        # Build UI per phase
        for i, phase in enumerate(("R", "W", "B")):
            phase_frame = tk.LabelFrame(self.body_frame, text=f"{phase} phase")
            phase_frame.grid(row=0, column=i, padx=(5,5), pady=(0,10))
            controller.frames[comp][phase] = phase_frame
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})

            canvas = tk.Canvas(
                phase_frame,
                width=300,
                height=400,
                relief=tk.SUNKEN, bd=1,
                background="white"
            )
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.grid(row=0, column=0, rowspan=3)
            canvas.grid_propagate(False)

            controller.sliders[comp].setdefault(phase, {})

            # Radio button panel
            radio_frame = tk.LabelFrame(phase_frame, text="Configuration")
            radio_frame.grid(row=0, column=1, padx=5, sticky="n")

            controller.radio_vars[phase] = tk.StringVar(value="")

            active_colour, inactive_colour = colours[phase]

            # Build sliders
            for i, pos in enumerate(positions, start=1):
                name = f"{phase}{i}"
                slider = canvas.create_rectangle(*pos[0:4], fill=inactive_colour, outline="")
                controller.sliders[comp][phase][name] = {
                    "canvas": canvas,
                    "id": slider,
                    "active": False,
                    "colours": (active_colour, inactive_colour),
                    "pos": pos[0:4],
                    "yrange": pos[4:]
                }
                # bind dragging; capture name correctly
                canvas.tag_bind(slider, "<B1-Motion>",
                                lambda e, n=name, c=comp, p=phase:
                                self.controller_drag_slider(c, p, n, e))

            # Radio buttons
            for combo_name in self.RL50kA_combos.keys():
                rb = tk.Radiobutton(
                    radio_frame,
                    text=combo_name,
                    variable=controller.radio_vars[phase],
                    value=combo_name,
                    width=10,
                    anchor="w",
                    command=lambda c=comp, p=phase: self.controller_select_combo(c, p)
                )
                rb.pack(anchor="w", side="top", padx=10, pady=2)

            # Entry box panel
            entries_frame = tk.LabelFrame(phase_frame, text="Link Heights")
            entries_frame.grid(row=1, column=1, padx=5, sticky="n")

            added = set()
            for name, slider in controller.sliders[comp][phase].items():
                if name in added:
                    continue
                entry_var = tk.StringVar()
                entry = tk.Entry(entries_frame, textvariable=entry_var, width=10)
                entry.pack(anchor="center", pady=5)

                y1 = slider["canvas"].coords(slider["id"])[1]
                entry_var.set(round(self.y_to_height(int(y1)), 2))

                # bind enter key
                entry.bind("<Return>",
                           lambda e, n=name, c=comp, p=phase:
                           self.controller_update_slider_from_entry(c, p, n))

                controller.entries[comp][phase][name] = entry_var

                # share entry var for linked slider
                if name in controller.linked_sliders:
                    partner = controller.linked_sliders[name]
                    controller.entries[comp][phase][partner] = entry_var
                    added.add(partner)
                added.add(name)

            # Output panels
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

            # Default config
            controller.radio_vars[phase].set("38 M-C")
            self.controller_select_combo(comp, phase)

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def controller_select_combo(self, comp, phase):
        combos = self.RL50kA_combos
        selected_combo = self.controller.radio_vars[phase].get()
        active_list = combos.get(selected_combo, [])
        for name, slider in self.controller.sliders[comp][phase].items():
            idx = name[1:]
            slider["active"] = idx in active_list
            self.update_slider_colour(comp, phase, name)
        # Recalculate since active set changed
        self.calc_impedance(phase)

    def update_slider_colour(self, comp, phase, name):
        slider = self.controller.sliders[comp][phase][name]
        active_colour, inactive_colour = slider["colours"]
        if slider["active"]:
            colour, border = active_colour, "black"
        else:
            colour, border = inactive_colour, ""
        slider["canvas"].itemconfig(slider["id"], fill=colour, outline=border)

    def controller_drag_slider(self, comp, phase, name, event):
        slider = self.controller.sliders[comp][phase][name]
        if slider["active"] == True:
            canvas = slider["canvas"]
            x1, y1, x2, y2 = canvas.coords(slider["id"])
            height = y2 - y1

            min_y = slider["yrange"][0]
            max_y = slider["yrange"][1]
            new_y1 = max(min_y, min(event.y, max_y - height))
            new_y2 = new_y1 + height

            # Move the main slider
            canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

            # If linked, move partner too
            if name in self.controller.linked_sliders:
                partner = self.controller.linked_sliders[name]
                # keep partner's original x positions
                partner_slider = self.controller.sliders[comp][phase][partner]
                px1, py1, px2, py2 = partner_slider["pos"]
                canvas.coords(partner_slider["id"], px1, new_y1, px2, new_y2)

            # Update entries for this slider (and its linked partner)
            self.update_entries_from_slider(comp, phase, name)
        else:
            return

    def controller_update_slider_from_entry(self, comp, phase, name):
        var = self.controller.entries[comp][phase][name]
        try:
            # user's entry is in "height", convert to y
            entered_y1 = round(self.height_to_y(float(var.get())))
        except Exception:
            return  # ignore invalid input

        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        # clamp to yrange
        min_y, max_y = slider["yrange"]
        new_y1 = max(min_y, min(entered_y1, max_y - height))
        new_y2 = new_y1 + height

        # move this slider
        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

        # set back clamped value (as height)
        if not (min_y < entered_y1 < max_y):
            var.set(round(self.y_to_height(int(new_y1)), 2))

        # if linked, move partner too
        if name in self.controller.linked_sliders:
            partner = self.controller.linked_sliders[name]
            px1, py1, px2, py2 = self.controller.sliders[comp][phase][partner]["pos"]
            canvas.coords(self.controller.sliders[comp][phase][partner]["id"], px1, new_y1, px2, new_y2)
            self.controller.entries[comp][phase][partner].set(round(self.y_to_height(int(new_y1)), 2))

        # recalc impedance
        self.calc_impedance(phase)

    def update_entries_from_slider(self, comp, phase, name):
        """Update Entry boxes from a slider position (called after dragging)."""
        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        output_h = self.y_to_height(y1)

        # Update this slider's entry var
        if name in self.controller.entries[comp][phase]:
            self.controller.entries[comp][phase][name].set(round(float(output_h), 2))

        # Update linked slider entry if any
        if name in self.controller.linked_sliders:
            partner = self.controller.linked_sliders[name]
            if partner in self.controller.entries[comp][phase]:
                self.controller.entries[comp][phase][partner].set(round(float(output_h), 2))

        # Recompute impedance
        self.calc_impedance(phase)

    def update_impedance_input(self, material):
        r_var = self.controller.constants["RL50kA"][f"{material}_R"].get()
        x_var = self.controller.constants["RL50kA"][f"{material}_X"].get()

        z_var = float(r_var) + float(x_var) * 1j

        if material == "copper":
            self.controller.copper = z_var
        elif material == "monel38":
            self.controller.monel38 = z_var
        elif material == "monel52":
            self.controller.monel52 = z_var

        for phase in ("R", "W", "B"):
            self.calc_impedance(phase)

    # ------------------------
    #  Local calculation methods
    # ------------------------
    def calc_impedance(self, phase):
        comp = "RL50kA"
        ctrl = self.controller

        if comp not in ctrl.entries or phase not in ctrl.entries[comp]:
            return

        if phase == "W":
            copperH = 4.3
        else:
            copperH = 4.0

        config = ctrl.radio_vars.get(phase, tk.StringVar(value="")).get()

        def read_H(name):
            try:
                return float(ctrl.entries[comp][phase][name].get())
            except Exception:
                return 0.0

        if config == "38 M-C":
            H = read_H(f"{phase}1")
            Z = (H - 1.5) * ctrl.monel38 + 1.5 * ctrl.monel52 + (copperH - H) * ctrl.copper
        elif config == "52 M-C":
            H = read_H(f"{phase}3")
            Z = H * ctrl.monel52 + (copperH - H) * ctrl.copper
        elif config == "38 M-M":
            H = read_H(f"{phase}5")
            Z = (H - 1.5) * ctrl.monel38 + 1.5 * ctrl.monel52
        elif config == "52 M-M":
            H = read_H(f"{phase}6")
            Z = H * ctrl.monel52
        else:
            H1 = read_H(f"{phase}1")
            H3 = read_H(f"{phase}3")
            H5 = read_H(f"{phase}5")

            if H1 > H5:
                Z1 = H3 * ctrl.monel52 / 2
                Z2 = ((1.5 - H3) * ctrl.monel52 + (H5 - 1.5) * ctrl.monel38) / 2
                Z3 = ((H1 - H3) * ctrl.copper + (H1 - H5) * ctrl.monel38) / 2
                Z23 = 1 / (1 / Z2 + 1 / Z3)
                Z = (Z1 + Z23) * 2
            else:
                Z1 = H3 * ctrl.monel52 / 2
                Z2 = ((1.5 - H3) * ctrl.monel52 + (H5 - 1.5) * ctrl.monel38) / 2
                Z3 = (H1 - H3) * ctrl.copper / 2
                Z4 = (H5 - H1) * ctrl.monel38 / 2
                Z23 = 1 / (1 / Z2 + 1 / Z3)
                Z = (Z1 + Z23 + Z4) * 2

        rvar = ctrl.output.get(comp, {}).get(phase, {}).get("resistance")
        xvar = ctrl.output.get(comp, {}).get(phase, {}).get("reactance")
        if rvar is not None and xvar is not None:
            rvar.set(round(np.real(Z), 4))
            xvar.set(round(np.imag(Z), 4))

        ctrl.calc_total_impedance(phase)

    def y_to_height(self, y):
        return 4 - y / 100

    def height_to_y(self, height):
        return (4 - height) * 100

# ------------------------
# 20kA Simulation Page
# ------------------------
class RL20kAFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RL20kA"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/20kA.jpg")).resize([210, 280])
        self.bg = ImageTk.PhotoImage(img)

        colours = {
            "R": "#A05252",
            "W": "#979797",
            "B": "#606ca6"
        }
        
        self.cores = self.controller.controller.constants["RL20kA"]

        canvas_frame = tk.Frame(self, padx=100)
        canvas_frame.pack(side="top", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=200, height=270,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(self.cores):
            controller.sliders[comp].setdefault(phase, {})
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})
            controller.frames[comp].setdefault(phase, {})

            phase_frame = tk.LabelFrame(canvas_frame, text=f"{phase} phase")
            phase_frame.pack(side="left", anchor="center", padx=10, pady=2)
            controller.frames[comp][phase] = phase_frame

            # scale & entry input
            scale_frame = tk.LabelFrame(phase_frame)
            scale_frame.grid(row=0, column=1, rowspan=2, padx=5, pady=5, ipadx=5, ipady=5)
            scale_frame.grid_columnconfigure(0, weight=1)
            scale_frame.grid_columnconfigure(1, weight=1)

            scalevar = tk.IntVar()
            scale = tk.Scale(
                scale_frame,
                from_=0,
                to=len(self.cores[phase]["turns"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p)
            )
            scale.grid(row=0, column=0, columnspan=2, pady=5, sticky="s")

            turn_var = tk.IntVar()
            entry = tk.Entry(
                scale_frame,
                textvariable=turn_var,
                width=6,
                state="readonly"
            )
            entry.grid(row=1, column=0, sticky="ne")
            turn_var.set(scale.get())

            tk.Label(scale_frame, text="Turns").grid(row=1, column=1, sticky="nw")

            controller.entries[comp][phase]["scalepos"] = scalevar
            controller.entries[comp][phase]["turns"] = turn_var

            # Output panel
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            resistance_var.set(f"{self.cores[phase]["R"][int(self.controller.entries["RL20kA"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{self.cores[phase]["X"][int(self.controller.entries["RL20kA"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase):
        turns = self.cores[phase]["turns"][int(val)]
        r_var = self.cores[phase]["R"][int(val)]
        x_var = self.cores[phase]["X"][int(val)]

        self.controller.entries["RL20kA"][phase]["turns"].set(turns)
        self.controller.output["RL20kA"][phase]["resistance"].set(f"{r_var:.2f}")
        self.controller.output["RL20kA"][phase]["reactance"].set(f"{x_var:.2f}")

        self.controller.calc_total_impedance(phase)

# ------------------------
# 8kA Simulation Page
# ------------------------
class RL8kAFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RL8kA"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/8kA.jpg")).resize([210, 280])
        self.bg = ImageTk.PhotoImage(img)

        colours = {
            "R": "#A05252",
            "W": "#979797",
            "B": "#606ca6"
        }
        
        self.cores = self.controller.controller.constants["RL8kA"]

        canvas_frame = tk.Frame(self, padx=100)
        canvas_frame.pack(side="top", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=200, height=270,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(self.cores):
            controller.sliders[comp].setdefault(phase, {})
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})
            controller.frames[comp].setdefault(phase, {})

            phase_frame = tk.LabelFrame(canvas_frame, text=f"{phase} phase")
            phase_frame.pack(side="left", anchor="center", padx=10, pady=2)
            controller.frames[comp][phase] = phase_frame

            # scale & entry input
            scale_frame = tk.LabelFrame(phase_frame)
            scale_frame.grid(row=0, column=1, rowspan=2, padx=5, pady=5, ipadx=5, ipady=5)
            scale_frame.grid_columnconfigure(0, weight=1)
            scale_frame.grid_columnconfigure(1, weight=1)

            scalevar = tk.IntVar()
            scale = tk.Scale(
                scale_frame,
                from_=0,
                to=len(self.cores[phase]["turns"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p)
            )
            scale.grid(row=0, column=0, columnspan=2, pady=5, sticky="s")

            turn_var = tk.IntVar()
            entry = tk.Entry(
                scale_frame,
                textvariable=turn_var,
                width=6,
                state="readonly"
            )
            entry.grid(row=1, column=0, sticky="ne")
            turn_var.set(scale.get())

            tk.Label(scale_frame, text="Turns").grid(row=1, column=1, sticky="nw")

            controller.entries[comp][phase]["scalepos"] = scalevar
            controller.entries[comp][phase]["turns"] = turn_var

            # Output panel
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            resistance_var.set(f"{self.cores[phase]["R"][int(self.controller.entries["RL8kA"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{self.cores[phase]["X"][int(self.controller.entries["RL8kA"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase):
        turns = self.cores[phase]["turns"][int(val)]
        r_var = self.cores[phase]["R"][int(val)]
        x_var = self.cores[phase]["X"][int(val)]

        self.controller.entries["RL8kA"][phase]["turns"].set(turns)
        self.controller.output["RL8kA"][phase]["resistance"].set(f"{r_var:.2f}")
        self.controller.output["RL8kA"][phase]["reactance"].set(f"{x_var:.2f}")

        self.controller.calc_total_impedance(phase)

# ------------------------
# Red Inductance Simulation Page
# ------------------------
class RLRedInductFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RLRedInduct"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/RedInduct.jpg")).resize([210, 280])
        self.bg = ImageTk.PhotoImage(img)

        colours = {
            "R": "#A05252",
            "W": "#979797",
            "B": "#606ca6"
        }
        
        self.cores = self.controller.controller.constants["RLRedInduct"]

        canvas_frame = tk.Frame(self, padx=100)
        canvas_frame.pack(side="top", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=200, height=270,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(self.cores):
            controller.sliders[comp].setdefault(phase, {})
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})
            controller.frames[comp].setdefault(phase, {})

            phase_frame = tk.LabelFrame(canvas_frame, text=f"{phase} phase")
            phase_frame.pack(side="left", anchor="center", padx=10, pady=2)
            controller.frames[comp][phase] = phase_frame

            # scale & entry input
            scale_frame = tk.LabelFrame(phase_frame)
            scale_frame.grid(row=0, column=1, rowspan=2, padx=5, pady=5, ipadx=5, ipady=5)
            scale_frame.grid_columnconfigure(0, weight=1)
            scale_frame.grid_columnconfigure(1, weight=1)

            scalevar = tk.IntVar()
            scale = tk.Scale(
                scale_frame,
                from_=0,
                to=len(self.cores[phase]["taps"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p)
            )
            scale.grid(row=0, column=0, columnspan=2, pady=5, sticky="s")

            turn_var = tk.IntVar()
            entry = tk.Entry(
                scale_frame,
                textvariable=turn_var,
                width=6,
                state="readonly"
            )
            entry.grid(row=1, column=0, sticky="ne")
            turn_var.set(scale.get())

            tk.Label(scale_frame, text="Turns").grid(row=1, column=1, sticky="nw")

            controller.entries[comp][phase]["scalepos"] = scalevar
            controller.entries[comp][phase]["turns"] = turn_var

            # Output panel
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            resistance_var.set(f"{self.cores[phase]["R"][int(self.controller.entries["RLRedInduct"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{self.cores[phase]["X"][int(self.controller.entries["RLRedInduct"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase):
        turns = self.cores[phase]["taps"][int(val)]
        r_var = self.cores[phase]["R"][int(val)]
        x_var = self.cores[phase]["X"][int(val)]

        self.controller.entries["RLRedInduct"][phase]["turns"].set(turns)
        self.controller.output["RLRedInduct"][phase]["resistance"].set(f"{r_var:.2f}")
        self.controller.output["RLRedInduct"][phase]["reactance"].set(f"{x_var:.2f}")

        self.controller.calc_total_impedance(phase)

@dataclass(frozen=True)
class Selection:
    names: List[int]
    total: float
    overshoot: float

# ------------------------
# Resistor Bank Simulation Page
# ------------------------
class RBankFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RBank"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/RBank.jpg")).resize([280, 210])
        self.bg = ImageTk.PhotoImage(img)

        colours = {
            "R": ("pink", "#A05252"),
            "W": ("white", "#979797"),
            "B": ("lightblue", "#606ca6")
        }
        
        self.resistors = self.controller.controller.constants["RBank"]
        self.resistance = {
            "R": 0,
            "W": 0,
            "B": 0
        }
        self.conductance = {
            "R": 0,
            "W": 0,
            "B": 0
        }

        self.top_frame = tk.Frame(self)
        self.top_frame.pack(side="left", padx=(150,0))
        self.top_frame.grid_columnconfigure((0,1), weight=1)

        canvas_frame = tk.Frame(self, padx=0)
        canvas_frame.pack(side="right", anchor="center")

        canvas = tk.Canvas(
            self.top_frame,
            width=270,
            height=150,
            relief=tk.SUNKEN,
            bd=1,
            background="white"
        )
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        # canvas.grid(row=0, column=0, padx=(2,2))
        canvas.grid_propagate(False)

        tk.Button(
            self.top_frame,
            text="Auto Set",
            command = lambda : self.calc_settings(),
            width=10,
            height=2
        ).grid(row=0, column=1, padx=(2,2), pady=20)

        for i, phase in enumerate(self.resistors):
            controller.sliders[comp].setdefault(phase, {})
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})
            controller.frames[comp].setdefault(phase, {})

            phase_frame = tk.LabelFrame(canvas_frame, text=f"{phase} phase")
            phase_frame.pack(side="left", anchor="center", padx=10, pady=10)
            controller.frames[comp][phase] = phase_frame

            # scale & entry input
            switch_frame = tk.LabelFrame(phase_frame)
            switch_frame.grid(row=0, column=1, rowspan=2, padx=5, pady=5, ipadx=5, ipady=5)
            switch_frame.grid_columnconfigure(0, weight=1)
            switch_frame.grid_columnconfigure(1, weight=1)

            for switch in self.resistors[f"{phase}"]["switch"]:
                self.controller.entries[comp][phase].setdefault(switch)

                name=f"S-{switch}"

                var = tk.BooleanVar()
                toggle = tk.Checkbutton(
                    switch_frame,
                    variable=var,
                    text=name,
                    command=lambda p=phase: self.calc_impedance(p),
                    indicatoron=False,
                    onvalue=True,
                    offvalue=False,
                    relief="raised",
                    bg=colours[f"{phase}"][1],
                    selectcolor=colours[f"{phase}"][0],
                    width=10,
                    height=1,
                    font=("Courier", 7, "bold")
                )
                toggle.pack(side="top", pady=0, ipady=0)

                var.set(False)

                self.controller.entries["RBank"][phase][name] = var

            # Output panel
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            resistance_var.set("Open")

            controller.output[comp][phase]["resistance"] = resistance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def calc_impedance(self, phase):
        print("Calc impedance accessed")
        self.conductance = {
            "R": 0,
            "W": 0,
            "B": 0
        }

        for i, switch in enumerate(self.resistors[f"{phase}"]["switch"]):
            if self.controller.entries["RBank"][phase][f"S-{switch}"].get() == True:
                self.conductance[f"{phase}"] = self.conductance[f"{phase}"] + self.resistors[f"{phase}"]["G"][i]
        
        try:
            self.resistance[f"{phase}"] = (1/self.conductance[f"{phase}"])*1000
            self.controller.output["RBank"][phase]["resistance"].set(f"{self.resistance[f"{phase}"]:.4f}")
        except:
            self.controller.output["RBank"][phase]["resistance"].set("Open")
        
        self.controller.calc_total_impedance(phase)
    
    def calc_settings(self):
        for i, phase in enumerate(("R", "W", "B")):

            R_diff = float(self.controller.controller.difference_entries[f"{phase}"]["R"].get())
            
            new_R = self.resistance[f"{phase}"] - R_diff

            if R_diff == 0:
                return
            else:
                new_G = (1/new_R)      # this is the conductance value

            G_values = self.resistors[f"{phase}"]["G"]
            n = len(G_values)

            self.best: Optional[Selection] = None

            for k in range(n, 0, -1):
                self.controller.entries["RBank"][phase][f"S-{k}"].set(False)

            for mask in range(1 << n):
                Gt = 0.0
                chosen = []
                for index in range(n):
                    if mask & (1 << index):
                        Gt += G_values[index]
                        chosen.append(index+1)

                if Gt == 0:
                    overshoot = 0 - new_R
                else:
                    overshoot = (1/Gt)*1000 - new_R

                cand = Selection(chosen, Gt, overshoot)
                # print(cand)

                if self.best is None or abs(cand.overshoot) < abs(self.best.overshoot):
                    self.best = cand
                    print(f"Best overshoot changed to {self.best.overshoot}")
                    
            # print(self.best)

            if self.best is None:
                messagebox.showerror("Could not find combination"); return
            
            for j in range(len(self.best.names)):
                self.controller.entries["RBank"][phase][f"S-{self.best.names[j]}"].set(True)
                # print(self.controller.entries["RBank"][phase][f"S-{k}"])
            
            self.calc_impedance(phase)

# ------------------------
# 78Monel Simulation Page
# ------------------------
class RL78MCFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RL78MC"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/76CM.png")).resize([400, 80])
        self.bg = ImageTk.PhotoImage(img)

        colours = {"R": ("pink", ""),
                   "W": ("white", ""),
                   "B": ("lightblue", "")}

        positions = [
            (20, 10, 30, 75, 0, 400)
        ]

        self.body_frame = tk.Frame(self)
        self.body_frame.pack(side="top", ipadx=5, ipady=5, padx=90)

        # Build UI per phase
        for phase in ("R", "W", "B"):
            phase_frame = tk.LabelFrame(self.body_frame, text=f"{phase} phase")
            phase_frame.pack(side="top", padx=10, pady=2)
            controller.frames[comp][phase] = phase_frame
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})

            canvas = tk.Canvas(
                phase_frame,
                width=400,
                height=80,
                relief=tk.SUNKEN,
                bd=1,
                background="white"
            )
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.grid(row=0, column=0)
            canvas.grid_propagate(False)

            controller.sliders[comp].setdefault(phase, {})

            active_colour, inactive_colour = colours[phase]

            # Build sliders
            for i, pos in enumerate(positions, start=1):
                name = f"{phase}{i}"
                slider = canvas.create_rectangle(*pos[0:4], fill=active_colour, outline="black")
                controller.sliders[comp][phase][name] = {
                    "canvas": canvas,
                    "id": slider,
                    "active": False,
                    "colours": (active_colour, inactive_colour),
                    "pos": pos[0:4],
                    "xrange": pos[4:]
                }
                # bind dragging; capture name correctly
                canvas.tag_bind(slider, "<B1-Motion>",
                                lambda e, n=name, c=comp, p=phase:
                                self.controller_drag_slider(c, p, n, e))


            # Entry box panel
            entries_frame = tk.LabelFrame(phase_frame, text="Link Position")
            entries_frame.grid(row=0, column=1, padx=5, pady=5, sticky="e")

            added = set()
            for name, slider in controller.sliders[comp][phase].items():
                if name in added:
                    continue
                entry_var = tk.StringVar()
                entry = tk.Entry(entries_frame, textvariable=entry_var, width=10)
                entry.pack(anchor="center", pady=5)

                x1 = slider["canvas"].coords(slider["id"])[0]
                entry_var.set(round(self.x_to_height(int(x1)), 2))

                # bind enter key
                entry.bind("<Return>",
                           lambda e, n=name, c=comp, p=phase:
                           self.controller_update_slider_from_entry(c, p, n))

                controller.entries[comp][phase][name] = entry_var

            # Output panels
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=0, column=2, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

            self.calc_impedance(f"{phase}")


    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def controller_drag_slider(self, comp, phase, name, event):
        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        width = x2 - x1

        min_x = slider["xrange"][0]
        max_x = slider["xrange"][1]
        new_x1 = max(min_x, min(event.x, max_x - width))
        new_x2 = new_x1 + width

        # Move the main slider
        canvas.coords(slider["id"], new_x1, y1, new_x2, y2)

        # Update entries for this slider (and its linked partner)
        self.update_entries_from_slider(comp, phase, name)

    def controller_update_slider_from_entry(self, comp, phase, name):
        var = self.controller.entries[comp][phase][name]
        try:
            # user's entry is in "height", convert to y
            entered_x1 = round(self.height_to_x(float(var.get())))
        except Exception:
            return  # ignore invalid input

        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        width = x2 - x1

        # clamp to xrange
        min_x, max_x = slider["xrange"]
        new_x1 = max(min_x, min(entered_x1, max_x - width))
        new_x2 = new_x1 + width

        # move this slider
        canvas.coords(slider["id"], new_x1, y1, new_x2, y2)

        # set back clamped value (as height)
        if not (min_x < entered_x1 < max_x):
            var.set(round(self.x_to_height(int(new_x1)), 2))

        # recalc impedance
        self.calc_impedance(phase)

    def update_entries_from_slider(self, comp, phase, name):
        """Update Entry boxes from a slider position (called after dragging)."""
        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        output_w = self.x_to_height(x1)

        # Update this slider's entry var
        if name in self.controller.entries[comp][phase]:
            self.controller.entries[comp][phase][name].set(round(float(output_w), 2))

        # Recompute impedance
        self.calc_impedance(phase)

    def calc_impedance(self, phase):
        def read_H(name):
            try:
                return float(self.controller.entries["RL78MC"][phase][name].get())
            except Exception:
                return 0.0
            
        R = 0.135

        W = read_H(f"{phase}1")

        Z = R*W

        # set outputs safely
        rvar = self.controller.output["RL78MC"][phase]["resistance"]
        xvar = self.controller.output["RL78MC"][phase]["reactance"]
        if rvar is not None and xvar is not None:
            rvar.set(round(np.real(Z), 4))
            xvar.set(round(np.imag(Z), 4))
        
        self.controller.calc_total_impedance(phase)


    def x_to_height(self, x):
        return x / 200

    def height_to_x(self, xpos):
        return xpos * 200

# ------------------------
# Tower Simulation Page
# ------------------------
class RLTowerFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RLTower"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/Tower.png")).resize([80, 240])
        self.bg = ImageTk.PhotoImage(img)

        colours = {"R": ("pink", ""),
                   "W": ("white", ""),
                   "B": ("lightblue", "")}

        positions = [
            (5, 100, 60, 106, 0, 228),
            (49, 120, 80, 126, 100, 228)
        ]

        self.connection_points = {
            "R": 1.72,
            "W": 1.32,
            "B": 1.72
        }

        self.body_frame = tk.Frame(self)
        self.body_frame.pack(side="top", ipadx=5, ipady=5, padx=60)

        # Build UI per phase
        for phase in ("R", "W", "B"):
            phase_frame = tk.LabelFrame(self.body_frame, text=f"{phase} phase")
            phase_frame.pack(side="left", padx=10, pady=2)
            controller.frames[comp][phase] = phase_frame
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})

            canvas = tk.Canvas(
                phase_frame,
                width=80,
                height=240,
                relief=tk.SUNKEN,
                bd=1,
                background="white"
            )
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.grid(row=0, column=0, rowspan=2)
            canvas.grid_propagate(False)

            controller.sliders[comp].setdefault(phase, {})

            active_colour, inactive_colour = colours[phase]

            con_y = self.height_to_y(self.connection_points[f"{phase}"])
            canvas.create_rectangle((0, con_y-3, 15, con_y+3), fill="gold", outline="")

            # Build sliders
            for i, pos in enumerate(positions, start=1):
                name = f"{phase}{i}"
                slider = canvas.create_rectangle(*pos[0:4], fill=active_colour, outline="black")
                controller.sliders[comp][phase][name] = {
                    "canvas": canvas,
                    "id": slider,
                    "active": False,
                    "colours": (active_colour, inactive_colour),
                    "pos": pos[0:4],
                    "yrange": pos[4:]
                }
                # bind dragging; capture name correctly
                canvas.tag_bind(slider, "<B1-Motion>",
                                lambda e, n=name, c=comp, p=phase:
                                self.controller_drag_slider(c, p, n, e))
            
            # Entry box panel
            entries_frame = tk.LabelFrame(phase_frame, text="Link Heights")
            entries_frame.grid(row=0, column=1, padx=5, pady=5, sticky="s")

            added = set()
            for name, slider in controller.sliders[comp][phase].items():
                if name in added:
                    continue
                entry_var = tk.StringVar()
                entry = tk.Entry(entries_frame, textvariable=entry_var, width=10)
                entry.pack(anchor="center", pady=5)

                y1 = slider["canvas"].coords(slider["id"])[1]
                entry_var.set(round(self.y_to_height(int(y1)), 2))

                # bind enter key
                entry.bind("<Return>",
                           lambda e, n=name, c=comp, p=phase:
                           self.controller_update_slider_from_entry(c, p, n))

                controller.entries[comp][phase][name] = entry_var

            # Output panels
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=1, column=1, padx=5, pady=5, sticky='n')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

            self.calc_impedance(f"{phase}")

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def controller_drag_slider(self, comp, phase, name, event):
        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        min_y = slider["yrange"][0]
        max_y = slider["yrange"][1]
        new_y1 = max(min_y, min(event.y, max_y - height))
        new_y2 = new_y1 + height

        # Move the main slider
        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

        # Update entries for this slider (and its linked partner)
        self.update_entries_from_slider(comp, phase, name)

    def controller_update_slider_from_entry(self, comp, phase, name):
        var = self.controller.entries[comp][phase][name]
        try:
            # user's entry is in "height", convert to y
            entered_y1 = round(self.height_to_y(float(var.get())))
        except Exception:
            return  # ignore invalid input

        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        # clamp to yrange
        min_y, max_y = slider["yrange"]
        new_y1 = max(min_y, min(entered_y1, max_y - height))
        new_y2 = new_y1 + height

        # move this slider
        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

        # set back clamped value (as height)
        if not (min_y < entered_y1 < max_y):
            var.set(round(self.y_to_height(int(new_y1)), 2))

        # recalc impedance
        self.calc_impedance(phase)

    def update_entries_from_slider(self, comp, phase, name):
        """Update Entry boxes from a slider position (called after dragging)."""
        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        output_h = self.y_to_height(y1)

        # Update this slider's entry var
        if name in self.controller.entries[comp][phase]:
            self.controller.entries[comp][phase][name].set(round(float(output_h), 2))

        # Recompute impedance
        self.calc_impedance(phase)

    def calc_impedance(self, phase):
        def read_H(name):
            try:
                return float(self.controller.entries["RLTower"][phase][name].get())
            except Exception:
                return 0.0
            
        if phase == "R":
            monel = 0.0152 + 0.2656j
        elif phase == "W":
            monel = 0.0152 + 0.220j
        elif phase == "B":
            monel = 0.0152 + 0.281j
        
        connheight = self.connection_points[f"{phase}"]

        H1 = read_H(f"{phase}1")
        H2 = read_H(f"{phase}2")

        if H1 > connheight:
            Z = (H1-connheight)*monel + abs(H1-H2)*monel
        else:
            Z = (connheight-H1)*monel + abs(H1-H2)*monel

        # set outputs safely
        rvar = self.controller.output["RLTower"][phase]["resistance"]
        xvar = self.controller.output["RLTower"][phase]["reactance"]
        if rvar is not None and xvar is not None:
            rvar.set(round(np.real(Z), 4))
            xvar.set(round(np.imag(Z), 4))
        
        self.controller.calc_total_impedance(phase)

    def y_to_height(self, y):
        return 4.55 - y / 52.75
    
    def height_to_y(self, height):
        return (4.55 - height) * 52.75

# ------------------------
# Wheel Simulation Page
# ------------------------
class RLWheelFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RLWheel"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/Wheel.jpg")).resize([210, 280])
        self.bg = ImageTk.PhotoImage(img)

        colours = {
            "R": "#A05252",
            "W": "#979797",
            "B": "#606ca6"
        }

        self.cores = self.controller.controller.constants["RLWheel"]

        canvas_frame = tk.Frame(self, padx=100)
        canvas_frame.pack(side="top", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=200, height=270,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(self.cores):
            controller.sliders[comp].setdefault(phase, {})
            controller.output[comp].setdefault(phase, {})
            controller.entries[comp].setdefault(phase, {})
            controller.frames[comp].setdefault(phase, {})

            phase_frame = tk.LabelFrame(canvas_frame, text=f"{phase} phase")
            phase_frame.pack(side="left", anchor="center", padx=10, pady=2)
            controller.frames[comp][phase] = phase_frame

            # scale & entry input
            scale_frame = tk.LabelFrame(phase_frame)
            scale_frame.grid(row=0, column=1, rowspan=2, padx=5, pady=5, ipadx=5, ipady=5)
            scale_frame.grid_columnconfigure(0, weight=1)
            scale_frame.grid_columnconfigure(1, weight=1)

            scalevar = tk.IntVar()
            scale = tk.Scale(
                scale_frame,
                from_=0,
                to=len(self.cores[phase]["turns"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p)
            )
            scale.grid(row=0, column=0, columnspan=2, pady=5, sticky="s")

            turn_var = tk.IntVar()
            entry = tk.Entry(
                scale_frame,
                textvariable=turn_var,
                width=6,
                state="readonly"
            )
            entry.grid(row=1, column=0, sticky="ne")
            turn_var.set(scale.get())

            tk.Label(scale_frame, text="Turns").grid(row=1, column=1, sticky="nw")

            controller.entries[comp][phase]["scalepos"] = scalevar
            controller.entries[comp][phase]["turns"] = turn_var

            # Output panel
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, pady=5, sticky='nsew')
            output_frame.grid_columnconfigure(0, weight=1)
            output_frame.grid_columnconfigure(1, weight=1)
            output_frame.grid_rowconfigure(0, weight=1)
            output_frame.grid_rowconfigure(1, weight=1)

            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0, sticky="se")
            resistance = tk.Entry(output_frame, textvariable=resistance_var,
                                  width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="sw")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0, sticky="ne")
            reactance = tk.Entry(output_frame, textvariable=reactance_var,
                                 width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="nw")

            resistance_var.set(f"{self.cores[phase]["R"][int(self.controller.entries["RLWheel"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{self.cores[phase]["X"][int(self.controller.entries["RLWheel"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var
    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase):
        turns = self.cores[phase]["turns"][int(val)]
        r_var = self.cores[phase]["R"][int(val)]
        x_var = self.cores[phase]["X"][int(val)]

        self.controller.entries["RLWheel"][phase]["turns"].set(turns)
        self.controller.output["RLWheel"][phase]["resistance"].set(f"{r_var:.2f}")
        self.controller.output["RLWheel"][phase]["reactance"].set(f"{x_var:.2f}")

        self.controller.calc_total_impedance(phase)

# ------------------------
# Run Locally (for testing this file directly)
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Refactored Simulator")
    temp=tk.Tk()
    app = simulator(root, temp)
    app.pack(fill="both", expand=True)
    root.mainloop()
