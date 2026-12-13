"""The curve-fitting model library: equation (in X), its parameters, a first guess from the data,
and a plain description. Equations use numpy names (exp, log, log10, sqrt…); fitting is lmfit's."""
import numpy as np

R = 8.314462618  # J/(mol·K)


def _span(x, y):
    i = np.argsort(x)
    return x[i], y[i], float(np.min(y)), float(np.max(y)), float(np.ptp(x)) or 1.0


def g_decay(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"Y0": y[0], "Plateau": y[-1], "K": 3 / w}


def g_growth(x, y):
    x, y, lo, hi, w = _span(x, y)
    pos = y[y > 0]
    k = np.log(pos[-1] / pos[0]) / w if len(pos) > 1 and pos[0] > 0 else 1 / w
    return {"Y0": max(y[0], 1e-9), "K": k}


def g_power(x, y):
    m = (x > 0) & (y > 0)
    if m.sum() >= 2:
        b, a = np.polyfit(np.log(x[m]), np.log(y[m]), 1)
        return {"A": float(np.exp(a)), "B": float(b)}
    return {"A": 1.0, "B": 1.0}


def g_log(x, y):
    m = x > 0
    if m.sum() >= 2:
        b, a = np.polyfit(np.log(x[m]), y[m], 1)
        return {"A": float(a), "B": float(b)}
    return {"A": 0.0, "B": 1.0}


def g_sigmoid(x, y):
    x, y, lo, hi, w = _span(x, y)
    mid = x[np.argmin(np.abs(y - (lo + hi) / 2))]
    return {"Bottom": lo, "Top": hi, "X50": mid, "Slope": 4 / w}


def g_dose(x, y):
    x, y, lo, hi, w = _span(x, y)
    pos = x[x > 0]
    mid = x[np.argmin(np.abs(y - (lo + hi) / 2))]
    return {"Bottom": lo, "Top": hi, "EC50": mid if mid > 0 else (float(np.median(pos)) if len(pos) else 1.0), "Hill": 1.0}


def g_peak(x, y):
    i = int(np.argmax(y))
    x2, y2, lo, hi, w = _span(x, y)
    return {"Amplitude": float(y[i]) - lo, "Center": float(x[i]), "Width": w / 6, "Baseline": lo}


def g_sat(x, y):
    x, y, lo, hi, w = _span(x, y)
    half = x[np.argmin(np.abs(y - hi / 2))]
    return {"Ymax": hi * 1.1, "K": float(half) if half > 0 else w / 4}


def g_arrh(x, y):
    m = (x > 0) & (y > 0)
    if m.sum() >= 2:
        b, a = np.polyfit(1 / x[m], np.log(y[m]), 1)
        return {"A": float(np.exp(a)), "Ea": float(-b * R)}
    return {"A": 1.0, "Ea": 50000.0}


def g_avrami(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"k": (1 / w) ** 2, "n": 2.0}


def g_freund(x, y):
    p = g_power(x, y)
    return {"Kf": p["A"], "n": 1 / p["B"] if p["B"] else 1.0}


def g_peak2(x, y):
    """Two peaks: the highest, and the highest far enough from it."""
    x, y, lo, hi, w = _span(x, y)
    i = int(np.argmax(y))
    far = np.abs(x - x[i]) > w / 8
    j = int(np.argmax(np.where(far, y, -np.inf))) if far.any() else i
    return {"A1": hi - lo, "C1": float(x[i]), "W1": w / 12, "A2": float(y[j]) - lo, "C2": float(x[j]), "W2": w / 12, "Baseline": lo}


def g_assoc(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"Y0": y[0], "Plateau": y[-1], "K": 3 / w}


def g_line(x, y):
    b, a = np.polyfit(x, y, 1) if len(x) > 1 else (0.0, float(np.mean(y)))
    return {"A": float(a), "B": float(b)}


def g_sine(x, y):
    """Period from the strongest frequency of the evenly spaced data (or the X span), amplitude from the spread."""
    x, y, lo, hi, w = _span(x, y)
    per = w / 2
    if len(x) >= 8:
        f = np.fft.rfftfreq(len(x), (x[-1] - x[0]) / (len(x) - 1) or 1)
        s = np.abs(np.fft.rfft(y - y.mean()))
        if len(s) > 1 and f[1 + int(np.argmax(s[1:]))] > 0:
            per = 1 / f[1 + int(np.argmax(s[1:]))]
    M = np.column_stack([np.sin(2 * np.pi * x / per), np.cos(2 * np.pi * x / per), np.ones_like(x)])
    s, c, y0 = np.linalg.lstsq(M, y, rcond=None)[0]
    return {"Y0": float(y0), "A": float(np.hypot(s, c)) or (hi - lo) / 2, "W": float(per), "Xc": float(-np.arctan2(c, s) * per / (2 * np.pi)), "T": w}


def g_sat_n(x, y):
    s = g_sat(x, y)
    return {**s, "Vmax": s["Ymax"], "Km": s["K"], "Kd": s["K"], "Bmax": s["Ymax"], "Khalf": s["K"], "n": 1.0, "h": 1.0}


def g_logdose(x, y):
    x, y, lo, hi, w = _span(x, y)
    mid = x[np.argmin(np.abs(y - (lo + hi) / 2))]
    return {"Bottom": lo, "Top": hi, "LogEC50": float(mid), "LogIC50": float(mid), "Hill": 1.0 if y[-1] >= y[0] else -1.0, "S": 1.0}


def g_twosite(x, y):
    s = g_sat(x, y)
    return {"Bmax1": s["Ymax"] / 2, "Kd1": s["K"] / 5, "Bmax2": s["Ymax"] / 2, "Kd2": s["K"] * 5}


def g_cdf(x, y):
    x, y, lo, hi, w = _span(x, y)
    mid = x[np.argmin(np.abs(y - (lo + hi) / 2))]
    return {"Top": hi, "L": float(mid) if mid > 0 else w / 2, "k": 2.0, "A": hi, "p": 2.0, "Linf": hi, "X0": float(x[0]), "t0": float(x[0]), "K": 2 / w}


def g_temp(x, y):
    a = g_arrh(x, y)
    return {**a, "dH": a["Ea"], "dS": 0.0, "B": a["Ea"] / R, "T0": max(float(np.min(x)) * 0.5, 1.0), "C": 1.0, "Theta": 0.0}


def g_recip(x, y):
    m = x != 0
    if m.sum() >= 2:
        b, a = np.polyfit(1 / x[m], y[m], 1)
        return {"A": float(a), "B": float(b), "S0": float(a), "K": float(b)}
    return {"A": 0.0, "B": 1.0, "S0": 0.0, "K": 1.0}


def g_isqrt(x, y):
    m = x > 0
    if m.sum() >= 2:
        b, a = np.polyfit(1 / np.sqrt(x[m]), y[m], 1)
        return {"S0": float(a), "K": float(b)}
    return {"S0": 0.0, "K": 1.0}


def g_order2(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"A0": float(y[0]) or 1.0, "k": 3 / (w * (abs(float(y[0])) or 1.0)), "k0": (float(y[0]) - float(y[-1])) / w}


def g_sine_line(x, y):
    """The straight line first, then the sine of what is left; the phase from a linear fit of sin and cos at that period."""
    ln = g_line(x, y)
    r = y - ln["A"] - ln["B"] * x
    w = g_sine(x, r)["W"]
    M = np.column_stack([np.sin(2 * np.pi * x / w), np.cos(2 * np.pi * x / w)])
    s, c = np.linalg.lstsq(M, r, rcond=None)[0]
    return {**ln, "Amp": float(np.hypot(s, c)) or float(np.std(r)), "W": w, "Xc": float(-np.arctan2(c, s) * w / (2 * np.pi))}


# [id, category, name, equation, guess, what it means, typical parameters, X range for the small picture]
LIBRARY = [
    ["exp_decay", "Exponential", "Exponential decay (one phase)", "(Y0 - Plateau)*exp(-K*X) + Plateau", g_decay, "Falls from Y0 to a plateau at rate K; half-life ln(2)/K.", {"Y0": 100, "Plateau": 10, "K": 0.5}, (0, 10)],
    ["exp_decay2", "Exponential", "Exponential decay (two phases)", "Plateau + SpanFast*exp(-KFast*X) + SpanSlow*exp(-KSlow*X)",
     lambda x, y: {"Plateau": float(np.min(y)), "SpanFast": float(np.ptp(y)) / 2, "SpanSlow": float(np.ptp(y)) / 2, "KFast": 10 / (float(np.ptp(x)) or 1), "KSlow": 1 / (float(np.ptp(x)) or 1)},
     "Two exponential phases with rates KFast and KSlow.", {"Plateau": 5, "SpanFast": 60, "SpanSlow": 35, "KFast": 2, "KSlow": 0.2}, (0, 10)],
    ["exp_decay3", "Exponential", "Exponential decay (three phases)", "Plateau + S1*exp(-K1*X) + S2*exp(-K2*X) + S3*exp(-K3*X)",
     lambda x, y: {"Plateau": float(np.min(y)), "S1": float(np.ptp(y)) / 3, "S2": float(np.ptp(y)) / 3, "S3": float(np.ptp(y)) / 3, "K1": 30 / (float(np.ptp(x)) or 1), "K2": 3 / (float(np.ptp(x)) or 1), "K3": 0.3 / (float(np.ptp(x)) or 1)},
     "Three exponential phases (fast, middle, slow).", {"Plateau": 2, "S1": 40, "S2": 35, "S3": 23, "K1": 5, "K2": 0.8, "K3": 0.1}, (0, 10)],
    ["exp_growth", "Exponential", "Exponential growth", "Y0*exp(K*X)", g_growth, "Grows from Y0 at rate K; doubling time ln(2)/K.", {"Y0": 1, "K": 0.3}, (0, 10)],
    ["exp_assoc", "Exponential", "One-phase association", "Y0 + (Plateau - Y0)*(1 - exp(-K*X))", g_assoc, "Rises from Y0 towards a plateau at rate K (binding over time, charging, heating).", {"Y0": 5, "Plateau": 100, "K": 0.5}, (0, 10)],
    ["exp_assoc2", "Exponential", "Two-phase association", "Y0 + SpanFast*(1 - exp(-KFast*X)) + SpanSlow*(1 - exp(-KSlow*X))",
     lambda x, y: {"Y0": float(np.min(y)), "SpanFast": float(np.ptp(y)) / 2, "SpanSlow": float(np.ptp(y)) / 2, "KFast": 10 / (float(np.ptp(x)) or 1), "KSlow": 1 / (float(np.ptp(x)) or 1)},
     "A rise in two phases, fast and slow.", {"Y0": 0, "SpanFast": 50, "SpanSlow": 50, "KFast": 2, "KSlow": 0.2}, (0, 10)],
    ["exp_linear", "Exponential", "Exponential decay with a sloping baseline", "A*exp(-K*X) + B*X + C", lambda x, y: {"A": float(np.ptp(y)), "K": 3 / (float(np.ptp(x)) or 1), "B": 0.0, "C": float(np.min(y))},
     "A decay over a straight baseline (drift).", {"A": 80, "K": 0.8, "B": 2, "C": 10}, (0, 10)],
    ["stretched", "Exponential", "Stretched exponential (Kohlrausch)", "A*exp(-(X/Tau)**Beta) + C", lambda x, y: {"A": float(np.ptp(y)), "Tau": (float(np.ptp(x)) or 1) / 3, "Beta": 0.7, "C": float(np.min(y))},
     "Relaxation with a spread of rates; Beta between 0 and 1.", {"A": 90, "Tau": 2, "Beta": 0.6, "C": 5}, (0.01, 10)],
    ["first_order", "Kinetics", "First-order reaction", "A0*exp(-k*X)", lambda x, y: {"A0": float(np.max(y)), "k": 3 / (float(np.ptp(x)) or 1)}, "Concentration against time; half-life ln(2)/k.", {"A0": 1, "k": 0.4}, (0, 10)],
    ["second_order", "Kinetics", "Second-order reaction", "A0/(1 + A0*k*X)", g_order2, "Concentration against time for a reaction of order two; half-life 1/(k·A0).", {"A0": 1, "k": 0.6}, (0, 10)],
    ["mm", "Kinetics", "Michaelis-Menten (saturation)", "Ymax*X/(K + X)", g_sat, "Rises to Ymax; half of Ymax at X = K.", {"Ymax": 100, "K": 2}, (0, 20)],
    ["subst_inhib", "Kinetics", "Substrate inhibition", "Vmax*X/(Km + X*(1 + X/Ki))", lambda x, y: {**g_sat_n(x, y), "Ki": float(np.max(x)) or 1.0}, "Rate rises, then falls at high substrate; Ki the inhibition constant.", {"Vmax": 100, "Km": 1, "Ki": 10}, (0, 30)],
    ["hill", "Kinetics", "Hill (allosteric sigmoidal)", "Vmax*X**h/(Khalf**h + X**h)", g_sat_n, "Cooperative binding or kinetics; h is the Hill coefficient.", {"Vmax": 100, "Khalf": 5, "h": 2.5}, (0, 20)],
    ["avrami", "Kinetics", "Avrami (JMAK) transformation", "1 - exp(-k*X**n)", g_avrami, "Fraction transformed against time; Avrami exponent n.", {"k": 0.01, "n": 2.5}, (0, 10)],
    ["arrhenius", "Kinetics", "Arrhenius (X is temperature in K)", "A*exp(-Ea/(8.314462618*X))", g_arrh, "Rate against temperature; Ea in J/mol.", {"A": 1e6, "Ea": 50000}, (280, 400)],
    ["eyring", "Kinetics", "Eyring (X is temperature in K)", "(1.380649e-23*X/6.62607015e-34)*exp(dS/8.314462618)*exp(-dH/(8.314462618*X))", g_temp,
     "Rate against temperature by transition-state theory: activation enthalpy dH (J/mol) and entropy dS (J/(mol·K)).", {"dH": 60000, "dS": -80}, (280, 400)],
    ["vft", "Kinetics", "Vogel-Fulcher-Tammann (X is temperature)", "A*exp(-B/(X - T0))", g_temp, "Viscosity, relaxation or conductivity of glasses and polymers near T0.", {"A": 1000, "B": 800, "T0": 150}, (250, 450)],
    ["logistic", "Growth and sigmoidal", "Logistic (sigmoid)", "Bottom + (Top - Bottom)/(1 + exp(-Slope*(X - X50)))", g_sigmoid, "S-shaped curve between Bottom and Top, half-way at X50.", {"Bottom": 0, "Top": 100, "X50": 5, "Slope": 1.5}, (0, 10)],
    ["gompertz", "Growth and sigmoidal", "Gompertz growth", "Bottom + (Top - Bottom)*exp(-exp(-Slope*(X - X50)))", g_sigmoid, "An asymmetric S-shaped growth curve.", {"Bottom": 0, "Top": 100, "X50": 4, "Slope": 1}, (0, 10)],
    ["richards", "Growth and sigmoidal", "Richards (generalised logistic)", "Bottom + (Top - Bottom)/(1 + Nu*exp(-Slope*(X - X50)))**(1/Nu)", lambda x, y: {**g_sigmoid(x, y), "Nu": 1.0},
     "A logistic curve whose asymmetry is set by Nu (Nu = 1: the logistic).", {"Bottom": 0, "Top": 100, "X50": 5, "Slope": 1.5, "Nu": 0.4}, (0, 10)],
    ["verhulst", "Growth and sigmoidal", "Population growth (Verhulst)", "K/(1 + ((K - N0)/N0)*exp(-r*X))", lambda x, y: {"K": float(np.max(y)) * 1.05, "N0": max(float(np.min(y)), 1e-9), "r": 6 / (float(np.ptp(x)) or 1)},
     "Grows from N0 at rate r to the carrying capacity K.", {"K": 1000, "N0": 10, "r": 1}, (0, 12)],
    ["monomolecular", "Growth and sigmoidal", "Monomolecular (Mitscherlich)", "A*(1 - exp(-K*(X - X0)))", g_cdf, "Growth slowing steadily towards A (crop yield, learning curves).", {"A": 100, "K": 0.4, "X0": 0}, (0, 12)],
    ["bertalanffy", "Growth and sigmoidal", "von Bertalanffy growth", "Linf*(1 - exp(-K*(X - t0)))**3", g_cdf, "Body mass against age: grows to Linf.", {"Linf": 100, "K": 0.3, "t0": 0}, (0, 15)],
    ["chapman", "Growth and sigmoidal", "Chapman-Richards", "A*(1 - exp(-k*X))**p", g_cdf, "Tree growth, cumulative yield: S-shaped with an asymmetry p.", {"A": 100, "k": 0.4, "p": 3}, (0, 15)],
    ["weibull_cdf", "Growth and sigmoidal", "Weibull cumulative", "Top*(1 - exp(-(X/L)**k))", g_cdf, "Cumulative failures or particle sizes: scale L, shape k.", {"Top": 1, "L": 5, "k": 2.5}, (0, 12)],
    ["tanh", "Growth and sigmoidal", "Hyperbolic tangent step", "Y0 + A*tanh((X - Xc)/W)", lambda x, y: {"Y0": float(np.mean(y)), "A": float(np.ptp(y)) / 2, "Xc": float(np.median(x)), "W": (float(np.ptp(x)) or 1) / 8},
     "A symmetric step between Y0 − A and Y0 + A around Xc (transitions, profiles).", {"Y0": 50, "A": 40, "Xc": 5, "W": 1}, (0, 10)],
    ["dose4", "Pharmacology", "Dose-response, 4 parameters (X is concentration)", "Bottom + (Top - Bottom)/(1 + (EC50/X)**Hill)", g_dose, "Response between Bottom and Top, half-way at EC50, steepness Hill.", {"Bottom": 0, "Top": 100, "EC50": 1, "Hill": 1.2}, (0.01, 30)],
    ["dose3", "Pharmacology", "Dose-response, Hill slope 1 (X is concentration)", "Bottom + (Top - Bottom)/(1 + EC50/X)", g_dose, "As the 4-parameter curve with the slope fixed at 1 (few points).", {"Bottom": 0, "Top": 100, "EC50": 1}, (0.01, 30)],
    ["logdose4", "Pharmacology", "Dose-response, 4 parameters (X is log concentration)", "Bottom + (Top - Bottom)/(1 + 10**((LogEC50 - X)*Hill))", g_logdose, "The same curve when X is log10 of the concentration; negative Hill for inhibition.", {"Bottom": 0, "Top": 100, "LogEC50": -6, "Hill": 1}, (-9, -3)],
    ["logdose5", "Pharmacology", "Dose-response, asymmetric 5 parameters (X is log)", "Bottom + (Top - Bottom)/(1 + 10**((LogEC50 - X)*Hill))**S", g_logdose, "Adds an asymmetry S (S = 1: the 4-parameter curve).", {"Bottom": 0, "Top": 100, "LogEC50": -6, "Hill": 1, "S": 0.5}, (-9, -3)],
    ["one_site", "Pharmacology", "Binding, one site (specific)", "Bmax*X/(Kd + X)", g_sat_n, "Specific binding against ligand: capacity Bmax, dissociation constant Kd.", {"Bmax": 100, "Kd": 3}, (0, 30)],
    ["one_site_ns", "Pharmacology", "Binding, one site with non-specific", "Bmax*X/(Kd + X) + NS*X", lambda x, y: {**g_sat_n(x, y), "NS": 0.0}, "Total binding: a specific site plus a straight non-specific part.", {"Bmax": 100, "Kd": 3, "NS": 1.5}, (0, 30)],
    ["two_site", "Pharmacology", "Binding, two sites", "Bmax1*X/(Kd1 + X) + Bmax2*X/(Kd2 + X)", g_twosite, "Two independent binding sites of different affinity.", {"Bmax1": 40, "Kd1": 0.5, "Bmax2": 60, "Kd2": 10}, (0, 40)],
    ["competitive", "Pharmacology", "Competitive binding, one site (X is log)", "Bottom + (Top - Bottom)/(1 + 10**(X - LogIC50))", g_logdose, "A labelled ligand displaced by an unlabelled one; IC50 = 10^LogIC50.", {"Bottom": 5, "Top": 100, "LogIC50": -6}, (-9, -3)],
    ["gauss", "Peaks", "Gaussian peak", "Baseline + Amplitude*exp(-0.5*((X - Center)/Width)**2)", g_peak, "A bell-shaped peak; FWHM = 2.355·Width.", {"Baseline": 2, "Amplitude": 50, "Center": 5, "Width": 1}, (0, 10)],
    ["gauss_area", "Peaks", "Gaussian peak (area)", "Baseline + Area/(Width*sqrt(2*pi))*exp(-0.5*((X - Center)/Width)**2)", lambda x, y: {**g_peak(x, y), "Area": g_peak(x, y)["Amplitude"] * g_peak(x, y)["Width"] * 2.5066},
     "A Gaussian peak with its area as a parameter (with its standard error).", {"Baseline": 2, "Area": 120, "Center": 5, "Width": 1}, (0, 10)],
    ["lorentz", "Peaks", "Lorentzian peak", "Baseline + Amplitude/(1 + ((X - Center)/Width)**2)", g_peak, "A peak with wider tails; FWHM = 2·Width.", {"Baseline": 2, "Amplitude": 50, "Center": 5, "Width": 0.8}, (0, 10)],
    ["pvoigt", "Peaks", "Pseudo-Voigt peak", "Baseline + Amplitude*(Eta/(1 + ((X - Center)/Width)**2) + (1 - Eta)*exp(-0.6931471805599453*((X - Center)/Width)**2))", lambda x, y: {**g_peak(x, y), "Eta": 0.5},
     "A mix of Lorentzian (Eta) and Gaussian (1 − Eta) of the same half width (spectra, diffraction).", {"Baseline": 2, "Amplitude": 50, "Center": 5, "Width": 1, "Eta": 0.5}, (0, 10)],
    ["pearson7", "Peaks", "Pearson VII peak", "Baseline + Amplitude/(1 + ((X - Center)/Width)**2*(2**(1/M) - 1))**M", lambda x, y: {**g_peak(x, y), "M": 2.0},
     "From Lorentzian (M = 1) to Gaussian (M large); half width Width.", {"Baseline": 2, "Amplitude": 50, "Center": 5, "Width": 1, "M": 2}, (0, 10)],
    ["lognormal_peak", "Peaks", "Log-normal peak", "Baseline + Amplitude*exp(-0.5*(log(X/Center)/Width)**2)", lambda x, y: {**g_peak(x, y), "Width": 0.3}, "A peak skewed to the right (particle sizes, chromatography).", {"Baseline": 0, "Amplitude": 50, "Center": 3, "Width": 0.4}, (0.1, 12)],
    ["gumbel_peak", "Peaks", "Extreme-value (Gumbel) peak", "Baseline + Amplitude*exp(-exp(-(X - Center)/Width) - (X - Center)/Width + 1)", g_peak, "A skewed peak with a long right tail.", {"Baseline": 0, "Amplitude": 50, "Center": 4, "Width": 1}, (0, 12)],
    ["gauss2", "Peaks", "Two Gaussian peaks", "Baseline + A1*exp(-0.5*((X - C1)/W1)**2) + A2*exp(-0.5*((X - C2)/W2)**2)", g_peak2, "Two overlapping bell-shaped peaks.", {"Baseline": 1, "A1": 50, "C1": 4, "W1": 0.7, "A2": 30, "C2": 6.5, "W2": 0.9}, (0, 10)],
    ["lorentz2", "Peaks", "Two Lorentzian peaks", "Baseline + A1/(1 + ((X - C1)/W1)**2) + A2/(1 + ((X - C2)/W2)**2)", g_peak2, "Two overlapping Lorentzian peaks.", {"Baseline": 1, "A1": 50, "C1": 4, "W1": 0.5, "A2": 30, "C2": 6.5, "W2": 0.7}, (0, 10)],
    ["power", "Power and rational", "Power law", "A*X**B", g_power, "Y = A·X^B, a straight line on log–log axes (creep, fatigue, scaling laws).", {"A": 2, "B": 1.5}, (0.1, 10)],
    ["power_c", "Power and rational", "Power law with an offset", "A*X**B + C", lambda x, y: {**g_power(x, y), "C": 0.0}, "A power law that starts from C.", {"A": 2, "B": 0.5, "C": 3}, (0.1, 10)],
    ["log", "Power and rational", "Logarithmic", "A + B*log(X)", g_log, "Y = A + B·ln(X).", {"A": 2, "B": 3}, (0.1, 10)],
    ["reciprocal", "Power and rational", "Reciprocal", "A + B/X", g_recip, "Y = A + B/X (falls towards A).", {"A": 2, "B": 8}, (0.5, 10)],
    ["rational", "Power and rational", "Rational (1, 1)", "(A + B*X)/(1 + C*X)", lambda x, y: {"A": float(np.min(y)), "B": 1.0, "C": 0.1}, "A ratio of two straight lines; levels off at B/C.", {"A": 1, "B": 5, "C": 0.4}, (0, 10)],
    ["hall_petch", "Power and rational", "Hall-Petch (X is grain size)", "S0 + K/sqrt(X)", g_isqrt, "Yield strength against grain size d: S0 + K·d^−½.", {"S0": 100, "K": 300}, (1, 100)],
    ["curie_weiss", "Power and rational", "Curie-Weiss (X is temperature)", "C/(X - Theta)", lambda x, y: {"C": float(np.median(y)) * float(np.median(x)), "Theta": float(np.min(x)) * 0.5}, "Magnetic susceptibility above the transition: Curie constant C, Weiss temperature Theta.", {"C": 5, "Theta": 20}, (40, 300)],
    ["langmuir", "Adsorption", "Langmuir isotherm", "Ymax*K*X/(1 + K*X)", lambda x, y: {"Ymax": float(np.max(y)) * 1.1, "K": 1 / (g_sat(x, y)["K"] or 1)}, "Monolayer adsorption: capacity Ymax, affinity K.", {"Ymax": 100, "K": 0.5}, (0, 20)],
    ["freundlich", "Adsorption", "Freundlich isotherm", "Kf*X**(1/n)", g_freund, "Adsorption on heterogeneous surfaces.", {"Kf": 10, "n": 2}, (0.1, 20)],
    ["sips", "Adsorption", "Sips (Langmuir-Freundlich) isotherm", "Qm*(K*X)**n/(1 + (K*X)**n)", lambda x, y: {"Qm": float(np.max(y)) * 1.1, "K": 1 / (g_sat(x, y)["K"] or 1), "n": 1.0}, "Langmuir with heterogeneity n (n = 1: Langmuir).", {"Qm": 100, "K": 0.3, "n": 0.7}, (0, 20)],
    ["bet", "Adsorption", "BET isotherm (X is P/P0)", "Qm*C*X/((1 - X)*(1 + (C - 1)*X))", lambda x, y: {"Qm": float(np.median(y)), "C": 50.0}, "Multilayer adsorption up to P/P0 ≈ 0.35: monolayer amount Qm, constant C.", {"Qm": 10, "C": 80}, (0.02, 0.35)],
    ["sine", "Waveforms", "Sine wave", "Y0 + A*sin(2*pi*(X - Xc)/W)", g_sine, "A sine of amplitude A and period W around Y0.", {"Y0": 0, "A": 10, "Xc": 0, "W": 4}, (0, 10)],
    ["damped_sine", "Waveforms", "Damped sine", "Y0 + A*exp(-X/T)*sin(2*pi*(X - Xc)/W)", g_sine, "An oscillation that dies away with time constant T.", {"Y0": 0, "A": 10, "T": 4, "Xc": 0, "W": 2}, (0, 10)],
    ["sine_line", "Waveforms", "Sine on a straight line", "A + B*X + Amp*sin(2*pi*(X - Xc)/W)", g_sine_line,
     "A periodic signal riding on a linear trend.", {"A": 0, "B": 1, "Amp": 2, "Xc": 0, "W": 3}, (0, 10)],
    ["parabola", "Baselines", "Parabola", "A + B*X + C*X**2", lambda x, y: dict(zip(("C", "B", "A"), map(float, np.polyfit(x, y, 2)))) if len(x) > 2 else {"A": 0, "B": 0, "C": 0}, "A second-order polynomial (a curved baseline).", {"A": 5, "B": -1, "C": 0.15}, (0, 10)],
    ["exp_baseline", "Baselines", "Exponential baseline", "A + B*exp(-X/T)", lambda x, y: {"A": float(np.min(y)), "B": float(np.ptp(y)), "T": (float(np.ptp(x)) or 1) / 3}, "A background that falls away (fluorescence, scattering).", {"A": 2, "B": 20, "T": 3}, (0, 10)],
    ["constant", "Baselines", "Constant", "A + 0*X", lambda x, y: {"A": float(np.mean(y))}, "A flat line at A (the mean, with its standard error).", {"A": 5}, (0, 10)],
]


# ---------- 0.5.14 (B58): sixty more models, each with its picture and, where there is one, its reference ----------
def _lin(x, y):
    b, a = np.polyfit(x, y, 1) if len(x) > 1 else (0.0, float(np.mean(y)))
    return float(a), float(b)


def g_halflife(x, y):
    d = g_decay(x, y)
    return {"Y0": d["Y0"], "Plateau": d["Plateau"], "HalfLife": 0.693 / d["K"]}


def g_assoc_half(x, y):
    d = g_assoc(x, y)
    return {"Y0": d.get("Y0", 0.0), "Plateau": d.get("Plateau", 1.0), "HalfTime": 0.693 / d["K"] if d.get("K") else 1.0}


def g_growth_c(x, y):
    d = g_growth(x, y)
    return {"Y0": d["Y0"], "K": d["K"], "C": 0.0}


def g_doubling(x, y):
    d = g_growth(x, y)
    return {"Y0": d["Y0"], "Td": 0.693 / d["K"] if d["K"] > 0 else 1.0}


def g_zero(x, y):
    a, b = _lin(x, y)
    return {"A0": a, "k": -b}


def g_nth(x, y):
    d = g_decay(x, y)
    return {"A0": max(d["Y0"], 1e-9), "k": d["K"] / max(d["Y0"], 1e-9) ** 0.5, "n": 1.5}


def g_consec(x, y):
    x, y, lo, hi, w = _span(x, y)
    tm = float(x[np.argmax(y)]) or w / 4
    return {"A0": 2.5 * hi, "k1": 2 / tm, "k2": 0.5 / tm}


def g_pso(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"qe": hi * 1.1, "k": 2 / (hi * w)}


def g_elovich(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"a": 10 * hi / w, "b": 3 / hi}


def g_sqrt_line(x, y):
    m = x >= 0
    b, a = np.polyfit(np.sqrt(x[m]), y[m], 1) if m.sum() > 1 else (1.0, 0.0)
    return {"Kid": float(b), "C": float(a)}


def g_lnarrh(x, y):
    m = x > 0
    b, a = np.polyfit(1 / x[m], y[m], 1) if m.sum() > 1 else (-5000.0, 10.0)
    return {"lnA": float(a), "Ea": float(-b * R)}


def g_zwiet(x, y):
    x, y, lo, hi, w = _span(x, y)
    s = np.gradient(y, x) if len(x) > 2 else np.ones_like(y)
    i = int(np.argmax(s))
    mu = float(s[i]) or hi / w
    lag = float(x[i] - (y[i] - lo) / mu) if mu else float(x[0])
    return {"A": hi - lo if lo > 0.05 * hi else hi, "Mu": mu, "Lambda": lag}


def g_jan(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"A": hi * 1.05, "B": lo, "k": (2 / w) ** 2, "c": 2.0}


def g_mmf(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"A": hi * 1.1, "B": lo, "K": (w / 2) ** 2, "d": 2.0}


def g_brody(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"A": hi * 1.1, "B": 1 - lo / (hi * 1.1) if hi else 0.9, "k": 2 / w}


def g_logdose_ic(x, y):
    d = g_logdose(x, y)
    return {**d, "Hill": abs(d.get("Hill", 1.0)), "LogIC50": d.get("LogEC50", float(np.median(x)))}


def g_twocomp(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"Bottom": lo, "Top": hi, "Frac": 0.5, "LogIC50a": float(np.percentile(x, 35)), "LogIC50b": float(np.percentile(x, 70))}


def g_emax(x, y):
    s = g_sat(x, y)
    x2, y2, lo, hi, w = _span(x, y)
    return {"E0": lo, "Emax": hi - lo, "EC50": s["K"]}


def g_semax(x, y):
    return {**g_emax(x, y), "n": 1.5}


def g_oral(x, y):
    x, y, lo, hi, w = _span(x, y)
    tm = float(x[np.argmax(y)]) or w / 4
    return {"A": 2 * hi, "ka": 2.5 / tm, "ke": 0.4 / tm}


def g_iv2(x, y):
    d = g_decay(x, y)
    return {"A": 0.7 * d["Y0"], "alpha": 4 * d["K"], "B": 0.3 * d["Y0"], "beta": 0.5 * d["K"]}


def g_bigauss(x, y):
    p = g_peak(x, y)
    return {**p, "W1": p["Width"], "W2": p["Width"]}


def g_peak_area(x, y):
    p = g_peak(x, y)
    return {"Baseline": p["Baseline"], "Area": p["Amplitude"] * p["Width"] * np.pi, "Center": p["Center"], "Width": p["Width"]}


def g_peak3(x, y):
    x, y, lo, hi, w = _span(x, y)
    return {"Baseline": lo, "A1": hi - lo, "C1": x[0] + 0.25 * w, "W1": w / 15, "A2": hi - lo, "C2": x[0] + 0.5 * w, "W2": w / 15, "A3": hi - lo, "C3": x[0] + 0.75 * w, "W3": w / 15}


def g_peak_line(x, y):
    p = g_peak(x, y)
    return {"A": p["Baseline"], "B": 0.0, "Amplitude": p["Amplitude"], "Center": p["Center"], "Width": p["Width"]}


def g_log10(x, y):
    m = x > 0
    b, a = np.polyfit(np.log10(x[m]), y[m], 1) if m.sum() > 1 else (1.0, 0.0)
    return {"A": float(a), "B": float(b)}


def g_isq(x, y):
    m = x != 0
    b, a = np.polyfit(1 / x[m] ** 2, y[m], 1) if m.sum() > 1 else (1.0, 0.0)
    return {"A": float(a), "B": float(b)}


def g_lin2(x, y):
    a, b = _lin(x, y)
    return {"A": a, "B": b}


def g_sqrt2(x, y):
    m = x >= 0
    b, a = np.polyfit(np.sqrt(x[m]), y[m], 1) if m.sum() > 1 else (1.0, 0.0)
    return {"A": float(a), "B": float(b)}


def g_hoerl(x, y):
    m = (x > 0) & (y > 0)
    if m.sum() > 3:
        c = np.linalg.lstsq(np.column_stack([np.ones(m.sum()), x[m], np.log(x[m])]), np.log(y[m]), rcond=None)[0]
        return {"A": float(np.exp(c[0])), "B": float(np.exp(c[1])), "C": float(c[2])}
    return {"A": 1.0, "B": 1.0, "C": 1.0}


def g_powx0(x, y):
    """The onset X0 by a search below the first X, each with its log-log line."""
    w, best = float(np.ptp(x)) or 1.0, None
    for f in (0.001, 0.01, 0.03, 0.1, 0.2, 0.4, 0.7, 1.0, 1.5, 2.5):
        x0 = float(np.min(x)) - f * w
        m = y > 0
        if m.sum() < 3:
            break
        b, a = np.polyfit(np.log(x[m] - x0), np.log(y[m]), 1)
        ss = float(np.sum((np.exp(a) * (x[m] - x0) ** b - y[m]) ** 2))
        if best is None or ss < best[0]:
            best = (ss, float(np.exp(a)), x0, float(b))
    return {"A": best[1], "X0": best[2], "B": best[3]} if best else {"A": 1.0, "X0": float(np.min(x)) - 0.1 * w, "B": 1.0}


def g_poly(k):
    def f(x, y):
        c = np.polyfit(x, y, k) if len(x) > k else np.zeros(k + 1)
        return dict(zip("EDCBA"[4 - k:], map(float, c)))
    return f


def g_ro(x, y):
    m = (x > 0) & (y > 0)
    E = float(np.median(x[m][: max(3, m.sum() // 4)] / y[m][: max(3, m.sum() // 4)])) if m.sum() > 2 else 1.0
    return {"E": E, "Sy": float(np.median(x)), "n": 8.0}


def g_planck(x, y):
    i = int(np.argmax(y))
    T = 2897.77 / float(x[i]) if x[i] > 0 else 5000.0
    return {"T": T, "A": float(y[i]) * float(x[i]) ** 5 * (np.exp(14387.77 / (x[i] * T)) - 1)}


def g_einstein(x, y):
    x2, y2, lo, hi, w = _span(x, y)
    return {"A": hi * 1.05, "TE": float(np.median(x))}


def g_cauchy(x, y):
    m = x != 0
    c = np.linalg.lstsq(np.column_stack([np.ones(m.sum()), 1 / x[m] ** 2, 1 / x[m] ** 4]), y[m], rcond=None)[0] if m.sum() > 2 else (1.5, 0.004, 0.0)
    return {"A": float(c[0]), "B": float(c[1]), "C": float(c[2])}


def g_sellmeier(x, y):
    return {"B": float(np.mean(y)) ** 2 - 1 if np.mean(y) > 1 else 1.0, "C": float(np.min(np.abs(x))) ** 2 / 4}


def g_antoine(x, y):
    m = y > 0
    if m.sum() > 3:
        best = None
        for C in (150.0, 200.0, 230.0, 273.15):
            b, a = np.polyfit(1 / (C + x[m]), np.log10(y[m]), 1)
            ss = float(np.sum((a + b / (C + x[m]) - np.log10(y[m])) ** 2))
            if best is None or ss < best[0]:
                best = (ss, a, -b, C)
        return {"A": float(best[1]), "B": float(best[2]), "C": best[3]}
    return {"A": 8.0, "B": 1700.0, "C": 230.0}


def g_wlf(x, y):
    return {"C1": 17.4, "C2": 51.6, "Tr": float(x[np.argmin(np.abs(y))])}


def g_malus(x, y):
    x2, y2, lo, hi, w = _span(x, y)
    return {"I0": hi - lo, "Phi": float(x[np.argmax(y)]) * np.pi / 180, "Bg": lo}


def g_rayleigh(x, y):
    m = x != 0
    b, a = np.polyfit(1 / x[m] ** 4, y[m], 1) if m.sum() > 1 else (1.0, 0.0)
    return {"A": float(b), "B": float(a)}


def g_dh(x, y):
    return {"A": 0.51, "B": 1.0}


def g_langevin(x, y):
    x2, y2, lo, hi, w = _span(x, y)
    return {"Ms": float(np.max(np.abs(y))) * 1.1, "a": float(np.max(np.abs(x))) / 5 or 1.0}


def g_debye(x, y):
    i = int(np.argmax(y))
    return {"A": 2 * float(y[i]), "Tau": 1 / float(x[i]) if x[i] else 1.0}


def g_temkin(x, y):
    m = x > 0
    b, a = np.polyfit(np.log(x[m]), y[m], 1) if m.sum() > 1 else (1.0, 0.0)
    return {"B": float(b), "A": float(np.exp(a / b)) if b else 1.0}


def g_toth(x, y):
    s = g_sat(x, y)
    return {"Qm": s["Ymax"], "K": 1 / s["K"], "t": 1.0}


def g_rp(x, y):
    s = g_sat(x, y)
    return {"K": s["Ymax"] / s["K"], "A": 1 / s["K"], "g": 1.0}


def g_lang2(x, y):
    s = g_sat(x, y)
    return {"Q1": s["Ymax"] / 2, "K1": 3 / s["K"], "Q2": s["Ymax"] / 2, "K2": 0.3 / s["K"]}


def g_sine2(x, y):
    s = g_sine(x, y)
    return {"Y0": s["Y0"], "A1": s["A"], "P1": 0.0, "A2": s["A"] / 3, "P2": 0.0, "W": s["W"]}


def g_sinesq(x, y):
    s = g_sine(x, y)
    x2, y2, lo, hi, w = _span(x, y)
    return {"Y0": lo, "A": hi - lo, "Xc": s["Xc"], "W": s["W"]}


def g_boltz(x, y):
    x2, y2, lo, hi, w = _span(x, y)
    return {"Bottom": lo, "Top": hi, "V50": float(x2[np.argmin(np.abs(y2 - (lo + hi) / 2))]), "Slope": w / 10 * (1 if y2[-1] >= y2[0] else -1)}


def g_q10(x, y):
    m = y > 0
    b, a = np.polyfit(x[m], np.log(y[m]), 1) if m.sum() > 1 else (0.07, 0.0)
    return {"R20": float(np.exp(a + 20 * b)), "Q10": float(np.exp(10 * b))}


def g_ricker(x, y):
    i = int(np.argmax(y))
    b = 1 / float(x[i]) if x[i] else 1.0
    return {"a": float(y[i]) * b * np.e, "b": b}


def g_holling3(x, y):
    x2, y2, lo, hi, w = _span(x, y)
    return {"a": 4 / w ** 2, "h": 1 / max(hi, 1e-9)}


def g_platt(x, y):
    x2, y2, lo, hi, w = _span(x, y)
    return {"Ps": hi * 1.05, "alpha": 3 * hi / w}


def g_monod(x, y):
    s = g_sat(x, y)
    return {"MuMax": s["Ymax"], "Ks": s["K"], "kd": 0.0}


MORE = [
    ["exp_decay_half", "Exponential", "Exponential decay (half-life)", "(Y0 - Plateau)*exp(-0.6931471805599453*X/HalfLife) + Plateau", g_halflife, "One-phase decay written with its half-life.", {"Y0": 100, "Plateau": 10, "HalfLife": 2}, (0, 10)],
    ["exp_assoc_half", "Exponential", "One-phase association (half-time)", "Y0 + (Plateau - Y0)*(1 - exp(-0.6931471805599453*X/HalfTime))", g_assoc_half, "A rise to a plateau written with its half-time.", {"Y0": 5, "Plateau": 80, "HalfTime": 1.5}, (0, 10)],
    ["exp_growth_c", "Exponential", "Exponential growth with offset", "Y0*exp(K*X) + C", g_growth_c, "Growth from a background C.", {"Y0": 2, "K": 0.35, "C": 5}, (0, 10)],
    ["exp_doubling", "Exponential", "Exponential growth (doubling time)", "Y0*2**(X/Td)", g_doubling, "Growth written with its doubling time Td.", {"Y0": 3, "Td": 2.5}, (0, 10)],
    ["zero_order", "Kinetics", "Zero-order reaction", "A0 - k*X", g_zero, "A constant rate: the amount falls in a straight line.", {"A0": 100, "k": 8}, (0, 10)],
    ["nth_order", "Kinetics", "n-th order reaction", "(A0**(1 - n) + (n - 1)*k*X)**(1/(1 - n))", g_nth, "Any reaction order n (not 1): first, second and between.", {"A0": 10, "k": 0.05, "n": 1.6}, (0, 10)],
    ["consecutive", "Kinetics", "Consecutive reactions, intermediate", "A0*k1/(k2 - k1)*(exp(-k1*X) - exp(-k2*X))", g_consec, "A → B → C: the intermediate B rises and falls (Atkins).", {"A0": 100, "k1": 1.2, "k2": 0.3}, (0, 10)],
    ["pso", "Kinetics", "Pseudo-second-order adsorption", "qe**2*k*X/(1 + qe*k*X)", g_pso, "Uptake with time toward qe (Ho & McKay 1999).", {"qe": 50, "k": 0.01}, (0, 10)],
    ["elovich", "Kinetics", "Elovich", "log(1 + a*b*X)/b", g_elovich, "Chemisorption slowing with coverage.", {"a": 40, "b": 0.1}, (0, 10)],
    ["intraparticle", "Kinetics", "Intraparticle diffusion", "Kid*sqrt(X) + C", g_sqrt_line, "Uptake controlled by diffusion in the pores (Weber & Morris 1963).", {"Kid": 12, "C": 3}, (0, 10)],
    ["arrhenius_ln", "Kinetics", "Arrhenius (ln k against T)", "lnA - Ea/(8.314462618*X)", g_lnarrh, "The logarithm of a rate against the temperature in K.", {"lnA": 20, "Ea": 50000}, (280, 380)],
    ["gompertz_zw", "Growth and sigmoidal", "Modified Gompertz (lag, rate, plateau)", "A*exp(-exp(Mu*2.718281828459045/A*(Lambda - X) + 1))", g_zwiet, "Microbial growth: plateau A, maximum rate Mu and lag Lambda (Zwietering 1990).", {"A": 8, "Mu": 2, "Lambda": 2}, (0, 10)],
    ["logistic_zw", "Growth and sigmoidal", "Modified logistic (lag, rate, plateau)", "A/(1 + exp(4*Mu/A*(Lambda - X) + 2))", g_zwiet, "Growth with plateau A, maximum rate Mu and lag Lambda (Zwietering 1990).", {"A": 8, "Mu": 2, "Lambda": 2}, (0, 10)],
    ["janoschek", "Growth and sigmoidal", "Janoschek", "A - (A - B)*exp(-k*X**c)", g_jan, "A flexible sigmoid from B to A.", {"A": 90, "B": 5, "k": 0.05, "c": 2}, (0, 10)],
    ["mmf", "Growth and sigmoidal", "Morgan-Mercer-Flodin", "(B*K + A*X**d)/(K + X**d)", g_mmf, "A sigmoid growth curve from B to A (Morgan et al. 1975).", {"A": 90, "B": 5, "K": 20, "d": 2.5}, (0, 10)],
    ["brody", "Growth and sigmoidal", "Brody", "A*(1 - B*exp(-k*X))", g_brody, "Growth slowing toward mature size A (Brody 1945).", {"A": 80, "B": 0.9, "k": 0.4}, (0, 10)],
    ["logdose4_ic", "Pharmacology", "log(inhibitor) against response, variable slope", "Bottom + (Top - Bottom)/(1 + 10**((X - LogIC50)*Hill))", g_logdose_ic, "Inhibition: from Top down to Bottom; IC50 = 10^LogIC50.", {"Bottom": 5, "Top": 100, "LogIC50": -6, "Hill": 1}, (-9, -3)],
    ["two_site_comp", "Pharmacology", "Competition at two sites", "Bottom + (Top - Bottom)*(Frac/(1 + 10**(X - LogIC50a)) + (1 - Frac)/(1 + 10**(X - LogIC50b)))", g_twocomp, "A competitor binding two sites of different affinity.", {"Bottom": 2, "Top": 100, "Frac": 0.4, "LogIC50a": -8, "LogIC50b": -5.5}, (-10, -3)],
    ["emax", "Pharmacology", "Emax model", "E0 + Emax*X/(EC50 + X)", g_emax, "Effect from a baseline E0 to E0 + Emax.", {"E0": 5, "Emax": 80, "EC50": 2}, (0, 10)],
    ["sigmoid_emax", "Pharmacology", "Sigmoid Emax model", "E0 + Emax*X**n/(EC50**n + X**n)", g_semax, "Emax with a Hill coefficient n.", {"E0": 5, "Emax": 80, "EC50": 3, "n": 2}, (0, 10)],
    ["pk_oral1", "Pharmacology", "One compartment, oral dose", "A*ka/(ka - ke)*(exp(-ke*X) - exp(-ka*X))", g_oral, "Concentration after an oral dose: absorption ka, elimination ke (Bateman).", {"A": 100, "ka": 1.5, "ke": 0.2}, (0, 24)],
    ["pk_iv2", "Pharmacology", "Two compartments, IV bolus", "A*exp(-alpha*X) + B*exp(-beta*X)", g_iv2, "Distribution (alpha) then elimination (beta) after an injection.", {"A": 80, "alpha": 1.5, "B": 20, "beta": 0.15}, (0, 24)],
    ["bigauss", "Peaks", "Asymmetric Gaussian (bi-Gaussian)", "Baseline + Amplitude*exp(-0.5*((X - Center)/(W1 + (W2 - W1)*(X > Center)))**2)", g_bigauss, "A peak with different widths on its two sides (tailing).", {"Baseline": 2, "Amplitude": 50, "Center": 4, "W1": 0.6, "W2": 1.5}, (0, 10)],
    ["logistic_peak", "Peaks", "Logistic peak", "Baseline + 4*Amplitude*exp(-(X - Center)/Width)/(1 + exp(-(X - Center)/Width))**2", g_peak, "The bell of a logistic's slope: heavier tails than a Gaussian.", {"Baseline": 2, "Amplitude": 50, "Center": 5, "Width": 0.6}, (0, 10)],
    ["sech_peak", "Peaks", "Hyperbolic secant peak", "Baseline + Amplitude/cosh((X - Center)/Width)", g_peak, "A peak with exponential tails (optical pulses).", {"Baseline": 2, "Amplitude": 50, "Center": 5, "Width": 0.8}, (0, 10)],
    ["lorentz_area", "Peaks", "Lorentzian peak (area)", "Baseline + Area/(pi*Width*(1 + ((X - Center)/Width)**2))", g_peak_area, "A Lorentzian written with its area; FWHM = 2·Width.", {"Baseline": 1, "Area": 100, "Center": 5, "Width": 0.7}, (0, 10)],
    ["gauss3", "Peaks", "Three Gaussian peaks", "Baseline + A1*exp(-0.5*((X - C1)/W1)**2) + A2*exp(-0.5*((X - C2)/W2)**2) + A3*exp(-0.5*((X - C3)/W3)**2)", g_peak3, "Three overlapping bell-shaped peaks.", {"Baseline": 1, "A1": 40, "C1": 2.5, "W1": 0.6, "A2": 60, "C2": 5, "W2": 0.7, "A3": 30, "C3": 7.5, "W3": 0.6}, (0, 10)],
    ["gauss_line", "Peaks", "Gaussian on a sloping baseline", "A + B*X + Amplitude*exp(-0.5*((X - Center)/Width)**2)", g_peak_line, "A peak on a straight background.", {"A": 5, "B": 1.5, "Amplitude": 40, "Center": 5, "Width": 0.8}, (0, 10)],
    ["log10", "Power and rational", "Logarithmic (base 10)", "A + B*log10(X)", g_log10, "Y rises by B for each tenfold X.", {"A": 2, "B": 5}, (0.1, 10)],
    ["inv_square", "Power and rational", "Inverse square", "A + B/X**2", g_isq, "Intensity falling with the square of the distance.", {"A": 1, "B": 50}, (1, 10)],
    ["line", "Power and rational", "Straight line", "A + B*X", g_lin2, "A straight line (for comparing with the curves).", {"A": 2, "B": 3}, (0, 10)],
    ["sqrt", "Power and rational", "Square root", "A + B*sqrt(X)", g_sqrt2, "Diffusion-like growth with √X.", {"A": 2, "B": 6}, (0, 10)],
    ["hoerl", "Power and rational", "Hoerl", "A*B**X*X**C", g_hoerl, "A power law times an exponential.", {"A": 5, "B": 0.8, "C": 1.5}, (0.1, 10)],
    ["power_x0", "Power and rational", "Power law with an onset", "A*(X - X0)**B", g_powx0, "A power law starting at X0.", {"A": 2, "X0": -1, "B": 1.5}, (0, 10)],
    ["cubic", "Baselines", "Cubic", "A + B*X + C*X**2 + D*X**3", g_poly(3), "A third-order polynomial.", {"A": 5, "B": -2, "C": 0.6, "D": -0.04}, (0, 10)],
    ["quartic", "Baselines", "Quartic", "A + B*X + C*X**2 + D*X**3 + E*X**4", g_poly(4), "A fourth-order polynomial.", {"A": 5, "B": -2, "C": 0.6, "D": -0.04, "E": 0.001}, (0, 10)],
    ["ramberg_osgood", "Materials and physics", "Ramberg-Osgood (strain from stress)", "X/E + 0.002*(X/Sy)**n", g_ro, "Strain from stress X: elastic plus plastic, 0.2 % offset at Sy (Ramberg & Osgood 1943).", {"E": 200000, "Sy": 300, "n": 10}, (10, 400)],
    ["planck", "Materials and physics", "Planck's law (X in µm)", "A/X**5/(exp(14387.77/(X*T)) - 1)", g_planck, "Black-body spectrum against wavelength in µm; T in K.", {"A": 1e8, "T": 3000}, (0.3, 5)],
    ["einstein_cv", "Materials and physics", "Einstein heat capacity", "A*(TE/X)**2*exp(TE/X)/(exp(TE/X) - 1)**2", g_einstein, "Heat capacity against temperature; Einstein temperature TE (A = 3R per mole of atoms).", {"A": 24.94, "TE": 300}, (20, 800)],
    ["cauchy_n", "Materials and physics", "Cauchy dispersion", "A + B/X**2 + C/X**4", g_cauchy, "Refractive index against wavelength (in µm).", {"A": 1.5, "B": 0.004, "C": 0.0001}, (0.4, 1.6)],
    ["sellmeier1", "Materials and physics", "Sellmeier (one term)", "sqrt(1 + B*X**2/(X**2 - C))", g_sellmeier, "Refractive index against wavelength in µm, one resonance at √C.", {"B": 1.1, "C": 0.01}, (0.4, 1.6)],
    ["antoine", "Materials and physics", "Antoine vapour pressure", "10**(A - B/(C + X))", g_antoine, "Vapour pressure against temperature in °C (Antoine 1888).", {"A": 8.07, "B": 1730.6, "C": 233.4}, (10, 100)],
    ["wlf", "Materials and physics", "WLF shift factor", "-C1*(X - Tr)/(C2 + X - Tr)", g_wlf, "log aT of a polymer against temperature (Williams, Landel & Ferry 1955).", {"C1": 17.4, "C2": 51.6, "Tr": 100}, (90, 160)],
    ["malus", "Materials and physics", "Malus's law (X in degrees)", "I0*cos(X*pi/180 - Phi)**2 + Bg", g_malus, "Light through a polariser at angle X.", {"I0": 100, "Phi": 0.5, "Bg": 2}, (0, 360)],
    ["rayleigh", "Materials and physics", "Rayleigh scattering", "A/X**4 + B", g_rayleigh, "Scattering falling with the fourth power of the wavelength.", {"A": 50, "B": 2}, (0.4, 1)],
    ["debye_huckel", "Materials and physics", "Extended Debye-Hückel", "-A*sqrt(X)/(1 + B*sqrt(X))", g_dh, "log of an activity coefficient against ionic strength.", {"A": 0.51, "B": 1.5}, (0.001, 0.5)],
    ["langevin", "Materials and physics", "Langevin (magnetisation)", "Ms*(1/tanh(X/a) - a/X)", g_langevin, "Paramagnetic magnetisation against field: saturation Ms.", {"Ms": 50, "a": 2}, (0.1, 20)],
    ["debye_loss", "Materials and physics", "Debye relaxation (loss)", "A*X*Tau/(1 + (X*Tau)**2)", g_debye, "Dielectric loss against angular frequency; its peak is at 1/Tau.", {"A": 10, "Tau": 0.5}, (0.05, 20)],
    ["temkin", "Adsorption", "Temkin isotherm", "B*log(A*X)", g_temkin, "Adsorption heat falling with coverage.", {"A": 5, "B": 10}, (0.5, 10)],
    ["toth", "Adsorption", "Tóth isotherm", "Qm*K*X/(1 + (K*X)**t)**(1/t)", g_toth, "A Langmuir with a heterogeneity t (t = 1: Langmuir).", {"Qm": 60, "K": 0.8, "t": 0.6}, (0, 10)],
    ["redlich_peterson", "Adsorption", "Redlich-Peterson isotherm", "K*X/(1 + A*X**g)", g_rp, "Between Langmuir (g = 1) and Henry.", {"K": 20, "A": 0.5, "g": 0.85}, (0, 10)],
    ["langmuir2", "Adsorption", "Dual-site Langmuir", "Q1*K1*X/(1 + K1*X) + Q2*K2*X/(1 + K2*X)", g_lang2, "Two kinds of site with different affinities.", {"Q1": 30, "K1": 3, "Q2": 40, "K2": 0.15}, (0, 10)],
    ["sine2", "Waveforms", "Sine with its second harmonic", "Y0 + A1*sin(2*pi*X/W + P1) + A2*sin(4*pi*X/W + P2)", g_sine2, "A periodic signal with a distorted shape.", {"Y0": 5, "A1": 10, "P1": 0.3, "A2": 4, "P2": 1.0, "W": 4}, (0, 10)],
    ["sine_sq", "Waveforms", "Squared sine", "Y0 + A*sin(pi*(X - Xc)/W)**2", g_sinesq, "Intensity of an oscillation (fringes), period W.", {"Y0": 2, "A": 20, "Xc": 0.5, "W": 3}, (0, 10)],
    ["boltzmann", "Biology", "Boltzmann (activation)", "Bottom + (Top - Bottom)/(1 + exp((V50 - X)/Slope))", g_boltz, "Channel activation against voltage: half-activation V50, slope factor in mV.", {"Bottom": 0, "Top": 1, "V50": -30, "Slope": 6}, (-80, 20)],
    ["q10", "Biology", "Q10 temperature coefficient", "R20*Q10**((X - 20)/10)", g_q10, "A rate against temperature in °C: ×Q10 every 10 °C, R20 at 20 °C.", {"R20": 5, "Q10": 2.3}, (0, 40)],
    ["ricker", "Biology", "Ricker stock-recruitment", "a*X*exp(-b*X)", g_ricker, "Recruits against stock, falling at high density (Ricker 1954).", {"a": 5, "b": 0.3}, (0, 15)],
    ["holling3", "Biology", "Holling type III", "a*X**2/(1 + a*h*X**2)", g_holling3, "A predator's sigmoid functional response: attack rate a, handling time h.", {"a": 0.4, "h": 0.1}, (0, 10)],
    ["platt", "Biology", "Photosynthesis–light (Platt)", "Ps*(1 - exp(-alpha*X/Ps))", g_platt, "Photosynthesis against light: initial slope alpha, maximum Ps (Platt et al. 1980).", {"Ps": 20, "alpha": 0.15}, (0, 1000)],
    ["monod_death", "Biology", "Monod with death rate", "MuMax*X/(Ks + X) - kd", g_monod, "Specific growth rate against substrate, less a death rate kd.", {"MuMax": 1.2, "Ks": 2, "kd": 0.05}, (0, 20)],
]
LIBRARY += MORE

MODELS = {m[0]: (m[2], m[3], m[4], m[5]) for m in LIBRARY}
CATEGORY = {m[0]: m[1] for m in LIBRARY}


def shape(mid, n=32):
    """A small picture of the model's curve: Y at n X values with its typical parameters, scaled to 0–1."""
    from lmfit.models import ExpressionModel
    import re
    m = next(v for v in LIBRARY if v[0] == mid)
    x = np.linspace(*m[7], n)
    with np.errstate(all="ignore"):
        y = np.asarray(ExpressionModel(re.sub(r"\bX\b", "x", m[3].replace("^", "**")), independent_vars=["x"]).eval(x=x, **m[6]), float) * np.ones_like(x)
    lo, hi = np.nanmin(y), np.nanmax(y)
    return [round(float((v - lo) / (hi - lo)), 3) if hi > lo else 0.5 for v in y]
