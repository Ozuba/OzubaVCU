"""Plots for the gerber-based RF trace simulation (system python with matplotlib).

usage: /usr/bin/python3 plot_results.py      -> results/<path>_geometry.png, results/<path>_sparams.png, results/summary.md
"""
import glob
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

import gerber_reader as gr
from common import BANDS
from sim_gerber import PATHS, region

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def geometry(path, F, I1):
    cfg = PATHS[path]
    w, xp1, xp2, yl, box = region(cfg, F)
    fig, ax = plt.subplots(figsize=(9, 6))
    for o in gr.in_box(I1, box):
        ax.add_patch(Polygon(o["poly"], fc="#d9d9d9", ec="none", zorder=0))
    for o in gr.in_box(F, box):
        rfnet = o["net"] == cfg["net"]
        col = "#c0392b" if rfnet else ("#b8860b" if o["net"] == "GND" else "#2c7fb8")
        ax.add_patch(Polygon(o["poly"], fc=col, ec="k", lw=0.2, alpha=0.85, zorder=2 if rfnet else 1))
    for o in gr.in_box(F, box):
        if o["func"] and "ViaPad" in o["func"]:
            ax.plot(*o["center"], "ko", ms=3, zorder=3)
    for ref in cfg["parts"]:
        c = (gr.pad(F, ref, 1)["center"] + gr.pad(F, ref, 2)["center"]) / 2
        ax.annotate(ref, c, color="k", fontsize=9, ha="center", zorder=4,
                    bbox=dict(fc="w", ec="none", alpha=0.7, pad=0.5))
    for k, xp in enumerate((xp1, xp2)):
        ax.plot([xp, xp], [yl - w, yl + w], "g-", lw=3, zorder=4)
        ax.annotate(f"port {k+1}", (xp, yl + 0.4), color="g", ha="center", zorder=4)
    ax.add_patch(plt.Rectangle(box[:2], box[2] - box[0], box[3] - box[1], fill=False, ls="--", ec="g"))
    ax.set_xlim(box[0] - 0.5, box[2] + 0.5)
    ax.set_ylim(box[3] + 0.5, box[1] - 0.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("y [mm] (KiCad)")
    ax.set_title(f"{path.upper()}: gerber F.Cu in model box (red RF net, gold GND, blue other; grey In1 GND)")
    fig.tight_layout()
    fig.savefig(os.path.join(RES, f"{path}_geometry.png"), dpi=150)
    plt.close(fig)


def sparams(path):
    files = sorted(glob.glob(os.path.join(RES, f"{path}*.npz")))
    if not files:
        return []
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
    rows = []
    for fn in files:
        d = np.load(fn)
        tag = os.path.basename(fn)[:-4]
        f = d["f"] / 1e9
        a1.plot(f, 20 * np.log10(abs(d["s11"])), label=tag)
        a2.plot(f, 20 * np.log10(abs(d["s21"])), label=tag)
        for name, (f1, f2) in BANDS.items():
            if ("GNSS" in name) != (path == "gps"):
                continue
            m = (d["f"] >= f1) & (d["f"] <= f2)
            rows.append((tag, name, 20 * np.log10(abs(d["s11"][m])).max(), 20 * np.log10(abs(d["s21"][m])).min(),
                         d["zin"][m].mean()))
    for ax in (a1, a2):
        for name, (f1, f2) in BANDS.items():
            ax.axvspan(f1 / 1e9, f2 / 1e9, color="orange", alpha=0.25)
        ax.grid(alpha=0.3)
        ax.legend()
    a1.axhline(-20, color="k", ls=":", lw=0.8)
    a1.set_ylabel("|S11| [dB]")
    a2.set_ylabel("|S21| [dB]")
    a2.set_xlabel("f [GHz]")
    a1.set_title(f"{path.upper()} RF trace (gerber model), shaded = LoRa / GNSS bands")
    fig.tight_layout()
    fig.savefig(os.path.join(RES, f"{path}_sparams.png"), dpi=150)
    plt.close(fig)
    return rows


if __name__ == "__main__":
    F = gr.read(os.path.join(HERE, "gerber", "board-F_Cu.gbr"))
    I1 = gr.read(os.path.join(HERE, "gerber", "board-In1_Cu.gbr"))
    rows = []
    for p in PATHS:
        geometry(p, F, I1)
        rows += sparams(p)
    if rows:
        out = ["# RF trace simulation results (openEMS, gerber model)", "",
               "| model | band | worst S11 | worst S21 | mean Zin |", "|---|---|---|---|---|"]
        out += [f"| {t} | {b} | {s11:.1f} dB | {s21:.2f} dB | {z.real:.1f}{z.imag:+.1f}j ohm |"
                for t, b, s11, s21, z in rows]
        open(os.path.join(RES, "summary.md"), "w").write("\n".join(out) + "\n")
        print("\n".join(out))
