import numpy as np
import cmath
from math import acos, radians
from scipy.optimize import root  # or fsolve

def current_phasor(Vk, Ik_mag, pf, lagging=True):
    """Return phasor I_k given complex Vk (phase-to-neutral), magnitude, PF and lead/lag."""
    # angle between V and I
    phi = np.arccos(np.clip(pf, -1.0, 1.0))
    if not lagging:
        phi = -phi  # leading: current leads voltage => subtract
    angle_Ik = np.angle(Vk) - phi
    return Ik_mag * np.exp(1j * angle_Ik)

def neutral_equations(x_vec, Vab, Vbc, Ia_mag, Ib_mag, Ic_mag, pfa, pfb, pfc, lag_a, lag_b, lag_c):
    """Return real and imaginary parts of I_a+I_b+I_c for root finding.
       x_vec = [u, v] real and imag parts of X."""
    X = x_vec[0] + 1j * x_vec[1]
    Va = X
    Vb = X - Vab
    Vc = X - Vab - Vbc

    Ia = current_phasor(Va, Ia_mag, pfa, lagging=lag_a)
    Ib = current_phasor(Vb, Ib_mag, pfb, lagging=lag_b)
    Ic = current_phasor(Vc, Ic_mag, pfc, lagging=lag_c)

    print(Vab)
    S = Ia + Ib + Ic
    # print(S)
    return [S.real, S.imag]  # we want these to be zero

# --- Example usage ---
# Provide complex line-to-line phasors (magnitudes + angles in radians):
Vab = 252 * np.exp(1j * np.radians(0.0))      # example: 400∠0°
Vbc = 252 * np.exp(1j * np.radians(-120.0))   # example
# Measured current magnitudes and PFs:
Ia_mag, Ib_mag, Ic_mag = 20000, 20000, 20000
pfa, pfb, pfc = 0.25, 0.25, 0.25
lag_a, lag_b, lag_c = True, True, True   # booleans, True if lagging, False if leading

# initial guess for X (u + jv) — use centroid or one voltage as guess
X0 = np.array([20.0, 0.0])  # guess: 200 + j0

sol = root(neutral_equations, X0, args=(Vab, Vbc, Ia_mag, Ib_mag, Ic_mag, pfa, pfb, pfc, lag_a, lag_b, lag_c))

if sol.success:
    X_sol = sol.x[0] + 1j * sol.x[1]
    Va = X_sol
    Vb = X_sol - Vab
    Vc = X_sol - Vab - Vbc

    # compute current phasors using the found Va/Vb/Vc
    Ia = current_phasor(Va, Ia_mag, pfa, lagging=lag_a)
    Ib = current_phasor(Vb, Ib_mag, pfb, lagging=lag_b)
    Ic = current_phasor(Vc, Ic_mag, pfc, lagging=lag_c)

    Za = Va / Ia
    Zb = Vb / Ib
    Zc = Vc / Ic

    print("X (neutral displacement) = ", X_sol)
    print("Za = ", Za, " Zb = ", Zb, " Zc = ", Zc)
else:
    raise RuntimeError("Root finder failed: " + str(sol.message))
