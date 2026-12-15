"""Minimal RS-274X (Gerber X2) reader for KiCad copper plots.

Turns every flash, draw and region into a closed polygon in KiCad board coordinates (mm, y down) and keeps
the X2 object attributes (TO.N net, TO.P ref/pin, TA.AperFunction), so the simulation can tell RF net,
GND, vias and component pads apart. Export with --disable-aperture-macros (KiCad then writes roundrect
pads as regions); supports C/R/O/P apertures, G01/G02/G03 (G75), G36/G37, D01/D02/D03.
"""
import math
import re

import numpy as np


def _circle(c, r, n=24):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def _stadium(p0, p1, r, n=12):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = math.hypot(*d)
    if L < 1e-9:
        return _circle(p0, r, 2 * n)
    ang = math.atan2(d[1], d[0])
    a1 = np.linspace(ang + np.pi / 2, ang + 3 * np.pi / 2, n)
    a2 = np.linspace(ang - np.pi / 2, ang + np.pi / 2, n)
    return np.r_[np.c_[p0[0] + r * np.cos(a1), p0[1] + r * np.sin(a1)],
                 np.c_[p1[0] + r * np.cos(a2), p1[1] + r * np.sin(a2)]]


def _arc(p0, p1, ij, cw, seg=0.05):
    c = (p0[0] + ij[0], p0[1] + ij[1])
    r = math.hypot(p0[0] - c[0], p0[1] - c[1])
    a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
    a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    sweep = a1 - a0
    if cw:
        sweep = sweep - 2 * math.pi if sweep >= 0 else sweep
    else:
        sweep = sweep + 2 * math.pi if sweep <= 0 else sweep
    n = max(2, int(abs(sweep) * r / seg) + 1)
    a = a0 + sweep * np.arange(1, n + 1) / n
    return list(zip(c[0] + r * np.cos(a), c[1] + r * np.sin(a)))


def _flash(ap, c):
    kind, p = ap
    if kind == "C":
        return _circle(c, p[0] / 2)
    if kind == "R":
        w, h = p[0] / 2, p[1] / 2
        return np.array([[c[0] - w, c[1] - h], [c[0] + w, c[1] - h], [c[0] + w, c[1] + h], [c[0] - w, c[1] + h]])
    if kind == "O":
        w, h = p[0], p[1]
        r = min(w, h) / 2
        if w >= h:
            return _stadium((c[0] - w / 2 + r, c[1]), (c[0] + w / 2 - r, c[1]), r)
        return _stadium((c[0], c[1] - h / 2 + r), (c[0], c[1] + h / 2 - r), r)
    if kind == "P":
        n, rot = int(p[1]), (p[2] if len(p) > 2 else 0.0)
        a = np.radians(rot) + np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.c_[c[0] + p[0] / 2 * np.cos(a), c[1] + p[0] / 2 * np.sin(a)]
    raise ValueError(kind)


def read(path):
    """Returns a list of dicts: poly (N,2 board mm), kind (flash/draw/region), net, pad (ref, pin) or None,
    func (aperture function), center (flash centre / region bbox centre), ap (aperture tuple or None)."""
    txt = open(path).read()
    stmts = re.findall(r"%[^%]*%|[^%*]+\*", txt)
    scale = 1e-6
    aps, cur_ap = {}, None
    obj_attr, ap_attr_pending, ap_attr = {}, None, {}
    interp, region, pts = "G01", False, []
    x = y = 0.0
    out = []

    def add(kind, poly, ap=None):
        poly = np.asarray(poly, float)
        poly[:, 1] = -poly[:, 1]  # gerber y up -> KiCad y down
        cen = poly.mean(0) if kind != "flash" else np.array([x, -y])
        out.append(dict(kind=kind, poly=poly, net=obj_attr.get("N"), pad=obj_attr.get("P"),
                        func=ap_attr.get(cur_ap, ap_attr_pending) if kind != "region" else ap_attr_pending,
                        center=cen, ap=ap))

    for s in stmts:
        s = s.strip()
        if s.startswith("%"):
            body = s.strip("%").rstrip("*")
            if body.startswith("FSLA"):
                m = re.match(r"FSLAX(\d)(\d)Y", body)
                scale = 10.0 ** -int(m.group(2))
            elif body.startswith("AD"):
                m = re.match(r"ADD(\d+)([A-Za-z_]+),?(.*)", body)
                vals = [float(v) for v in m.group(3).split("X")] if m.group(3) else []
                aps[int(m.group(1))] = (m.group(2), vals)
                ap_attr[int(m.group(1))] = ap_attr_pending
            elif body.startswith("TO.N,"):
                obj_attr["N"] = body[5:]
            elif body.startswith("TO.P,"):
                f = body[5:].split(",")
                obj_attr["P"] = (f[0], f[1] if len(f) > 1 else "")
            elif body.startswith("TA.AperFunction,"):
                ap_attr_pending = body[16:]
            elif body.startswith("TD"):
                k = body[3:]
                if not k:
                    obj_attr, ap_attr_pending = {}, None
                elif k == "AperFunction":
                    ap_attr_pending = None
                else:
                    obj_attr.pop(k[0] if k in ("N", "P") else k, None)
            continue
        s = s.rstrip("*")
        if s.startswith("G04") or not s:
            continue
        if s in ("G01", "G02", "G03"):
            interp = s
            continue
        if s == "G75" or s.startswith("M02"):
            continue
        if s == "G36":
            region, pts = True, []
            continue
        if s == "G37":
            if len(pts) > 2:
                add("region", pts)
            region, pts = False, []
            continue
        m = re.fullmatch(r"D(\d+)", s)
        if m and int(m.group(1)) >= 10:
            cur_ap = int(m.group(1))
            continue
        m = re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])", s)
        if not m:
            continue
        nx = int(m.group(1)) * scale if m.group(1) else x
        ny = int(m.group(2)) * scale if m.group(2) else y
        ij = (int(m.group(3) or 0) * scale, int(m.group(4) or 0) * scale)
        d = m.group(5)
        if d == "2":
            if region and len(pts) > 2:
                add("region", pts)
            pts = [(nx, ny)] if region else pts
        elif d == "1":
            seg = [(nx, ny)] if interp == "G01" else _arc((x, y), (nx, ny), ij, interp == "G02")
            if region:
                pts += seg
            else:
                kind, p = aps[cur_ap]
                r = (p[0] if kind == "C" else min(p[:2])) / 2
                prev = (x, y)
                for q in seg:
                    add("draw", _stadium(prev, q, r), aps[cur_ap])
                    prev = q
        elif d == "3":
            x, y = nx, ny
            add("flash", _flash(aps[cur_ap], (nx, ny)), aps[cur_ap])
        x, y = nx, ny
    return out


def bbox(o):
    p = o["poly"]
    return p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()


def in_box(objs, box):
    x0, y0, x1, y1 = box
    keep = []
    for o in objs:
        a, b, c, d = bbox(o)
        if c >= x0 and a <= x1 and d >= y0 and b <= y1:
            keep.append(o)
    return keep


def pad(objs, ref, pin):
    for o in objs:
        if o["pad"] == (ref, str(pin)):
            return o
    raise KeyError(f"{ref}.{pin}")


def points_in_polys(pts, polys):
    """Boolean mask: point inside any polygon (even-odd per polygon; keyhole-fractured regions are fine)."""
    pts = np.asarray(pts, float)
    hit = np.zeros(len(pts), bool)
    for p in polys:
        x0, y0 = p[:, 0], p[:, 1]
        x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
        inside = np.zeros(len(pts), bool)
        for a, b, c, d in zip(x0, y0, x1, y1):
            if b == d:
                continue
            cross = ((b > pts[:, 1]) != (d > pts[:, 1])) & (pts[:, 0] < a + (pts[:, 1] - b) * (c - a) / (d - b))
            inside ^= cross
        hit |= inside
    return hit
