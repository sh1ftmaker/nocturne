#!/usr/bin/env python3
"""Generates an MJCF character with the joint layout of MimicKit's stock humanoid (15 bodies, 28 DoF, same
body and joint names and order) but other proportions, and a meta file for retargeting and training.

    python scripts/make_char.py mascot    -> assets/mascot/mascot.xml, assets/mascot/mascot_meta.yaml
    python scripts/make_char.py guest178  -> assets/guest178/guest178.xml (stock humanoid scaled to 1.78 m)
    python scripts/make_char.py stock     -> assets/stock/stock.xml (regenerates the stock numbers, as a check)

Proportions of the mascot come from logs/mascot_measure.json (scripts/measure_mascot.py on
web/assets/glb/mascot_*.glb): the rigs are 2.15 units tall and are shown at 2.45 m, so x1.14. Median of the
five biped mascots (roxy, knight, pirate, witch, princess), rounded:
    ankle 0.16, knee 0.63, hip 1.14, neck 1.75, head top 2.45, shoulder half-width 0.20, hip half-width 0.14
Mass is set per body (soft plush: 110 kg in total, far below a human scaled to this size, about 175 kg).

PD gains: the stock gains are scaled per joint so that the natural frequency and the damping ratio of the
joint driving its outboard subtree stay what they are on the stock humanoid (k, d ~ subtree inertia about the
joint); leg and abdomen joints get at least the scale of (total mass x leg length), since in stance they
carry the body. Torque limits and armatures use the same scale.
"""
import os
import sys
import xml.etree.ElementTree as ET

import numpy as np
import yaml

PHYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STOCK = dict(
    pelvis_r=0.09, pelvis_z=0.07, waist_r=0.07, waist_z=0.205,
    torso_z=0.236151, torso_r=0.11, torso_geom_z=0.12,
    clav=(-0.0060125, 0.0457775, 0.2287955, -0.016835, 0.128177, 0.2376182), clav_r=0.045,
    neck_z=0.223894, head_z=0.175, head_r=0.095,
    shoulder=(-0.02405, 0.18311, 0.24350), uarm_len=0.274788, uarm_r=0.045, uarm_geom=(0.03, 0.23),
    larm_len=0.258947, larm_r=0.04, larm_geom=(0.035, 0.1875), hand_r=0.04,
    hip_y=0.084887, thigh_len=0.421546, thigh_r=0.055, thigh_geom=(0.04, 0.36),
    shin_len=0.409870, shin_r=0.05, shin_geom=(0.03, 0.355),
    foot_pos=(0.045, 0.0, -0.0225), foot_size=(0.0885, 0.045, 0.0275),
    # kg per body, None keeps the stock densities
    mass=None,
    dens=dict(pelvis=2226, torso=1623, head=1081, upper_arm=982, lower_arm=1056, hand=1865, thigh=1269,
              shin=1014, foot=1141),
)

MASCOT = dict(
    pelvis_r=0.17, pelvis_z=0.10, waist_r=0.15, waist_z=0.27,
    torso_z=0.30, torso_r=0.21, torso_geom_z=0.14,
    clav=(-0.008, 0.06, 0.27, -0.02, 0.15, 0.28), clav_r=0.07,
    neck_z=0.31, head_z=0.40, head_r=0.30,
    shoulder=(-0.03, 0.21, 0.27), uarm_len=0.33, uarm_r=0.075, uarm_geom=(0.04, 0.27),
    larm_len=0.30, larm_r=0.068, larm_geom=(0.04, 0.20), hand_r=0.095,
    hip_y=0.14, thigh_len=0.51, thigh_r=0.11, thigh_geom=(0.05, 0.43),
    shin_len=0.47, shin_r=0.09, shin_geom=(0.04, 0.40),
    foot_pos=(0.07, 0.0, -0.09), foot_size=(0.18, 0.085, 0.07),
    mass=dict(pelvis=22.0, torso=28.0, head=9.0, upper_arm=3.2, lower_arm=2.0, hand=1.0, thigh=11.5,
              shin=5.5, foot=2.3),
)

def scaled(p, k):
    # the stock humanoid scaled uniformly by k (densities kept, so the mass goes with k^3)
    q = {}
    for key, v in p.items():
        if key in ("mass", "dens"):
            q[key] = v
        elif isinstance(v, tuple):
            q[key] = tuple(x * k for x in v)
        else:
            q[key] = v * k
    return q


# a guest: 1.78 m (the stock humanoid is 1.61 m)
GUEST178 = scaled(STOCK, 1.78 / 1.611)

# joint: (stiffness, damping, torque limit, armature), the stock values
GAINS = dict(abdomen=(1000, 100, 200, 0.02), neck=(100, 10, 50, 0.01), shoulder=(400, 40, 100, 0.02),
             elbow=(300, 30, 70, 0.01), hip=(500, 50, 200, 0.02), knee=(500, 50, 150, 0.02),
             ankle=(400, 40, 90, 0.01))
STANCE_JOINTS = ("abdomen", "hip", "knee", "ankle")


def vol_sphere(r):
    return 4.0 / 3.0 * np.pi * r ** 3


def vol_capsule(r, l):
    return np.pi * r * r * l + vol_sphere(r)


def body_geoms(p):
    # body -> list of (kind, center in the body frame, r, length, box half sizes)
    clav = np.array(p["clav"])
    clav_len = float(np.linalg.norm(clav[3:] - clav[:3]))
    clav_mid = 0.5 * (clav[3:] + clav[:3])

    def cap(a, b, r, axis):
        c = np.zeros(3)
        c[axis] = 0.5 * (a + b)
        return ("capsule", c, r, abs(b - a), None)
    return {
        "pelvis": [("sphere", np.array([0, 0, p["pelvis_z"]]), p["pelvis_r"], 0, None),
                   ("sphere", np.array([0, 0, p["waist_z"]]), p["waist_r"], 0, None)],
        "torso": [("sphere", np.array([0, 0, p["torso_geom_z"]]), p["torso_r"], 0, None),
                  ("capsule", clav_mid, p["clav_r"], clav_len, None),
                  ("capsule", clav_mid * np.array([1, -1, 1]), p["clav_r"], clav_len, None)],
        "head": [("sphere", np.array([0, 0, p["head_z"]]), p["head_r"], 0, None)],
        "upper_arm": [cap(p["uarm_geom"][0], p["uarm_geom"][1], p["uarm_r"], 1)],
        "lower_arm": [cap(p["larm_geom"][0], p["larm_geom"][1], p["larm_r"], 1)],
        "hand": [("sphere", np.zeros(3), p["hand_r"], 0, None)],
        "thigh": [cap(-p["thigh_geom"][0], -p["thigh_geom"][1], p["thigh_r"], 2)],
        "shin": [cap(-p["shin_geom"][0], -p["shin_geom"][1], p["shin_r"], 2)],
        "foot": [("box", np.array(p["foot_pos"]), 0, 0, np.array(p["foot_size"]))],
    }


def geom_vol(g):
    kind, c, r, l, box = g
    if kind == "sphere":
        return vol_sphere(r)
    if kind == "capsule":
        return vol_capsule(r, l)
    return 8.0 * float(np.prod(box))


def densities(p):
    geoms = body_geoms(p)
    if p["mass"] is None:
        dens = dict(p["dens"])
    else:
        dens = {b: p["mass"][b] / sum(geom_vol(g) for g in geoms[b]) for b in geoms}
    mass = {b: dens[b] * sum(geom_vol(g) for g in geoms[b]) for b in geoms}
    return dens, mass


def body_inertia(p, b, dens):
    # mass, center of mass and a scalar inertia about the center of mass (the mean of the principal
    # inertias of each geom, good enough for scaling gains)
    ms, cs, Is = [], [], []
    for g in body_geoms(p)[b]:
        kind, c, r, l, box = g
        m = dens[b] * geom_vol(g)
        if kind == "sphere":
            I = 0.4 * m * r * r
        elif kind == "capsule":
            I = m * (0.25 * r * r + (l + r) ** 2 / 12.0) * 2.0 / 3.0 + 0.5 * m * r * r / 3.0
        else:
            I = m * float(np.sum(box ** 2)) * 2.0 / 9.0
        ms.append(m)
        cs.append(c)
        Is.append(I)
    m = sum(ms)
    com = sum(mi * ci for mi, ci in zip(ms, cs)) / m
    I = sum(Ii + mi * float(np.sum((ci - com) ** 2)) for Ii, mi, ci in zip(Is, ms, cs))
    return m, com, I


def subtree_inertia(p, dens):
    # inertia of the outboard subtree about each joint group, in the rest pose (arms out to the side)
    def chain(parts):
        # parts: list of (body, offset of the body frame from the joint)
        I = 0.0
        for b, off in parts:
            m, com, Ib = body_inertia(p, b, dens)
            I += Ib + m * float(np.sum((np.array(off) + com) ** 2))
        return I
    arm = [("upper_arm", (0, 0, 0)), ("lower_arm", (0, p["uarm_len"], 0)),
           ("hand", (0, p["uarm_len"] + p["larm_len"], 0))]
    upper = [("torso", (0, 0, 0)), ("head", (0, 0, p["neck_z"]))] + \
        2 * [(b, np.array(o) + np.array(p["shoulder"])) for b, o in arm]
    return {
        "neck": chain([("head", (0, 0, 0))]),
        "shoulder": chain(arm),
        "elbow": chain([("lower_arm", (0, 0, 0)), ("hand", (0, p["larm_len"], 0))]),
        "abdomen": chain(upper),
        "hip": chain([("thigh", (0, 0, 0)), ("shin", (0, 0, -p["thigh_len"])),
                      ("foot", (0, 0, -p["thigh_len"] - p["shin_len"]))]),
        "knee": chain([("shin", (0, 0, 0)), ("foot", (0, 0, -p["shin_len"]))]),
        "ankle": chain([("foot", (0, 0, 0))]),
    }


def collision_spheres(p):
    out = {}
    for b, geoms in body_geoms(p).items():
        sph = []
        for kind, c, r, l, box in geoms:
            if kind == "sphere":
                sph.append([float(c[0]), float(c[1]), float(c[2]), float(r)])
            elif kind == "capsule":
                axis = 1 if b in ("upper_arm", "lower_arm", "torso") else 2
                for sgn in (-0.5, 0.5):
                    e = np.array(c, dtype=float)
                    e[axis] += sgn * l
                    sph.append([float(e[0]), float(e[1]), float(e[2]), float(r)])
            else:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for sz in (-1, 1):
                            e = c + box * np.array([sx, sy, sz])
                            sph.append([float(e[0]), float(e[1]), float(e[2]), 0.0])
        out[b] = [[round(v, 5) for v in s4] for s4 in sph]
    return out


def f(x):
    return "{:.6g}".format(float(x))


def joint(name, axis, rng, g):
    k, d, lim, arm = g
    return ('<joint name="{}" type="hinge" axis="{}" range="{}" actuatorfrcrange="-{} {}" stiffness="{}" '
            'damping="{}" armature="{}"/>').format(name, axis, rng, f(lim), f(lim), f(k), f(d), f(arm))


def build_xml(name, p, gains, dens):
    c = p["clav"]
    sh = p["shoulder"]
    fp = p["foot_pos"]
    fs = p["foot_size"]
    L = []
    A = L.append
    A('<mujoco model="{}">'.format(name))
    A('  <compiler angle="radian"/>')
    A('  <default>')
    A('    <motor ctrlrange="-1 1" ctrllimited="true"/>')
    A('    <default class="body">')
    A('      <geom condim="1" friction="1.0 0.05 0.05" solimp=".9 .99 .003" solref=".015 1"/>')
    A('      <joint limited="true" solimplimit="0 .99 .01"/>')
    A('    </default>')
    A('  </default>')
    A('  <worldbody>')
    A('    <body name="pelvis" pos="0 0 0" childclass="body">')
    A('      <freejoint name="root"/>')
    A('      <geom name="pelvis" type="sphere" pos="0 0 {}" size="{}" density="{}"/>'.format(f(p["pelvis_z"]), f(p["pelvis_r"]), f(dens["pelvis"])))
    A('      <geom name="upper_waist" type="sphere" pos="0 0 {}" size="{}" density="{}"/>'.format(f(p["waist_z"]), f(p["waist_r"]), f(dens["pelvis"])))
    A('      <body name="torso" pos="0 0 {}">'.format(f(p["torso_z"])))
    A('        ' + joint("abdomen_x", "1 0 0", "-1.0472 1.0472", gains["abdomen"]))
    A('        ' + joint("abdomen_y", "0 1 0", "-1.0472 1.5708", gains["abdomen"]))
    A('        ' + joint("abdomen_z", "0 0 1", "-1.2217 1.2217", gains["abdomen"]))
    A('        <geom name="torso" type="sphere" pos="0 0 {}" size="{}" density="{}"/>'.format(f(p["torso_geom_z"]), f(p["torso_r"]), f(dens["torso"])))
    A('        <geom name="right_clavicle" type="capsule" fromto="{} {} {} {} {} {}" size="{}" density="{}"/>'.format(
        f(c[0]), f(-c[1]), f(c[2]), f(c[3]), f(-c[4]), f(c[5]), f(p["clav_r"]), f(dens["torso"])))
    A('        <geom name="left_clavicle" type="capsule" fromto="{} {} {} {} {} {}" size="{}" density="{}"/>'.format(
        f(c[0]), f(c[1]), f(c[2]), f(c[3]), f(c[4]), f(c[5]), f(p["clav_r"]), f(dens["torso"])))
    A('        <body name="head" pos="0 0 {}">'.format(f(p["neck_z"])))
    A('          ' + joint("neck_x", "1 0 0", "-0.8727 0.8727", gains["neck"]))
    A('          ' + joint("neck_y", "0 1 0", "-0.6981 1.0472", gains["neck"]))
    A('          ' + joint("neck_z", "0 0 1", "-0.7854 0.7854", gains["neck"]))
    A('          <geom name="head" type="sphere" pos="0 0 {}" size="{}" density="{}"/>'.format(f(p["head_z"]), f(p["head_r"]), f(dens["head"])))
    A('        </body>')
    for side, s in (("right", -1.0), ("left", 1.0)):
        if side == "right":
            rx, rz, re = "-1.9199 2.4435", "-1.0472 2.7925", "0 2.7925"
        else:
            rx, rz, re = "-2.4435 1.9199", "-2.7925 1.0472", "-2.7925 0"
        A('        <body name="{}_upper_arm" pos="{} {} {}">'.format(side, f(sh[0]), f(s * sh[1]), f(sh[2])))
        A('          ' + joint(side + "_shoulder_x", "1 0 0", rx, gains["shoulder"]))
        A('          ' + joint(side + "_shoulder_y", "0 1 0", "-1.5708 1.5708", gains["shoulder"]))
        A('          ' + joint(side + "_shoulder_z", "0 0 1", rz, gains["shoulder"]))
        A('          <geom name="{}_upper_arm" type="capsule" fromto="0 {} 0 0 {} 0" size="{}" density="{}"/>'.format(
            side, f(s * p["uarm_geom"][0]), f(s * p["uarm_geom"][1]), f(p["uarm_r"]), f(dens["upper_arm"])))
        A('          <body name="{}_lower_arm" pos="0 {} 0">'.format(side, f(s * p["uarm_len"])))
        A('            ' + joint(side + "_elbow", "0 0 1", re, gains["elbow"]))
        A('            <geom name="{}_lower_arm" type="capsule" fromto="0 {} 0 0 {} 0" size="{}" density="{}"/>'.format(
            side, f(s * p["larm_geom"][0]), f(s * p["larm_geom"][1]), f(p["larm_r"]), f(dens["lower_arm"])))
        A('            <body name="{}_hand" pos="0 {} 0">'.format(side, f(s * p["larm_len"])))
        A('              <geom name="{}_hand" type="sphere" size="{}" density="{}"/>'.format(side, f(p["hand_r"]), f(dens["hand"])))
        A('            </body>')
        A('          </body>')
        A('        </body>')
    A('      </body>')
    for side, s in (("right", -1.0), ("left", 1.0)):
        rx = "-1.0472 0.5236" if side == "right" else "-0.5236 1.0472"
        A('      <body name="{}_thigh" pos="0 {} 0">'.format(side, f(s * p["hip_y"])))
        A('        ' + joint(side + "_hip_x", "1 0 0", rx, gains["hip"]))
        A('        ' + joint(side + "_hip_y", "0 1 0", "-2.4435 1.0472", gains["hip"]))
        A('        ' + joint(side + "_hip_z", "0 0 1", "-1.0472 1.0472", gains["hip"]))
        A('        <geom name="{}_thigh" type="capsule" fromto="0 0 {} 0 0 {}" size="{}" density="{}"/>'.format(
            side, f(-p["thigh_geom"][0]), f(-p["thigh_geom"][1]), f(p["thigh_r"]), f(dens["thigh"])))
        A('        <body name="{}_shin" pos="0 0 {}">'.format(side, f(-p["thigh_len"])))
        A('          ' + joint(side + "_knee", "0 1 0", "0 2.7925", gains["knee"]))
        A('          <geom name="{}_shin" type="capsule" fromto="0 0 {} 0 0 {}" size="{}" density="{}"/>'.format(
            side, f(-p["shin_geom"][0]), f(-p["shin_geom"][1]), f(p["shin_r"]), f(dens["shin"])))
        A('          <body name="{}_foot" pos="0 0 {}">'.format(side, f(-p["shin_len"])))
        A('            ' + joint(side + "_ankle_x", "1 0 0", "-0.5236 0.5236", gains["ankle"]))
        A('            ' + joint(side + "_ankle_y", "0 1 0", "-0.9599 0.9599", gains["ankle"]))
        A('            ' + joint(side + "_ankle_z", "0 0 1", "-0.6981 0.6981", gains["ankle"]))
        A('            <geom name="{}_foot" type="box" pos="{} {} {}" size="{} {} {}" density="{}"/>'.format(
            side, f(fp[0]), f(fp[1]), f(fp[2]), f(fs[0]), f(fs[1]), f(fs[2]), f(dens["foot"])))
        A('          </body>')
        A('        </body>')
        A('      </body>')
    A('    </body>')
    A('  </worldbody>')
    A('  <actuator>')
    order = [("abdomen", ["abdomen_x", "abdomen_y", "abdomen_z"]), ("neck", ["neck_x", "neck_y", "neck_z"])]
    for side in ("right", "left"):
        order += [("shoulder", [side + "_shoulder_x", side + "_shoulder_y", side + "_shoulder_z"]),
                  ("elbow", [side + "_elbow"])]
    for side in ("right", "left"):
        order += [("hip", [side + "_hip_x", side + "_hip_z", side + "_hip_y"]), ("knee", [side + "_knee"]),
                  ("ankle", [side + "_ankle_x", side + "_ankle_y", side + "_ankle_z"])]
    for g, names in order:
        for n in names:
            A("    <motor name='{}' gear='{}' joint='{}'/>".format(n, f(gains[g][2]), n))
    A('  </actuator>')
    A('</mujoco>')
    return "\n".join(L) + "\n"


def dims(p):
    sole = -p["foot_pos"][2] + p["foot_size"][2]
    leg = p["thigh_len"] + p["shin_len"]
    root_h = leg + sole
    height = root_h + p["torso_z"] + p["neck_z"] + p["head_z"] + p["head_r"]
    return dict(sole=sole, leg=leg, root_h=root_h, height=height)


def main():
    name = sys.argv[1]
    p = {"mascot": MASCOT, "stock": STOCK, "guest178": GUEST178}[name]
    dens, mass = densities(p)
    sdens, smass = densities(STOCK)
    total = mass["pelvis"] + mass["torso"] + mass["head"] + 2 * sum(mass[b] for b in ("upper_arm", "lower_arm", "hand", "thigh", "shin", "foot"))
    stotal = smass["pelvis"] + smass["torso"] + smass["head"] + 2 * sum(smass[b] for b in ("upper_arm", "lower_arm", "hand", "thigh", "shin", "foot"))
    d, sd = dims(p), dims(STOCK)

    I = subtree_inertia(p, dens)
    Is = subtree_inertia(STOCK, sdens)
    stance_scale = (total * d["leg"]) / (stotal * sd["leg"])
    gains = {}
    scales = {}
    for g, (k, dmp, lim, arm) in GAINS.items():
        s = I[g] / Is[g]
        if g in STANCE_JOINTS:
            s = max(s, stance_scale)
        if g == "ankle":
            # the big shoe has a large inertia about the ankle, but a drive that stiff is not needed
            s = min(s, 1.3 * stance_scale)
        scales[g] = s
        gains[g] = (round(k * s, 1), round(dmp * s, 2), round(lim * s, 1), round(arm * s, 4))

    out_dir = os.path.join(PHYS, "assets", name)
    os.makedirs(out_dir, exist_ok=True)
    xml = build_xml(name, p, gains, dens)
    ET.fromstring(xml)
    with open(os.path.join(out_dir, name + ".xml"), "w") as fh:
        fh.write(xml)

    scale = d["leg"] / sd["leg"]
    init_pose = [0, 0, round(d["root_h"] + 0.002, 4), 0, 0, 0] + [0.0] * 28
    init_pose[6 + 6] = 1.5708      # right_shoulder_x: arms down
    init_pose[6 + 10] = -1.5708    # left_shoulder_x
    meta = {
        "name": name,
        "height": round(d["height"], 3),
        "root_height": round(d["root_h"], 4),
        "sole": round(d["sole"], 4),
        "leg_length": round(d["leg"], 4),
        "total_mass": round(total, 2),
        "mass": {b: round(m, 3) for b, m in mass.items()},
        "scale": round(scale, 4),                    # leg length ratio to the stock humanoid: root translation
        "time_scale": round(float(np.sqrt(scale)), 4),  # Froude: clips are slowed down by this factor
        "stock_sole": round(sd["sole"], 4),
        "contact_height": round(d["sole"] + (0.0646 - sd["sole"]) * scale, 4),
        "init_pose": init_pose,
        "gain_scale": {g: round(s, 3) for g, s in scales.items()},
        "gains_k_d_limit_armature": {g: list(v) for g, v in gains.items()},
        # spheres [x, y, z, r] in the frame of each body (right side; mirror y for the left) that bound its
        # geoms from below, for the ground clearance fix when retargeting
        "spheres": collision_spheres(p),
        "stock_spheres": collision_spheres(STOCK),
        "head_center_offset": {"mascot": p["head_z"], "stock": STOCK["head_z"]},
        "fall_init_motions": ["humanoid_getup_facedown.pkl", "humanoid_getup_faceup.pkl"],
    }
    with open(os.path.join(out_dir, name + "_meta.yaml"), "w") as fh:
        yaml.safe_dump(meta, fh, sort_keys=False, default_flow_style=None, width=200)
    print("{}: height {:.3f} m, root {:.3f} m, mass {:.1f} kg (stock {:.1f} kg, {:.3f} m), leg scale {:.3f}".format(
        name, d["height"], d["root_h"], total, stotal, sd["height"], scale))
    print("gain scales:", {g: round(s, 2) for g, s in scales.items()})
    print("masses:", {b: round(m, 2) for b, m in mass.items()})


if __name__ == "__main__":
    main()
