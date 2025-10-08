import tkinter as tk
from PIL import Image, ImageTk
import sys
import os
import numpy as np

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and PyInstaller """
    try:
        # PyInstaller stores files in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class simulator(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.name = "3 Phase Impedance Simulator"

        # Define available components (fault levels)
        self.components = ["50kA"]

        self.copper = 0.015 + 0.5j
        self.monel38 = 0.87 + 0.26j
        self.monel52 = 0.48 + 0.38j

        # Load background image
        self.img = Image.open(resource_path("backgrounds/50kA.png")).resize([300, 400])
        self.bg = ImageTk.PhotoImage(self.img)

        # main frame
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(side="top", padx=10, pady=10)

        # Control buttons
        # button_frame = tk.Frame(self.main_frame)
        # button_frame.pack(side="top", pady=10)
        # tk.Button(button_frame, text="Red Phase", width=10, background="pink", command=lambda: self.show_phase("R")).pack(side="left", padx=5)
        # tk.Button(button_frame, text="White Phase", width=10, background="white", command=lambda: self.show_phase("W")).pack(side="left", padx=5)
        # tk.Button(button_frame, text="Blue Phase", width=10, background="lightblue", command=lambda: self.show_phase("B")).pack(side="left", padx=5)

        # container for all phases
        self.RL50kA_frame = tk.Frame(self.main_frame)
        self.RL50kA_frame.pack(side="top", padx=10, pady=10, expand=True)

        self.RL50kA_combos = {
            "38 M-C": ["1", "2"],
            "52 M-C": ["3", "4"],
            "38 M-M": ["5"],
            "52 M-M": ["6"],
            "Bridge": ["1", "2", "3", "4", "5"]
        }

        self.linked_sliders = {
            "R1": "R2",   # R1 is linked with R2
            "R2": "R1",   # and vice versa
            "R3": "R4",   
            "R4": "R3",
            "W1": "W2",
            "W2": "W1",   
            "W3": "W4",   
            "W4": "W3",
            "B1": "B2",   
            "B2": "B1",   
            "B3": "B4",   
            "B4": "B3",
        }

        # Nested dicts
        self.frames = {}
        self.sliders = {}
        self.phase_canvases = {}
        self.radio_vars = {}
        self.entries = {}
        self.output = {}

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

        # Build one frame per phase
        for comp in self.components:
            self.frames[comp] = {}
            self.sliders[comp] = {}
            self.phase_canvases[comp] = {}
            self.entries[comp] = {}
            self.output[comp] ={}

        '''
        BUILDING FOR EACH PHASE
        '''
        for phase in ("R", "W", "B"):
            phase_frame = tk.LabelFrame(self.RL50kA_frame, text="50kA")
            phase_frame.pack(side="left", padx=10)
            self.frames["50kA"][phase] = phase_frame
            self.entries["50kA"][phase] = {}
            self.output["50kA"][phase] = {}

            canvas = tk.Canvas(phase_frame, width=300, height=400, relief=tk.SUNKEN, bd=1, background="white")
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.grid(row=0, column=0, rowspan=3)
            canvas.grid_propagate(False)
            self.phase_canvases["50kA"][phase] = canvas

            self.sliders["50kA"][phase] = {}






            # radio button panel
            radio_frame = tk.LabelFrame(phase_frame, text="Configuration")
            radio_frame.grid(row=0, column=1, padx=5)

            # shared variable for all radios in this phase
            self.radio_vars[phase] = tk.StringVar(value="")

            active_colour, inactive_colour = colours[phase]

            # sliders for this phase
            for i, pos in enumerate(positions, start=1):
                name = f"{phase}{i}"
                slider = canvas.create_rectangle(*pos[0:4], fill=inactive_colour, outline="")
                self.sliders["50kA"][phase][name] = {"canvas": canvas,
                                    "id": slider,
                                    "active": False,
                                    "colours": (active_colour, inactive_colour),
                                    "pos": pos[0:4],
                                    "yrange": pos[4:]}
                
                # Bind mouse events
                canvas.tag_bind(slider, "<B1-Motion>", lambda e, n=name, c="50kA", p=phase: self.drag_slider(c, p, n, e))

            # radio button
            for combo_name, active_list in self.RL50kA_combos.items():
                rb = tk.Radiobutton(
                    radio_frame,
                    text=combo_name,
                    variable=self.radio_vars[phase],
                    value=combo_name,
                    width=10,
                    anchor="w",
                    command=lambda c="50kA", p=phase: self.select_combo(c, p)
                )
                rb.pack(anchor="w", side="top", padx=10)






            # Entry box panel for direct slider control
            entries_frame = tk.LabelFrame(phase_frame, text="Link Heights")
            entries_frame.grid(row=1, column=1, padx=5, sticky="n")

            added = set()  # track linked sliders we’ve already handled
            for name, slider in self.sliders["50kA"][phase].items():
                if name in added:
                    continue  # skip partner if already processed

                entry_var = tk.StringVar()
                entry = tk.Entry(entries_frame, textvariable=entry_var, width=10)
                entry.pack(anchor="center", pady=5)

                # initialize with current y-position
                y1 = slider["canvas"].coords(slider["id"])[1]
                entry_var.set(round(self.y_to_height(int(y1)), 2))

                # bind enter key
                entry.bind("<Return>", lambda e, n=name, c="50kA", p=phase: self.update_slider_from_entry(c, p, n))

                self.entries["50kA"][phase][name] = entry_var

                # if linked, share the same entry variable
                if name in self.linked_sliders:
                    partner = self.linked_sliders[name]
                    self.entries["50kA"][phase][partner] = entry_var
                    added.add(partner)
                added.add(name)




            # Output
            output_frame = tk.LabelFrame(phase_frame, text="Impedance")
            output_frame.grid(row=2, column=1, padx=5, sticky='n')
            
            resistance_var = tk.StringVar()
            tk.Label(output_frame, text="R (mΩ)").grid(row=0, column=0)
            resistance = tk.Entry(output_frame, textvariable=resistance_var, width=10, state="readonly")
            resistance.grid(row=0, column=1, padx=2, pady=2, sticky="n")

            reactance_var = tk.StringVar()
            tk.Label(output_frame, text="X (mΩ)").grid(row=1, column=0)
            reactance = tk.Entry(output_frame, textvariable=reactance_var, width=10, state="readonly")
            reactance.grid(row=1, column=1, padx=2, pady=2, sticky="n")

            self.output["50kA"][phase]["resistance"] = resistance_var
            self.output["50kA"][phase]["reactance"] = reactance_var

            
            # Start with 38 monel copper selected
            self.radio_vars[phase].set("38 M-C")
            self.select_combo("50kA", phase)

        # Start with Red visible
        self.show_phase("R")

        # print(self.output)

    '''
    Functions
    '''

    def select_combo(self, comp, phase):
        selected_combo = self.radio_vars[phase].get()
        # print(selected_combo)
        active_list = self.RL50kA_combos.get(selected_combo, [])

        for name, slider in self.sliders[comp][phase].items():
            # name looks like "R1", so compare only the number part
            index = name[1:]  
            slider["active"] = index in active_list
            self.update_slider_colour(comp, phase, name)

    def update_slider_colour(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        active_colour, inactive_colour = slider["colours"]
         
        if slider["active"]:
            colour = active_colour
            border = "black"
        else:
            colour = inactive_colour
            border = ""
        slider["canvas"].itemconfig(slider["id"], fill=colour, outline=border)

    def drag_slider(self, comp, phase, name, event):
        slider = self.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        # Constrain Y motion
        min_y = slider["yrange"][0]
        max_y = slider["yrange"][1]
        new_y1 = max(min_y, min(event.y, max_y - height))
        new_y2 = new_y1 + height

        # Move the main slider
        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

        # If linked, move its partner too
        if name in self.linked_sliders:
            partner = self.linked_sliders[name]
            partner_slider = self.sliders[comp][phase][partner]
            px1, py1, px2, py2 = partner_slider["pos"]  # use original x coords
            canvas.coords(partner_slider["id"], px1, new_y1, px2, new_y2)
        
        # update entry boxes
        self.update_entries_from_slider(comp, phase, name)

    def update_slider_from_entry(self, comp, phase, name):
        var = self.entries[comp][phase][name]
        try:
            new_y1 = self.height_to_y(float(var.get()))
        except ValueError:
            return  # ignore invalid input


        slider = self.sliders[comp][phase][name]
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
        if name in self.linked_sliders:
            partner = self.linked_sliders[name]
            px1, py1, px2, py2 = self.sliders[comp][phase][partner]["pos"]
            canvas.coords(self.sliders[comp][phase][partner]["id"], px1, new_y1, px2, new_y2)

        # update entry var to reflect clamped position
        var.set(round(self.y_to_height(int(new_y1)), 2))

        self.calc_impedance(comp, phase)
        

    def update_entries_from_slider(self, comp, phase, name):
        """Update the Entry box corresponding to a slider (or linked slider)."""
        slider = self.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])

        output_y = self.y_to_height(y1)

        # Update this slider's entry
        if comp in self.entries and phase in self.entries[comp] and name in self.entries[comp][phase]:
            self.entries[comp][phase][name].set(round(float(output_y), 2))

        # Update linked slider entry if any
        if name in self.linked_sliders:
            partner = self.linked_sliders[name]
            if partner in self.entries[comp][phase]:
                self.entries[comp][phase][partner].set(round(float(output_y), 2))

        self.calc_impedance(comp, phase)


    def y_to_height(self, y):
        return 4 - y/100

    def height_to_y(self, height):
        return 400 - height*100


    def show_phase(self, phase):
        for comp in self.components:
            self.frames[comp][phase].tkraise()

    def get_positions(self, comp):
        out = {}
        for phase in ("R", "W", "B"):
            out[phase] = {}
            for name, slider in self.sliders[comp][phase].items():
                coords = slider["canvas"].coords(slider["id"])
                out[comp][phase][name] = {
                    "coords": coords,
                    "active": slider["active"],
                    "checked": self.check_vars[comp][phase][name].get()
                }
        return out
    
    def calc_impedance(self, comp, phase):
        if phase == "W":
            copperH = 4.3
        else:
            copperH = 4

        if comp == "50kA":
            configuration = self.radio_vars[phase].get()
            if configuration == "38 M-C":
                H = float(self.entries[comp][phase][f"{phase}1"].get())
                Z = (H-1.5)*self.monel38 + 1.5*self.monel52 + (copperH-H)*self.copper
                self.output[comp][phase]["resistance"].set(round(np.real(Z), 4))
                self.output[comp][phase]["reactance"].set(round(np.imag(Z), 4))
            elif configuration == "52 M-C":
                H = float(self.entries[comp][phase][f"{phase}3"].get())
                Z = H*self.monel52 + (copperH-H)*self.copper
                self.output[comp][phase]["resistance"].set(round(np.real(Z), 4))
                self.output[comp][phase]["reactance"].set(round(np.imag(Z), 4))
            elif configuration == "38 M-M":
                H = float(self.entries[comp][phase][f"{phase}5"].get())
                Z = (H-1.5)*self.monel38 + 1.5*self.monel52
                self.output[comp][phase]["resistance"].set(round(np.real(Z), 4))
                self.output[comp][phase]["reactance"].set(round(np.imag(Z), 4))
            elif configuration == "52 M-M":
                H = float(self.entries[comp][phase][f"{phase}6"].get())
                Z = H*self.monel52
                self.output[comp][phase]["resistance"].set(round(np.real(Z), 4))
                self.output[comp][phase]["reactance"].set(round(np.imag(Z), 4))
            else:
                H1 = float(self.entries[comp][phase][f"{phase}1"].get())
                H3 = float(self.entries[comp][phase][f"{phase}3"].get())
                H5 = float(self.entries[comp][phase][f"{phase}5"].get())

                if H1 > H5:
                    Z1 = H3*self.monel52/2
                    Z2 = ((1.5-H3)*self.monel52 + (H5-1.5)*self.monel38)/2
                    Z3 = ((H1-H3)*self.copper + (H1-H5)*self.monel38)/2

                    Z23 = 1 / (1/Z2 + 1/Z3)
                    Z = (Z1 + Z23) * 2

                    self.output[comp][phase]["resistance"].set(round(np.real(Z), 4))
                    self.output[comp][phase]["reactance"].set(round(np.imag(Z), 4))
                else:
                    Z1 = H3*self.monel52/2
                    Z2 = ((1.5-H3)*self.monel52 + (H5-1.5)*self.monel38)/2
                    Z3 = (H1-H3)*self.copper/2
                    Z4 = (H5-H1)*self.monel38/2

                    Z23 = 1 / (1/Z2 + 1/Z3)
                    Z = (Z1 + Z23 + Z4) * 2
                    self.output[comp][phase]["resistance"].set(round(np.real(Z), 4))
                    self.output[comp][phase]["reactance"].set(round(np.imag(Z), 4))
        elif comp == "20kA":
            return
            

# Local test only (this part won’t run if imported)
if __name__ == "__main__":
    root = tk.Tk()
    app = simulator(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
