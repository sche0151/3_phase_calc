import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import sympy
import math

# style = ttk.Style()
# style.configure("Custom.TLabelframe", background="red")
# style.configure("Custom.White_Labelframe", background="white")
# style.configure("Custom.Blue_Labelframe", background="blue")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("3 Phase Resistance Calculator")
        self.resizable(False, False)

        # Input window
        self.top_frame = ttk.Frame(self)
        self.top_frame.pack(side="top", padx=10, pady=5)

        # Red phase entry
        self.red_frame = ttk.Labelframe(self.top_frame, text="Red phase")
        self.red_voltage_entry = ttk.Entry(self.red_frame, width=10)
        self.red_voltage_label = ttk.Label(self.red_frame, text="V(RW): ")
        self.red_current_entry = ttk.Entry(self.red_frame, width=10)
        self.red_current_label = ttk.Label(self.red_frame, text="I(R): ")

        self.red_frame.grid(row=0, column=0, padx=5, pady=5)
        self.red_voltage_label.grid(row=0, column=0, padx=2, pady=2)
        self.red_voltage_entry.grid(row=0, column=1, padx=2, pady=2)
        self.red_current_label.grid(row=1, column=0, padx=2, pady=2)
        self.red_current_entry.grid(row=1, column=1, padx=2, pady=2)

        # white phase entry
        self.white_frame = ttk.Labelframe(self.top_frame, text="White phase")
        self.white_voltage_entry = ttk.Entry(self.white_frame, width=10)
        self.white_voltage_label = ttk.Label(self.white_frame, text="V(WB): ")
        self.white_current_entry = ttk.Entry(self.white_frame, width=10)
        self.white_current_label = ttk.Label(self.white_frame, text="I(W): ")

        self.white_frame.grid(row=0, column=1, padx=5, pady=5)
        self.white_voltage_label.grid(row=0, column=0, padx=2, pady=2)
        self.white_voltage_entry.grid(row=0, column=1, padx=2, pady=2)
        self.white_current_label.grid(row=1, column=0, padx=2, pady=2)
        self.white_current_entry.grid(row=1, column=1, padx=2, pady=2)

        # blue phase entry
        self.blue_frame = ttk.Labelframe(self.top_frame, text="Blue phase")
        self.blue_voltage_entry = ttk.Entry(self.blue_frame, width=10)
        self.blue_voltage_label = ttk.Label(self.blue_frame, text="V(BR): ")
        self.blue_current_entry = ttk.Entry(self.blue_frame, width=10)
        self.blue_current_label = ttk.Label(self.blue_frame, text="I(B): ")

        self.blue_frame.grid(row=0, column=2, padx=5, pady=5)
        self.blue_voltage_label.grid(row=0, column=0, padx=2, pady=2)
        self.blue_voltage_entry.grid(row=0, column=1, padx=2, pady=2)
        self.blue_current_label.grid(row=1, column=0, padx=2, pady=2)
        self.blue_current_entry.grid(row=1, column=1, padx=2, pady=2)

        # other entries
        self.middle_frame = ttk.Labelframe(self, text="Load options")
        self.middle_frame.pack(side="top", padx=10, pady=5, expand=True)

        self.pf_label = ttk.Label(self.middle_frame, text="Power Factor:")
        self.pf_entry = ttk.Entry(self.middle_frame, width=10)

        self.parallels = tk.IntVar()
        options = [1, 1, 2, 3, 4, 5, 6]
        self.parallels_label = ttk.Label(self.middle_frame, text="No. of loads:")
        self.parallels_select = ttk.OptionMenu(self.middle_frame, self.parallels, *options)

        self.yconnected = tk.BooleanVar()
        self.yconnected.set(True)
        self.radio_wye = ttk.Radiobutton(self.middle_frame, text="Y-Connected", variable=self.yconnected, value=True)
        self.radio_delta = ttk.Radiobutton(self.middle_frame, text="Δ-Connected", variable=self.yconnected, value=False)

        self.pf_label.grid(row=0, column=0, padx=10, pady=2)
        self.pf_entry.grid(row=0, column=1, padx=10, pady=2)
        self.parallels_label.grid(row=1, column=0, padx=2, pady=2)
        self.parallels_select.grid(row=1, column=1, padx=2, pady=2)
        self.radio_wye.grid(row=0, column=2, padx=10, pady=2)
        self.radio_delta.grid(row=1, column=2, padx=10, pady=2)

        # output
        self.output_frame = ttk.Labelframe(self, text="Impedances")
        self.output_frame.pack(side="top", padx=10, pady=5, expand=True)

        self.red_out_str = tk.StringVar(value="")
        self.white_out_str = tk.StringVar(value="")
        self.blue_out_str = tk.StringVar(value="")

        self.output_red = ttk.Entry(self.output_frame, width=20, textvariable=self.red_out_str, state="readonly")
        self.output_white = ttk.Entry(self.output_frame, width=20, textvariable=self.white_out_str, state="readonly")
        self.output_blue = ttk.Entry(self.output_frame, width=20, textvariable=self.blue_out_str, state="readonly")
        self.calculate_button = ttk.Button(self.output_frame, text="Calculate", command=lambda: self.calculate())

        self.output_red.grid(row=0, column=0, padx=5, pady=2)
        self.output_white.grid(row=0, column=1, padx=5, pady=2)
        self.output_blue.grid(row=0, column=2, padx=5, pady=2)
        self.calculate_button.grid(row=1, column=1, pady=10)

        # notice
        self.notice = ttk.Label(self, text="Please enter line-to-line values only.")
        self.notice.pack(side="top", pady=10)

    def calculate(self):
        # this assumes Y-connected load
        Vp_red = float(self.red_voltage_entry.get())/(3**0.5)
        Ip_red = float(self.red_current_entry.get())

        Vp_white = float(self.white_voltage_entry.get())/(3**0.5)
        Ip_white = float(self.white_current_entry.get())      

        Vp_blue = float(self.blue_voltage_entry.get())/(3**0.5)
        Ip_blue = float(self.blue_current_entry.get())

        pf = float(self.pf_entry.get())

        Z_red = Vp_red/Ip_red
        Z_white = Vp_white/Ip_white
        Z_blue = Vp_blue/Ip_blue

        try:
            phi = math.acos(pf)
        except:
            messagebox.showwarning("Error", "Power factor must be between -1 and 1.")

        R_red = Z_red*math.cos(phi)
        X_red = Z_red*math.sin(phi)

        R_white = Z_white*math.cos(phi)
        X_white = Z_white*math.sin(phi)

        R_blue = Z_blue*math.cos(phi)
        X_blue = Z_blue*math.sin(phi)

        self.red_out_str.set(value=f"{R_red:.2f}+{X_red:.2f}j")
        self.white_out_str.set(f"{R_white:.2f}+{X_white:.2f}j")
        self.blue_out_str.set(value=f"{R_blue:.2f}+{X_blue:.2f}j")





if __name__ == "__main__":
    app = App()
    app.mainloop()
