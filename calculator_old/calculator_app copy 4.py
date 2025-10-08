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

        self.measured_frame = ttk.Labelframe(self.top_frame, text="Measured values")
        self.target_frame = ttk.Labelframe(self.top_frame, text="Target values")

        self.measured_frame.pack(side="top", padx=5, pady=5)
        self.target_frame.pack(side="top", padx=5, pady=5)

        # define phases
        phases = [
            ("Red", "V(RW)", "I(R)"),
            ("White", "V(WB)", "I(W)"),
            ("Blue", "V(BR)", "I(B)"),
        ]

        connections = 1

        # Dictionaries: {phase: [ {voltage, voltage_angle, current, pf}, ... ]}
        self.measured_entries = {}
        self.target_entries = {}

        for row, (phase, v_label, i_label) in enumerate(phases):
            # build frames for each phase
            self.measured_entries[phase] = self.build_phase(
                parent=self.measured_frame,
                title=f"{phase} phase",
                v_text=v_label,
                i_text=i_label,
                col=row,
                n_connections = connections
            )
            self.target_entries[phase] = self.build_phase(
                parent=self.target_frame,
                title=f"{phase} phase",
                v_text=v_label,
                i_text=i_label,
                col=row,
                n_connections = connections
            )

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
            math.radians(Vrw_angle - np.sign(Irw_pf)*math.acos(Irw_pf)) # Minus if pf lag, add if pf lead
            )

        Vwb_angle = float(self.white_voltage_angle_entry.get())
        Iwb_pf = float(self.white_current_pf_entry.get())
        Vwb = cmath.rect(
            float(self.white_voltage_entry.get()), 
            math.radians(Vwb_angle)
            )
        Iw = cmath.rect(
            float(self.white_current_entry.get()),
            math.radians(Vwb_angle - np.sign(Iwb_pf)*math.acos(Iwb_pf)) # Minus if pf lag, add if pf lead
            )   

        Vbr_angle = float(self.blue_voltage_angle_entry.get())
        Ibr_pf = float(self.blue_current_pf_entry.get())
        Vbr = cmath.rect(
            float(self.blue_voltage_entry.get()), 
            math.radians(Vbr_angle)
            )
        Ib = cmath.rect(
            float(self.blue_current_entry.get()),
            math.radians(Vbr_angle - np.sign(Ibr_pf)*math.acos(Ibr_pf)) # Minus if pf lag, add if pf lead
            )

        A = np.array(
            [
            [Ir, -Iw, 0],
            [0,  Iw, -Ib],
            [-Ir, 0,  Ib]
            ], dtype=complex
        )

        V = np.array(
            [Vrw, Vwb, Vbr],
            dtype=complex
        )

        Z, residuals, rank, s = np.linalg.lstsq(A, V, rcond=None)
        Zr, Zw, Zb = Z

        self.red_out_str.set(f"{Zr:.4g}")
        self.white_out_str.set(f"{Zw:.4g}")
        self.blue_out_str.set(f"{Zb:.4g}")

    def build_phase(self, parent, title, v_text, i_text, col, n_connections):
        frame = ttk.Labelframe(parent, text=title)
        frame.grid(row=0, column=col, padx=5, pady=5, sticky="n")

        entries = []

        # header row
        ttk.Label(frame, text="Conn").grid(row=0, column=0, padx=2, pady=2)
        ttk.Label(frame, text=f"{v_text}").grid(row=0, column=1, padx=2, pady=2)
        ttk.Label(frame, text="∠").grid(row=0, column=2, padx=2, pady=2)
        ttk.Label(frame, text=f"{i_text}").grid(row=0, column=3, padx=2, pady=2)
        ttk.Label(frame, text="PF").grid(row=0, column=4, padx=2, pady=2)

        for i in range(n_connections):
            row_idx = i + 1  # +1 to skip header

            # connection label
            ttk.Label(frame, text=f"{i+1}").grid(row=row_idx, column=0, padx=2, pady=2)

            # entries
            v_entry = ttk.Entry(frame, width=8)
            v_angle_entry = ttk.Entry(frame, width=5)
            i_entry = ttk.Entry(frame, width=8)
            pf_entry = ttk.Entry(frame, width=5)

            v_entry.grid(row=row_idx, column=1, padx=2, pady=2)
            v_angle_entry.grid(row=row_idx, column=2, padx=2, pady=2)
            i_entry.grid(row=row_idx, column=3, padx=2, pady=2)
            pf_entry.grid(row=row_idx, column=4, padx=2, pady=2)

            entries.append({
                "voltage": v_entry,
                "voltage_angle": v_angle_entry,
                "current": i_entry,
                "pf": pf_entry,
            })

        return entries




if __name__ == "__main__":
    app = App()
    app.mainloop()
