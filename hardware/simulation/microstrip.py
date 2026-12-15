"""50-ohm RF trace width from microstrip theory (Hammerstad & Jensen 1980, with copper-thickness correction).

Line: F.Cu trace over the In1.Cu GND plane, separated by the JLC 7628 prepreg (see common.py).
Writes results/microstrip.md.

usage: python3 microstrip.py [--z0 50]
"""
import argparse
import math
import os

from common import BANDS, ER_FR4, H_PP, T_CU, TAND_FR4

ETA0 = 376.730313
C0 = 299792458.0
SIGMA_CU = 5.8e7


def z01(u):
    """Air-filled microstrip impedance, zero thickness (H&J)."""
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    return ETA0 / (2 * math.pi) * math.log(f / u + math.sqrt(1 + 4 / u ** 2))


def eps_e(u, er):
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)


def microstrip(w, h=H_PP, t=T_CU, er=ER_FR4):
    """Returns (Z0, eps_eff) for strip width w, dielectric height h, copper thickness t (all mm)."""
    u, tn = w / h, t / h
    du1 = tn / math.pi * math.log(1 + 4 * math.e / (tn / math.tanh(math.sqrt(6.517 * u)) ** 2))
    dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1
    u1, ur = u + du1, u + dur
    ee = eps_e(ur, er) * (z01(u1) / z01(ur)) ** 2
    return z01(ur) / math.sqrt(eps_e(ur, er)), ee


def width_for(z0, **kw):
    lo, hi = 0.01, 2.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if microstrip(mid, **kw)[0] > z0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def loss_db_per_mm(w, f, z0, ee, er=ER_FR4):
    """Conductor (smooth copper, Rs/(Z0 w)) + dielectric loss."""
    rs = math.sqrt(math.pi * f * 4e-7 * math.pi / SIGMA_CU)
    a_c = rs / (z0 * w * 1e-3) * 8.686 * 1e-3
    lam0 = C0 / f * 1e3
    a_d = 27.3 * er * (ee - 1) * TAND_FR4 / (math.sqrt(ee) * (er - 1) * lam0)
    return a_c + a_d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--z0", type=float, default=50.0)
    a = ap.parse_args()

    w_exact = width_for(a.z0)
    w = round(w_exact / 0.01) * 0.01          # 10 um layout grid
    z0, ee = microstrip(w)
    gap = math.ceil(3 * H_PP / 0.05) * 0.05    # GND pour clearance >= 3h -> pour does not load the line

    rows = []
    for name, (f1, f2) in BANDS.items():
        f = (f1 + f2) / 2
        rows.append((name, f, loss_db_per_mm(w, f, z0, ee), C0 / f / math.sqrt(ee) * 1e3))

    sens = [("nominal", {}), ("er -0.2", {"er": ER_FR4 - 0.2}), ("er +0.2", {"er": ER_FR4 + 0.2}),
            ("h -10 %", {"h": H_PP * 0.9}), ("h +10 %", {"h": H_PP * 1.1}),
            ("w -20 um (etch)", {"w": w - 0.02}), ("w +20 um", {"w": w + 0.02}),
            ("t 45 um (plated)", {"t": 0.045})]

    out = [f"# 50-ohm microstrip width (Hammerstad-Jensen, thickness-corrected)\n",
           f"Stackup: F.Cu {T_CU*1e3:.0f} um over In1 GND, JLC 7628 prepreg h = {H_PP} mm, er = {ER_FR4}, "
           f"tan_d = {TAND_FR4}.\n",
           f"- exact width for {a.z0:.0f} ohm: **{w_exact:.4f} mm**",
           f"- layout width: **{w:.2f} mm** -> Z0 = {z0:.2f} ohm, eps_eff = {ee:.3f}",
           f"- F.Cu GND pour clearance: **{gap:.2f} mm** (>= 3h, so the line stays a microstrip; "
           f"the pour + via fence only shield it)\n",
           "| band | f | loss | guided lambda |", "|---|---|---|---|"]
    out += [f"| {n} | {f/1e6:.0f} MHz | {l:.4f} dB/mm | {lg:.1f} mm |" for n, f, l, lg in rows]
    out += ["", "Sensitivity (layout width unless noted):", "", "| case | Z0 |", "|---|---|"]
    for name, kw in sens:
        kw = dict(kw)
        ww = kw.pop("w", w)
        out.append(f"| {name} | {microstrip(ww, **kw)[0]:.1f} ohm |")
    out += ["", "Solder mask over the line lowers Z0 by roughly 1-2 ohm; it is not included here."]

    txt = "\n".join(out) + "\n"
    os.makedirs("results", exist_ok=True)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "microstrip.md"), "w") as fh:
        fh.write(txt)
    print(txt)
