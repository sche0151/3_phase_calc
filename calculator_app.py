import tkinter as tk
from tkinter import messagebox
from scipy.optimize import least_squares
import math, cmath
import numpy as np

class calculator(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.name = "Impedance Calculator"
        self.controller = controller

        
        # top frame
        self.top_frame = tk.Frame(self)
        self.top_frame.pack(side="top", padx=10, pady=5)

        self.measured_frame = tk.LabelFrame(self.top_frame, text="Measured values")
        self.target_frame = tk.LabelFrame(self.top_frame, text="Target values")
        self.middle_frame = tk.Frame(self.top_frame)

        self.measured_frame.pack(side="top", padx=5, pady=5)
        self.target_frame.pack(side="top", padx=5, pady=5)
        self.middle_frame.pack(side="top")


        # define phases
        phases = [
            ("R", "Vr (V)", "Ir (kA)"),
            ("W", "Vw (V)", "Iw (kA)"),
            ("B", "Vb (V)", "Ib (kA)"),
        ]

        connections = 1
        self.current_unit = 1000
                
        # copydown button
        self.copydown_button = tk.Button(self.middle_frame, text="Copy downward", command= lambda: self.copydown(phases, connections), width=25)
        self.copydown_button.grid(row=0, column=1)

        tk.Button(self.middle_frame, text="Copy measured across", command= lambda: self.copyacross(self.measured_entries, connections), width=25).grid(row=0, column=0)
        tk.Button(self.middle_frame, text="Copy target across", command= lambda: self.copyacross(self.target_entries, connections),width=25).grid(row=0, column=2)

        # Dictionaries: {phase: [ {voltage, voltage_angle, current, pf}, ... ]}
        self.measured_entries = {}
        self.target_entries = {}
        self.measured_output_entries = []   # list of dicts, one per connection
        self.target_output_entries = []   # list of dicts, one per connection

        for row, (phase, v_label, i_label) in enumerate(phases):
            # build frames for each phase
            self.measured_entries[phase] = self.build_phase_pf(
                parent=self.measured_frame,
                title=f"{phase} phase",
                v_text=v_label,
                i_text=i_label,
                col=row,
                n_connections = connections,
                Ein=self.measured_entries,
                Eout=self.measured_output_entries
            )
            # print(self.measured_entries)
            self.target_entries[phase] = self.build_phase_pf(
                parent=self.target_frame,
                title=f"{phase} phase",
                v_text=v_label,
                i_text=i_label,
                col=row,
                n_connections = connections,
                Ein=self.target_entries,
                Eout=self.target_output_entries
            )

        # bottom frame
        self.bottom_frame = tk.Frame(self)
        self.bottom_frame.pack(side="top", padx=10, pady=10)

        # Load type
        self.options_frame = tk.LabelFrame(self.bottom_frame, text="Load type")
        # self.options_frame.pack(side="right", padx=10, pady=5, expand=True)

        self.yconnected = tk.BooleanVar()
        self.yconnected.set(True)
        self.radio_wye = tk.Radiobutton(self.options_frame, text="Y-Connected", variable=self.yconnected, value=True)
        self.radio_delta = tk.Radiobutton(self.options_frame, text="Δ-Connected", variable=self.yconnected, value=False)

        self.radio_wye.grid(row=0, column=2, padx=10, pady=2)
        self.radio_delta.grid(row=1, column=2, padx=10, pady=2)

        # output
        self.measured_output_frame_outer = tk.LabelFrame(self.bottom_frame, text="Measured Impedances")
        self.measured_output_frame_outer.pack(side="left", padx=10, pady=5, expand=True)
        self.target_output_frame_outer = tk.LabelFrame(self.bottom_frame, text="Target Impedances")
        self.target_output_frame_outer.pack(side="left", padx=10, pady=5, expand=True)

        self.measured_output_frame = tk.Frame(self.measured_output_frame_outer)
        self.measured_output_frame.pack(side="top", expand=True)
        self.target_output_frame = tk.Frame(self.target_output_frame_outer)
        self.target_output_frame.pack(side="top", expand=True)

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
        
        self.difference_output_frame_outer = tk.LabelFrame(self, text="Difference Impedances")
        self.difference_output_frame_outer.pack(side="left", padx=10, pady=5, expand=True)
        self.difference_output_frame = tk.Frame(self.difference_output_frame_outer)
        # self.difference_output_frame.pack(side="top", expand=True)
        self.difference_entries = []   # list of dicts, one per connection
        self.difference_entries = self.build_output(
            parent=self.difference_output_frame,
            input=self.difference_entries,
            n_connections=connections
        )
        # tk.Button(
        #     self.difference_output_frame_outer, 
        #     text="Calculate", command=lambda: self.calculate_difference(self.measured_output_entries, self.target_output_entries, self.difference_entries, connections)
        #     ).pack(side="bottom", pady=5)

        # self.populate(phases, connections)

    def copydown(self, phases, n_connections):
        for i, (phase, v_label, i_label) in enumerate(phases):
                for j in range(n_connections):
                    row_idx = j

                    self.target_entries[f"{phase}"][f"Connection {row_idx}"]["voltage"].delete(0, tk.END)
                    self.target_entries[f"{phase}"][f"Connection {row_idx}"]["current"].delete(0, tk.END)
                    self.target_entries[f"{phase}"][f"Connection {row_idx}"]["pf"].delete(0, tk.END)

                    self.target_entries[f"{phase}"][f"Connection {row_idx}"]["voltage"].insert(
                        0,
                        str(self.measured_entries[f"{phase}"][f"Connection {row_idx}"]["voltage"].get())
                        )
                    
                    self.target_entries[f"{phase}"][f"Connection {row_idx}"]["current"].insert(
                        0,
                        str(self.measured_entries[f"{phase}"][f"Connection {row_idx}"]["current"].get())
                        )
                    
                    self.target_entries[f"{phase}"][f"Connection {row_idx}"]["pf"].insert(
                        0, str(self.measured_entries[f"{phase}"][f"Connection {row_idx}"]["pf"].get())
                        )
                        
    def copyacross(self, dict, n_connections):
        for j in range(n_connections):
            row_idx = j

            dict["W"][f"Connection {row_idx}"]["voltage"].delete(0, tk.END)
            dict["W"][f"Connection {row_idx}"]["current"].delete(0, tk.END)
            dict["W"][f"Connection {row_idx}"]["pf"].delete(0, tk.END)
            dict["B"][f"Connection {row_idx}"]["voltage"].delete(0, tk.END)
            dict["B"][f"Connection {row_idx}"]["current"].delete(0, tk.END)
            dict["B"][f"Connection {row_idx}"]["pf"].delete(0, tk.END)

            dict["W"][f"Connection {row_idx}"]["voltage"].insert(
                0,
                str(dict["R"][f"Connection {row_idx}"]["voltage"].get())
                )
            
            dict["W"][f"Connection {row_idx}"]["current"].insert(
                0,
                str(dict["R"][f"Connection {row_idx}"]["current"].get())
                )
            
            dict["W"][f"Connection {row_idx}"]["pf"].insert(
                0, str(dict["R"][f"Connection {row_idx}"]["pf"].get())
                )

            dict["B"][f"Connection {row_idx}"]["voltage"].insert(
                0,
                str(dict["R"][f"Connection {row_idx}"]["voltage"].get())
                )
            
            dict["B"][f"Connection {row_idx}"]["current"].insert(
                0,
                str(dict["R"][f"Connection {row_idx}"]["current"].get())
                )
            
            dict["B"][f"Connection {row_idx}"]["pf"].insert(
                0, str(dict["R"][f"Connection {row_idx}"]["pf"].get())
                )

    def populate(self, phases, n_connections):
        for i, (phase, v_label, i_label) in enumerate(phases):
            for j in range(n_connections):
                row_idx = j
                self.measured_entries[f"{phase}"][f"Connection {row_idx}"]["voltage"].insert(0, "232")
                self.measured_entries[f"{phase}"][f"Connection {row_idx}"]["current"].insert(0, "20")
                self.measured_entries[f"{phase}"][f"Connection {row_idx}"]["pf"].insert(0, "0.25")
                self.target_entries[f"{phase}"][f"Connection {row_idx}"]["voltage"].insert(0, "232")
                self.target_entries[f"{phase}"][f"Connection {row_idx}"]["current"].insert(0, "20")
                self.target_entries[f"{phase}"][f"Connection {row_idx}"]["pf"].insert(0, "0.25")

    def build_phase_pf(self, parent, title, v_text, i_text, col, n_connections, Ein, Eout):
            # access format:
            # dictionary['Phase'][connection]['value name']
            # self.measured_entries["Red"][0]["voltage"]

            frame = tk.LabelFrame(parent, text=title)
            frame.grid(row=0, column=col, padx=5, pady=5, sticky="n")

            entries = {}

            # header row
            tk.Label(frame, text=f"{v_text}").grid(row=0, column=1, padx=2, pady=2)
            tk.Label(frame, text=f"{i_text}").grid(row=0, column=2, padx=2, pady=2)
            tk.Label(frame, text="P.F.").grid(row=0, column=3, padx=2, pady=2)

            for i in range(n_connections):
                row_idx = i + 1  # +1 to skip header

                # entries
                v_entry = tk.Entry(frame, width=12)
                i_entry = tk.Entry(frame, width=12)
                pf_entry = tk.Entry(frame, width=5)

                v_entry.grid(row=row_idx, column=1, padx=2, pady=2)
                i_entry.grid(row=row_idx, column=2, padx=2, pady=2)
                pf_entry.grid(row=row_idx, column=3, padx=2, pady=2)

                v_entry.bind(
                    "<Return>",
                    lambda e:
                    self.calculate_minimise(Ein, Eout, n_connections)
                )

                i_entry.bind(
                    "<Return>",
                    lambda e:
                    self.calculate_minimise(Ein, Eout, n_connections)
                )

                pf_entry.bind(
                    "<Return>",
                    lambda e:
                    self.calculate_minimise(Ein, Eout, n_connections)
                )

                entries.setdefault(f"Connection {i}", {
                    "voltage": v_entry,
                    "current": i_entry,
                    "pf": pf_entry,
                })
            return entries

    def build_output(self, parent, input, n_connections):
        # access format:
        # dictionary[connection]['Phase'].set()

        entries = []

        # header row

        tk.Label(parent, text="Red phase").grid(row=0, column=1, padx=2, pady=2)
        tk.Label(parent, text="White phase").grid(row=0, column=2, padx=2, pady=2)
        tk.Label(parent, text="Blue phase").grid(row=0, column=3, padx=2, pady=2)       
        
        for i in range(n_connections):  # up to any no. of connections
            row_entries = {}

            row_idx = i*2 + 1

            # StringVars for this row
            zr_str = tk.StringVar(value="")
            zw_str = tk.StringVar(value="")
            zb_str = tk.StringVar(value="")

            # Labels: resistance or reactance
            tk.Label(parent, text="R (mΩ)").grid(row=row_idx, column=0, padx=5, pady=2)
            tk.Label(parent, text="X (mΩ)").grid(row=row_idx+1, column=0, padx=5, pady=2)

            # Red output
            row_entries["R"] = {}
            row_entries["R"]["R"] = tk.StringVar()
            row_entries["R"]["X"] = tk.StringVar()
            out_red_resistance = tk.Entry(parent, width=10, textvariable=row_entries["R"]["R"], state="readonly")
            out_red_resistance.grid(row=row_idx, column=1, padx=5, pady=2)
            out_red_reactance = tk.Entry(parent, width=10, textvariable=row_entries["R"]["X"], state="readonly")
            out_red_reactance.grid(row=row_idx+1, column=1, padx=5, pady=2)

            # White output
            row_entries["W"] = {}
            row_entries["W"]["R"] = tk.StringVar()
            row_entries["W"]["X"] = tk.StringVar()
            out_White_resistance = tk.Entry(parent, width=10, textvariable=row_entries["W"]["R"], state="readonly")
            out_White_resistance.grid(row=row_idx, column=2, padx=5, pady=2)
            out_White_reactance = tk.Entry(parent, width=10, textvariable=row_entries["W"]["X"], state="readonly")
            out_White_reactance.grid(row=row_idx+1, column=2, padx=5, pady=2)

            # Blue output
            row_entries["B"] = {}
            row_entries["B"]["R"] = tk.StringVar()
            row_entries["B"]["X"] = tk.StringVar()
            out_Blue_resistance = tk.Entry(parent, width=10, textvariable=row_entries["B"]["R"], state="readonly")
            out_Blue_resistance.grid(row=row_idx, column=3, padx=5, pady=2)
            out_Blue_reactance = tk.Entry(parent, width=10, textvariable=row_entries["B"]["X"], state="readonly")
            out_Blue_reactance.grid(row=row_idx+1, column=3, padx=5, pady=2)

            entries.append(row_entries)

        return entries
    
    def calculate_minimise(self, in_dict, out_dict, n_connections):
        if in_dict == self.measured_entries:
            out_dict = self.measured_output_entries
        elif in_dict == self.target_entries:
            out_dict = self.target_output_entries
        self.minimise_calculation(in_dict, out_dict, n_connections)
        try:
            self.calculate_difference(self.measured_output_entries, self.target_output_entries, self.difference_entries, n_connections)
        except:
            print("Could not calculate difference properly")


    def minimise_calculation(self, in_dict, out_dict, n_connections):
        try:
            for conn in range(n_connections):

                Ir_mag = float(in_dict["R"][f"Connection {conn}"]["current"].get())*self.current_unit
                Iw_mag = float(in_dict["W"][f"Connection {conn}"]["current"].get())*self.current_unit
                Ib_mag = float(in_dict["B"][f"Connection {conn}"]["current"].get())*self.current_unit

                Ir_phi = angle_from_pf(float(in_dict["R"][f"Connection {conn}"]["pf"].get()))

                Ir_angle, Iw_angle, Ib_angle = side_directions_from_lengths(Ir_mag, Iw_mag, Ib_mag, Ir_phi)

                Vr_angle = Ir_angle - Ir_phi
                Vw_angle = Iw_angle - angle_from_pf(float(in_dict["W"][f"Connection {conn}"]["pf"].get()))
                Vb_angle = Ib_angle - angle_from_pf(float(in_dict["B"][f"Connection {conn}"]["pf"].get()))

                Vr_input = phasor_maker(float(in_dict["R"][f"Connection {conn}"]["voltage"].get()), 0)
                Vw_input = phasor_maker(float(in_dict["W"][f"Connection {conn}"]["voltage"].get()), 120)
                Vb_input = phasor_maker(float(in_dict["B"][f"Connection {conn}"]["voltage"].get()), 240)
                
                Vrw_mag = abs(-Vr_input + Vw_input)
                Vwb_mag = abs(-Vw_input + Vb_input)
                Vbr_mag = abs(-Vb_input + Vr_input)

                Vr_mag, Vw_mag, Vb_mag = solve_rays_from_triangle(Vwb_mag, Vbr_mag, Vrw_mag, Vr_angle, Vw_angle, Vb_angle)

                Vr = phasor_maker(Vr_mag, Vr_angle)
                Vw = phasor_maker(Vw_mag, Vw_angle)
                Vb = phasor_maker(Vb_mag, Vb_angle)

                Ir = phasor_maker(Ir_mag, Ir_angle)
                Iw = phasor_maker(Iw_mag, Iw_angle)
                Ib = phasor_maker(Ib_mag, Ib_angle)

                Zr = Vr/Ir
                Zw = Vw/Iw
                Zb = Vb/Ib

                out_dict[conn]["R"]["R"].set(f"{np.real(Zr)*1000:.4f}")
                out_dict[conn]["R"]["X"].set(f"{np.imag(-Zr)*1000:.4f}")
                out_dict[conn]["W"]["R"].set(f"{np.real(Zw)*1000:.4f}")
                out_dict[conn]["W"]["X"].set(f"{np.imag(-Zw)*1000:.4f}")
                out_dict[conn]["B"]["R"].set(f"{np.real(Zb)*1000:.4f}")
                out_dict[conn]["B"]["X"].set(f"{np.imag(-Zb)*1000:.4f}")               
        except:
            messagebox.showerror("Error", "Please enter all values")
        return

    def calculate_difference(self, in_dict1, in_dict2, out_dict, n_connections):
        for conn in range(n_connections):
            for phase in ("R", "W", "B"):
                R1 = float(in_dict1[conn][f"{phase}"]["R"].get())
                R2 = float(in_dict2[conn][f"{phase}"]["R"].get())
                out_dict[conn][f"{phase}"]["R"].set(f"{np.real(R2-R1):.4f}")
                self.difference_entries[conn][f"{phase}"]["R"].set(f"{np.real(R2-R1):.4f}")
                
                X1 = float(in_dict1[conn][f"{phase}"]["X"].get())
                X2 = float(in_dict2[conn][f"{phase}"]["X"].get())
                out_dict[conn][f"{phase}"]["X"].set(f"{np.real(X2-X1):.4f}")
                self.difference_entries[conn][f"{phase}"]["X"].set(f"{np.real(X2-X1):.4f}")
        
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

def side_directions_from_lengths(a, b, c, phi_deg):
    """
    Given side lengths a,b,c and side A direction phi_deg (degrees),
    with sides ordered A->B->C counterclockwise, return directions (deg)
    theta_A, theta_B, theta_C measured from +X (0..360).
    """
    # triangle existence
    if not (a + b > c and b + c > a and c + a > b):
        raise ValueError("Invalid side lengths: triangle inequality violated")

    # helper: safe arccos
    def safe_acos(x):
        return math.acos(max(-1.0, min(1.0, x)))

    # interior angles between adjacent sides:
    # interior at vertex between A and B (opposite side c)
    cos_beta = (a*a + b*b - c*c) / (2*a*b)
    beta = safe_acos(cos_beta)  # radians

    # interior at vertex between B and C (opposite side a) -> gamma at vertex between B and C
    cos_gamma = (b*b + c*c - a*a) / (2*b*c)
    gamma = safe_acos(cos_gamma)  # radians

    # directions (radians)
    theta_A = math.radians(phi_deg)
    theta_B = theta_A + (math.pi - beta)   # rotate CCW by exterior angle
    theta_C = theta_B + (math.pi - gamma)

    # normalize to 0..360 degrees
    def norm_deg(rad):
        deg = math.degrees(rad) % 360.0
        if deg < 0:
            deg += 360.0
        return deg

    return norm_deg(theta_A), norm_deg(theta_B), norm_deg(theta_C)

def angle_from_pf(pf):
    return np.degrees(np.arccos(pf))*np.sign(pf)

def solve_rays_from_triangle(a, b, c, phiA_deg, phiB_deg, phiC_deg, x0=None):
    """
    Solve for rA, rB, rC > 0 such that vertices at r_k * exp(j*phi_k) have side lengths a,b,c.
    Angles in degrees. Returns (rA, rB, rC).
    Raises RuntimeError if solver fails or no positive solution found.
    """
    # convert angles to radians
    phiA = math.radians(phiA_deg)
    phiB = math.radians(phiB_deg)
    phiC = math.radians(phiC_deg)

    cosAB = math.cos(phiA - phiB)
    cosBC = math.cos(phiB - phiC)
    cosCA = math.cos(phiC - phiA)

    # residual function (3 residuals)
    def residuals(r):
        rA, rB, rC = r
        # enforce nonnegativity softly: return big residual if negative
        if rA <= 0 or rB <= 0 or rC <= 0:
            return np.array([1e6 + max(0,-rA), 1e6 + max(0,-rB), 1e6 + max(0,-rC)])
        res1 = rA*rA + rB*rB - 2*rA*rB*cosAB - c*c   # |A-B|^2 - c^2 = 0
        res2 = rB*rB + rC*rC - 2*rB*rC*cosBC - a*a   # |B-C|^2 - a^2 = 0
        res3 = rC*rC + rA*rA - 2*rC*rA*cosCA - b*b   # |C-A|^2 - b^2 = 0
        return np.array([res1, res2, res3], dtype=float)

    # initial guess: average triangle size / (2*sin) is messy; use simple safe guess
    if x0 is None:
        avg_side = (a + b + c) / 3.0
        x0 = np.array([avg_side, avg_side, avg_side])

    # solve with bounds to enforce positivity
    sol = least_squares(residuals, x0, bounds=(1e-9, np.inf), xtol=1e-12, ftol=1e-12, gtol=1e-12)

    if not sol.success:
        raise RuntimeError("Solver failed: " + sol.message)

    rA, rB, rC = sol.x
    # sanity check: residuals small
    if np.linalg.norm(residuals(sol.x)) > 1e-6:
        raise RuntimeError("No consistent positive solution found (residual too large).")

    return rA, rB, rC

def phasor_maker(mag, angle):
    return mag * np.exp(1j * np.radians(angle))

# ------------------------
# Run Locally (for testing this file directly)
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Refactored calculator")
    app = calculator(root)
    app.pack(fill="both", expand=True)
    root.mainloop()