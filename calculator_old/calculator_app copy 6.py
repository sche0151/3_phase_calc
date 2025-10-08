import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import sympy
from scipy.optimize import root
import math, cmath
import numpy as np

# style = ttk.Style()
# style.configure("Custom.TLabelframe", background="red")
# style.configure("Custom.White_Labelframe", background="white")
# style.configure("Custom.Blue_Labelframe", background="blue")

def neutral_equations(x_vec, Vrw, Vwb, Ir_mag, Iw_mag, Ib_mag, pfr, pfw, pfb):
    """Return real and imaginary parts of I_a+I_b+I_c for root finding.
       x_vec = [u, v] real and imag parts of X."""
    X = x_vec[0] + 1j * x_vec[1]
    Vr = X
    Vw = X - Vrw
    Vb = X - Vrw - Vwb

    Ir = cmath.rect(
        Ir_mag,
        np.angle(Vr) - np.sign(pfr)*math.acos(pfr)
    )

    Iw = cmath.rect(
        Iw_mag,
        np.angle(Vw) - np.sign(pfw)*math.acos(pfw)
    )

    Ib = cmath.rect(
        Ib_mag,
        np.angle(Vb) - np.sign(pfb)*math.acos(pfb)
    )

    S = Ir + Iw + Ib
    # print(S)
    return [S.real, S.imag]  # we want these to be zero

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
        self.bottom_frame.pack(side="top", padx=10, pady=10)

        # Load type
        self.options_frame = ttk.Labelframe(self.bottom_frame, text="Load type")
        self.options_frame.pack(side="right", padx=10, pady=5, expand=True)

        self.yconnected = tk.BooleanVar()
        self.yconnected.set(True)
        self.radio_wye = ttk.Radiobutton(self.options_frame, text="Y-Connected", variable=self.yconnected, value=True)
        self.radio_delta = ttk.Radiobutton(self.options_frame, text="Δ-Connected", variable=self.yconnected, value=False)

        self.radio_wye.grid(row=0, column=2, padx=10, pady=2)
        self.radio_delta.grid(row=1, column=2, padx=10, pady=2)

        # output
        self.measured_output_frame_outer = ttk.Labelframe(self.bottom_frame, text="Measured Impedances")
        self.measured_output_frame_outer.pack(side="left", padx=10, pady=5, expand=True)
        self.target_output_frame_outer = ttk.Labelframe(self.bottom_frame, text="Target Impedances")
        self.target_output_frame_outer.pack(side="left", padx=10, pady=5, expand=True)

        self.measured_output_frame = ttk.Frame(self.measured_output_frame_outer)
        self.measured_output_frame.pack(side="top", expand=True)
        self.target_output_frame = ttk.Frame(self.target_output_frame_outer)
        self.target_output_frame.pack(side="top", expand=True)

        self.measured_output_entries = []   # list of dicts, one per connection
        self.target_output_entries = []   # list of dicts, one per connection

        self.measured_output_entries = self.build_output(
            parent=self.measured_output_frame,
            input=self.measured_entries,
            n_connections=connections
        )
        self.target_output_entries = self.build_output(
            parent=self.target_output_frame,
            input=self.target_entries,
            n_connections=connections
        )

        ttk.Button(
            self.measured_output_frame_outer, 
            text="Calculate", command=lambda: self.calculate_matrix(self.measured_entries, self.measured_output_entries, connections)
            ).pack(side="bottom")
        
        ttk.Button(
            self.target_output_frame_outer, 
            text="Calculate", command=lambda: self.calculate_matrix(self.target_entries, self.target_output_entries, connections)
            ).pack(side="bottom")

        self.populate(phases, connections)

    def populate(self, phases, n_connections):
        for i, (phase, v_label, i_label) in enumerate(phases):
            for j in range(n_connections):
                row_idx = j
                self.measured_entries[f"{phase}"][row_idx]["voltage"].insert(0, "252")
                self.measured_entries[f"{phase}"][row_idx]["voltage_angle"].insert(0, "120")
                self.measured_entries[f"{phase}"][row_idx]["current"].insert(0, "20000")
                self.measured_entries[f"{phase}"][row_idx]["pf"].insert(0, "0.25")

    def build_phase(self, parent, title, v_text, i_text, col, n_connections):
            # access format:
            # dictionary['Phase'][connection]['value name']
            # self.measured_entries["Red"][0]["voltage"]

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
                v_entry = ttk.Entry(frame, width=12)
                v_angle_entry = ttk.Entry(frame, width=5)
                i_entry = ttk.Entry(frame, width=12)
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

    def build_output(self, parent, input, n_connections):
        # access format:
        # dictionary[connection]['Phase'].set()

        entries = []

        # header row
        ttk.Label(parent, text="Conn").grid(row=0, column=0, padx=2, pady=2)
        ttk.Label(parent, text="Red phase").grid(row=0, column=1, padx=2, pady=2)
        ttk.Label(parent, text="White phase").grid(row=0, column=2, padx=2, pady=2)
        ttk.Label(parent, text="Blue phase").grid(row=0, column=3, padx=2, pady=2)       
        
        for i in range(n_connections):  # up to any no. of connections
            row_entries = {}

            row_idx = i + 1

            # StringVars for this row
            zr_str = tk.StringVar(value="")
            zw_str = tk.StringVar(value="")
            zb_str = tk.StringVar(value="")

            # Labels: Conn #
            ttk.Label(parent, text=f"{i+1}").grid(row=row_idx, column=0, padx=5, pady=2)

            # Red output
            row_entries["Red"] = tk.StringVar()
            out_red = ttk.Entry(parent, width=15, textvariable=row_entries["Red"], state="readonly")
            out_red.grid(row=row_idx, column=1, padx=5, pady=2)

            # White output
            row_entries["White"] = tk.StringVar()
            out_white = ttk.Entry(parent, width=15, textvariable=row_entries["White"], state="readonly")
            out_white.grid(row=row_idx, column=2, padx=5, pady=2)

            # Blue output
            row_entries["Blue"] = tk.StringVar()
            out_blue = ttk.Entry(parent, width=15, textvariable=row_entries["Blue"], state="readonly")
            out_blue.grid(row=row_idx, column=3, padx=5, pady=2)

            entries.append(row_entries)
        

        # print(entries)
        return entries

    def calculate(self, in_dict, out_dict, n_connections):
        # this assumes Y-connected load
        for conn in range(n_connections):
            # current = float(in_dict["Red"][conn]["current"].get())
            # pf = float(in_dict["Red"][conn]["pf"].get())

            Vrw = cmath.rect(
                float(in_dict["Red"][conn]["voltage"].get()), 
                math.radians(float(in_dict["Red"][conn]["voltage_angle"].get()))
            )

            Vwb = cmath.rect(
                float(in_dict["White"][conn]["voltage"].get()), 
                math.radians(float(in_dict["White"][conn]["voltage_angle"].get()))
            )

            Vbr = cmath.rect(
                float(in_dict["Blue"][conn]["voltage"].get()), 
                math.radians(float(in_dict["Blue"][conn]["voltage_angle"].get()))
            )

            Ir_mag = float(in_dict["Red"][conn]["current"].get())
            Iw_mag = float(in_dict["White"][conn]["current"].get())
            Ib_mag = float(in_dict["Blue"][conn]["current"].get())

            pfr = float(in_dict["Red"][conn]["pf"].get())
            pfw = float(in_dict["White"][conn]["pf"].get())
            pfb = float(in_dict["Blue"][conn]["pf"].get())

            X0 = np.array([200.0, 0.0])
            
            sol = root(neutral_equations, X0, args=(Vrw, Vwb, Ir_mag, Iw_mag, Ib_mag, pfr, pfw, pfb))

            if sol.success:
                X_sol = sol.x[0] + 1j*(sol.x[1])

                Vr = X_sol
                Vw = X_sol - Vrw
                Vb = X_sol - Vrw - Vwb

                Ir = cmath.rect(
                    Ir_mag,
                    np.angle(Vr) - np.sign(pfr)*math.acos(pfr)
                )

                Iw = cmath.rect(
                    Iw_mag,
                    np.angle(Vw) - np.sign(pfw)*math.acos(pfw)
                )

                Ib = cmath.rect(
                    Ib_mag,
                    np.angle(Vb) - np.sign(pfb)*math.acos(pfb)
                )

                Zr = Vr / Ir
                Zw = Vw / Iw
                Zb = Vb / Ib

                out_dict[conn]["Red"].set(f"{Zr:.4f}")
                out_dict[conn]["White"].set(f"{Zw:.4f}")
                out_dict[conn]["Blue"].set(f"{Zb:.4f}")
            else:
                raise RuntimeError("Root finder failed: " + str(sol.message))

    def calculate_matrix(self, in_dict, out_dict, n_connections):
        for conn in range(n_connections):

            Vrw = cmath.rect(
                float(in_dict["Red"][conn]["voltage"].get()), 
                math.radians(float(in_dict["Red"][conn]["voltage_angle"].get()))
            )

            Vwb = cmath.rect(
                float(in_dict["White"][conn]["voltage"].get()), 
                math.radians(float(in_dict["White"][conn]["voltage_angle"].get()))
            )

            Vbr = cmath.rect(
                float(in_dict["Blue"][conn]["voltage"].get()), 
                math.radians(float(in_dict["Blue"][conn]["voltage_angle"].get()))
            )
   
            Ir_mag = float(in_dict["Red"][conn]["current"].get())
            Iw_mag = float(in_dict["White"][conn]["current"].get())
            Ib_mag = float(in_dict["Blue"][conn]["current"].get())

            pfr = float(in_dict["Red"][conn]["pf"].get())
            pfw = float(in_dict["White"][conn]["pf"].get())
            pfb = float(in_dict["Blue"][conn]["pf"].get())

            Ir = cmath.rect(
                Ir_mag,
                np.angle(Vrw) - np.sign(pfr)*math.acos(pfr)
            )

            Iw = cmath.rect(
                Iw_mag,
                np.angle(Vwb) - np.sign(pfw)*math.acos(pfw)
            )

            Ib = cmath.rect(
                Ib_mag,
                np.angle(Vbr) - np.sign(pfb)*math.acos(pfb)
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

            out_dict[conn]["Red"].set(f"{Zr:.4f}")
            out_dict[conn]["White"].set(f"{Zw:.4f}")
            out_dict[conn]["Blue"].set(f"{Zb:.4f}")




if __name__ == "__main__":
    app = App()
    app.mainloop()


