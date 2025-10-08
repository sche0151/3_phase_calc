import tkinter as tk
from PIL import Image, ImageTk
import sys
import os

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

        # Load background image
        self.img = Image.open(resource_path("backgrounds/50kA.png")).resize([300, 500])
        self.bg = ImageTk.PhotoImage(self.img)

        # main frame
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(side="top", padx=10, pady=10)

        # Control buttons
        button_frame = tk.Frame(self.main_frame)
        button_frame.pack(side="top", pady=10)
        tk.Button(button_frame, text="Show Red", command=lambda: self.show_phase("R")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Show White", command=lambda: self.show_phase("W")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Show Blue", command=lambda: self.show_phase("B")).pack(side="left", padx=5)

        # container for all phases
        self.RL50kA_frame = tk.Frame(self.main_frame)
        self.RL50kA_frame.pack(side="top", padx=10, pady=10, expand=True)

        self.RL50kA_combos = {
            "Combo1": ["1", "2"],             # only slider 1 active
            "Combo2": ["3", "4"],        # sliders 2 and 3 active
            "Combo3": ["1", "4"],        # sliders 1 and 4 active
            "Combo4": ["1", "2", "3"],   # sliders 1, 2, 3 active
            "Combo5": ["1", "2", "3", "4"]  # all active
        }

        self.linked_sliders = {
            "R1": "R2",   # R1 is linked with R2
            "R2": "R1",   # and vice versa
            "R3": "R4",   
            "R4": "R3"
        }

        # Nested dicts
        self.frames = {}
        self.sliders = {}
        self.phase_canvases = {}
        self.radio_vars = {}

        colours = {"R": ("red", ""),
                "W": ("gray", ""),
                "B": ("blue", "")}

        positions = [(70, 200, 140, 207, 150, 240),
                    (160, 200, 230, 207, 150, 240),
                    (70, 300, 140, 307, 300, 340),
                    (160, 300, 230, 307, 300, 340),
                    (100, 250, 200, 257, 300, 340),
                    (100, 300, 200, 307, 290, 330),
                    (100, 350, 200, 357, 340, 390)]

        # Build one frame per phase
        for comp in self.components:
            self.frames[comp] = {}
            self.sliders[comp] = {}
            self.phase_canvases[comp] = {}

        for phase in ("R", "W", "B"):
            phase_frame = tk.LabelFrame(self.RL50kA_frame, text="50kA")
            phase_frame.grid(row=0, column=0)
            self.frames["50kA"][phase] = phase_frame

            canvas = tk.Canvas(phase_frame, width=300, height=500, highlightthickness=0)
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.grid(row=0, column=0, rowspan=2)
            self.phase_canvases["50kA"][phase] = canvas

            self.sliders["50kA"][phase] = {}

            # radio button panel
            radio_frame = tk.Frame(phase_frame)
            radio_frame.grid(row=0, column=1)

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
                    command=lambda c="50kA", p=phase: self.select_combo(c, p)
                )
                rb.pack(anchor="w")

        # Start with Red visible
        self.show_phase("R")


    def toggle_slider(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        slider["active"] = not slider["active"]
        self.check_vars[comp][phase][name].set(slider["active"])
        self.update_slider_colour(comp, phase, name)

    def select_combo(self, comp, phase):
        selected_combo = self.radio_vars[phase].get()
        active_list = self.RL50kA_combos.get(selected_combo, [])

        for name, slider in self.sliders[comp][phase].items():
            # name looks like "R1", so compare only the number part
            index = name[1:]  
            slider["active"] = index in active_list
            self.update_slider_colour(comp, phase, name)

    def update_slider_colour(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        active_colour, inactive_colour = slider["colours"]
        colour = active_colour if slider["active"] else inactive_colour
        slider["canvas"].itemconfig(slider["id"], fill=colour)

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

        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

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
    
    

# Local test only (this part won’t run if imported)
if __name__ == "__main__":
    root = tk.Tk()
    app = simulator(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
