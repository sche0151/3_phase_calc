import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import sympy
import math, cmath
import numpy as np

# style = ttk.Style()
# style.configure("Custom.TLabelframe", background="red")
# style.configure("Custom.White_Labelframe", background="white")
# style.configure("Custom.Blue_Labelframe", background="blue")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("3 Phase Resistance Calculator")
        self.resizable(False, False)

        # top frame
        self.top_frame = ttk.Frame(self)
        self.top_frame.pack(side="top", padx=10, pady=5)

        self.measured_frame = ttk.Labelframe(self.top_frame, text="Measured line-to-line values")
        self.target_frame = ttk.Labelframe(self.top_frame, text="Target line-to-line values")

        self.measured_frame.pack()
        self.target_frame.pack()

        # Red phase entry
        self.red_frame = ttk.Labelframe(self.measured_frame, text="Red phase")
        self.red_voltage_entry = ttk.Entry(self.red_frame, width=12)
        self.red_voltage_label = ttk.Label(self.red_frame, text="V(RW): ")
        self.red_voltage_angle_label = ttk.Label(self.red_frame, text="∠")
        self.red_voltage_angle_entry = ttk.Entry(self.red_frame, width=5)
        self.red_current_entry = ttk.Entry(self.red_frame, width=12)
        self.red_current_label = ttk.Label(self.red_frame, text="I(R): ")
        self.red_current_pf_label = ttk.Label(self.red_frame, text="PF")
        self.red_current_pf_entry = ttk.Entry(self.red_frame, width=5)

        self.red_frame.grid(row=0, column=0, padx=5, pady=5)
        self.red_voltage_label.grid(row=0, column=0, padx=2, pady=2)
        self.red_voltage_entry.grid(row=0, column=1, padx=2, pady=2)
        self.red_voltage_angle_label.grid(row=0, column=2, padx=2, pady=2)
        self.red_voltage_angle_entry.grid(row=0, column=3, padx=2, pady=2)
        self.red_current_label.grid(row=1, column=0, padx=2, pady=2)
        self.red_current_entry.grid(row=1, column=1, padx=2, pady=2)
        self.red_current_pf_label.grid(row=1, column=2, padx=2, pady=2)
        self.red_current_pf_entry.grid(row=1, column=3, padx=2, pady=2)


        # white phase entry
        self.white_frame = ttk.Labelframe(self.measured_frame, text="white phase")
        self.white_voltage_entry = ttk.Entry(self.white_frame, width=12)
        self.white_voltage_label = ttk.Label(self.white_frame, text="V(RW): ")
        self.white_voltage_angle_label = ttk.Label(self.white_frame, text="∠")
        self.white_voltage_angle_entry = ttk.Entry(self.white_frame, width=5)
        self.white_current_entry = ttk.Entry(self.white_frame, width=12)
        self.white_current_label = ttk.Label(self.white_frame, text="I(R): ")
        self.white_current_pf_label = ttk.Label(self.white_frame, text="PF")
        self.white_current_pf_entry = ttk.Entry(self.white_frame, width=5)

        self.white_frame.grid(row=0, column=1, padx=5, pady=5)
        self.white_voltage_label.grid(row=0, column=0, padx=2, pady=2)
        self.white_voltage_entry.grid(row=0, column=1, padx=2, pady=2)
        self.white_voltage_angle_label.grid(row=0, column=2, padx=2, pady=2)
        self.white_voltage_angle_entry.grid(row=0, column=3, padx=2, pady=2)
        self.white_current_label.grid(row=1, column=0, padx=2, pady=2)
        self.white_current_entry.grid(row=1, column=1, padx=2, pady=2)
        self.white_current_pf_label.grid(row=1, column=2, padx=2, pady=2)
        self.white_current_pf_entry.grid(row=1, column=3, padx=2, pady=2)

        # blue phase entry
        self.blue_frame = ttk.Labelframe(self.measured_frame, text="blue phase")
        self.blue_voltage_entry = ttk.Entry(self.blue_frame, width=12)
        self.blue_voltage_label = ttk.Label(self.blue_frame, text="V(RW): ")
        self.blue_voltage_angle_label = ttk.Label(self.blue_frame, text="∠")
        self.blue_voltage_angle_entry = ttk.Entry(self.blue_frame, width=5)
        self.blue_current_entry = ttk.Entry(self.blue_frame, width=12)
        self.blue_current_label = ttk.Label(self.blue_frame, text="I(R): ")
        self.blue_current_pf_label = ttk.Label(self.blue_frame, text="PF")
        self.blue_current_pf_entry = ttk.Entry(self.blue_frame, width=5)

        self.blue_frame.grid(row=0, column=2, padx=5, pady=5)
        self.blue_voltage_label.grid(row=0, column=0, padx=2, pady=2)
        self.blue_voltage_entry.grid(row=0, column=1, padx=2, pady=2)
        self.blue_voltage_angle_label.grid(row=0, column=2, padx=2, pady=2)
        self.blue_voltage_angle_entry.grid(row=0, column=3, padx=2, pady=2)
        self.blue_current_label.grid(row=1, column=0, padx=2, pady=2)
        self.blue_current_entry.grid(row=1, column=1, padx=2, pady=2)
        self.blue_current_pf_label.grid(row=1, column=2, padx=2, pady=2)
        self.blue_current_pf_entry.grid(row=1, column=3, padx=2, pady=2)

        # bottom frame
        self.bottom_frame = ttk.Frame(self)
        self.bottom_frame.pack(side="top", padx=10, pady=5)

        # Load type
        self.options_frame = ttk.Labelframe(self.bottom_frame, text="Load type")
        self.options_frame.pack(side="left", padx=10, pady=5, expand=True)

        self.yconnected = tk.BooleanVar()
        self.yconnected.set(True)
        self.radio_wye = ttk.Radiobutton(self.options_frame, text="Y-Connected", variable=self.yconnected, value=True)
        self.radio_delta = ttk.Radiobutton(self.options_frame, text="Δ-Connected", variable=self.yconnected, value=False)

        self.radio_wye.grid(row=0, column=2, padx=10, pady=2)
        self.radio_delta.grid(row=1, column=2, padx=10, pady=2)

        # output
        self.output_frame = ttk.Frame(self.bottom_frame)
        self.output_frame.pack(side="left", padx=10, pady=5, expand=True)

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

        self.populate_entries() # for testing

    def calculate(self):
        # this assumes Y-connected load

        Vrw_angle = float(self.red_voltage_angle_entry.get())
        Irw_pf = float(self.red_current_pf_entry.get())
        Vrw = cmath.rect(
            float(self.red_voltage_entry.get()), 
            math.radians(Vrw_angle)
            )
        Ir = cmath.rect(
            float(self.red_current_entry.get()),
            math.radians(Vrw_angle) - np.sign(Irw_pf)*math.acos(abs(Irw_pf)) # Minus if pf lag, add if pf lead
            )

        Vwb_angle = float(self.white_voltage_angle_entry.get())
        Iwb_pf = float(self.white_current_pf_entry.get())
        Vwb = cmath.rect(
            float(self.white_voltage_entry.get()), 
            math.radians(Vwb_angle)
            )
        Iw = cmath.rect(
            float(self.white_current_entry.get()),
            math.radians(Vwb_angle) - np.sign(Iwb_pf)*math.acos(abs(Iwb_pf)) # Minus if pf lag, add if pf lead
            )   

        Vbr_angle = float(self.blue_voltage_angle_entry.get())
        Ibr_pf = float(self.blue_current_pf_entry.get())
        Vbr = cmath.rect(
            float(self.blue_voltage_entry.get()), 
            math.radians(Vbr_angle)
            )
        # print(Vbr)
        Ib = cmath.rect(
            float(self.blue_current_entry.get()),
            math.radians(Vbr_angle) - np.sign(Ibr_pf)*math.acos(abs(Ibr_pf)) # Minus if pf lag, add if pf lead
            )

        A = np.array(
            [
            [Ir, -Iw, 0],
            [0,  Iw, -Ib],
            [-Ir, 0,  Ib]
            ], dtype=complex
        )
        # print(A)

        V = np.array(
            [Vrw, Vwb, Vbr],
            dtype=complex
        )
        # print(V)

        Z, residuals, rank, s = np.linalg.lstsq(A, V, rcond=None)
        # print(Z)
        Zr, Zw, Zb = Z

        self.red_out_str.set(f"{Zr:.4g}")
        self.white_out_str.set(f"{Zw:.4g}")
        self.blue_out_str.set(f"{Zb:.4g}")

    def populate_entries(self):
        self.red_current_entry.insert(0, "20000")
        self.red_current_pf_entry.insert(0, "0.25")
        self.red_voltage_entry.insert(0, "252")
        self.red_voltage_angle_entry.insert(0, "120")

        self.white_current_entry.insert(0, "20000")
        self.white_current_pf_entry.insert(0, "0.25")
        self.white_voltage_entry.insert(0, "252")
        self.white_voltage_angle_entry.insert(0, "120")

        self.blue_current_entry.insert(0, "20000")
        self.blue_current_pf_entry.insert(0, "0.25")
        self.blue_voltage_entry.insert(0, "252")
        self.blue_voltage_angle_entry.insert(0, "120")




if __name__ == "__main__":
    app = App()
    app.mainloop()

# A = np.array([[14270.50983125+14012.58538444j, -14270.50983125-14012.58538444j, 0+0j],
#               [0+0j, 14270.50983125+14012.58538444j, -14270.50983125-14012.58538444j],
#               [-14270.50983125-14012.58538444j, 0+0j, 14270.50983125+14012.58538444j]
#               ], dtype=complex)

# B = np.array([-126.+218.23840175j, -126.+218.23840175j, -126.+218.23840175j], dtype=complex)

# print(np.linalg.lstsq(A, B))