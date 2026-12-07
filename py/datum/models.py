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
