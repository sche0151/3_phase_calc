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

        # Nested dicts
        self.frames = {}
        self.sliders = {}
        self.phase_canvases = {}
        self.check_vars = {}

        colours = {"R": ("red", ""),
                "W": ("gray", ""),
                "B": ("blue", "")}

        positions = [(70, 200, 130, 205, 200, 240),
                    (100, 250, 200, 255, 240, 260),
                    (100, 300, 200, 305, 290, 330),
                    (100, 350, 200, 355, 340, 390)]

        # Build one frame per phase
        for comp in self.components:
            self.frames[comp] = {}
            self.sliders[comp] = {}
            self.phase_canvases[comp] = {}
            self.check_vars[comp] = {}

        for phase in ("R", "W", "B"):
            phase_frame = tk.LabelFrame(self.RL50kA_frame, text="50kA")
            phase_frame.grid(row=0, column=0)
            self.frames["50kA"][phase] = phase_frame

            canvas = tk.Canvas(phase_frame, width=300, height=500, highlightthickness=0)
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.pack(side="left", fill="both", expand=True)
            self.phase_canvases["50kA"][phase] = canvas

            self.sliders["50kA"][phase] = {}
            self.check_vars["50kA"][phase] = {}

            # checkbox panel
            check_frame = tk.Frame(phase_frame)
            check_frame.pack(side="right", padx=5)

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

                # BooleanVar linked to checkbox
                var = tk.BooleanVar(value=False)
                self.check_vars["50kA"][phase][name] = var
                cb = tk.Checkbutton(check_frame, text=name, variable=var, width=10,
                                    command=lambda n=name, c=comp, p=phase: self.toggle_from_checkbox(c, p, n))
                cb.pack(anchor="w")

        # Start with Red visible
        self.show_phase("R")


    def toggle_slider(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        slider["active"] = not slider["active"]
        self.check_vars[comp][phase][name].set(slider["active"])
        self.update_slider_colour(comp, phase, name)

    def toggle_from_checkbox(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        slider["active"] = self.check_vars[comp][phase][name].get()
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
