#!/usr/bin/env python3
"""Top-down plans of the park, drawn from the shipped data (web/data/layout.json, web/data/manifest/*.json
and the building catalog). North is up, 1 unit = 1 m.

    python3 tools/park_plan.py            # writes docs/maps/plan/*.svg and *.png (needs rsvg-convert)

Two flavours per area:
  <area>_clean.png      ground levels, water, walls, building footprints, streets. No small text. This is the
                        control image handed to the image model, so the painted map keeps the true layout.
  <area>_annotated.png  the same with every landmark named and the level of each terrace: for modelling agents.
Areas: park, hub, court, hexwood, circuit, lagoon, revue.
"""
import json, math, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "web", "data")
OUT = os.path.join(ROOT, "docs", "maps", "plan")
ZONES = ["hub", "court", "hexwood", "circuit", "lagoon", "revue"]
NAMES = {"hub": "THE PROMISE", "court": "THE GILDED COURT", "hexwood": "HEXWOOD CARNIVAL",
         "circuit": "VELVET CIRCUIT", "lagoon": "SIREN'S LAGOON", "revue": "THE VELVET REVUE"}
# ground tint per land (low level, high level)
TINT = {"hub": ((196, 170, 150), (236, 214, 190)), "court": ((214, 208, 196), (252, 248, 236)),
        "hexwood": ((120, 104, 140), (182, 160, 196)), "circuit": ((92, 100, 140), (160, 176, 220)),
        "lagoon": ((150, 170, 150), (214, 220, 190)), "revue": ((168, 110, 130), (232, 176, 190))}
ROOF = {"hub": "#7a4a3a", "court": "#b89a52", "hexwood": "#3d2a52", "circuit": "#2a2f5c",
        "lagoon": "#7c3b34", "revue": "#8c2f52"}

layout = json.load(open(os.path.join(DATA, "layout.json")))
catalog = json.load(open(os.path.join(ROOT, "web", "assets", "glb", "lt", "catalog.json")))
man = {z: json.load(open(os.path.join(DATA, "manifest", z + ".json"))) for z in ZONES}
park = json.load(open(os.path.join(DATA, "park.json")))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ground(z, out):
    g = next((e for e in man[z] if e["kind"] == "GROUND"), None)
    if not g:
        return
    p = g["props"]
    nx, ny, cell = p["nx"], p["ny"], p["cell"]
    hs = p["heights"]
    holes = set(p.get("holes", []))
    lo, hi = TINT[z]
    rects = layout["zones"][z]["rects"]
    for j in range(ny):
        north = p["north0"] + j * cell
        zc = -north
        i = 0
        while i < nx:
            k = j * nx + i
            x = p["x0"] + i * cell
            inside = any(r[0] - 0.5 <= x <= r[1] + 0.5 and r[2] - 0.5 <= zc <= r[3] + 0.5 for r in rects)
            if k in holes or not inside:
                i += 1
                continue
            # run-length: merge neighbours on the same 0.25 m band
            band = round(hs[k] / 25)
            i2 = i + 1
            while i2 < nx and (j * nx + i2) not in holes and round(hs[j * nx + i2] / 25) == band:
                i2 += 1
            h = band * 0.25
            t = max(0.0, min(1.0, (h + 3.0) / 16.0))
            c = lerp(lo, hi, t)
            # 1 m contour lines every whole metre read as terraces
            out.append(f'<rect x="{x - cell / 2:.2f}" y="{zc - cell / 2:.2f}" width="{(i2 - i) * cell:.2f}" '
                       f'height="{cell:.2f}" fill="rgb{c}"/>')
            i = i2


def rect_el(x, z, w, d, yaw, attrs):
    return (f'<rect x="{-w / 2:.2f}" y="{-d / 2:.2f}" width="{w:.2f}" height="{d:.2f}" '
            f'transform="translate({x:.2f} {z:.2f}) rotate({-math.degrees(yaw):.1f})" {attrs}/>')


def draw(area, annotated):
    if area == "park":
        b = layout["bounds"]
        x0, x1, z0, z1 = b[0] - 6, b[1] + 6, b[2] - 6, b[3] + 6
        zones = ZONES
    else:
        rs = layout["zones"][area]["rects"]
        x0 = min(r[0] for r in rs) - 8
        x1 = max(r[1] for r in rs) + 8
        z0 = min(r[2] for r in rs) - 8
        z1 = max(r[3] for r in rs) + 8
        zones = ZONES  # neighbours are drawn too, so the edges make sense
    W, H = x1 - x0, z1 - z0
    fs = max(W, H) / 200.0  # text scale
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {z0} {W} {H}" width="{W * 10:.0f}" height="{H * 10:.0f}" '
         f'font-family="DejaVu Sans, Arial, sans-serif">',
         f'<rect x="{x0}" y="{z0}" width="{W}" height="{H}" fill="#191326"/>']
    for z in zones:
        ground(z, o)
    # water
    for z in zones:
        for e in man[z]:
            if e["kind"] == "WATER" and "poly" in e["props"]:
                pts = " ".join(f"{p[0]},{p[1]}" for p in e["props"]["poly"])
                o.append(f'<polygon points="{pts}" fill="#2fb7c4" stroke="#0e6f86" stroke-width="0.3"/>')
    # streets (guest lanes)
    for z in zones:
        for e in man[z]:
            if e["kind"] == "PATH":
                pts = " ".join(f"{p[0]:.1f},{p[2]:.1f}" for p in e["props"]["points"])
                o.append(f'<polyline points="{pts}" fill="none" stroke="#fff4d8" stroke-opacity="0.55" '
                         f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    # walls and solid things
    for z in zones:
        for e in man[z]:
            if e["kind"] != "COLLIDER":
                continue
            p, pos = e["props"], e["pos"]
            if e["id"] == "box":
                o.append(rect_el(pos[0], pos[2], p["w"], p["d"], e.get("yaw", 0), 'fill="#2b2238" fill-opacity="0.8"'))
            elif e["id"] == "circle":
                o.append(f'<circle cx="{pos[0]:.2f}" cy="{pos[2]:.2f}" r="{p.get("r", p.get("radius", 0.5)):.2f}" '
                         f'fill="#2b2238" fill-opacity="0.8"/>')
    # buildings
    for z in zones:
        for e in man[z]:
            if e["kind"] != "BUILDING":
                continue
            c = catalog.get(e["id"])
            if not c:
                continue
            s = e["props"].get("scale", 1.0)
            o.append(rect_el(e["pos"][0], e["pos"][2], c["width"] * s, c["depth"] * s, e.get("yaw", 0),
                             f'fill="{ROOF[z]}" stroke="#120c1c" stroke-width="0.25"'))
    # rides and stages: big shapes
    for z in zones:
        for e in man[z]:
            pos = e["pos"]
            if e["kind"] == "DYN" and "radius" in e["props"]:
                o.append(f'<circle cx="{pos[0]}" cy="{pos[2]}" r="{e["props"]["radius"]}" fill="#e6b455" '
                         f'fill-opacity="0.55" stroke="#e6b455" stroke-width="0.4"/>')
            if e["kind"] == "STAGE" and pos[1] < 30:
                o.append(rect_el(pos[0], pos[2], 9, 6, e.get("yaw", 0), 'fill="#ff4fa0" fill-opacity="0.7"'))
    # land borders
    for z in ZONES:
        for r in layout["zones"][z]["rects"]:
            o.append(f'<rect x="{r[0]}" y="{r[2]}" width="{r[1] - r[0]}" height="{r[3] - r[2]}" fill="none" '
                     f'stroke="#191326" stroke-width="0.9" stroke-dasharray="3 2" stroke-opacity="0.7"/>')
    b = layout["bounds"]
    o.append(f'<rect x="{b[0]}" y="{b[2]}" width="{b[1] - b[0]}" height="{b[3] - b[2]}" fill="none" stroke="#e6b455" stroke-width="1.6"/>')
    # portals
    for p in layout["portals"]:
        o.append(f'<circle cx="{p["pos"][0]}" cy="{p["pos"][2]}" r="{p["width"] / 2}" fill="#fff" fill-opacity="0.9" '
                 f'stroke="#e6b455" stroke-width="0.6"/>')
    sp = layout["spawn"]["pos"]
    o.append(f'<path d="M{sp[0] - 4} {sp[2] + 9} L{sp[0]} {sp[2] + 3} L{sp[0] + 4} {sp[2] + 9}Z" fill="#e6b455"/>')

    def label(x, z, text, size=2.0, fill="#fff", anchor="middle", weight="bold"):
        s = size * fs if area == "park" else size * 0.55
        o.append(f'<text x="{x:.1f}" y="{z:.1f}" font-size="{s:.2f}" fill="{fill}" text-anchor="{anchor}" '
                 f'font-weight="{weight}" stroke="#191326" stroke-width="{s * 0.22:.2f}" paint-order="stroke">{esc(text)}</text>')

    if annotated:
        sym = {"RIDE": "#e6b455", "GAME": "#7ee08a", "SHOP": "#8fc4ff", "STALL": "#ffb37a", "MASCOT": "#ff4fa0",
               "DATE": "#d79bff", "SHOW": "#ff7a7a", "STAMP": "#ffffff", "PHOTO": "#b8fff4"}
        for z in zones:
            if area != "park" and z != area:
                continue
            for e in man[z]:
                k = e["kind"]
                if k not in sym:
                    continue
                x, zz = e["pos"][0], e["pos"][2]
                name = e["props"].get("name")
                if not name:
                    for group in ("rides", "games", "shows", "shops", "stalls"):
                        name = name or park.get(group, {}).get(e["id"], {}).get("name")
                name = name or e["id"]
                if k == "MASCOT":
                    name = "mascot: " + e["id"]
                if k == "DATE":
                    name = "nook: " + name + (f' ({e["props"].get("mascot")})' if e["props"].get("mascot") else "")
                if k in ("STAMP", "PHOTO") and area == "park":
                    continue
                r = 1.1 if area == "park" else 0.7
                o.append(f'<circle cx="{x}" cy="{zz}" r="{r}" fill="{sym[k]}" stroke="#191326" stroke-width="0.25"/>')
                label(x, zz - r - 0.5, f"{name}  +{e['pos'][1]:.0f}m" if area != "park" else name, 1.5, sym[k])
        for p in layout["portals"]:
            label(p["pos"][0], p["pos"][2] + 0.6, p["id"].replace("_", " "), 1.4, "#191326", weight="normal")
        if area != "park":
            for e in man[area]:
                if e["kind"] == "BUILDING":
                    label(e["pos"][0], e["pos"][2], e["id"], 0.9, "#f4e6c8", weight="normal")
    for z in ZONES:
        if area != "park" and z != area:
            continue
        rs = layout["zones"][z]["rects"]
        big = max(rs, key=lambda r: (r[1] - r[0]) * (r[3] - r[2]))
        label((big[0] + big[1]) / 2, big[2] + 7 if area == "park" else z0 + 5.5, NAMES[z], 3.4, "#ffe9bd")
    # scale bar and north
    bx, bz = x0 + 4, z1 - 3
    o.append(f'<rect x="{bx}" y="{bz - 1}" width="20" height="0.8" fill="#fff"/>')
    label(bx + 10, bz - 1.8, "20 m", 1.6)
    label(x1 - 5, z0 + 5, "N ↑", 2.2)
    o.append("</svg>")
    name = f"{area}_{'annotated' if annotated else 'clean'}"
    svg = os.path.join(OUT, name + ".svg")
    open(svg, "w").write("\n".join(o))
    png = os.path.join(OUT, name + ".png")
    px = 2048 if area == "park" else 1792
    subprocess.run(["rsvg-convert", "-w", str(px), svg, "-o", png], check=True)
    return png


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for a in ["park"] + ZONES:
        for ann in (False, True):
            print(draw(a, ann))
