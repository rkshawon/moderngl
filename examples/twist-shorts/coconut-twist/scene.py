"""Coconut Twist — Tropical beach tutorial + giant falling anvil twist (9.65 s, 9:16)."""

import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

import numpy as np

SHARED = Path(__file__).resolve().parent.parent / "_shared"
if str(SHARED) not in sys.path:
    sys.path.insert(0, str(SHARED))

from engine.camera import Shot
from engine.core import V, align, ease, lerp, rot, tilt, unit
from engine.scene import Scene
from rig import (
    M_BARK, M_GOLD, M_GRASS, M_GROUND, M_METAL, M_WOOD,
    SERIES_LOOK,
    build_camper, build_grass_tuft, build_ground_grid, build_knife,
    build_rock, flat_tris, head_center, make_shader, ring, rounded_box,
    smooth_ball, smooth_loft, smooth_tube,
)

# Story-specific materials (121+)
M_SAND = 121
M_OCEAN = 122
M_FOAM = 123
M_PALM_TRUNK = 124
M_PALM_LEAF = 125
M_COCO_SHELL = 126
M_COCO_WHITE = 127
M_ANVIL = 128

EXTRA_CASES = """
    else if (k == 121) {
        // Warm golden tropical beach sand with subtle wind ripples
        float rip = sin(p.z * 9.0 + sin(p.x * 0.6) * 2.0) * 0.025;
        float wet = 1.0 - smoothstep(-9.0, -5.0, p.z);
        vec3 drySand = mix(vec3(0.76, 0.64, 0.44), vec3(0.88, 0.76, 0.54), sat(a * 0.6 + grit * 0.25)) + rip;
        base = mix(drySand, drySand * vec3(0.66, 0.62, 0.58), wet);
        rough = mix(0.88, 0.36, wet);
        specAmt = mix(0.05, 0.40, wet);
    } else if (k == 122) {
        // Sparkling turquoise tropical ocean
        float wave = sin(p.z * 1.4 + tm * 2.4 + p.x * 0.3) * 0.04;
        base = mix(vec3(0.04, 0.40, 0.52), vec3(0.10, 0.64, 0.68), sat(wave * 5.0 + 0.5));
        rough = 0.14;
        specAmt = 1.45;
        reflAmt = 0.55 * fres;
    } else if (k == 123) {
        // Crisp white ocean foam / coconut milk splash
        base = vec3(0.95, 0.96, 0.94);
        rough = 0.42;
        specAmt = 0.55;
    } else if (k == 124) {
        // Ringed tropical palm trunk
        float seg = 1.0 - smoothstep(0.0, 0.16, abs(fract(p.y * 2.4) - 0.5));
        base = mix(vec3(0.36, 0.26, 0.16), vec3(0.50, 0.38, 0.24), sat(a * 0.6 + seg * 0.4));
        rough = 0.86;
        specAmt = 0.06;
    } else if (k == 125) {
        // Lush sunlit palm frond green
        base = mix(vec3(0.12, 0.36, 0.10), vec3(0.30, 0.56, 0.16), sat(a * 0.65 + n.y * 0.45));
        rough = 0.62;
        specAmt = 0.22;
    } else if (k == 126) {
        // Fibrous brown coconut husk
        float fiber = sin(p.x * 65.0 + p.y * 18.0) * 0.045;
        base = mix(vec3(0.24, 0.135, 0.068), vec3(0.42, 0.25, 0.12), sat(a * 0.7 + grit * 0.3)) + fiber;
        rough = 0.90;
        specAmt = 0.06;
    } else if (k == 127) {
        // Bright creamy white coconut meat interior
        base = vec3(0.96, 0.94, 0.88);
        rough = 0.55;
        specAmt = 0.24;
    } else if (k == 128) {
        // Heavy dark forged cast-iron anvil
        base = vec3(0.15, 0.16, 0.185) * (0.92 + 0.14 * grit);
        rough = 0.34;
        specAmt = 1.25;
        reflAmt = 0.38 * fres;
    }
"""

SHADER = make_shader(
    extra_cases=EXTRA_CASES,
    sun_col="vec3(1.38, 1.18, 0.90)",
    sky_fill="vec3(0.48, 0.68, 0.88)",
    ground_bounce="vec3(0.42, 0.35, 0.24)",
)

STUMP_C = V(0.0, 0.0, 1.15)
COCO_C = V(0.0, 0.94, 1.15)


def _beach_h(x, z):
    if z > -6.0:
        return 0.06 * sin(x * 0.25) + 0.04 * cos(z * 0.3)
    return max(-1.2, (z + 6.0) * 0.075)


def _build_palm_tree(m, base, height=8.5, lean_vec=(1.2, 0.0, -0.4), seed=0):
    rng = np.random.default_rng(seed)
    o = np.asarray(base, float)
    lv = np.asarray(lean_vec, float)
    rings = []
    segs = 11
    for i in range(segs):
        f = i / (segs - 1)
        curve = f * f
        c = o + lv * curve + V(0, f * height, 0)
        r = 0.32 * (1.0 - 0.45 * f) + (0.04 if i == 0 else 0.0)
        rings.append(ring(c, r, r, sides=20))
    smooth_loft(m, rings, M_PALM_TRUNK, cap_start=True, cap_end=True)
    top = o + lv + V(0, height, 0)
    # 3 hanging green/brown coconuts under crown
    for ci in range(3):
        ca = ci * 2.1 + seed
        smooth_ball(m, top + V(cos(ca) * 0.34, -0.26, sin(ca) * 0.34), (0.18, 0.21, 0.18), M_COCO_SHELL, sides=16, stacks=9)
    # 9 arched multi-segment palm fronds
    for fi in range(9):
        ang = (fi / 9.0) * 2 * pi + rng.uniform(-0.18, 0.18)
        dir_h = V(cos(ang), 0.0, sin(ang))
        side = V(-sin(ang), 0.0, cos(ang))
        flen = rng.uniform(3.2, 4.4)
        droop = rng.uniform(1.6, 2.5)
        n_seg = 5
        for si in range(n_seg):
            f0, f1 = si / n_seg, (si + 1) / n_seg
            p0 = top + dir_h * (f0 * flen) + V(0, 0.9 * sin(f0 * pi * 0.72) - f0 * f0 * droop, 0)
            p1 = top + dir_h * (f1 * flen) + V(0, 0.9 * sin(f1 * pi * 0.72) - f1 * f1 * droop, 0)
            w0 = 0.56 * sin(max(0.15, f0) * pi)
            w1 = 0.56 * sin(min(0.95, f1) * pi)
            v0, v1 = p0 - side * w0, p0 + side * w0
            v2, v3 = p1 - side * w1, p1 + side * w1
            flat_tris(m, [v0, v1, v2, v3], [(0, 1, 2), (1, 3, 2), (0, 2, 1), (1, 2, 3)], M_PALM_LEAF, c=float(fi % 4))


def _build_environment(m):
    build_ground_grid(m, _beach_h, xs=np.linspace(-58, 58, 73), zs=np.linspace(-46, 20, 61), mat=M_SAND)

    # Sparkling turquoise ocean slab behind shoreline
    ox = np.linspace(-64, 64, 24)
    oz = np.linspace(-68, -7.8, 18)
    ogrid = np.empty((len(oz), len(ox), 3))
    for iz, z in enumerate(oz):
        for ix, x in enumerate(ox):
            ogrid[iz, ix] = (x, -0.32 + 0.08 * sin(x * 0.25 + z * 0.4), z)
    otris = []
    W = len(ox)
    for iz in range(len(oz) - 1):
        for ix in range(W - 1):
            a = iz * W + ix
            otris.extend([(a, a + W, a + 1), (a + 1, a + W, a + W + 1)])
    flat_tris(m, ogrid.reshape(-1, 3), otris, M_OCEAN)
    # White shoreline surf foam line
    smooth_tube(m, V(-48, -0.22, -8.2), V(48, -0.22, -7.4), 0.36, 0.36, M_FOAM, sides=16)

    # Distant volcanic island silhouette behind sea
    smooth_ball(m, V(-18, -1.5, -52), (18, 9.5, 11), M_PALM_LEAF, sides=24, stacks=10)
    smooth_ball(m, V(16, -2.0, -56), (16, 7.5, 10), M_PALM_LEAF, sides=24, stacks=10)

    # Sunlit tropical driftwood/palm chopping block stump
    smooth_tube(m, STUMP_C, STUMP_C + V(0, 0.68, 0), 0.48, 0.44, M_PALM_TRUNK, sides=24)
    smooth_tube(m, STUMP_C + V(0, 0.68, 0), STUMP_C + V(0, 0.72, 0), 0.43, 0.43, M_WOOD, sides=24)

    # Framing tropical palms & coastal boulders
    palms = [
        (V(-5.8, -0.1, -3.5), 9.2, (2.2, 0.0, 0.8), 11),
        (V(-9.4, -0.15, -5.8), 10.6, (1.8, 0.0, -0.6), 12),
        (V(5.8, -0.1, -4.4), 8.8, (-2.0, 0.0, 0.5), 13),
        (V(10.5, -0.2, -6.2), 11.2, (-2.4, 0.0, -0.8), 14),
        (V(-2.2, -0.2, -6.8), 9.8, (-1.2, 0.0, 0.4), 15),
    ]
    for pos, h, lv, sd in palms:
        _build_palm_tree(m, pos, h, lv, seed=sd)

    for i, (bx, bz, br) in enumerate([
        (-3.6, -1.8, (0.85, 0.45, 0.68)),
        (-4.5, -1.0, (0.48, 0.28, 0.42)),
        (3.8, -2.5, (0.95, 0.52, 0.76)),
        (2.8, -4.2, (0.55, 0.32, 0.48)),
        (-1.6, 2.2, (0.34, 0.20, 0.30)),
    ]):
        build_rock(m, V(bx, _beach_h(bx, bz) + 0.08, bz), br, seed=50 + i)

    rng = np.random.default_rng(19)
    for i in range(18):
        ang = rng.uniform(0, 2 * pi)
        dist = rng.uniform(2.6, 8.2)
        gx, gz = cos(ang) * dist, sin(ang) * dist
        if gz < -5.8:
            continue
        build_grass_tuft(m, V(gx, _beach_h(gx, gz), gz), h=rng.uniform(0.32, 0.62), seed=90 + i)


def _build_coconut(m, pos, score_prog=0.0, twist_a=0.0, smashed=0.0, t=0.0):
    """High-poly fibrous brown coconut (28×16) with 3 eyes, score groove, and smashed white halves + splash!"""
    o = np.asarray(pos, float)
    if smashed < 0.04:
        # Intact coconut (two hemispheres rotating slightly on twist attempt)
        smooth_ball(m, o, (0.24, 0.22, 0.24), M_COCO_SHELL, sides=28, stacks=16, R=rot(twist_a * 0.45))
        # Subtle score groove band around middle
        if score_prog > 0.05:
            smooth_loft(m, [ring(o + V(0, -0.015, 0), 0.243, 0.243, 28), ring(o + V(0, 0.015, 0), 0.243, 0.243, 28)],
                        M_COCO_WHITE, cap_start=False, cap_end=False)
        # 3 classic dark coconut eyes
        for ea in (-0.32, 0.32, 0.0):
            ey = 0.09 if ea == 0.0 else 0.03
            smooth_ball(m, o + (V(ea * 0.26, ey, 0.215) @ rot(twist_a * 0.45).T), (0.028, 0.028, 0.018), M_BARK, sides=10, stacks=6)
    else:
        # Smashed apart flat into 2 flying open white-fleshed coconut halves + dramatic splash!
        sep = 0.45 + smashed * 1.45
        for side in (-1, 1):
            hc = o + V(side * sep, 0.06 + max(0.0, 0.55 * smashed * (1.0 - smashed)), 0.08 * side)
            Rh = rot(side * smashed * 1.2) @ tilt(side * 1.15)
            smooth_ball(m, hc, (0.23, 0.16, 0.23), M_COCO_SHELL, sides=24, stacks=12, R=Rh)
            smooth_ball(m, hc + (V(0, 0.05, 0) @ Rh.T), (0.20, 0.10, 0.20), M_COCO_WHITE, sides=22, stacks=10, R=Rh)
        # Radial white coconut-milk splash droplets
        rng = np.random.default_rng(int(t * 20) % 41 + 7)
        for i in range(36):
            ang = (i / 36.0) * 2 * pi + rng.uniform(-0.14, 0.14)
            sp = rng.uniform(0.65, 2.75) * min(1.0, smashed * 1.35)
            dy = max(0.0, (1.0 - smashed * 0.85) * rng.uniform(0.75, 2.55))
            dp = o + V(cos(ang) * sp, 0.14 + dy, sin(ang) * sp)
            r = rng.uniform(0.042, 0.082) * (1.0 - 0.30 * smashed)
            smooth_ball(m, dp, (r, r * 1.25, r), M_FOAM, sides=10, stacks=6)


def _build_giant_anvil(m, center):
    """Massive iconic forged cast-iron anvil with chamfered horn, waist, and heavy stepped foot."""
    o = np.asarray(center, float)
    # Stepped rectangular base + waist + wide top face
    rounded_box(m, o + V(0, 0.22, 0), (1.72, 0.44, 1.05), M_ANVIL, bevel=0.22)
    rounded_box(m, o + V(0, 0.56, 0), (1.36, 0.26, 0.84), M_ANVIL, bevel=0.24)
    rounded_box(m, o + V(0, 0.94, 0), (0.98, 0.56, 0.66), M_ANVIL, bevel=0.25)
    rounded_box(m, o + V(0, 1.40, 0), (1.92, 0.42, 0.96), M_ANVIL, bevel=0.20)
    # Tapered smooth classic anvil horn extending left (-X)
    R_horn = align(V(-1, 0, 0))
    smooth_loft(m, [
        ring(o + V(-0.92, 1.38, 0), 0.30, 0.34, 24, R_horn),
        ring(o + V(-1.42, 1.38, 0), 0.22, 0.25, 24, R_horn),
        ring(o + V(-1.95, 1.42, 0), 0.10, 0.11, 24, R_horn),
        ring(o + V(-2.22, 1.44, 0), 0.03, 0.03, 24, R_horn),
    ], M_ANVIL, cap_start=False, cap_end=True)
    # Small heel lip on right (+X)
    rounded_box(m, o + V(1.12, 1.40, 0), (0.48, 0.30, 0.86), M_ANVIL, bevel=0.22)


def world(m):
    _build_environment(m)


def animate(m, t):
    # Locked words.json timings:
    # 0.058-1.283: "Can't open a coconut?"
    # 1.723-2.648: "Score around the middle,"
    # 2.863-3.813: "tap along the seam,"
    # 3.863-5.638: "and twist both halves apart."
    # 5.918-6.693: "If that doesn't work,"
    # 6.893-8.187: "just drop a giant anvil." ("anvil": 7.818)
    # Delayed anvil reveal at 7.30s (0.52s before "anvil."!), SLAM at 7.82s -> 9.65s hard cut!

    yaw = 0.04
    feet_l = V(-0.48, 0.0, -0.35)
    feet_r = V(0.48, 0.0, -0.25)

    if t < 1.55:
        # Shot 1: Opening hook — coconut on chopping block, camper holding both sides trying to inspect/open it
        _build_coconut(m, COCO_C, score_prog=0.0, twist_a=0.12 * sin(t * 7.0))
        hip = V(0.0, 1.42, -0.05)
        lean = 0.42
        hand_neg = COCO_C + V(-0.26, 0.04, -0.04)
        hand_pos = COCO_C + V(0.26, 0.04, -0.04)
        build_camper(m, hip, yaw, lean, 0.34, 0.14 * sin(t * 5.5), feet_l, feet_r,
                     hand_neg, hand_pos, open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0.6, -0.2, 0.6), fwd_pos_x=V(-0.6, -0.2, 0.6))

    elif t < 7.30:
        # Shot 2: Score (1.6-2.75), Tap seam (2.75-3.90), Twist halves (3.90-5.75), Fail shrug (5.75-7.30)
        score_p = ease(1.70, 2.65, t)
        scoring = 1.55 <= t < 2.75
        tapping = 2.75 <= t < 3.90
        twisting = 3.90 <= t < 5.75
        shrug = ease(5.75, 6.18, t)
        twist_a = 0.48 * sin((t - 3.90) * 10.5) if twisting else 0.0

        _build_coconut(m, COCO_C, score_prog=score_p, twist_a=twist_a)

        hip = V(0.0, 1.40 + 0.14 * shrug, -0.05)
        lean = 0.44 - 0.22 * shrug
        head_pitch = 0.36 - 0.16 * shrug
        head_yaw = 0.22 * sin((t - 5.75) * 8.5) * shrug

        if scoring:
            sc = (t - 1.55) / 1.20
            hand_neg = COCO_C + V(-0.26, 0.02, -0.04)
            hand_pos = COCO_C + V(0.36 + 0.08 * sin(sc * pi * 4.0), 0.24 + 0.05 * cos(sc * pi * 4.0), 0.14)
            build_knife(m, hand_pos, V(-0.78, -0.36, -0.10))
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         hand_neg, hand_pos, open_neg_x=True, open_pos_x=False,
                         fwd_neg_x=V(0.6, -0.2, 0.6), fwd_pos_x=V(-0.78, -0.32, 0.18))
        elif tapping:
            tp = abs(sin((t - 2.75) * 14.0))
            hand_neg = COCO_C + V(-0.26, 0.02, -0.04)
            hand_pos = COCO_C + V(0.38, 0.18 + 0.22 * tp, 0.10)
            build_knife(m, hand_pos, V(-0.80, -0.30 - 0.22 * tp, -0.06))
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         hand_neg, hand_pos, open_neg_x=True, open_pos_x=False,
                         fwd_neg_x=V(0.6, -0.2, 0.6), fwd_pos_x=V(-0.82, -0.28, 0.18))
        else:
            t_neg = COCO_C + V(-0.26, 0.05 + 0.08 * sin(twist_a), -0.04)
            t_pos = COCO_C + V(0.26, 0.05 - 0.08 * sin(twist_a), -0.04)
            hand_neg = lerp(t_neg, V(-1.02, 2.02, 0.65), shrug)
            hand_pos = lerp(t_pos, V(1.02, 2.02, 0.65), shrug)
            build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                         hand_neg, hand_pos, open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=lerp(V(0.6, -0.2, 0.6), V(-0.78, 0.45, 0.42), shrug),
                         fwd_pos_x=lerp(V(-0.6, -0.2, 0.6), V(0.78, 0.45, 0.42), shrug))

    else:
        # Shot 3: GIANT ANVIL DROP (revealed at 7.30s — 0.52s before "anvil." at 7.82s!)
        fall_p = ease(7.30, 7.82, t)
        # Accelerating gravity curve!
        drop_y = lerp(6.8, 0.72, fall_p * fall_p)
        impact = ease(7.80, 9.15, t)
        smashed = ease(7.80, 8.95, t)

        _build_coconut(m, COCO_C, score_prog=1.0, smashed=smashed, t=t)
        _build_giant_anvil(m, V(0.0, drop_y, 1.15))

        # Sand dust shockwave ring on impact
        if 7.80 < t < 9.35:
            pts = [(cos(i * 0.9) * (0.65 + impact * 2.4), 0.25 + impact * 1.15, 1.15 + sin(i * 0.9) * (0.65 + impact * 2.4)) for i in range(9)]
            m.air.emit(np.asarray(pts), 0.35 + 0.55 * impact, 0.42 * (1.0 - 0.5 * impact), 3, 0.5)
            m.uniforms["flash"] = float(0.18 * max(0.0, 1.0 - (t - 7.80) * 3.0))
            m.uniforms["burst"] = tuple(float(v) for v in COCO_C)

        # Camper standing cleanly back-right covering ears & watching anvil smash!
        yaw3, lean3, hp3, hy3 = -0.60, -0.06, 0.06, -0.18
        hip = V(2.05, 1.94, -0.55)
        hc3, R_h3 = head_center(hip, yaw3, lean3, hp3, hy3)
        ear_neg = hc3 + (V(-0.36, -0.02, -0.02) @ R_h3.T)
        ear_pos = hc3 + (V(0.36, -0.02, -0.02) @ R_h3.T)
        build_camper(m, hip, yaw3, lean3, hp3, hy3, V(1.82, 0.0, -0.85), V(2.26, 0.0, -0.22),
                     ear_neg, ear_pos, open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0, 1, 0), fwd_pos_x=V(0, 1, 0))


shot1 = Shot("coco_hook", 0.0, [
    (0.0, (4.35, 2.75, 6.25), (-0.08, 1.48, 0.48), 50),
    (1.55, (3.95, 2.52, 5.65), (-0.05, 1.42, 0.62), 49),
], light="noon", shadow=((0.0, 1.2, 0.6), 14.0))

shot2 = Shot("coco_tutorial", 1.55, [
    (1.55, (4.20, 2.68, 5.95), (-0.04, 1.38, 0.65), 49),
    (3.90, (3.92, 2.52, 5.52), (-0.04, 1.32, 0.78), 48),
    (5.75, (4.00, 2.56, 5.65), (-0.04, 1.36, 0.74), 48),
    (7.30, (4.25, 2.70, 6.02), (-0.05, 1.46, 0.64), 50),
], light="noon", shadow=((0.0, 1.2, 0.8), 11.0))

shot3 = Shot("anvil_drop", 7.30, [
    (7.30, (8.65, 3.25, 7.65), (0.65, 2.45, 0.45), 56),
    (7.82, (8.55, 3.05, 7.45), (0.62, 1.75, 0.45), 56, 3.4),
    (8.15, (8.85, 3.22, 7.80), (0.68, 1.85, 0.48), 58, -2.6),
    (8.65, (8.70, 3.16, 7.60), (0.65, 1.82, 0.45), 57, 1.4),
    (9.65, (8.95, 3.28, 7.90), (0.66, 1.88, 0.48), 58),
], light="noon", shadow=((0.4, 1.8, 0.4), 17.0), rush=((7.76, 8.55),), fast=((8.55, 9.65),))

scene = Scene(
    length=9.65,
    fps=30,
    shots=[shot1, shot2, shot3],
    world=world,
    animate=animate,
    cast=(),
    look=SERIES_LOOK,
    shader=SHADER,
    music=0.52,
    cues=[
        (0.0, "wind"),
        (1.90, "click"),
        (2.35, "click"),
        (2.95, "click"),
        (3.25, "click"),
        (3.55, "click"),
        (5.95, "wind"),
        (7.30, "pass"),
        (7.82, "thump"),
        (7.82, "crack"),
        (7.86, "rumble"),
        (8.45, "rumble"),
    ],
)
