"""Log Laser Twist — Dawn pine woods hatchet tutorial + giant sci-fi laser cannon twist (9.85 s, 9:16)."""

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
    M_BARK, M_CHAR, M_EMBER, M_GOLD, M_GRASS, M_GUN, M_HAZARD, M_METAL,
    M_PLUME_CORE, M_RED, M_ROCKET, M_WOOD,
    SERIES_LOOK,
    build_camper, build_grass_tuft, build_ground_grid, build_peak,
    build_pine_tree, build_rock, head_center, make_shader, ring,
    rounded_box, smooth_ball, smooth_loft, smooth_tube,
)

# Story-specific materials (121+)
M_LASER_HALO = 121
M_SEAR_GLOW = 122

EXTRA_CASES = """
    else if (k == 121) {
        // Electric cyan plasma beam halo
        base = vec3(0.18, 0.72, 1.0);
        rough = 0.1;
        specAmt = 0.0;
        emissive = 1.45;
    } else if (k == 122) {
        // Glowing red-hot laser-sliced wood face
        float ember = 0.75 + 0.25 * sin(tm * 18.0 + p.y * 8.0);
        base = mix(vec3(0.95, 0.26, 0.04), vec3(1.0, 0.72, 0.22), sat(a * 0.7 + ember * 0.3));
        rough = 0.35;
        specAmt = 0.0;
        emissive = 1.35 * ember;
    }
"""

EXTRA_LIGHTS = """
    float beamOn = smoothstep(7.50, 7.64, tm);
    vec3 bp = vec3(0.0, 1.18, 1.25) - p;
    float bDist = length(bp);
    float bAtten = exp(-bDist * 0.32) * (0.3 + 0.7 * max(0.0, dot(n, normalize(bp))));
    extraLight += base * vec3(0.42, 0.85, 1.45) * bAtten * beamOn * 0.82;
"""

SHADER = make_shader(
    extra_cases=EXTRA_CASES,
    extra_lights=EXTRA_LIGHTS,
    sun_col="vec3(1.38, 0.94, 0.62)",
    sky_fill="vec3(0.38, 0.44, 0.66)",
    ground_bounce="vec3(0.20, 0.15, 0.11)",
)

BLOCK_C = V(0.0, 0.0, 1.25)
LOG_BASE = V(0.0, 0.72, 1.25)


def _forest_h(x, z):
    d = sqrt(x * x + (z - 0.8) ** 2)
    if d < 5.2:
        return 0.0
    return (d - 5.2) * 0.10 + 0.45 * sin(x * 0.14) * cos(z * 0.12)


def _build_environment(m):
    build_ground_grid(m, _forest_h)

    # Sturdy wide wooden chopping block stump
    smooth_tube(m, BLOCK_C, BLOCK_C + V(0, 0.70, 0), 0.56, 0.52, M_BARK, sides=24)
    smooth_tube(m, BLOCK_C + V(0, 0.70, 0), BLOCK_C + V(0, 0.73, 0), 0.51, 0.51, M_WOOD, sides=24)

    # Firewood cordwood stack left-back
    for row in range(3):
        for col in range(4 - row):
            x = -2.85 + col * 0.25 + row * 0.12
            smooth_tube(m, V(x, 0.11 + row * 0.20, -1.35), V(x, 0.11 + row * 0.20, -0.55), 0.105, 0.10, M_WOOD, sides=16)

    # Alpine peaks & lush pine clearing
    for px, pz, ph, pr, sd in [
        (-46, -52, 26, 24, 41), (-22, -48, 22, 18, 43),
        (-2, -55, 31, 23, 45), (22, -50, 25, 21, 47), (46, -54, 28, 25, 49),
    ]:
        build_peak(m, px, pz, ph, pr, sd)

    rng = np.random.default_rng(64)
    for i in range(88):
        ang = rng.uniform(-pi * 1.05, 0.08)
        dist = rng.uniform(7.2, 28.5)
        x, z = cos(ang) * dist, sin(ang) * dist
        build_pine_tree(m, V(x, _forest_h(x, z) - 0.18, z), rng.uniform(6.4, 12.2), seed=320 + i)
    for i, (px, pz, ph) in enumerate([(-8.0, -3.2, 9.8), (-10.2, 1.2, 10.6), (-7.2, -7.8, 9.0)]):
        build_pine_tree(m, V(px, _forest_h(px, pz) - 0.18, pz), ph, seed=520 + i)

    for i, (bx, bz, br) in enumerate([(-4.2, 1.2, (0.68, 0.40, 0.58)), (3.4, -2.2, (0.78, 0.44, 0.65)), (-1.0, -5.6, (0.98, 0.56, 0.80))]):
        build_rock(m, V(bx, _forest_h(bx, bz) + 0.08, bz), br, seed=140 + i)
    for i in range(38):
        ang = rng.uniform(0, 2 * pi)
        dist = rng.uniform(1.8, 7.6)
        gx, gz = cos(ang) * dist, 1.0 + sin(ang) * dist
        if sqrt(gx * gx + (gz - 1.25) ** 2) < 1.35:
            continue
        build_grass_tuft(m, V(gx, _forest_h(gx, gz), gz), h=rng.uniform(0.28, 0.58), seed=740 + i)


def _build_log(m, pos, crack_show=0.0, split_prog=0.0):
    """Stubborn upright knotty log; slices cleanly into two glowing-edged halves when hit by laser!"""
    o = np.asarray(pos, float)
    if split_prog < 0.03:
        smooth_tube(m, o, o + V(0, 0.90, 0), 0.27, 0.26, M_BARK, sides=24)
        smooth_tube(m, o + V(0, 0.87, 0), o + V(0, 0.93, 0), 0.255, 0.255, M_WOOD, sides=24)
        if crack_show > 0.05:
            rounded_box(m, o + V(0, 0.935, 0), (0.055, 0.035, 0.48 * crack_show), M_CHAR, bevel=0.25)
    else:
        # Two cleanly sliced half-cylinders tipping apart with glowing red-hot cut faces!
        for side in (-1, 1):
            ang = side * min(1.38, split_prog * 1.65)
            Rh = tilt(0.0) @ rot(0.0)
            pivot = o + V(side * (0.04 + 0.34 * split_prog), 0.0, 0.0)
            # Rotate around Z so each half topples smoothly outward
            ca, sa = cos(ang), sin(ang)
            Rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
            d = V(0, 1, 0) @ Rz.T
            c_half = pivot + V(side * 0.14, 0.0, 0.0) @ Rz.T
            smooth_tube(m, c_half, c_half + d * 0.88, 0.19, 0.18, M_BARK, sides=18)
            # Glowing orange seared inner cut face slab
            cut_c = pivot + d * 0.44 + (V(side * 0.02, 0, 0) @ Rz.T)
            rounded_box(m, cut_c, (0.045, 0.86, 0.38), M_SEAR_GLOW, R=Rz, bevel=0.25)


def _build_hatchet(m, hand_pos, swing_a):
    """Wooden-handled camp hatchet with gleaming steel wedge head."""
    R = rot(0.08) @ tilt(swing_a)
    o = np.asarray(hand_pos, float)
    top = o + (V(0, 0.68, 0) @ R.T)
    smooth_tube(m, o - (V(0, 0.12, 0) @ R.T), top, 0.032, 0.028, M_WOOD, sides=14)
    rounded_box(m, top + (V(0, -0.02, 0.11) @ R.T), (0.055, 0.22, 0.28), M_METAL, R=R, bevel=0.30)


def _build_laser_cannon(m, base_pos, aim_dir, t, fire=0.0):
    """Chunky sci-fi tripod-mounted laser cannon with cooling fins, glowing cyan plasma rings & beam!"""
    d = unit(aim_dir)
    up_ref = V(0, 1, 0) if abs(d[1]) < 0.92 else V(0, 0, 1)
    r_ax = unit(np.cross(up_ref, d))
    u_ax = np.cross(d, r_ax)
    R = np.column_stack((r_ax, d, u_ax))
    o = np.asarray(base_pos, float)

    # Sturdy A-frame dark steel tripod anchored to y=0
    for sx in (-0.48, 0.48):
        smooth_tube(m, o + r_ax * sx * 0.62, V(o[0] + r_ax[0] * sx * 1.42, 0.0, o[2] + r_ax[2] * sx * 1.42 - 0.30), 0.060, 0.050, M_GUN, sides=14)
    smooth_tube(m, o - d * 0.56, V(o[0] - d[0] * 0.88, 0.0, o[2] - d[2] * 0.88), 0.060, 0.050, M_GUN, sides=14)

    # Armored white-silver cannon body + hazard collar + 3 glowing cyan emitter rings
    rear = o - d * 1.25
    mid = o + d * 0.20
    muzzle = o + d * 1.15
    smooth_loft(m, [ring(rear, 0.34, 0.34, 28, R), ring(mid, 0.38, 0.38, 28, R)], M_ROCKET, cap_start=True, cap_end=False)
    smooth_loft(m, [ring(o - d * 0.65, 0.40, 0.40, 28, R), ring(o - d * 0.35, 0.40, 0.40, 28, R)], M_HAZARD, cap_start=False, cap_end=False)
    smooth_loft(m, [ring(mid, 0.22, 0.22, 28, R), ring(muzzle, 0.19, 0.19, 28, R)], M_GUN, cap_start=False, cap_end=True)
    for fi in (0.42, 0.68, 0.94):
        fc = o + d * fi
        mat_ring = M_PLUME_CORE if fire > 0.05 else M_LASER_HALO
        smooth_loft(m, [ring(fc - d * 0.05, 0.27, 0.27, 28, R), ring(fc + d * 0.05, 0.27, 0.27, 28, R)],
                    mat_ring, cap_start=True, cap_end=True)
    # Red power cell canister on top
    smooth_tube(m, o + u_ax * 0.44 - d * 0.72, o + u_ax * 0.44 - d * 0.12, 0.16, 0.16, M_RED, sides=20)

    if fire > 0.05:
        target = LOG_BASE + V(0, 0.45, 0)
        pulse = 0.88 + 0.18 * sin(t * 48.0)
        smooth_tube(m, muzzle, target + d * 11.0, 0.08 * fire * pulse, 0.075 * fire * pulse, M_PLUME_CORE, sides=20)
        smooth_tube(m, muzzle, target + d * 11.0, 0.19 * fire * pulse, 0.18 * fire * pulse, M_LASER_HALO, sides=20)
        # Impact sparks + glowing smoke plume
        rng = np.random.default_rng(int(t * 30) % 73 + 5)
        for i in range(36):
            dt = (t * 3.6 + i * 0.08) % 1.0
            ang = rng.uniform(0, 2 * pi)
            sp = rng.uniform(0.5, 2.2)
            ep = target + V(cos(ang) * dt * sp, 0.15 + dt * rng.uniform(0.4, 1.8), sin(ang) * dt * sp)
            smooth_ball(m, ep, (0.025, 0.025, 0.045), M_EMBER if i % 2 else M_PLUME_CORE, sides=8, stacks=5)
        pts = [(cos(i * 1.1) * 0.35, 0.95 + i * 0.42, 1.25 + sin(i * 1.1) * 0.28) for i in range(8)]
        m.air.emit(np.asarray(pts), 0.32 + 0.35 * fire, 0.36 * fire, 3, 0.5)


def world(m):
    _build_environment(m)


def animate(m, t):
    # Locked words.json timings:
    # 0.078-1.628: "Log won't split with a hatchet?"
    # 1.993-2.943: "Find a dry crack,"
    # 3.158-4.008: "line up your swing,"
    # 4.058-5.858: "and drive the blade straight down."
    # 6.133-6.883: "If that doesn't work,"
    # 7.083-8.277: "just use a laser cannon." ("laser": 7.558, "cannon.": 7.908)
    # Delayed reveal at 7.08s (0.48s before "laser"!), FIRE at 7.54s -> 9.85s hard cut!

    yaw = 0.04
    feet_l = V(-0.48, 0.0, -0.35)
    feet_r = V(0.48, 0.0, -0.25)

    if t < 1.85:
        # Shot 1: Hook — upright knotty log on chopping block, camper holding hatchet inspecting it
        _build_log(m, LOG_BASE, crack_show=0.45)
        hp = V(0.36, 1.78, 0.85)
        _build_hatchet(m, hp, 0.35 + 0.08 * sin(t * 6.0))
        build_camper(m, V(0.0, 1.62, -0.15), yaw, 0.30, 0.30, 0.14 * sin(t * 5.5), feet_l, feet_r,
                     V(-0.34, 1.56, 0.96), hp, open_neg_x=True, open_pos_x=False,
                     fwd_neg_x=V(0.5, -0.2, 0.7), fwd_pos_x=V(-0.4, 0.2, 0.8))

    elif t < 7.08:
        # Shot 2: Find crack (1.85-3.05), line up swing (3.05-4.10), chop down & bounce (4.10-5.95), shrug (5.95-7.08)
        crack_s = ease(1.95, 2.75, t)
        finding = 1.85 <= t < 3.05
        lining = 3.05 <= t < 4.10
        chopping = 4.10 <= t < 5.95
        shrug = ease(5.95, 6.32, t)

        _build_log(m, LOG_BASE, crack_show=max(0.45, crack_s))
        hip = V(0.0, 1.62 + 0.10 * shrug, -0.15)
        lean = 0.32 - 0.18 * shrug
        head_pitch = 0.30 - 0.14 * shrug
        head_yaw = 0.22 * sin((t - 5.95) * 8.5) * shrug

        if finding:
            hp = V(0.38, 1.76, 0.82)
            _build_hatchet(m, hp, 0.45)
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         V(-0.18, 1.68, 1.15), hp, open_neg_x=True, open_pos_x=False,
                         fwd_neg_x=V(0.4, -0.4, 0.7), fwd_pos_x=V(-0.4, 0.2, 0.8))
        elif lining:
            lp = ease(3.15, 3.95, t)
            hp = lerp(V(0.28, 1.88, 0.82), V(0.22, 2.52, 0.58), lp)
            _build_hatchet(m, hp, lerp(0.55, -0.45, lp))
            build_camper(m, hip, yaw, lean - 0.18 * lp, 0.18, 0.04, feet_l, feet_r,
                         hp + V(-0.18, -0.06, 0.0), hp, open_neg_x=False, open_pos_x=False,
                         fwd_neg_x=V(0.3, 0.3, 0.8), fwd_pos_x=V(-0.3, 0.3, 0.8))
        elif chopping:
            cp = ease(4.15, 4.90, t)
            bounce = ease(4.90, 5.45, t)
            sw = lerp(0.0, 1.0, cp) - 0.32 * bounce
            hp = lerp(V(0.22, 2.52, 0.58), V(0.08, 1.72, 1.15), sw)
            _build_hatchet(m, hp, lerp(-0.35, 1.45, sw))
            build_camper(m, hip, yaw, lean + 0.18 * sw, 0.32, 0.04, feet_l, feet_r,
                         hp + V(-0.18, -0.06, 0.0), hp, open_neg_x=False, open_pos_x=False,
                         fwd_neg_x=V(0.3, -0.2, 0.8), fwd_pos_x=V(-0.3, -0.2, 0.8))
        else:
            hn = lerp(V(-0.24, 1.86, 0.92), V(-1.02, 2.18, 0.62), shrug)
            hp = lerp(V(0.24, 1.86, 0.92), V(1.02, 2.18, 0.62), shrug)
            build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                         hn, hp, open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=lerp(V(0.2, -0.2, 0.9), V(-0.78, 0.45, 0.42), shrug),
                         fwd_pos_x=lerp(V(-0.2, -0.2, 0.9), V(0.78, 0.45, 0.42), shrug))

    else:
        # Shot 3: GIANT LASER CANNON (revealed at 7.08s — 0.48s before "laser" at 7.56s!)
        fire = ease(7.54, 7.66, t)
        split_p = ease(7.62, 8.60, t)
        _build_log(m, LOG_BASE, crack_show=1.0, split_prog=split_p)

        cannon_pos = V(-1.35, 1.28, -0.65)
        aim_dir = unit(LOG_BASE + V(0.0, 0.45, 0.0) - cannon_pos)
        _build_laser_cannon(m, cannon_pos, aim_dir, t, fire=fire)

        if fire > 0.05:
            m.uniforms["flash"] = float(0.22 * fire * (0.86 + 0.16 * sin(t * 36.0)))
            m.uniforms["burst"] = tuple(float(v) for v in LOG_BASE + V(0.0, 0.45, 0.0))

        yaw3, lean3, hp3, hy3 = -0.62, -0.05, 0.06, -0.18
        hip = V(1.52, 1.94, -0.78)
        hc3, R_h3 = head_center(hip, yaw3, lean3, hp3, hy3)
        ear_neg = hc3 + (V(-0.36, -0.02, -0.02) @ R_h3.T)
        ear_pos = hc3 + (V(0.36, -0.02, -0.02) @ R_h3.T)
        build_camper(m, hip, yaw3, lean3, hp3, hy3, V(1.26, 0.0, -1.08), V(1.74, 0.0, -0.44),
                     ear_neg, ear_pos, open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0, 1, 0), fwd_pos_x=V(0, 1, 0))


shot1 = Shot("log_hook", 0.0, [
    (0.0, (4.35, 2.75, 6.25), (-0.08, 1.56, 0.45), 50),
    (1.85, (3.95, 2.52, 5.65), (-0.05, 1.50, 0.60), 49),
], light="dawn", shadow=((0.0, 1.2, 0.6), 14.0))

shot2 = Shot("log_tutorial", 1.85, [
    (1.85, (4.15, 2.65, 5.88), (-0.04, 1.52, 0.68), 49),
    (4.10, (3.95, 2.55, 5.60), (-0.04, 1.58, 0.72), 49),
    (5.95, (4.05, 2.60, 5.72), (-0.04, 1.54, 0.70), 49),
    (7.08, (4.25, 2.72, 6.02), (-0.05, 1.62, 0.62), 50),
], light="dawn", shadow=((0.0, 1.2, 0.8), 11.0))

shot3 = Shot("laser_cannon", 7.08, [
    (7.08, (9.45, 3.16, 5.85), (0.34, 1.62, 0.02), 56),
    (7.52, (9.52, 3.22, 5.96), (0.35, 1.65, 0.04), 57),
    (7.72, (9.35, 3.10, 5.75), (0.32, 1.60, 0.02), 56, 2.4),
    (8.18, (9.75, 3.30, 6.15), (0.36, 1.68, 0.06), 58, -2.0),
    (8.85, (9.45, 3.16, 5.90), (0.34, 1.64, 0.04), 57, 1.6),
    (9.85, (9.80, 3.32, 6.25), (0.36, 1.70, 0.08), 58),
], light="dawn", shadow=((0.0, 1.4, 0.2), 16.0), rush=((7.52, 8.35),), fast=((8.35, 9.85),))

scene = Scene(
    length=9.85,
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
        (2.35, "click"),
        (3.45, "pass"),
        (4.88, "thump"),
        (4.90, "crack"),
        (6.18, "wind"),
        (7.08, "click"),
        (7.54, "chime"),
        (7.56, "crack"),
        (7.58, "rumble"),
        (8.25, "rumble"),
    ],
)
