import numpy as np
from scipy.optimize import minimize

def current_phasor_from_V(Vk, Ik_mag, pf, lagging=True):
    pf = float(np.clip(pf, -1.0, 1.0))
    phi = np.arccos(pf)
    if not lagging:
        phi = -phi
    angle_Ik = np.angle(Vk) - phi
    return Ik_mag * np.exp(1j * angle_Ik)

def objective_real(x, Vab_meas, Vbc_meas, Vca_meas,
                   Ia_mag, Ib_mag, Ic_mag,
                   pfa, pfb, pfc,
                   lag_a, lag_b, lag_c,
                   w_kcl=1.0, w_v=1.0):
    # x contains real and imag parts: [ReVa, ImVa, ReVb, ImVb, ReVc, ImVc]
    Va = x[0] + 1j*x[1]
    Vb = x[2] + 1j*x[3]
    Vc = x[4] + 1j*x[5]

    # currents (phasors) built from each phase voltage
    Ia = current_phasor_from_V(Va, Ia_mag, pfa, lagging=lag_a)
    Ib = current_phasor_from_V(Vb, Ib_mag, pfb, lagging=lag_b)
    Ic = current_phasor_from_V(Vc, Ic_mag, pfc, lagging=lag_c)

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
                                       lag_a=True, lag_b=True, lag_c=True,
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
                         lag_a, lag_b, lag_c,
                         w_kcl, w_v),
                   method='L-BFGS-B',
                   tol=1e-12)

    if not res.success:
        raise RuntimeError("Optimizer failed: " + res.message)

    x_opt = res.x
    Va = x_opt[0] + 1j*x_opt[1]
    Vb = x_opt[2] + 1j*x_opt[3]
    Vc = x_opt[4] + 1j*x_opt[5]

    Ia = current_phasor_from_V(Va, Ia_mag, pfa, lagging=lag_a)
    Ib = current_phasor_from_V(Vb, Ib_mag, pfb, lagging=lag_b)
    Ic = current_phasor_from_V(Vc, Ic_mag, pfc, lagging=lag_c)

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


Vab_meas = 252 * np.exp(1j * np.radians(120))
Vbc_meas = 252 * np.exp(1j * np.radians(120))
Vca_meas = 252 * np.exp(1j * np.radians(120))

result = solve_phase_voltages_least_squares(Vab_meas, Vbc_meas, Vca_meas,
                                       20000, 20000, 20000,
                                       0.25, 0.25, 0.25,
                                       lag_a=True, lag_b=True, lag_c=True,
                                       w_kcl=1.0, w_v=1.0, x0=None)

print(result["Za"])
print(result["Zb"])
print(result["Zc"])