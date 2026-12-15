"""Simplified openEMS FDTD of the GPS / LoRa RF traces, built from the exported Gerber + X2 attributes.

Model (simplifications, on purpose):
  * region = from the module RF pad (port 1) to 2.0 mm before the SMA centre pin (port 2); the module
    and the SMA through-hole transition are not modelled
  * F.Cu = every Gerber object in the region (tracks, pads, GND pour), PEC, 35 um thick
  * In1.Cu = solid GND (PEC boundary at the In1 face); the gerber is checked to be solid GND there
  * dielectric = JLC 7628 prepreg (er 4.4, tan_d 0.02); no solder mask; 1.5 mm air above
  * closed box: PMC x ends, PEC side walls and lid (radiation of a h = 0.1 mm microstrip is negligible)
  * GND vias = PEC posts F.Cu -> In1 at every GND ViaPad flash
  * GPS bias tee / ESD as lumped elements across their pads: L1 27 nH, C22 10 nF, R12 10 ohm, D6 0.3 pF
  * ports = 50 ohm lumped ports, vertical (In1 -> trace) under the trace

usage: python sim_gerber.py gps|lora [--no-parts]
       (venv with openEMS; LD_LIBRARY_PATH=~/opt/openEMS/lib)
Writes results/<path>[_noparts].s2p and .npz
"""
import argparse
import json
import os
import shutil

import numpy as np

import gerber_reader as gr
from common import (F0, FC, F_START, F_STOP, T_CU, ER_FR4, Z_FCU, Z_PP_TOP, Z_TOP,
                    fr4, smooth, write_touchstone)

HERE = os.path.dirname(os.path.abspath(__file__))
GAP = json.load(open(os.path.join(HERE, "results", "layout_params.json")))["gap"]  # F.Cu pour clearance
PATHS = {
    #        module pad   SMA centre pin  RF net           half-height of region (y)
    "gps": dict(p1=("U5", 11), sma=("RF2", 5), net="Net-(D6-K)", hy=3.9,
                parts={"L1": dict(L=27e-9), "C22": dict(C=10e-9), "R12": dict(R=10.0), "D6": dict(C=0.3e-12)}),
    "lora": dict(p1=("U16", 12), sma=("RF1", 5), net="Net-(U16-RF)", hy=3.0, parts={}),
}
P2_BACKOFF = 2.0   # port 2 this far before the SMA centre (In1/In2 void r = 1.9 mm starts there)
STUB = 0.10        # board kept beyond each port, to the PMC boundary (stays clear of the SMA In1 void)


def merge(lines, tol=0.012):
    lines = np.sort(np.unique(np.round(lines, 5)))
    out = [lines[0]]
    for v in lines[1:]:
        if v - out[-1] > tol:
            out.append(v)
    return np.array(out)


def region(cfg, F):
    """Trace width, port x positions, line y and model box (board mm) for one path."""
    p1 = gr.pad(F, *cfg["p1"])["center"]
    sma = gr.pad(F, *cfg["sma"])["center"]
    rf = [o for o in F if o["net"] == cfg["net"] and o["kind"] == "draw"]
    w = rf[0]["ap"][1][0]
    xp1, xp2 = p1[0], sma[0] - P2_BACKOFF
    yl = float(np.mean([p1[1], sma[1]]))
    return w, xp1, xp2, yl, (xp1 - STUB, yl - cfg["hy"], xp2 + STUB, yl + cfg["hy"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", choices=PATHS)
    ap.add_argument("--no-parts", action="store_true")
    ap.add_argument("--end", type=float, default=1e-4)
    a = ap.parse_args()
    cfg = PATHS[a.path]
    tag = a.path + ("_noparts" if a.no_parts else "")

    F = gr.read(os.path.join(HERE, "gerber", "board-F_Cu.gbr"))
    I1 = gr.read(os.path.join(HERE, "gerber", "board-In1_Cu.gbr"))

    w, xp1, xp2, yl, box = region(cfg, F)
    objs = gr.in_box(F, box)

    # In1 must be solid GND under the region (it is the PEC boundary of the model)
    xs, ys = np.meshgrid(np.linspace(box[0], box[2], 120), np.linspace(box[1], box[3], 120))
    cov = gr.points_in_polys(np.c_[xs.ravel(), ys.ravel()],
                          [o["poly"] for o in gr.in_box(I1, box) if o["net"] == "GND"]).mean()
    print(f"{tag}: w={w} port1 x={xp1:.3f} port2 x={xp2:.3f} y={yl:.3f}  {len(objs)} F.Cu objects, "
          f"In1 GND coverage {cov*100:.1f} %")

    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    from openEMS.physical_constants import C0

    sim = os.path.join(HERE, "runs", tag)
    shutil.rmtree(sim, ignore_errors=True)
    os.makedirs(sim)
    FDTD = openEMS(EndCriteria=a.end, NrTS=600000)
    FDTD.SetGaussExcite(F0, FC)
    # closed box: PMC at the x ends (trace ends open, 0.1 mm stub), PEC side walls (GND pour) and PEC lid 1.5 mm
    # above the board (15 h -> no effect on Z0). MUR here went unstable with metal/FR4 crossing it.
    FDTD.SetBoundaryCond(["PMC", "PMC", "PEC", "PEC", "PEC", "PEC"])
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(1e-3)

    z_air = 1.5
    sub = fr4(CSX)
    sub.AddBox([box[0], box[1], Z_PP_TOP], [box[2], box[3], Z_FCU], priority=1)
    cu = CSX.AddMetal("FCu")
    for o in objs:
        p = o["poly"]
        cu.AddLinPoly([p[:, 0], p[:, 1]], "z", Z_FCU, T_CU, priority=10)

    mx = [box[0], box[2], xp1, xp2]
    my = [box[1], box[3], yl]
    # thirds rule on the trace edges (field singularity) + pour edges
    d = 0.045
    for s in (-1, 1):
        e = yl + s * w / 2
        my += [e - s * d / 3, e + s * 2 * d / 3]
        my += [yl + s * (w / 2 + GAP)]
    vias = [o for o in objs if o["func"] and "ViaPad" in o["func"] and o["net"] == "GND"]
    vm = CSX.AddMetal("vias")
    for v in vias:
        c = v["center"]
        vm.AddCylinder([c[0], c[1], Z_PP_TOP], [c[0], c[1], Z_TOP], 0.15, priority=20)
        mx += [c[0]]
        my += [c[1]]

    if not a.no_parts:
        for ref, val in cfg["parts"].items():
            pa, pb = gr.pad(F, ref, 1), gr.pad(F, ref, 2)
            ba, bb = gr.bbox(pa), gr.bbox(pb)
            ax = 0 if abs(pa["center"][0] - pb["center"][0]) > abs(pa["center"][1] - pb["center"][1]) else 1
            lo, hi = (ba, bb) if pa["center"][ax] < pb["center"][ax] else (bb, ba)
            g0, g1 = lo[ax + 2], hi[ax]           # gap between the pads along the part axis
            t = 1 - ax
            c = (max(ba[t], bb[t]) + min(ba[t + 2], bb[t + 2])) / 2
            hw = 0.15
            start, stop = [0, 0, Z_FCU], [0, 0, Z_TOP]
            start[ax], stop[ax] = g0, g1
            start[t], stop[t] = c - hw, c + hw
            el = CSX.AddLumpedElement(ref, ny="xy"[ax], caps=True, **val)
            el.AddBox(start, stop, priority=30)
            (mx if ax == 0 else my).extend([g0, g1])
            (my if ax == 0 else mx).extend([c - hw, c + hw])
            print(f"  {ref} {val} gap {g0:.3f}..{g1:.3f} along {'xy'[ax]}")

    lam_min = C0 / F_STOP / np.sqrt(ER_FR4) * 1e3
    res = min(0.1, lam_min / 40)
    mesh.SetLines("x", smooth(merge(mx), res))
    mesh.SetLines("y", smooth(merge(my), res))
    z = [Z_PP_TOP, Z_FCU, Z_TOP, Z_TOP + z_air] + list(np.linspace(Z_PP_TOP, Z_FCU, 4))
    mesh.SetLines("z", smooth(merge(z, 0.01), 0.25))
    for ax_, n in zip("xyz", (mesh.GetLines("x"), mesh.GetLines("y"), mesh.GetLines("z"))):
        print(f"  mesh {ax_}: {len(n)} lines, min cell {np.diff(n).min()*1e3:.1f} um")

    ports = []
    for k, xp in enumerate((xp1, xp2)):
        ports.append(FDTD.AddLumpedPort(k + 1, 50, [xp, yl - w / 2, Z_PP_TOP], [xp, yl + w / 2, Z_FCU], "z",
                                        excite=1.0 if k == 0 else 0))

    CSX.Write2XML(os.path.join(sim, "model.xml"))
    FDTD.Run(sim, cleanup=True, verbose=1)

    f = np.linspace(F_START, F_STOP, 441)
    for p in ports:
        p.CalcPort(sim, f, ref_impedance=50)
    s11 = ports[0].uf_ref / ports[0].uf_inc
    s21 = ports[1].uf_ref / ports[0].uf_inc
    S = np.zeros((2, 2, len(f)), complex)
    S[0, 0], S[1, 0], S[0, 1], S[1, 1] = s11, s21, s21, s11   # reciprocal; S22 not excited
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    write_touchstone(os.path.join(HERE, "results", f"{tag}.s2p"), f, S,
                     comment=f"OzubaVCU {tag}, openEMS from gerber, w={w} mm, JLC7628 er={ER_FR4}\n"
                             f"S22/S12 copied from S11/S21 (only port 1 excited)")
    zin = 50 * (1 + s11) / (1 - s11)
    np.savez(os.path.join(HERE, "results", f"{tag}.npz"), f=f, s11=s11, s21=s21, zin=zin, w=w,
             xp1=xp1, xp2=xp2, yl=yl, box=box)
    for fq in (868e6, 915e6, 1575.42e6):
        k = np.argmin(abs(f - fq))
        print(f"  {fq/1e6:7.1f} MHz  S11 {20*np.log10(abs(s11[k])):6.1f} dB  S21 {20*np.log10(abs(s21[k])):6.2f} dB"
              f"  Zin {zin[k].real:5.1f}{zin[k].imag:+5.1f}j")


if __name__ == "__main__":
    main()
