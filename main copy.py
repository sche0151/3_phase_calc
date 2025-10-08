import tkinter as tk
from calculator_app import calculator
from simulator_app import simulator


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HP Lab Toolbox")
        self.configure(bg="lightgray")
        self.resizable(False, False)

         # --- Top Menu Bar ---
        top_frame = tk.Frame(self, bg="white", pady=5)
        top_frame.pack(fill="x")

        logo = tk.Label(top_frame, text="⚡", font=("Arial", 18))
        logo.pack(side="left", padx=10)

        self.screen_title = tk.Label(top_frame, font=("Arial", 18, "bold"), bg="white")
        self.screen_title.pack(side="right", padx=15)


        # Container to hold all frames
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}  # store references to frames
        self.frames_buttons = {}

        # Initialize all screens
        for F in (calculator, simulator):
            frame = F(container)
            self.frames[F] = frame
            frame.grid(row=0, column=0, sticky="nsew")

            # Navigation button
            btn = tk.Button(top_frame, text=frame.name,
                            command=lambda n=F: self.show_frame(n))
            btn.pack(side="left", padx=5, pady=2)
            self.frames_buttons[frame.name] = btn

        # Show the DeviceControl screen first
        self.show_frame(calculator)

    def show_frame(self, screen):
        frame = self.frames[screen]

        if frame:
            frame.tkraise()
            self.screen_title.config(text=f"{frame.name}")
        for n, btn in self.frames_buttons.items():
            if n == frame.name:
                btn.config(relief="sunken", state="disabled")
            else:
                btn.config(relief="raised", state="normal")


if __name__ == "__main__":
    app = App()
    app.mainloop()