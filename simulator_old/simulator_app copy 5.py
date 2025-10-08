import tkinter as tk
from PIL import Image, ImageTk


class simulator(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.name = "3 Phase Impedance Simulator"

        # Define available components (fault levels)
        self.components = ["50kA", "20kA"]
        self.active_component = "50kA"

        # Load background image
        self.img = Image.open("Internship/3_phase_calc/50kA.png").resize([300, 500])
        self.bg = ImageTk.PhotoImage(self.img)

        # main frame
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(side="top", padx=10, pady=10)

        # container for components
        self.container = tk.Frame(self.main_frame)
        self.container.pack(side="top", padx=10, pady=10, expand=True)

        # Nested dicts
        self.frames = {}
        self.sliders = {}
        self.phase_canvases = {}
        self.check_vars = {}

        colors = {"R": ("red", "darkred"),
                  "W": ("white", "lightgrey"),
                  "B": ("blue", "darkblue")}

        positions = [(100, 200, 200, 220),
                     (100, 250, 200, 270),
                     (100, 300, 200, 320),
                     (100, 350, 200, 370)]

        # Build all components + phases
        for comp in self.components:
            self.frames[comp] = {}
            self.sliders[comp] = {}
            self.phase_canvases[comp] = {}
            self.check_vars[comp] = {}

            comp_frame = tk.Frame(self.container)
            comp_frame.grid(row=0, column=0, sticky="nsew")
            self.frames[comp]["_root"] = comp_frame  # root container for this component

            for phase in ("R", "W", "B"):
                phase_frame = tk.Frame(comp_frame)
                phase_frame.place(x=0, y=0, relwidth=1, relheight=1)
                self.frames[comp][phase] = phase_frame

                canvas = tk.Canvas(phase_frame, width=300, height=500, highlightthickness=0)
                canvas.create_image(0, 0, image=self.bg, anchor="nw")
                canvas.pack(fill="both", expand=True, side="left")
                self.phase_canvases[comp][phase] = canvas

                self.sliders[comp][phase] = {}
                self.check_vars[comp][phase] = {}

                # checkbox panel
                check_frame = tk.Frame(phase_frame)
                check_frame.pack(side="right", padx=5)

                # sliders for this phase
                active_color, inactive_color = colors[phase]
                for i, pos in enumerate(positions, start=1):
                    name = f"{phase}{i}"
                    slider = canvas.create_rectangle(*pos, fill=inactive_color, outline="black")
                    self.sliders[comp][phase][name] = {
                        "canvas": canvas,
                        "id": slider,
                        "active": False,
                        "colors": (active_color, inactive_color),
                        "pos": pos
                    }

                    var = tk.BooleanVar(value=False)
                    self.check_vars[comp][phase][name] = var
                    cb = tk.Checkbutton(check_frame, text=name, variable=var,
                                        command=lambda n=name, c=comp, p=phase: self.toggle_from_checkbox(c, p, n))
                    cb.pack(anchor="w")

                    # Bind mouse events
                    canvas.tag_bind(slider, "<Button-1>", lambda e, n=name, c=comp, p=phase: self.toggle_slider(c, p, n))
                    canvas.tag_bind(slider, "<B1-Motion>", lambda e, n=name, c=comp, p=phase: self.drag_slider(c, p, n, e))

        # Buttons for switching
        button_frame = tk.Frame(self.main_frame)
        button_frame.pack(pady=10)

        # Component (fault level) buttons
        for comp in self.components:
            tk.Button(button_frame, text=f"Show {comp}", command=lambda c=comp: self.show_component(c)).pack(side="left", padx=5)

        # Phase buttons
        tk.Button(button_frame, text="Red Phase", command=lambda: self.show_phase("R")).pack(side="left", padx=5)
        tk.Button(button_frame, text="White Phase", command=lambda: self.show_phase("W")).pack(side="left", padx=5)
        tk.Button(button_frame, text="Blue Phase", command=lambda: self.show_phase("B")).pack(side="left", padx=5)

        # Start with 50kA Red visible
        self.show_component("50kA")
        self.show_phase("R")

    def toggle_slider(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        slider["active"] = not slider["active"]
        self.check_vars[comp][phase][name].set(slider["active"])
        self.update_slider_color(comp, phase, name)

    def toggle_from_checkbox(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        slider["active"] = self.check_vars[comp][phase][name].get()
        self.update_slider_color(comp, phase, name)

    def update_slider_color(self, comp, phase, name):
        slider = self.sliders[comp][phase][name]
        active_color, inactive_color = slider["colors"]
        color = active_color if slider["active"] else inactive_color
        slider["canvas"].itemconfig(slider["id"], fill=color)

    def drag_slider(self, comp, phase, name, event):
        slider = self.sliders[comp][phase][name]
        canvas = slider["canvas"]
        x1, y1, x2, y2 = canvas.coords(slider["id"])
        height = y2 - y1

        min_y = slider["pos"][1] - 20
        max_y = slider["pos"][1] + 40
        new_y1 = max(min_y, min(event.y, max_y - height))
        new_y2 = new_y1 + height

        canvas.coords(slider["id"], x1, new_y1, x2, new_y2)

    def show_component(self, comp):
        self.active_component = comp
        self.frames[comp]["_root"].tkraise()

    def show_phase(self, phase):
        self.frames[self.active_component][phase].tkraise()

    def get_all_positions(self):
        out = {}
        for comp in self.components:
            out[comp] = {}
            for phase in ("R", "W", "B"):
                out[comp][phase] = {}
                for name, slider in self.sliders[comp][phase].items():
                    coords = slider["canvas"].coords(slider["id"])
                    out[comp][phase][name] = {
                        "coords": coords,
                        "active": slider["active"],
                        "checked": self.check_vars[comp][phase][name].get()
                    }
        return out


if __name__ == "__main__":
    root = tk.Tk()
    app = simulator(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
