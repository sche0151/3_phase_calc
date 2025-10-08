import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import sympy
from scipy.optimize import root, minimize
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

def current_phasor_from_V(Vk, Ik_mag, pf):
    pf = float(np.clip(pf, -1.0, 1.0))
    phi = np.arccos(abs(pf))
    if pf < 0:
        phi = -phi
    angle_Ik = np.angle(Vk) - phi
    return Ik_mag * np.exp(1j * angle_Ik)

def objective_real(x, Vab_meas, Vbc_meas, Vca_meas,
                   Ia_mag, Ib_mag, Ic_mag,
                   pfa, pfb, pfc,
                   w_kcl=1.0, w_v=1.0):
    # x contains real and imag parts: [ReVa, ImVa, ReVb, ImVb, ReVc, ImVc]
    Va = x[0] + 1j*x[1]
    Vb = x[2] + 1j*x[3]
    Vc = x[4] + 1j*x[5]

    # currents (phasors) built from each phase voltage
    Ia = current_phasor_from_V(Va, Ia_mag, pfa)
    Ib = current_phasor_from_V(Vb, Ib_mag, pfb)
    Ic = current_phasor_from_V(Vc, Ic_mag, pfc)

    # KCL residual
    S = Ia + Ib + Ic
    kcl_term = (S.real**2 + S.imag**2)

    # voltage-fit residuals
    r_ab = Vab_meas - (Va - Vb)
    r_bc = Vbc_meas - (Vb - Vc)
    r_ca = Vca_meas - (Vc - Va)
    v_term = (abs(r_ab)**2 + abs(r_bc)**2 + abs(r_ca)**2)

    return w_kcl * kcl_term + w_v * v_term

def solve_phase_voltages_least_squares(Vab_meas, Vbc_meas, Vca_meas,
                                       Ia_mag, Ib_mag, Ic_mag,
                                       pfa, pfb, pfc,
                                       w_kcl=1.0, w_v=1.0, x0=None):
    # initial guess: build an approximate Va,Vb,Vc by picking a neutral X guess (centroid)
    if x0 is None:
        Va0 = 0+0j
        Vb0 = Va0 - Vab_meas
        Vc0 = Vb0 - Vbc_meas
        centroid = (Va0 + Vb0 + Vc0) / 3.0
        Va_guess = centroid
        Vb_guess = centroid - Vab_meas
        Vc_guess = centroid - Vab_meas - Vbc_meas
        x0 = [Va_guess.real, Va_guess.imag,
              Vb_guess.real, Vb_guess.imag,
              Vc_guess.real, Vc_guess.imag]

    res = minimize(objective_real, x0,
                   args=(Vab_meas, Vbc_meas, Vca_meas,
                         Ia_mag, Ib_mag, Ic_mag,
                         pfa, pfb, pfc,
                         w_kcl, w_v),
                   method='L-BFGS-B',
                   tol=1e-12)

    if not res.success:
        raise RuntimeError("Optimizer failed: " + res.message)

    x_opt = res.x
    Va = x_opt[0] + 1j*x_opt[1]
    Vb = x_opt[2] + 1j*x_opt[3]
    Vc = x_opt[4] + 1j*x_opt[5]

    Ia = current_phasor_from_V(Va, Ia_mag, pfa)
    Ib = current_phasor_from_V(Vb, Ib_mag, pfb)
    Ic = current_phasor_from_V(Vc, Ic_mag, pfc)

    Za = Va / Ia
    Zb = Vb / Ib
    Zc = Vc / Ic

    residual_kcl = Ia + Ib + Ic
    residual_v = (Vab_meas - (Va - Vb), Vbc_meas - (Vb - Vc), Vca_meas - (Vc - Va))

    return {
        "Va": Va, "Vb": Vb, "Vc": Vc,
        "Ia": Ia, "Ib": Ib, "Ic": Ic,
        "Za": Za, "Zb": Zb, "Zc": Zc,
        "residual_kcl": residual_kcl,
        "residual_v": residual_v,
        "success": res.success,
        "fun": res.fun
    }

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
            ("Red", "V(RW)", "I(R) kA"),
            ("White", "V(WB)", "I(W) kA"),
            ("Blue", "V(BR)", "I(B) kA"),
        ]

        connections = 1
        self.current_unit = 1000

        # mcmd = (self.)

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
                self.measured_entries[f"{phase}"][row_idx]["voltage_angle"].insert(0, str(0 + i*120))
                self.measured_entries[f"{phase}"][row_idx]["current"].insert(0, "20")
                self.measured_entries[f"{phase}"][row_idx]["current_angle"].insert(0, str(20 + i*120))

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
            ttk.Label(frame, text="∠").grid(row=0, column=4, padx=2, pady=2)

            for i in range(n_connections):
                row_idx = i + 1  # +1 to skip header

                # connection label
                ttk.Label(frame, text=f"{i+1}").grid(row=row_idx, column=0, padx=2, pady=2)

                # entries
                v_entry = ttk.Entry(frame, width=12)
                v_angle_entry = ttk.Entry(frame, width=5)
                i_entry = ttk.Entry(frame, width=12)
                i_angle_entry = ttk.Entry(frame, width=5)

                v_entry.grid(row=row_idx, column=1, padx=2, pady=2)
                v_angle_entry.grid(row=row_idx, column=2, padx=2, pady=2)
                i_entry.grid(row=row_idx, column=3, padx=2, pady=2)
                i_angle_entry.grid(row=row_idx, column=4, padx=2, pady=2)

                entries.append({
                    "voltage": v_entry,
                    "voltage_angle": v_angle_entry,
                    "current": i_entry,
                    "current_angle": i_angle_entry,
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
        try:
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

                Ir = cmath.rect(
                    float(in_dict["Red"][conn]["current"].get())*self.current_unit, 
                    math.radians(float(in_dict["Red"][conn]["current_angle"].get()))
                )

                Iw = cmath.rect(
                    float(in_dict["White"][conn]["current"].get())*self.current_unit, 
                    math.radians(float(in_dict["White"][conn]["current_angle"].get()))
                )

                Ib = cmath.rect(
                    float(in_dict["Blue"][conn]["current"].get())*self.current_unit, 
                    math.radians(float(in_dict["Blue"][conn]["current_angle"].get()))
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
        except:
            messagebox.showerror("Error", "Please enter all values")

    def calculate_minimise(self, in_dict, out_dict, n_connections):
        for conn in range(n_connections):

            Vrw = float(in_dict["Red"][conn]["voltage"].get()) * np.exp(1j *
                np.radians(float(in_dict["Red"][conn]["voltage_angle"].get())))

            Vwb = float(in_dict["White"][conn]["voltage"].get()) * np.exp(1j *
                np.radians(float(in_dict["White"][conn]["voltage_angle"].get())))

            Vbr = float(in_dict["Blue"][conn]["voltage"].get()) * np.exp(1j *
                np.radians(float(in_dict["Blue"][conn]["voltage_angle"].get())))
   
            Ir_mag = float(in_dict["Red"][conn]["current"].get())
            Iw_mag = float(in_dict["White"][conn]["current"].get())
            Ib_mag = float(in_dict["Blue"][conn]["current"].get())

            pfr = float(in_dict["Red"][conn]["pf"].get())
            pfw = float(in_dict["White"][conn]["pf"].get())
            pfb = float(in_dict["Blue"][conn]["pf"].get())

            result = solve_phase_voltages_least_squares(Vrw, Vwb, Vbr,
                                       Ir_mag, Iw_mag, Ib_mag,
                                       pfr, pfw, pfb,
                                       w_kcl=1.0, w_v=1.0, x0=None)
            
            # print(result)

            out_dict[conn]["Red"].set(f"{result["Va"]:.4f}")
            out_dict[conn]["White"].set(f"{result["Vb"]:.4f}")
            out_dict[conn]["Blue"].set(f"{result["Vc"]:.4f}")

    def validate_angle(self, P):
        if P == "":
            return True
        try: 
            value = float(P)
        except ValueError:
            return False
        
        return -360 <= value <= 360
    
    def validate_mag(self, P):
        if P == "":
            return True
        try: 
            value = float(P)
        except ValueError:
            return False
        
        return 0 <= value
        
if __name__ == "__main__":
    app = App()
    app.mainloop()


