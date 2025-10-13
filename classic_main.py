import tkinter as tk
from tkinter import filedialog, messagebox
from calculator_app import calculator
from simulator_app import simulator
import json

# --- Win98-look Chrome Mixin -----------------------------------------------
WIN98_GRAY  = "#c0c0c0"
WIN98_DARK  = "#808080"
WIN98_LIGHT = "#ffffff"
WIN98_TEXT  = "#000000"

class Win98Chrome:
    def _init_win98_chrome(self, title="App", start_w=900, start_h=600):
        # Hide the native frame, draw our own
        self.overrideredirect(True)
        self.configure(bg=WIN98_GRAY)
        self.geometry(f"{start_w}x{start_h}+100+100")
        self._is_max = False
        self._restore_geom = None

        # Outer raised border
        outer = tk.Frame(self, bg=WIN98_GRAY, bd=2, relief="raised")
        outer.pack(fill="both", expand=True)
        self._outer = outer

        # Title bar
        tb = tk.Frame(outer, bg=WIN98_GRAY, bd=2, relief="raised")
        tb.pack(fill="x")
        self._titlebar = tb

        # Title/icon
        sys_icon = tk.Canvas(tb, width=16, height=16, bg=WIN98_GRAY, highlightthickness=0)
        sys_icon.create_rectangle(1, 1, 15, 15, outline=WIN98_DARK, fill=WIN98_LIGHT)
        sys_icon.pack(side="left", padx=(2, 4), pady=1)
        self._title_lbl = tk.Label(tb, text=title, bg=WIN98_GRAY, fg=WIN98_TEXT)
        self._title_lbl.pack(side="left", pady=1)

        # Caption buttons
        cap = tk.Frame(tb, bg=WIN98_GRAY)
        cap.pack(side="right", padx=2)
        self._btn_min = self._caption_button(cap, "_", self._iconify_win, width=18)
        self._btn_max = self._caption_button(cap, "▢", self._toggle_max_restore, width=18)
        self._btn_cls = self._caption_button(cap, "X", self.destroy, width=18)

        # Client area (use this instead of 'self' as parent for app UI)
        self.client = tk.Frame(outer, bg=WIN98_GRAY, bd=2, relief="sunken")
        self.client.pack(fill="both", expand=True)

        # Resize grip
        self._grip = tk.Frame(self.client, bg=WIN98_GRAY, cursor="size_nw_se")
        self._grip.place(relx=1.0, rely=1.0, x=-2, y=-2, anchor="se")
        self._grip.bind("<Button-1>", self._start_resize)
        self._grip.bind("<B1-Motion>", self._do_resize)

        # Dragging
        for w in (tb, self._title_lbl, sys_icon):
            w.bind("<Button-1>", self._start_move)
            w.bind("<B1-Motion>", self._do_move)

        # Keep custom frame after iconify/deiconify
        self.bind("<Unmap>", self._reapply_overrideredirect)
        self.bind("<Map>", self._reapply_overrideredirect)

        # Keyboard shortcuts
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Alt-F4>", lambda e: self.destroy())

    def _caption_button(self, parent, text, cmd, width=20):
        btn = tk.Label(parent, text=text, width=2, bd=2, relief="raised",
                       bg=WIN98_GRAY, fg=WIN98_TEXT)
        btn.pack(side="right", padx=1, pady=1)
        btn.bind("<ButtonPress-1>", lambda e: btn.config(relief="sunken"))
        btn.bind("<ButtonRelease-1>", lambda e: (btn.config(relief="raised"), cmd()))
        btn.configure(width=max(2, width // 8))
        return btn

    def _reapply_overrideredirect(self, _e=None):
        self.after(0, lambda: self.overrideredirect(True))

    def _iconify_win(self):
        self.overrideredirect(False)
        self.iconify()

    def _toggle_max_restore(self):
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        if not self._is_max:
            self._restore_geom = self.geometry()
            self.geometry(f"{screen_w}x{screen_h}+0+0")
            self._is_max = True
        else:
            if self._restore_geom:
                self.geometry(self._restore_geom)
            self._is_max = False

    # --- move/drag ---
    def _start_move(self, event):
        self._x_off = event.x_root - self.winfo_rootx()
        self._y_off = event.y_root - self.winfo_rooty()

    def _do_move(self, event):
        x = event.x_root - self._x_off
        y = event.y_root - self._y_off
        self.geometry(f"+{x}+{y}")

    # --- resize ---
    def _start_resize(self, event):
        self._start_w = self.winfo_width()
        self._start_h = self.winfo_height()
        self._start_rx = event.x_root
        self._start_ry = event.y_root

    def _do_resize(self, event):
        dx = event.x_root - self._start_rx
        dy = event.y_root - self._start_ry
        w = max(500, self._start_w + dx)
        h = max(350, self._start_h + dy)
        self.geometry(f"{w}x{h}")

    def set_title98(self, text: str):
        self._title_lbl.config(text=text)

    def fit_to_content(self):
        # Helpful after you change visible pages
        self.update_idletasks()
        # Slight padding to avoid clipping borders
        req_w = self.winfo_reqwidth()
        req_h = self.winfo_reqheight()
        self.geometry(f"{req_w}x{req_h}")

# --- Your App, unchanged logic, just parented into client -------------------
class App(Win98Chrome, tk.Tk):
    def __init__(self):
        tk.Tk.__init__(self)
        self._init_win98_chrome(title="HP Lab Toolbox", start_w=1000, start_h=650)

        # OPTIONAL: you had self.resizable(False, False), but we now manage resize via grip
        # self.resizable(False, False)

        # --- Top Menu Bar --- (parent = self.client instead of self)
        self.top_frame = tk.Frame(self.client, bg="white", pady=5)
        self.top_frame.pack(fill="x")

        logo = tk.Label(self.top_frame, text="⚡", font=("Arial", 18))
        logo.pack(side="left", padx=10)

        self.screen_title = tk.Label(self.top_frame, font=("Arial", 18, "bold"), bg="white")
        self.screen_title.pack(side="right", padx=15)

        # Container to hold all frames (parent = self.client)
        container = tk.Frame(self.client, bg="white")
        container.pack(fill="both", expand=True)

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        self.frames_buttons = {}

        # Initialize all screens
        for F in (simulator, calculator):
            frame = F(container, controller=self)
            self.frames[F] = frame
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_remove()

            btn = tk.Button(
                self.top_frame,
                text=frame.name,
                command=lambda n=F: self.show_frame(n),
                height=1
            )
            btn.pack(side="left", padx=(0, 10))
            self.frames_buttons[frame.name] = btn
        
        # save & load buttons
        tk.Button(
            self.top_frame, text="Load", command=self.load_file, height=1, width=10
        ).pack(side="left", padx=(0,10))

        tk.Button(
            self.top_frame, text="Save", command=self.save_file, height=1, width=10
        ).pack(side="left", padx=(0,10))

        # Show the first screen
        self.show_frame(simulator)

    # --- your existing methods, with small tweaks ---------------------------
    def show_frame(self, screen):
        for f in self.frames.values():
            f.grid_remove()

        frame = self.frames[screen]
        frame.grid()
        frame.tkraise()
        self.screen_title.config(text=f"{frame.name}")
        self.set_title98(f"HP Lab Toolbox — {frame.name}")

        # Fit window to visible page (works well with custom chrome)
        self.fit_to_content()

        for n, btn in self.frames_buttons.items():
            if n == frame.name:
                btn.config(relief="sunken", state="disabled")
            else:
                btn.config(relief="raised", state="normal")
        
    def save_file(self):
        file_path = filedialog.asksaveasfilename(
            title="Save Configuration",
            defaultextension=".json",
            initialdir="./",
            filetypes=[("JSON files", "*.json")]
        )
        if not file_path:
            return
        
        sim = self.frames[simulator]
        output = [
            self.extract_values(sim.entries),
            self.extract_values(sim.radio_vars),
            self.extract_values(sim.enabled)
        ]
        with open(file_path, "w") as f:
            json.dump(output, f, indent=4)

    def extract_values(self, d):
        result = {}
        for key, val in d.items():
            if isinstance(val, dict):
                result[key] = self.extract_values(val)
            elif hasattr(val, "get"):
                result[key] = val.get()
            else:
                result[key] = val
        return result
    
    def load_file(self):
        file_path = filedialog.askopenfilename(
            title="Load Configuration",
            defaultextension=".json",
            initialdir="./",
            filetypes=[("JSON files", "*.json")]
        )
        if not file_path:
            return
        
        sim = self.frames[simulator]
        try:
            with open(file_path, "r") as f:
                loaded = json.load(f)
            self.restore_values(sim.entries, loaded[0])
            self.restore_values(sim.radio_vars, loaded[1])
            self.restore_values(sim.enabled, loaded[2])
            self.refresh_all_graphics()
            messagebox.showinfo("Success", f"Loaded config from:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config:\n{e}")

    def restore_values(self, d, data):
        for key, val in data.items():
            if key in d:
                if isinstance(val, dict) and isinstance(d[key], dict):
                    self.restore_values(d[key], val)
                elif hasattr(d[key], "set"):
                    d[key].set(val)

    def refresh_all_graphics(self):
        sim = self.frames[simulator]
        for i, phase in enumerate(("R", "W", "B")):
            for name in sim.sliders["RL50kA"][f"{phase}"]:
                sim.components["RL50kA"].controller_update_slider_from_entry("RL50kA", phase, name)
                sim.components["RL50kA"].controller_select_combo("RL50kA", phase)
            
            for name in sim.sliders["RLTower"][f"{phase}"]:
                sim.components["RLTower"].controller_update_slider_from_entry("RLTower", phase, name)
            
            for name in sim.sliders["RL76MC"][f"{phase}"]:
                sim.components["RL76MC"].controller_update_slider_from_entry("RL76MC", phase, name)

            sim.components["RL20kA"].update_value_from_scale(
                sim.entries["RL20kA"][phase]["scalepos"].get(), phase
            )
            sim.components["RL8kA"].update_value_from_scale(
                sim.entries["RL8kA"][phase]["scalepos"].get(), phase
            )
            sim.components["RLRedInduct"].update_value_from_scale(
                sim.entries["RLRedInduct"][phase]["scalepos"].get(), phase
            )
            sim.components["RLWheel"].update_value_from_scale(
                sim.entries["RLWheel"][phase]["scalepos"].get(), phase
            )
            sim.components["RBank"].calc_impedance(phase)

if __name__ == "__main__":
    app = App()
    app.mainloop()
