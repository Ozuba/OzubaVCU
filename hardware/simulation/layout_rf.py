"""RF routing for OzubaVCU through the KiCad 10 IPC API (kicad-python / kipy).

1. The SMA connectors set each line (RF1/RF2 sit at the right, symmetric about the board centre):
     GPS : line y = RF2 centre pin -> L1.2 and D6.1 are moved onto it (y only)
     LoRa: line y = RF1 centre pin
   The modules are placed by hand: if U5.11 / U16.12 is not on its line, the script prints the
   needed shift and stops without routing.
2. Draws, as one undoable commit in the open PCB editor:
   * GPS : U5.11 -> RF2 centre pin, one straight 50-ohm microstrip over L1.2 / D6.1   (net Net-(D6-K))
           plus the active-antenna bias feed U5 VCC_RF -> R12 -> L1 / C22
   * LoRa: U16.12 -> RF1 centre pin, one straight segment                             (net Net-(U16-RF))
   * microstrip over In1 GND (width from microstrip.py); local F.Cu GND pour kept >= 3h away
     (clearance --gap, so it does not load the line) with GND via fences on both sides
   * In1/In2 copper voids (rule areas) under each SMA centre pin

usage: python layout_rf.py [--w 0.37] [--gap 0.65] [--void-r 1.9] [--dry-run]
Re-running first removes everything this script created before (items are tagged by name / net / position).
"""
import argparse
import json
import math
import os

from kipy import KiCad
from kipy.board_types import (BoardLayer, IslandRemovalMode,
                              Track, Via, Zone, ZoneConnectionStyle, ZoneType)
from kipy.geometry import PolygonWithHoles, PolyLine, PolyLineNode, Vector2

ap = argparse.ArgumentParser()
ap.add_argument("--w", type=float, default=0.37)
ap.add_argument("--gap", type=float, default=0.65)
ap.add_argument("--void-r", type=float, default=1.9)
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

NM = 1_000_000
P = Vector2.from_xy_mm
GPS_NET, LORA_NET = "Net-(D6-K)", "Net-(U16-RF)"
BIAS_NETS = ("Net-(C22-Pad1)", "Net-(U5-VCC_RF)")
TAG = "RF_"  # prefix of zone / rule-area names created here

# ---------------------------------------------------------------------------------------------
PATHS = {
    #        module pad     SMA centre pin  parts moved onto the line (ref, pad on the line)
    "gps": dict(start=("U5", "11"), end=("RF2", "5"), align=[("L1", "2"), ("D6", "1")], net=GPS_NET,
                fence_x=[127.60, 128.60, 129.60], pour_hy=(4.2, 4.4), pour_x0=122.60),
    "lora": dict(start=("U16", "12"), end=("RF1", "5"), align=[], net=LORA_NET,
                 fence_x=[126.80, 127.80, 128.80], pour_hy=(4.78, 4.42), pour_x0=124.20),
}
FENCE_DY = round(args.w / 2 + args.gap + 0.35, 2)   # fence rows inside the pour (via r 0.3 + 0.05)
SMA_RING_R = 2.4           # GND vias around the SMA pin, outside the In1/In2 void
POUR_X1 = 136.50
# GPS vias off the regular fence (module GND pads, D6 GND pad, C22 return), (x, dy from the GPS line)
GPS_EXTRA_VIAS = [(124.70, -FENCE_DY), (126.30, -FENCE_DY), (124.60, FENCE_DY), (127.35, 3.15)]
# module GND pads next to the RF pad that the pour cannot reach (0.65 mm keep-out around the RF pad):
# strap each to a fence via with a short 0.4 mm GND track. (pad, via x, via side +1 / -1 of the line)
GND_STRAPS = [(("U5", "10"), 124.60, +1), (("U16", "11"), 126.80, +1)]
BIAS = [  # (from pad, to pad), 0.25 mm
    (("U5", "9"), ("R12", "2")),
    (("R12", "1"), ("C22", "1")),
    (("L1", "1"), ("R12", "1")),
]
# vias placed by earlier versions of this script (removed on re-run)
LEGACY_VIAS = [(126.80, 121.05), (127.80, 121.04), (128.80, 121.03), (126.80, 122.47), (127.80, 122.46),
               (128.80, 122.45), (132.35, 119.33), (132.35, 124.13), (134.75, 121.73), (124.70, 102.80),
               (126.10, 102.60), (124.60, 104.35), (127.35, 106.65), (131.915, 101.10), (131.915, 105.90),
               (134.315, 103.50), (127.60, 102.80), (128.60, 102.80), (129.60, 102.80), (127.60, 104.20),
               (128.60, 104.20), (129.60, 104.20)]
# ---------------------------------------------------------------------------------------------


def poly(points):
    pl = PolyLine()
    for x, y in points:
        pl.append(PolyLineNode.from_point(P(x, y)))
    pl.closed = True
    pwh = PolygonWithHoles()
    pwh.outline = pl
    return pwh


def circle(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


kicad = KiCad()
board = kicad.get_board()
nets = {n.name: n for n in board.get_nets()}
gnd = nets["GND"]
fps = {fp.reference_field.text.value: fp for fp in board.get_footprints()}


def pad(ref, num):
    for p in fps[ref].definition.pads:
        if p.number == num:
            return p
    raise KeyError(f"{ref}.{num}")


def pad_xy(ref, num):
    p = pad(ref, num)
    return p.position.x / NM, p.position.y / NM


# ---- 1. align the parts onto each line (line y = SMA centre pin) -------------------------------
moved, off = [], []
for name, cfg in PATHS.items():
    yl = pad_xy(*cfg["end"])[1]
    dm = yl - pad_xy(*cfg["start"])[1]
    if abs(dm) > 1e-6:
        off.append(f"{name}: move {cfg['start'][0]} by dy = {dm:+.4f} mm to put pad {cfg['start'][1]} on y = {yl:.4f}")
    for ref, num in cfg["align"]:
        dy = yl - pad_xy(ref, num)[1]
        if abs(dy) > 1e-6:
            fp = fps[ref]
            fp.position = Vector2.from_xy(fp.position.x, fp.position.y + round(dy * NM))
            moved.append(fp)
            print(f"{name}: move {ref} by dy = {dy*1e3:+.1f} um")
if off:
    print("module RF pad(s) off the connector line, place them first:\n  " + "\n  ".join(off))
    raise SystemExit(1)
if moved and not args.dry_run:
    c = board.begin_commit()
    board.update_items(moved)
    board.push_commit(c, "Align RF parts on straight GPS / LoRa lines")
    fps = {fp.reference_field.text.value: fp for fp in board.get_footprints()}

# ---- 2. geometry from the (aligned) pad positions -----------------------------------------------
tracks, vias, pours, voids, lines = [], [], {}, {}, {}
for name, cfg in PATHS.items():
    a, b = pad_xy(*cfg["start"]), pad_xy(*cfg["end"])
    yl = b[1]
    a = (a[0], yl)
    lines[name] = [a, b]
    tracks.append((cfg["net"], a, b, args.w))
    for x in cfg["fence_x"]:
        vias += [(x, yl - FENCE_DY), (x, yl + FENCE_DY)]
    vias += [(b[0], yl - SMA_RING_R), (b[0], yl + SMA_RING_R), (b[0] + SMA_RING_R, yl)]
    up, dn = cfg["pour_hy"]
    pours[f"RF_GND_{name.upper()}"] = [(cfg["pour_x0"], yl - up), (POUR_X1, yl - up), (POUR_X1, yl + dn),
                                       (cfg["pour_x0"], yl + dn)]
    voids[f"RF_VOID_{name.upper()}"] = b
yg = lines["gps"][0][1]
vias += [(x, yg + dy) for x, dy in GPS_EXTRA_VIAS]
straps = []
for (ref, num), vx, side in GND_STRAPS:
    ly = lines["gps" if ref == "U5" else "lora"][0][1]
    straps.append(("GND", pad_xy(ref, num), (vx, ly + side * FENCE_DY), 0.4))
tracks += straps
for pa, pb in BIAS:
    tracks.append((pad(*pa).net.name, pad_xy(*pa), pad_xy(*pb), 0.25))

# ---- remove what a previous run created ------------------------------------------------------
strap_starts = [(round(a[0], 3), round(a[1], 3)) for _, a, _, _ in straps]
old = [t for t in board.get_tracks() if t.net.name in (GPS_NET, LORA_NET) + BIAS_NETS
       or (t.net.name == "GND" and (round(t.start.x / NM, 3), round(t.start.y / NM, 3)) in strap_starts)]
known = LEGACY_VIAS + vias
for dy in (0.70,):  # fences / extras of earlier runs on the current lines (0.17 mm trace, 0.30 mm gap)
    for name, cfg in PATHS.items():
        yl = lines[name][0][1]
        known += [(x, yl + s * dy) for x in cfg["fence_x"] for s in (-1, 1)]
    known += [(124.70, yg - 0.70), (126.10, yg - 0.90), (124.60, yg + 0.85)]


def is_ours(v):  # any net: a fence via left under a moved trace gets re-netted by KiCad
    x, y = v.position.x / NM, v.position.y / NM
    return any(abs(x - kx) < 0.02 and abs(y - ky) < 0.02 for kx, ky in known)


old += [v for v in board.get_vias() if v.net.name in ("GND", GPS_NET, LORA_NET) and is_ours(v)]
old += [z for z in board.get_zones() if z.name.startswith(TAG)]

new = []
for net, a, b, w in tracks:
    t = Track()
    t.start, t.end = P(*a), P(*b)
    t.width = round(w * NM)
    t.layer = BoardLayer.BL_F_Cu
    t.net = nets[net]
    new.append(t)
for x, y in vias:
    v = Via()
    v.position = P(x, y)
    v.diameter = round(0.6 * NM)
    v.drill_diameter = round(0.3 * NM)
    v.net = gnd
    new.append(v)
for name, pts in pours.items():
    z = Zone()
    z.type = ZoneType.ZT_COPPER
    z.name = name
    z.layers = [BoardLayer.BL_F_Cu]
    z.net = gnd
    z.outline = poly(pts)
    z.priority = 20
    z.clearance = round(args.gap * NM)
    z.min_thickness = round(0.2 * NM)
    z.island_mode = IslandRemovalMode.IRM_ALWAYS
    z.connection.zone_connection = ZoneConnectionStyle.ZCS_FULL
    new.append(z)
for name, c in voids.items():
    z = Zone()
    z.type = ZoneType.ZT_RULE_AREA
    z.name = name
    z.layers = [BoardLayer.BL_In1_Cu, BoardLayer.BL_In2_Cu]
    z.outline = poly(circle(c, args.void_r))
    ra = z.rule_area_settings
    ra.keepout_copper = True      # no zone fill: In1 GND / In2 power planes stay clear of the pin
    ra.keepout_vias = False
    ra.keepout_tracks = True
    ra.keepout_pads = False       # the connector's own pin
    ra.keepout_footprints = False
    new.append(z)

for name, (a, b) in lines.items():
    print(f"{name}: straight line y = {a[1]:.4f}, x {a[0]:.4f} -> {b[0]:.4f} ({b[0]-a[0]:.2f} mm)")
print(f"removing {len(old)} old items, creating {len(new)} items (w={args.w} gap={args.gap} void_r={args.void_r})")
if args.dry_run:
    raise SystemExit

commit = board.begin_commit()
if old:
    board.remove_items(old)
board.create_items(new)
board.push_commit(commit, f"RF routing GPS/LoRa (w={args.w} gap={args.gap} void r={args.void_r})")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "layout_params.json"), "w") as fh:
    json.dump({"w": args.w, "gap": args.gap, "void_r": args.void_r, "lines": lines, "sma_centres": voids}, fh, indent=1)
try:
    board.refill_zones()
except Exception as e:  # the IPC ping can time out while KiCad is still filling; the commit is already in
    print("refill_zones:", e, "(press B in the editor if the pours look stale)")
print("done")
