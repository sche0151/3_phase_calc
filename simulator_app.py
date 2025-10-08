import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import sys
import os
import numpy as np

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
        self.target_entries = {}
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

        # Simulation constants
        self.constants = {}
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
        nav_frame = tk.Frame(self, bd=1, relief="raised")
        nav_frame.pack(side="top", fill="x", ipady=5)

        self.pages = {}
        self.page_buttons = {}

        # Add navigation buttons dynamically when adding pages
        self.nav_frame = nav_frame
        tk.Button(self.nav_frame, text=" ", relief="ridge", state="disabled").pack(side="left", padx=5)

        self.impedance_frame = tk.Frame(self.nav_frame)
        self.impedance_frame.pack(side="right", padx=20)

        self.impedance_frame_top = tk.Frame(self.impedance_frame)
        self.impedance_frame_top.pack(side="top")

        for i, phase in enumerate(("R", "W", "B")):
            phase_frame = tk.LabelFrame(self.impedance_frame_top, text=f"{phase} phase")
            phase_frame.pack(side="left", padx=10)

            tk.Label(phase_frame, text="R (mΩ/m)").grid(row=0, column=0)
            self.resistance_display = tk.Entry(
                phase_frame,
                textvariable=self.total_Z[f"{phase}"]["resistance"],
                width=8,
                state="readonly"
            )
            self.resistance_display.grid(row=0, column=1)

            tk.Label(phase_frame, text="    X (mΩ/m)").grid(row=0, column=2)
            self.reactance_display = tk.Entry(
                phase_frame,
                textvariable=self.total_Z[f"{phase}"]["reactance"],
                width=8,
                state="readonly"
            )
            self.reactance_display.grid(row=0, column=3)

        self.impedance_frame_bottom = tk.Frame(self.impedance_frame)
        self.impedance_frame_bottom.pack(side="bottom")

        for i, phase in enumerate(("R", "W", "B")):
            self.target_entries[f"{phase}"] = {}
            self.target_entries[f"{phase}"]["R"] = tk.StringVar()
            self.target_entries[f"{phase}"]["X"] = tk.StringVar()
        
            phase_frame = tk.LabelFrame(self.impedance_frame_bottom, text=f"{phase} phase target")
            phase_frame.pack(side="left", padx=10)

            tk.Label(phase_frame, text="R (mΩ/m)").grid(row=0, column=0)
            self.resistance_display = tk.Entry(
                phase_frame,
                textvariable=self.target_entries[f"{phase}"]["R"],
                width=8,
                state="readonly"
            )
            self.resistance_display.grid(row=0, column=1)

            tk.Label(phase_frame, text="    X (mΩ/m)").grid(row=0, column=2)
            self.reactance_display = tk.Entry(
                phase_frame,
                textvariable=self.target_entries[f"{phase}"]["X"],
                width=8,
                state="readonly"
            )
            self.reactance_display.grid(row=0, column=3)
        # Container for page frames
        self.page_container = tk.Frame(self, bg="blue")
        self.page_container.pack(fill="both", expand=True)

        # Register pages
        self.add_page("Component Selection", SelectionFrame)
        self.add_page("50kA", RL50kAFrame)
        self.add_page("Inductor Cores", ComboFrame)
        self.add_page("Others", ComboFrame2)

        # Show first page
        self.show_page("Component Selection")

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
    # def calc_impedance(self, comp, phase):
    #     if comp not in self.entries or phase not in self.entries[comp]:
    #         return

    #     if phase == "W":
    #         copperH = 4.3
    #     else:
    #         copperH = 4.0

    #     config = self.radio_vars.get(phase, tk.StringVar(value="")).get()

    #     def read_H(name):
    #         try:
    #             return float(self.entries[comp][phase][name].get())
    #         except Exception:
    #             return 0.0

    #     if comp == "RL50kA":
    #         if config == "38 M-C":
    #             H = read_H(f"{phase}1")
    #             Z = (H - 1.5) * self.monel38 + 1.5 * self.monel52 + (copperH - H) * self.copper
    #         elif config == "52 M-C":
    #             H = read_H(f"{phase}3")
    #             Z = H * self.monel52 + (copperH - H) * self.copper
    #         elif config == "38 M-M":
    #             H = read_H(f"{phase}5")
    #             Z = (H - 1.5) * self.monel38 + 1.5 * self.monel52
    #         elif config == "52 M-M":
    #             H = read_H(f"{phase}6")
    #             Z = H * self.monel52
    #         else:
    #             H1 = read_H(f"{phase}1")
    #             H3 = read_H(f"{phase}3")
    #             H5 = read_H(f"{phase}5")

    #             if H1 > H5:
    #                 Z1 = H3 * self.monel52 / 2
    #                 Z2 = ((1.5 - H3) * self.monel52 + (H5 - 1.5) * self.monel38) / 2
    #                 Z3 = ((H1 - H3) * self.copper + (H1 - H5) * self.monel38) / 2
    #                 Z23 = 1 / (1 / Z2 + 1 / Z3)
    #                 Z = (Z1 + Z23) * 2
    #             else:
    #                 Z1 = H3 * self.monel52 / 2
    #                 Z2 = ((1.5 - H3) * self.monel52 + (H5 - 1.5) * self.monel38) / 2
    #                 Z3 = (H1 - H3) * self.copper / 2
    #                 Z4 = (H5 - H1) * self.monel38 / 2
    #                 Z23 = 1 / (1 / Z2 + 1 / Z3)
    #                 Z = (Z1 + Z23 + Z4) * 2

    #         rvar = self.output.get(comp, {}).get(phase, {}).get("resistance")
    #         xvar = self.output.get(comp, {}).get(phase, {}).get("reactance")
    #         if rvar is not None and xvar is not None:
    #             rvar.set(round(np.real(Z), 4))
    #             xvar.set(round(np.imag(Z), 4))

    #     self.calc_total_impedance(phase)

    def create_enable(self, comp, frame):
        sel_page = self.pages["Component Selection"]
        self.enabled.setdefault(comp, {})
        enable_Var = tk.BooleanVar()
        enable_Var.set(True)
        self.enabled[comp] = enable_Var
        enable_frame = tk.Frame(frame)
        enable_frame.pack(side="top", pady=2)

        tk.Checkbutton(
            enable_frame,
            variable=enable_Var,
            text="Enable Component",
            onvalue=True,
            offvalue=False,
            command=lambda: self.update_impedance_from_button()
        ).pack()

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
        
        self.total_Z[f"{phase}"]["resistance"].set(round(total_R, 4))
        self.total_Z[f"{phase}"]["reactance"].set(round(total_X, 4))

    def update_impedance_from_button(self):
        for phase in ("R", "W", "B"):
            self.calc_total_impedance(phase)

    # Utility conversions
    # def y_to_height(self, y):
    #     return 4 - y / 100

    # def height_to_y(self, height):
    #     return 400 - height * 100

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
        super().__init__(parent)
        self.parent = parent
        self.controller = controller

        self.check_frame = tk.LabelFrame(self, text="Enable Components")
        self.check_frame.grid(row=0, column=0, padx=(400,5), pady=100, sticky="we")

        self.target_frame = tk.LabelFrame(self, text="Target output")
        self.target_frame.grid(row=0, column=1, padx=(5,400))
        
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
                textvariable=controller.target_entries[f"{phase}"]["R"],
                state="readonly"
            )
            out_red_resistance.grid(row=row_idx, column=i, padx=5, pady=2)

            out_red_reactance = tk.Entry(
                self.target_frame,
                width=10,
                textvariable=controller.target_entries[f"{phase}"]["X"],
                state="readonly"
            )
            out_red_reactance.grid(row=row_idx+1, column=i, padx=5, pady=2)
            
        tk.Button(
            self.target_frame, 
            text="Calculate", command=lambda: self.calculate_target()
            ).grid(row=self.target_frame.grid_size()[1], column=0, columnspan=4, pady=5)

    def calculate_target(self):
        # calculate target
        diff = self.controller.controller.frames[calculator].difference_entries
        try:
            for i, phase in enumerate(("R", "W", "B")):
                if phase == "R":
                    phase_name = "Red"
                elif phase == "W":
                    phase_name = "White"
                elif phase == "B":
                    phase_name = "Blue"

                R_old = self.controller.total_Z[f"{phase}"]["resistance"].get()
                R_diff = float(diff[0][f"{phase_name}"]["R"].get())
                R_new = R_old + R_diff
                self.controller.target_entries[f"{phase}"]["R"].set(R_new)

                X_old = self.controller.total_Z[f"{phase}"]["reactance"].get()
                X_diff = float(diff[0][f"{phase_name}"]["X"].get())
                X_new = X_old + X_diff
                self.controller.target_entries[f"{phase}"]["X"].set(X_new)
        except:
            messagebox.showerror("Error", "Please perform prerequisite calculations")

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
# RBank, Tower, 76MC Page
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

        self.containerRL76MC = tk.LabelFrame(self, text="76MC")
        self.containerRL76MC.grid(row=1, column=1, padx=5, pady=(0,5))
        RL76MC = RL76MCFrame(self.containerRL76MC, controller)
        RL76MC.grid(row=0, column=0)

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
        controller.create_enable(comp, self)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})
        controller.constants.setdefault(comp, {})

        # Load background image
        img = Image.open(resource_path("backgrounds/50kA.png")).resize([300, 400])
        self.bg = ImageTk.PhotoImage(img)

        RL50kA_combos = {
            "38 M-C": ["1", "2"],
            "52 M-C": ["3", "4"],
            "38 M-M": ["5"],
            "52 M-M": ["6"],
            "Bridge": ["1", "2", "3", "4", "5"]
        }

        colours = {"R": ("pink", ""),
                   "W": ("white", ""),
                   "B": ("lightblue", "")}

        positions = [
            (40, 200, 115, 205, 100, 250),
            (185, 200, 260, 205, 100, 250),
            (40, 300, 95, 305, 250, 400),
            (205, 300, 260, 305, 250, 400),
            (90, 230, 210, 235, 100, 250),
            (65, 300, 235, 305, 250, 400)
        ]

        # Frame for entering copper & monel impedance per metre values
        self.z_entry_frame = tk.LabelFrame(self, text="Impedance per metre")
        self.z_entry_frame.pack(side="top", padx=5, pady=0, ipady=5)

        prefill = [self.controller.copper, self.controller.monel38, self.controller.monel52]

        # building frame per material
        materials = ["copper", "monel38", "monel52"]

        for i in range(len(materials)):
            # capitalise for printing names
            mat = materials[i].capitalize()
            name = f"{materials[i]}"

            frame = tk.Frame(self.z_entry_frame)
            frame.pack(side="left", anchor="center", padx=10)
            
            # resistance
            tk.Label(frame, text=f"{mat}:").pack(side="left", anchor="center")
            r_entry_var = tk.StringVar()
            r_entry = tk.Entry(frame, textvariable=r_entry_var, width=8)
            r_entry.pack(side="left", anchor="center", padx=1)
            tk.Label(frame, text="+").pack(side="left", anchor="center")

            # reactance
            x_entry_var = tk.StringVar()
            x_entry = tk.Entry(frame, textvariable=x_entry_var, width=8)
            x_entry.pack(side="left", anchor="center", padx=1)
            tk.Label(frame, text="j (mΩ/m)").pack(side="left", anchor="center")

            controller.constants[comp][f"{name}_R"] = r_entry_var
            controller.constants[comp][f"{name}_X"] = x_entry_var

            r_entry_var.set(np.real(prefill[i]))
            x_entry_var.set(np.imag(prefill[i]))

            # bind enter key
            r_entry.bind("<Return>", lambda e, n=name: self.update_impedance_input(material=n))
            x_entry.bind("<Return>", lambda e, n=name: self.update_impedance_input(material=n))
        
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
            for combo_name in RL50kA_combos.keys():
                rb = tk.Radiobutton(
                    radio_frame,
                    text=combo_name,
                    variable=controller.radio_vars[phase],
                    value=combo_name,
                    width=10,
                    anchor="w",
                    command=lambda c=comp, p=phase: self.controller_select_combo(c, p, RL50kA_combos)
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
            self.controller_select_combo(comp, phase, RL50kA_combos)

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def controller_select_combo(self, comp, phase, combos):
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

    def controller_update_slider_from_entry(self, comp, phase, name):
        var = self.controller.entries[comp][phase][name]
        # print(f"called with {comp}, {phase}, {name}")
        try:
            # user's entry is in "height", convert to y
            new_y1 = int(self.height_to_y(float(var.get())))
        except Exception:
            return  # ignore invalid input

        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        # clamp to yrange
        min_y, max_y = slider["yrange"]
        new_y1 = max(min_y, min(new_y1, max_y - height))
        new_y2 = new_y1 + height

        # move this slider
        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

        # if linked, move partner too
        if name in self.controller.linked_sliders:
            partner = self.controller.linked_sliders[name]
            px1, py1, px2, py2 = self.controller.sliders[comp][phase][partner]["pos"]
            canvas.coords(self.controller.sliders[comp][phase][partner]["id"], px1, new_y1, px2, new_y2)

        # set back clamped value (as height)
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
        # print("recalculating")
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
        return 400 - height * 100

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
        controller.create_enable(comp, self)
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
        
        cores = {
            "R":{
                "turns": [
                    0,
                    0.75,
                    1.75,
                    2.75,
                    3.75,
                    4.75,
                    5.75,
                    6.75,
                    7.75,
                    8.75,
                    9.75,
                    10.75,
                    11.75,
                    12.75
                ],
                "R": [
                    0,
                    0.1275,
                    0.2975,
                    0.4675,
                    0.6375,
                    0.8075,
                    0.9775,
                    1.1475,
                    1.3175,
                    1.4875,
                    1.6575,
                    1.8275,
                    1.9975,
                    2.1675
                ],
                "X": [
                    0,
                    0.79,
                    1.51,
                    2.82,
                    4.47,
                    6.35,
                    8.36,
                    10.51,
                    12.72,
                    14.92,
                    17.31,
                    19.70,
                    22.21,
                    24.72
                ]
            },
            "W":{
                "turns": [
                    0,
                    0.75,
                    1.75,
                    2.75,
                    3.75,
                    4.75,
                    5.75,
                    6.75,
                    7.75,
                    8.75,
                    9.75,
                    10.75,
                    11.75,
                    12.75
                ],
                "R": [
                    0,
                    0.1275,
                    0.2975,
                    0.4675,
                    0.6375,
                    0.8075,
                    0.9775,
                    1.1475,
                    1.3175,
                    1.4875,
                    1.6575,
                    1.8275,
                    1.9975,
                    2.1675
                ],
                "X": [
                    0,
                    0.94,
                    1.91,
                    3.28,
                    4.96,
                    6.83,
                    8.70,
                    10.71,
                    12.95,
                    15.26,
                    17.62,
                    20.12,
                    22.62,
                    25.13
                ]
            },
            "B":{
                "turns": [
                    0,
                    0.75,
                    1.75,
                    2.75,
                    3.75,
                    4.75,
                    5.75,
                    6.75,
                    7.75,
                    8.75,
                    9.75,
                    10.75,
                    11.75,
                    12.75
                ],
                "R": [
                    0,
                    0.1275,
                    0.2975,
                    0.4675,
                    0.6375,
                    0.8075,
                    0.9775,
                    1.1475,
                    1.3175,
                    1.4875,
                    1.6575,
                    1.8275,
                    1.9975,
                    2.1675
                ],
                "X": [
                    0,
                    0.94,
                    1.91,
                    3.28,
                    4.96,
                    6.83,
                    8.70,
                    10.71,
                    12.95,
                    15.26,
                    17.62,
                    20.12,
                    22.62,
                    25.13
                ]
            },
        }

        canvas_frame = tk.Frame(self)
        canvas_frame.pack(side="left", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=210, height=280,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(cores):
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
                to=len(cores[phase]["turns"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p, cores)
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

            resistance_var.set(f"{cores[phase]["R"][int(self.controller.entries["RL20kA"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{cores[phase]["X"][int(self.controller.entries["RL20kA"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase, cores):
        turns = cores[phase]["turns"][int(val)]
        r_var = cores[phase]["R"][int(val)]
        x_var = cores[phase]["X"][int(val)]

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
        controller.create_enable(comp, self)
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
        
        cores = {
            "R":{
                "turns": [
                    0,
                    1,
                    2,
                    3,
                    4,
                    5,
                    6,
                    7,
                    8,
                    9,
                    10,
                    11,
                    12,
                    13,
                    14,
                    15,
                    16,
                    17,
                    18,
                    19,
                    20,
                    21,
                    22,
                    23,
                    24,
                    25,
                    26,
                    27,
                    28,
                    29,
                    30,
                    31,
                    32,
                    33,
                    34,
                    35,
                    36,
                    37,
                    38,
                    39,
                    40,
                    41,
                    42,
                    43,
                    44,
                    45,
                    46,
                    47
                ],
                "R": [
                    0.000,
                    0.485,
                    0.970,
                    1.455,
                    1.940,
                    2.425,
                    2.910,
                    3.395,
                    3.880,
                    4.365,
                    4.850,
                    5.335,
                    5.820,
                    6.305,
                    6.790,
                    7.275,
                    7.760,
                    8.245,
                    8.730,
                    9.215,
                    9.700,
                    10.185,
                    10.670,
                    11.155,
                    11.640,
                    12.125,
                    12.610,
                    13.095,
                    13.580,
                    14.065,
                    14.550,
                    15.035,
                    15.520,
                    16.005,
                    16.490,
                    16.975,
                    17.460,
                    17.945,
                    18.430,
                    18.915,
                    19.400,
                    19.885,
                    20.370,
                    20.855,
                    21.340,
                    21.825,
                    22.310,
                    22.795
                ],
                "X": [
                    0,
                    0.75,
                    2.21,
                    4.12,
                    6.70,
                    9.57,
                    13.01,
                    16.60,
                    20.68,
                    24.76,
                    29.44,
                    33.04,
                    37.67,
                    42.55,
                    47.73,
                    53.10,
                    58.60,
                    64.21,
                    69.92,
                    75.64,
                    81.38,
                    87.25,
                    93.25,
                    99.34,
                    105.49,
                    111.94,
                    116.10,
                    122.30,
                    129.04,
                    136.30,
                    143.60,
                    150.91,
                    158.22,
                    165.39,
                    172.56,
                    179.94,
                    187.31,
                    193.91,
                    201.11,
                    201.11,
                    201.11,
                    201.11,
                    201.11,
                    201.11,
                    201.11,
                    201.11,
                    201.11,
                    201.11
                ]
            },
            "W":{
                "turns": [
                    0,
                    1,
                    2,
                    3,
                    4,
                    5,
                    6,
                    7,
                    8,
                    9,
                    10,
                    11,
                    12,
                    13,
                    14,
                    15,
                    16,
                    17,
                    18,
                    19,
                    20,
                    21,
                    22,
                    23,
                    24,
                    25,
                    26,
                    27,
                    28,
                    29,
                    30,
                    31,
                    32,
                    33,
                    34,
                    35,
                    36,
                    37,
                    38,
                    39,
                    40,
                    41,
                    42,
                    43,
                    44,
                    45,
                    46,
                    47,
                    48,
                    49
                ],
                "R": [
                    0.00,
                    0.49,
                    0.97,
                    1.46,
                    1.94,
                    2.43,
                    2.91,
                    3.40,
                    3.88,
                    4.37,
                    4.85,
                    5.34,
                    5.82,
                    6.31,
                    6.79,
                    7.28,
                    7.76,
                    8.25,
                    8.73,
                    9.22,
                    9.70,
                    10.19,
                    10.67,
                    11.16,
                    11.64,
                    12.13,
                    12.61,
                    13.10,
                    13.58,
                    14.07,
                    14.55,
                    15.04,
                    15.52,
                    16.01,
                    16.49,
                    16.98,
                    17.46,
                    17.95,
                    18.43,
                    18.92,
                    19.40,
                    19.89,
                    20.37,
                    20.86,
                    21.34,
                    21.83,
                    22.31,
                    22.80,
                    23.28,
                    23.77
                ],
                "X": [
                    0.00 ,
                    0.76 ,
                    2.01 ,
                    3.71 ,
                    5.80 ,
                    8.40 ,
                    11.48 ,
                    14.76 ,
                    18.42 ,
                    22.33 ,
                    26.84 ,
                    31.40 ,
                    36.08 ,
                    40.80 ,
                    45.92 ,
                    51.40 ,
                    56.91 ,
                    62.45 ,
                    68.05 ,
                    73.85 ,
                    79.86 ,
                    86.10 ,
                    92.44 ,
                    98.59 ,
                    106.17 ,
                    112.32 ,
                    112.32 ,
                    124.61 ,
                    131.43 ,
                    137.91 ,
                    144.39 ,
                    151.44 ,
                    158.48 ,
                    165.13 ,
                    171.77 ,
                    176.88 ,
                    185.99 ,
                    193.00 ,
                    200.00 ,
                    207.16 ,
                    214.32 ,
                    221.47 ,
                    228.61 ,
                    235.64 ,
                    242.67 ,
                    249.54 ,
                    256.40 ,
                    262.48 ,
                    262.48 ,
                    262.48 
                ]
            },
            "B":{
                "turns": [
                    0,
                    1,
                    2,
                    3,
                    4,
                    5,
                    6,
                    7,
                    8,
                    9,
                    10,
                    11,
                    12,
                    13,
                    14,
                    15,
                    16,
                    17,
                    18,
                    19,
                    20,
                    21,
                    22,
                    23,
                    24,
                    25,
                    26,
                    27,
                    28,
                    29,
                    30,
                    31,
                    32,
                    33,
                    34,
                    35,
                    36,
                    37,
                    38,
                    39,
                    40,
                    41,
                    42,
                    43,
                    44,
                    45,
                    46,
                    47
                ],
                "R": [
                    0.00,
                    0.49,
                    0.99,
                    1.48,
                    1.97,
                    2.47,
                    2.96,
                    3.45,
                    3.94,
                    4.44,
                    4.93,
                    5.42,
                    5.92,
                    6.41,
                    6.90,
                    7.40,
                    7.89,
                    8.38,
                    8.87,
                    9.37,
                    9.86,
                    10.35,
                    10.85,
                    11.34,
                    11.83,
                    12.33,
                    12.82,
                    13.31,
                    13.80,
                    14.30,
                    14.79,
                    15.28,
                    15.76,
                    16.27,
                    16.76,
                    17.26,
                    17.75,
                    18.24,
                    18.73,
                    19.23,
                    19.72,
                    20.21,
                    20.71,
                    21.20,
                    21.69,
                    22.19,
                    22.68,
                    23.17
                ],
                "X": [
                    0.00 ,
                    0.88 ,
                    2.17 ,
                    4.11 ,
                    6.25 ,
                    9.02 ,
                    12.02 ,
                    15.59 ,
                    19.28 ,
                    23.20 ,
                    27.52 ,
                    32.10 ,
                    36.76 ,
                    41.70 ,
                    46.82 ,
                    52.10 ,
                    57.50 ,
                    63.03 ,
                    68.62 ,
                    74.50 ,
                    80.58 ,
                    86.70 ,
                    92.95 ,
                    99.40 ,
                    105.15 ,
                    111.60 ,
                    118.14 ,
                    124.94 ,
                    131.76 ,
                    138.60 ,
                    145.48 ,
                    152.40 ,
                    159.32 ,
                    166.21 ,
                    173.09 ,
                    180.20 ,
                    187.30 ,
                    194.22 ,
                    194.22 ,
                    208.75 ,
                    215.82 ,
                    222.38 ,
                    228.93 ,
                    236.19 ,
                    243.44 ,
                    250.07 ,
                    256.70 ,
                    263.37 
                ]
            },
        }

        canvas_frame = tk.Frame(self)
        canvas_frame.pack(side="left", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=210, height=280,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(cores):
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
                to=len(cores[phase]["turns"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p, cores)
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

            resistance_var.set(f"{cores[phase]["R"][int(self.controller.entries["RL8kA"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{cores[phase]["X"][int(self.controller.entries["RL8kA"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase, cores):
        turns = cores[phase]["turns"][int(val)]
        r_var = cores[phase]["R"][int(val)]
        x_var = cores[phase]["X"][int(val)]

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
        controller.create_enable(comp, self)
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
        
        cores = {
            "R": {
                "R": [0, 0.028089888, 0.046067416, 0.064044944, 0.1],
                "X": [0, 88.20224719, 144.6516854, 201.1011236, 314],
                "taps": [0, 25, 41, 57, 89]
            },
            "W": {
                "R": [0, 0.028089888, 0.046067416, 0.064044944, 0.071910112, 0.1],
                "X": [0, 88.20224719, 144.6516854, 201.1011236, 225.7977528, 314],
                "taps": [0, 25, 41, 57, 64, 89]
            },
            "B": {
                "R": [0, 0.028089888, 0.046067416, 0.064044944, 0.1],
                "X": [0, 88.20224719, 144.6516854, 201.1011236, 314],
                "taps": [0, 25, 41, 57, 89]
            },
        }

        canvas_frame = tk.Frame(self)
        canvas_frame.pack(side="left", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=210, height=280,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(cores):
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
                to=len(cores[phase]["taps"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p, cores)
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

            resistance_var.set(f"{cores[phase]["R"][int(self.controller.entries["RLRedInduct"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{cores[phase]["X"][int(self.controller.entries["RLRedInduct"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var

    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase, cores):
        turns = cores[phase]["taps"][int(val)]
        r_var = cores[phase]["R"][int(val)]
        x_var = cores[phase]["X"][int(val)]

        self.controller.entries["RLRedInduct"][phase]["turns"].set(turns)
        self.controller.output["RLRedInduct"][phase]["resistance"].set(f"{r_var:.2f}")
        self.controller.output["RLRedInduct"][phase]["reactance"].set(f"{x_var:.2f}")

        self.controller.calc_total_impedance(phase)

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
        controller.create_enable(comp, self)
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
        
        self.resistors = {
                "R": {
                "switch": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
                "R": [10.903, 6.726, 3.245, 1.62, 0.974, 0.5066, 0.236, 0.115, 0.0521, 0.0308, 0.0165],
                "siemens": [0.09172, 0.14868, 0.30817, 0.61728, 1.02669, 1.97394, 4.23729, 8.69565, 19.1939, 32.4675, 60.6061]
            },
            "W": {
                "switch": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
                "R": [7.72, 4.827, 2.858, 1.504, 0.949, 0.487, 0.232, 0.112, 0.0552, 0.0284, 0.0141],
                "siemens": [0.12953, 0.20717, 0.3499, 0.66489, 1.05374, 2.05339, 4.31034, 8.92857, 18.1159, 35.2113, 70.922]
            },
            "B": {
                "switch": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
                "R": [7.72, 4.827, 3.04, 1.56, 0.974, 0.506, 0.232, 0.119, 0.055, 0.03, 0.0142],
                "siemens": [0.12953, 0.20717, 0.32895, 0.64103, 1.02669, 1.97628, 4.31034, 8.40336, 18.1818, 33.3333, 70.4225]
            },
        }

        canvas_frame = tk.Frame(self)
        canvas_frame.pack(side="top", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=280, height=210,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="top")
        canvas.grid_propagate(False)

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
                print(name)

                var = tk.BooleanVar()
                toggle = tk.Checkbutton(
                    switch_frame,
                    variable=var,
                    text=name,
                    command=lambda p=phase: self.calc_impedance(p, self.resistors),
                    indicatoron=False,
                    onvalue=True,
                    offvalue=False,
                    relief="raised",
                    bg=colours[f"{phase}"][1],
                    selectcolor=colours[f"{phase}"][0],
                    width=10
                )
                toggle.pack(side="top", pady=2)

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
        conductance = 0
        for i, switch in enumerate(self.resistors[f"{phase}"]["switch"]):
            # print(i, name)
            if self.controller.entries["RBank"][phase][f"S-{switch}"].get() == True:
                conductance = conductance + self.resistors[f"{phase}"]["siemens"][i-1]
        
        try:
            resistance = (1/conductance)*1000
            self.controller.output["RBank"][phase]["resistance"].set(f"{resistance:.4f}")
        except:
            self.controller.output["RBank"][phase]["resistance"].set("Open")
        
        self.controller.calc_total_impedance(phase)

# ------------------------
# 76Monel Simulation Page
# ------------------------
class RL76MCFrame(tk.Frame):
    def __init__(self, parent, controller: simulator):
        super().__init__(parent)
        self.controller = controller
        comp = "RL76MC"
        self.controller.components[comp] = self

        # Register storage for this config
        controller.create_enable(comp, self)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})
        controller.constants.setdefault(comp, {})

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
        self.body_frame.pack(side="top", ipadx=5, ipady=5)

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
            new_x1 = int(self.height_to_x(float(var.get())))
        except Exception:
            return  # ignore invalid input

        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        width = x2 - x1

        # clamp to yrange
        min_x, max_x = slider["xrange"]
        new_x1 = max(min_x, min(new_x1, max_x - width))
        new_x2 = new_x1 + width

        # move this slider
        canvas.coords(slider["id"], new_x1, y1, new_x2, y2)

        # set back clamped value (as height)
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
                return float(self.controller.entries["RL76MC"][phase][name].get())
            except Exception:
                return 0.0
            
        R = 0.135

        W = read_H(f"{phase}1")

        Z = R*W

        # set outputs safely
        rvar = self.controller.output["RL76MC"][phase]["resistance"]
        xvar = self.controller.output["RL76MC"][phase]["reactance"]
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
        controller.create_enable(comp, self)
        controller.sliders.setdefault(comp, {})
        controller.entries.setdefault(comp, {})
        controller.output.setdefault(comp, {})
        controller.frames.setdefault(comp, {})
        controller.constants.setdefault(comp, {})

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
        self.body_frame.pack(side="top", ipadx=5, ipady=5)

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
            new_y1 = int(self.height_to_y(float(var.get())))
        except Exception:
            return  # ignore invalid input

        slider = self.controller.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        # clamp to yrange
        min_y, max_y = slider["yrange"]
        new_y1 = max(min_y, min(new_y1, max_y - height))
        new_y2 = new_y1 + height

        # move this slider
        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

        # set back clamped value (as height)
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
        return 240 - height * 52.75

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
        controller.create_enable(comp, self)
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
        
        cores = {
            "R":{
                "turns": [
                    0,
                    1,
                    2,
                    3
                ],
                "R": [
                    0,
                    0.045,
                    0.091,
                    0.134
                ],
                "X": [
                    0,
                    0.134,
                    0.519,
                    1.140
                ]
            },
            "W":{
                "turns": [
                    0,
                    1,
                    2,
                    3
                ],
                "R": [
                    0,
                    0.045,
                    0.091,
                    0.134
                ],
                "X": [
                    0,
                    0.134,
                    0.519,
                    1.140
                ]
            },
            "B":{
                "turns": [
                    0,
                    1,
                    2,
                    3
                ],
                "R": [
                    0,
                    0.045,
                    0.091,
                    0.134
                ],
                "X": [
                    0,
                    0.134,
                    0.519,
                    1.140
                ]
            },
        }

        canvas_frame = tk.Frame(self)
        canvas_frame.pack(side="left", anchor="center")

        canvas = tk.Canvas(canvas_frame, width=210, height=280,
                            relief=tk.SUNKEN, bd=1, background="white")
        canvas.create_image(0, 0, image=self.bg, anchor="nw")
        canvas.pack(side="left")
        canvas.grid_propagate(False)

        for i, phase in enumerate(cores):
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
                to=len(cores[phase]["turns"])-1,
                orient="vertical",
                troughcolor=colours[f"{phase}"],
                length=140,
                width=40,
                sliderlength=20,
                showvalue=False,
                variable=scalevar,
                command=lambda var, p=phase: self.update_value_from_scale(var, p, cores)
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

            resistance_var.set(f"{cores[phase]["R"][int(self.controller.entries["RLWheel"][phase]["turns"].get())]:.2f}")
            reactance_var.set(f"{cores[phase]["X"][int(self.controller.entries["RLWheel"][phase]["turns"].get())]:.2f}")

            controller.output[comp][phase]["resistance"] = resistance_var
            controller.output[comp][phase]["reactance"] = reactance_var
    # ------------------------
    # Page-level delegated methods (operating against controller storage)
    # ------------------------
    def update_value_from_scale(self, val, phase, cores):
        turns = cores[phase]["turns"][int(val)]
        r_var = cores[phase]["R"][int(val)]
        x_var = cores[phase]["X"][int(val)]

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
    app = simulator(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
