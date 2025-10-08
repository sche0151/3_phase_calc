import tkinter as tk
from PIL import Image, ImageTk


class simulator(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.name = "3 Phase Impedance Simulator"

        # Load background image
        self.img = Image.open("Internship/3_phase_calc/50kA.png").resize([300, 500])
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

        # phase frames
        self.frames = {}
        self.sliders = {}
        self.phase_canvases = {}

        colours = {"R": ("red", "darkred"),
                "W": ("white", "darkgray"),
                "B": ("blue", "darkblue")}

        positions = [(70, 200, 130, 205, 200, 240),
                    (100, 250, 200, 255, 240, 260),
                    (100, 300, 200, 305, 290, 330),
                    (100, 350, 200, 355, 340, 390)]

        # Build one frame per phase
        for phase in ("R", "W", "B"):
            frame = tk.Frame(self.RL50kA_frame)
            frame.grid(row=0, column=0)
            self.frames["50kA"][phase] = frame

            check_frame = tk.Frame(self.RL50kA_frame)
            check_frame.grid(row=0, column=1)

            canvas = tk.Canvas(frame, width=300, height=500, highlightthickness=0)
            canvas.create_image(0, 0, image=self.bg, anchor="nw")
            canvas.pack(fill="both", expand=True)
            self.phase_canvases["50kA"][phase] = canvas

            active_colour, inactive_colour = colours[phase]

            # sliders for this phase
            for i, pos in enumerate(positions, start=1):
                name = f"{phase}{i}"
                slider = canvas.create_rectangle(*pos[0:4], fill=inactive_colour, outline="black")
                self.sliders["50kA"][name] = {"canvas": canvas,
                                    "id": slider,
                                    "active": False,
                                    "colours": (active_colour, inactive_colour),
                                    "pos": pos[0:4],
                                    "yrange": pos[4:]}
                # Bind mouse events
                canvas.tag_bind(slider, "<B1-Motion>", lambda e, n=name: self.drag_slider("50kA", n, e))

                # BooleanVar linked to checkbox
                var = tk.BooleanVar(value=False)
                self.check_vars[name] = var
                cb = tk.Checkbutton(check_frame, text=f"{phase}{i}", variable=var,
                                    command=lambda n=name: self.toggle_from_checkbox("50kA", n))
                cb.pack(anchor="w")

        # Start with Red visible
        self.show_phase("R")


    def toggle_from_checkbox(self, component, name):
        """Toggle slider from checkbox"""
        slider = self.sliders[component][name]
        slider["active"] = self.check_vars[name].get()
        self.update_slider_colour(component, name)

    def update_slider_colour(self, component, name):
        slider = self.sliders[component][name]
        active_colour, inactive_colour = slider["colours"]
        colour = active_colour if slider["active"] else inactive_colour
        slider["canvas"].itemconfig(slider["id"], fill=colour)

    def drag_slider(self, component, name, event):
        slider = self.sliders[component][name]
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
        """Raise the requested phase frame"""
        self.frames[phase].tkraise()

    def get_all_positions(self, component):
        """Return current positions and states of all sliders"""
        out = {}
        for name, slider in self.sliders[component].items():
            coords = slider["canvas"].coords(slider["id"])
            out[name] = {"coords": coords, "active": slider["active"]}
        return out
    
    

# Local test only (this part won’t run if imported)
if __name__ == "__main__":
    root = tk.Tk()
    app = simulator(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
