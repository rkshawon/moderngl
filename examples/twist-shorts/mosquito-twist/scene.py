"""Mosquito Twist — Dusk lakeside camp tutorial + giant UV mega bug zapper twist (10.00 s, 9:16)."""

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
    M_BARK, M_EMBER, M_GOLD, M_GRASS, M_GUN, M_HAZARD, M_METAL, M_PINE,
    M_PLUME_CORE, M_RED, M_ROCK, M_WOOD,
    SERIES_LOOK,
    build_camper, build_grass_tuft, build_ground_grid, build_lantern,
    build_mug, build_peak, build_pine_tree, build_rock, build_tent,
    head_center, make_shader, ring, rounded_box, smooth_ball, smooth_loft,
    smooth_tube,
)

# Story-specific materials (121+)
M_LAKE = 121
M_ZAP_UV = 122
M_ARC = 123
M_WING = 124

EXTRA_CASES = """
    else if (k == 121) {
        // Calm reflective dusk mountain lake
        float wave = sin(p.z * 1.6 + tm * 2.0 + p.x * 0.4) * 0.03;
        base = mix(vec3(0.08, 0.14, 0.24), vec3(0.16, 0.26, 0.38), sat(wave * 6.0 + 0.5));
        rough = 0.12;
        specAmt = 1.45;
        reflAmt = 0.65 * fres;
    } else if (k == 122) {
        // Intense neon violet-blue UV bug zapper tube
        float pulse = 0.85 + 0.20 * sin(tm * 32.0);
        base = vec3(0.46, 0.38, 1.0) * pulse;
        rough = 0.1;
        specAmt = 0.0;
        emissive = 1.75;
    } else if (k == 123) {
        // Crackling electric cyan-white lightning arc
        base = vec3(0.76, 0.90, 1.0);
        rough = 0.05;
        specAmt = 0.0;
        emissive = 2.0;
    } else if (k == 124) {
        // Bright translucent-looking mosquito wing highlight
        base = vec3(0.84, 0.88, 0.95);
        rough = 0.25;
        specAmt = 0.9;
    }
"""

EXTRA_LIGHTS = """
    // Warm lantern glow around stump (-1.65, 0.82, 0.72)
    vec3 lp = vec3(-1.65, 0.82, 0.72) - p;
    float lDist = length(lp);
    extraLight += base * vec3(1.35, 0.78, 0.32) * exp(-lDist * 0.48) * max(0.0, dot(n, normalize(lp))) * 0.60;

    // Electric violet-blue UV flash once mega bug zapper fires (tm >= 7.56)
    float zapOn = smoothstep(7.50, 7.68, tm);
    float zapPulse = 0.78 + 0.28 * abs(sin(tm * 36.0));
    vec3 zp = vec3(-1.05, 1.85, 0.85) - p;
    float zDist = length(zp);
    extraLight += base * vec3(0.62, 0.56, 1.75) * exp(-zDist * 0.28) * (0.3 + 0.7 * max(0.0, dot(n, normalize(zp)))) * zapOn * zapPulse * 0.85;
"""

SHADER = make_shader(extra_cases=EXTRA_CASES, extra_lights=EXTRA_LIGHTS)

BOWL_C = V(0.0, 0.0, 1.25)
ZAP_C = V(-1.05, 0.0, 0.85)


def _camp_h(x, z):
    if z < -6.5:
        return max(-1.0, (z + 6.5) * 0.09)
    d = sqrt(x * x + (z - 0.8) ** 2)
    if d < 5.2:
        return 0.0
    return (d - 5.2) * 0.09 + 0.35 * sin(x * 0.14) * cos(z * 0.12)


def _build_environment(m):
    build_ground_grid(m, _camp_h, zs=np.linspace(-30, 22, 61))

    # Calm reflective dusk lake behind camp
    lx = np.linspace(-64, 64, 18)
    lz = np.linspace(-62, -7.8, 12)
    lg = np.empty((len(lz), len(lx), 3))
    for iz, z in enumerate(lz):
        for ix, x in enumerate(lx):
            lg[iz, ix] = (x, -0.25, z)
    ltris = []
    W = len(lx)
    for iz in range(len(lz) - 1):
        for ix in range(W - 1):
            a = iz * W + ix
            ltris.extend([(a, a + W, a + 1), (a + 1, a + W, a + W + 1)])
    from rig import flat_tris
    flat_tris(m, lg.reshape(-1, 3), ltris, M_LAKE)

    # Cozy orange tent left-back + stump lantern + red mug
    build_tent(m, V(-3.55, 0.0, -2.55), yaw=0.62)
    stump = V(-1.65, 0.0, 0.72)
    smooth_tube(m, stump, stump + V(0, 0.62, 0), 0.36, 0.32, M_BARK, sides=22)
    smooth_tube(m, stump + V(0, 0.62, 0), stump + V(0, 0.645, 0), 0.31, 0.31, M_WOOD, sides=22)
    build_lantern(m, stump + V(0.0, 0.645, 0.0))
    build_mug(m, stump + V(0.19, 0.645, 0.15))

    # Smoking metal tin bowl with green pine needles at BOWL_C
    smooth_tube(m, BOWL_C, BOWL_C + V(0, 0.28, 0), 0.32, 0.38, M_GUN, sides=24)
    smooth_tube(m, BOWL_C + V(0, 0.24, 0), BOWL_C + V(0, 0.32, 0), 0.30, 0.34, M_PINE, sides=20)

    # Distant peaks & pine forest along shoreline
    for px, pz, ph, pr, sd in [
        (-46, -52, 26, 24, 51), (-22, -48, 22, 18, 53),
        (-2, -55, 31, 23, 55), (22, -50, 25, 21, 57), (46, -54, 28, 25, 59),
    ]:
        build_peak(m, px, pz, ph, pr, sd)
    rng = np.random.default_rng(88)
    for i in range(64):
        x = rng.uniform(-28, 28)
        z = rng.uniform(-22, -8.5)
        if abs(x) < 6.0 and z > -16.0:
            continue
        build_pine_tree(m, V(x, _camp_h(x, z) - 0.18, z), rng.uniform(6.5, 12.0), seed=360 + i)
    for i, (px, pz, ph) in enumerate([(-8.4, -3.2, 9.8), (-10.6, 1.0, 10.6), (7.8, -3.5, 9.6), (9.5, -1.0, 10.4)]):
        build_pine_tree(m, V(px, _camp_h(px, pz) - 0.18, pz), ph, seed=560 + i)
    for i, (bx, bz, br) in enumerate([(-4.6, 1.4, (0.68, 0.38, 0.56)), (3.4, -2.0, (0.76, 0.44, 0.65))]):
        build_rock(m, V(bx, _camp_h(bx, bz) + 0.08, bz), br, seed=180 + i)
    for i in range(34):
        ang = rng.uniform(0, 2 * pi)
        dist = rng.uniform(1.8, 7.2)
        gx, gz = cos(ang) * dist, 1.0 + sin(ang) * dist
        if gz < -6.2 or sqrt(gx * gx + (gz - 1.25) ** 2) < 1.2:
            continue
        build_grass_tuft(m, V(gx, _camp_h(gx, gz), gz), h=rng.uniform(0.28, 0.56), seed=780 + i)


def _build_mosquitoes(m, t, center, count=6, zapped=0.0):
    """Oversized stylized buzzing mosquitoes with fluttering bright wings so they read clearly on 9:16!"""
    if zapped > 0.65:
        return
    positions = []
    for i in range(count):
        ang = t * (4.2 + 0.7 * (i % 3)) + i * (2 * pi / count)
        rad = 0.62 + 0.28 * sin(t * 2.5 + i * 1.7)
        y = center[1] + 0.25 * sin(t * 6.5 + i * 2.1) + 0.22 * (i % 3 - 1)
        mp = V(center[0] + cos(ang) * rad, y, center[2] + sin(ang) * rad * 0.75)
        positions.append(mp)
        if zapped > 0.05:
            continue
        smooth_ball(m, mp, (0.064, 0.048, 0.112), M_GUN, sides=10, stacks=6)
        wf = sin(t * 65.0 + i * 1.3) * 0.06
        for sx in (-1, 1):
            smooth_ball(m, mp + V(sx * 0.108, 0.052 + wf, -0.01), (0.098, 0.015, 0.046), M_WING, sides=8, stacks=4)
    return positions


def _build_lightning_arc(m, p0, p1, t, seed=0):
    """Jagged crackling electric blue-white arc connecting zapper tower to target point."""
    rng = np.random.default_rng(int(t * 30) + seed * 17)
    segs = 7
    pts = [np.asarray(p0, float)]
    for i in range(1, segs):
        f = i / segs
        base = lerp(p0, p1, f)
        jit = V(rng.uniform(-0.26, 0.26), rng.uniform(-0.26, 0.26), rng.uniform(-0.20, 0.20))
        pts.append(base + jit)
    pts.append(np.asarray(p1, float))
    for i in range(segs):
        smooth_tube(m, pts[i], pts[i + 1], 0.042, 0.036, M_ARC, sides=8)


def _build_mega_zapper(m, base_pos, t, zap=0.0):
    """Oversized industrial tripod-mounted neon violet-blue mega bug-zapper tower!"""
    o = np.asarray(base_pos, float)
    # Sturdy tripod legs up to platform y=0.95
    plat = o + V(0, 0.95, 0)
    for i in range(3):
        a = (i / 3.0) * 2 * pi + 0.4
        foot = o + V(cos(a) * 0.88, 0.0, sin(a) * 0.88)
        smooth_tube(m, plat, foot, 0.058, 0.050, M_GUN, sides=12)
    # Heavy yellow hazard base + top dome cap
    smooth_tube(m, plat - V(0, 0.06, 0), plat + V(0, 0.22, 0), 0.72, 0.68, M_HAZARD, sides=28)
    top = plat + V(0, 1.98, 0)
    smooth_tube(m, top, top + V(0, 0.28, 0), 0.72, 0.56, M_HAZARD, sides=28)
    smooth_ball(m, top + V(0, 0.36, 0), (0.18, 0.14, 0.18), M_RED, sides=16, stacks=8)
    # 3 blazing vertical neon violet-blue UV core tubes
    for a in (0.0, 2 * pi / 3, 4 * pi / 3):
        tc = plat + V(cos(a) * 0.22, 0.22, sin(a) * 0.22)
        smooth_tube(m, tc, tc + V(0, 1.76, 0), 0.14, 0.14, M_ARC if zap > 0.2 else M_ZAP_UV, sides=18)
    # Outer protective vertical metal wire cage bars
    for bi in range(12):
        ba = (bi / 12.0) * 2 * pi
        b0 = plat + V(cos(ba) * 0.62, 0.22, sin(ba) * 0.62)
        smooth_tube(m, b0, b0 + V(0, 1.76, 0), 0.022, 0.022, M_GUN, sides=8)
    # Horizontal metal ring bands around cage
    for hy in (0.65, 1.15, 1.65):
        smooth_loft(m, [ring(plat + V(0, hy - 0.03, 0), 0.64, 0.64, 28), ring(plat + V(0, hy + 0.03, 0), 0.64, 0.64, 28)],
                    M_GUN, cap_start=False, cap_end=False)

    if zap > 0.05:
        hub = plat + V(0, 1.15, 0)
        targets = [
            hub + V(1.6, 0.65, 0.6),
            hub + V(1.9, 1.25, -0.3),
            hub + V(1.1, 1.75, 0.8),
            hub + V(-1.2, 1.45, 0.5),
            hub + V(0.5, 2.05, -0.4),
        ]
        for ti, tp in enumerate(targets):
            _build_lightning_arc(m, hub, tp, t, seed=ti + 1)
        # Harmless comic smoke puffs & bright electric sparks!
        rng = np.random.default_rng(int(t * 25) % 47 + 9)
        for i in range(34):
            dt = (t * 3.5 + i * 0.09) % 1.0
            ang = rng.uniform(0, 2 * pi)
            sp = rng.uniform(0.4, 2.3)
            ep = hub + V(cos(ang) * dt * sp, rng.uniform(-0.4, 1.8) * dt, sin(ang) * dt * sp)
            smooth_ball(m, ep, (0.026, 0.026, 0.042), M_ARC if i % 2 else M_EMBER, sides=8, stacks=4)
        pts = [(hub[0] + cos(i * 1.0) * 0.9, hub[1] + 0.4 + (i % 3) * 0.45, hub[2] + sin(i * 1.0) * 0.8) for i in range(8)]
        m.air.emit(np.asarray(pts), 0.34 + 0.35 * zap, 0.38 * zap, 3, 0.5)


def world(m):
    _build_environment(m)


def animate(m, t):
    # Locked words.json timings:
    # 0.049-1.624: "Mosquitoes ruining your camp?"
    # 1.979-3.329: "Burn green pine needles,"
    # 3.404-4.554: "fan the smoke downwind,"
    # 4.604-5.854: "and zip your tent tight."
    # 6.114-6.889: "If that doesn't work,"
    # 7.089-8.406: "just use a mega bug zapper." ("mega": 7.539, "zapper.": 8.039)
    # Delayed reveal at 7.08s (0.46s before "mega"!), ZAP at 7.56s -> 10.00s hard cut!

    yaw = 0.04
    feet_l = V(-0.48, 0.0, -0.35)
    feet_r = V(0.48, 0.0, -0.25)

    if t < 1.85:
        # Shot 1: Hook — camper standing by smoking tin bowl swatting buzzing mosquitoes!
        hip = V(0.0, 1.82, -0.10)
        _build_mosquitoes(m, t, V(0.0, 2.95, 0.35), count=6)
        wave = 0.42 * sin(t * 14.0)
        build_camper(m, hip, yaw, 0.14, 0.10, 0.24 * sin(t * 7.5), feet_l, feet_r,
                     V(-0.72 + wave * 0.4, 2.85 + 0.22 * cos(t * 14.0), 0.65),
                     V(0.76 - wave * 0.4, 2.65, 0.72),
                     open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0.2, 0.6, 0.6), fwd_pos_x=V(-0.2, 0.5, 0.6))

    elif t < 7.08:
        # Shot 2: Smoke pine needles (1.85-3.35), fan smoke (3.35-4.65), gesture tent (4.65-6.00), shrug (6.00-7.08)
        burning = 1.85 <= t < 3.35
        fanning = 3.35 <= t < 4.65
        zipping = 4.65 <= t < 6.00
        shrug = ease(6.00, 6.38, t)

        _build_mosquitoes(m, t, V(0.0, 2.75, 0.40), count=6)
        # Rising green-grey pine-needle smoke from bowl!
        pts = [(sin(t * 3.5 + i) * (0.16 + 0.24 * (1.0 if fanning else 0.0)),
                0.35 + ((t * 1.15 + i * 0.24) % 1.95),
                1.25 + cos(t * 2.8 + i) * 0.12) for i in range(10)]
        m.air.emit(np.asarray(pts), 0.30 if fanning else 0.24, 0.42, 3, 0.42)

        hip = V(0.0, 1.56 + 0.24 * shrug, -0.10)
        lean = 0.36 - 0.22 * shrug
        head_pitch = 0.28 - 0.18 * shrug
        head_yaw = 0.24 * sin((t - 6.00) * 8.5) * shrug

        if burning:
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         V(-0.34, 1.44, 0.96), V(0.32, 1.48, 0.92),
                         open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=V(0.4, -0.4, 0.7), fwd_pos_x=V(-0.4, -0.4, 0.7))
        elif fanning:
            fw = 0.45 * sin((t - 3.35) * 15.0)
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         V(-0.38, 1.48, 0.92), V(0.34 + fw, 1.66, 1.02),
                         open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=V(0.3, -0.2, 0.8), fwd_pos_x=V(-0.8, 0.1, 0.5))
        elif zipping:
            build_camper(m, hip, yaw, lean - 0.12, 0.16, -0.48, feet_l, feet_r,
                         V(-0.88, 2.02, 0.42), V(0.32, 1.72, 0.75),
                         open_neg_x=True, open_pos_x=False,
                         fwd_neg_x=V(-0.6, 0.2, 0.6), fwd_pos_x=V(-0.3, -0.2, 0.8))
        else:
            hn = lerp(V(-0.55, 1.88, 0.65), V(-1.02, 2.42, 0.58), shrug)
            hp = lerp(V(0.55, 1.88, 0.65), V(1.02, 2.42, 0.58), shrug)
            build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                         hn, hp, open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=lerp(V(0.2, 0.0, 0.9), V(-0.78, 0.45, 0.42), shrug),
                         fwd_pos_x=lerp(V(-0.2, 0.0, 0.9), V(0.78, 0.45, 0.42), shrug))

    else:
        # Shot 3: MEGA BUG ZAPPER (revealed at 7.08s — 0.46s before "mega" at 7.54s!)
        zap = ease(7.56, 7.72, t)
        _build_mega_zapper(m, ZAP_C, t, zap=zap)
        _build_mosquitoes(m, t, ZAP_C + V(0.65, 2.35, 0.25), count=6, zapped=ease(7.60, 8.35, t))

        if zap > 0.05:
            m.uniforms["flash"] = float(0.06 * zap * (0.78 + 0.24 * abs(sin(t * 36.0))))
            m.uniforms["burst"] = tuple(float(v) for v in ZAP_C + V(0.0, 1.85, 0.0))

        yaw3, lean3, hp3, hy3 = -0.60, -0.05, 0.06, -0.18
        hip = V(1.58, 1.94, -0.58)
        hc3, R_h3 = head_center(hip, yaw3, lean3, hp3, hy3)
        ear_neg = hc3 + (V(-0.36, -0.02, -0.02) @ R_h3.T)
        ear_pos = hc3 + (V(0.36, -0.02, -0.02) @ R_h3.T)
        build_camper(m, hip, yaw3, lean3, hp3, hy3, V(1.32, 0.0, -0.88), V(1.80, 0.0, -0.24),
                     ear_neg, ear_pos, open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0, 1, 0), fwd_pos_x=V(0, 1, 0))


shot1 = Shot("bug_hook", 0.0, [
    (0.0, (4.35, 2.95, 6.45), (-0.08, 2.15, 0.25), 52),
    (1.85, (4.05, 2.78, 5.95), (-0.05, 2.05, 0.38), 51),
], light="dusk", shadow=((0.0, 1.4, 0.6), 14.0))

shot2 = Shot("bug_tutorial", 1.85, [
    (1.85, (4.25, 2.78, 6.08), (-0.04, 1.88, 0.55), 50),
    (4.65, (4.10, 2.72, 5.88), (-0.04, 1.92, 0.58), 50),
    (6.00, (4.25, 2.82, 6.05), (-0.04, 1.98, 0.52), 51),
    (7.08, (4.45, 2.92, 6.32), (-0.05, 2.08, 0.45), 51),
], light="dusk", shadow=((0.0, 1.4, 0.6), 12.0))

shot3 = Shot("bug_zapper", 7.08, [
    (7.08, (9.45, 3.25, 6.65), (0.35, 1.98, 0.35), 57),
    (7.56, (9.52, 3.30, 6.75), (0.36, 2.02, 0.38), 58),
    (7.78, (9.35, 3.18, 6.52), (0.32, 1.95, 0.34), 57, 2.6),
    (8.22, (9.75, 3.38, 6.92), (0.38, 2.06, 0.40), 58, -2.2),
    (8.90, (9.45, 3.24, 6.68), (0.35, 2.00, 0.36), 57, 1.4),
    (10.00, (9.80, 3.42, 7.02), (0.36, 2.08, 0.40), 58),
], light="dusk", shadow=((0.0, 1.6, 0.4), 17.0), rush=((7.56, 8.42),), fast=((8.42, 10.00),))

scene = Scene(
    length=10.00,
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
        (3.55, "pass"),
        (3.95, "pass"),
        (4.85, "click"),
        (6.20, "wind"),
        (7.08, "click"),
        (7.56, "chime"),
        (7.58, "crack"),
        (7.62, "rumble"),
        (7.95, "crack"),
        (8.35, "rumble"),
    ],
)
