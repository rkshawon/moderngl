"""Tent Stake Twist — Rocky alpine camp tutorial + giant wrecking ball twist (10.65 s, 9:16)."""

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
    M_GOLD, M_GRASS, M_GUN, M_HAZARD, M_METAL, M_RED, M_ROCK, M_WOOD,
    SERIES_LOOK,
    build_camper, build_grass_tuft, build_ground_grid, build_peak,
    build_pine_tree, build_rock, build_tent, head_center, make_shader,
    ring, rounded_box, smooth_ball, smooth_loft, smooth_tube,
)

# Story-specific materials (121+)
M_GRAVEL = 121
M_BALL_IRON = 122
M_MALLET_HEAD = 123

EXTRA_CASES = """
    else if (k == 121) {
        // Rocky alpine dirt & crushed gravel around campsite (organic grit, zero periodic grid!)
        float d = length(p.xz - vec2(0.0, 1.35));
        float pad = 1.0 - smoothstep(1.2, 3.6, d + (a - 0.5) * 0.6);
        vec3 gravel = mix(vec3(0.30, 0.28, 0.25), vec3(0.50, 0.46, 0.40), sat(a * 0.68 + grit * 0.36)) + grit * 0.07;
        vec3 turf = mix(vec3(0.14, 0.24, 0.11), vec3(0.26, 0.34, 0.15), a) + grit * 0.03;
        base = mix(turf, gravel, pad);
        rough = 0.90;
        specAmt = 0.05;
    } else if (k == 122) {
        // Heavy cast-steel wrecking ball with subtle worn sheen
        base = vec3(0.18, 0.195, 0.22) * (0.90 + 0.18 * grit);
        rough = 0.30;
        specAmt = 1.30;
        reflAmt = 0.42 * fres;
    } else if (k == 123) {
        // Dark rubber camping mallet head
        base = vec3(0.14, 0.13, 0.13);
        rough = 0.62;
        specAmt = 0.22;
    }
"""

SHADER = make_shader(
    extra_cases=EXTRA_CASES,
    sun_col="vec3(1.32, 1.24, 1.12)",
    sky_fill="vec3(0.46, 0.64, 0.90)",
    ground_bounce="vec3(0.28, 0.26, 0.22)",
)

STAKE_C = V(0.0, 0.0, 1.35)


def _alpine_h(x, z):
    d = sqrt(x * x + (z - 0.6) ** 2)
    if d < 5.5:
        return 0.0
    return (d - 5.5) * 0.12 + 0.50 * sin(x * 0.14) * cos(z * 0.12)


def _build_environment(m):
    build_ground_grid(m, _alpine_h, mat=M_GRAVEL)

    # Cozy orange A-frame tent left-back
    build_tent(m, V(-3.15, 0.0, -1.85), yaw=0.72)

    # Alpine mountain peaks ringing background
    for px, pz, ph, pr, sd in [
        (-46, -52, 28, 24, 31),
        (-22, -48, 24, 19, 33),
        (-2, -56, 33, 24, 35),
        (22, -50, 27, 21, 37),
        (46, -54, 30, 25, 39),
    ]:
        build_peak(m, px, pz, ph, pr, sd)

    # Dense evergreen pines encircling campsite
    rng_t = np.random.default_rng(73)
    for i in range(84):
        ang = rng_t.uniform(-pi * 1.05, 0.08)
        dist = rng_t.uniform(7.5, 28.0)
        x, z = cos(ang) * dist, sin(ang) * dist
        if -5.5 < x < -1.0 and -4.5 < z < 0.2:
            continue
        build_pine_tree(m, V(x, _alpine_h(x, z) - 0.18, z), rng_t.uniform(6.4, 12.2), seed=300 + i)
    for i, (px, pz, ph) in enumerate([(-8.2, -3.4, 9.8), (-10.4, 1.0, 10.6), (-7.2, -7.8, 9.0)]):
        build_pine_tree(m, V(px, _alpine_h(px, pz) - 0.18, pz), ph, seed=500 + i)

    # Framing alpine boulders & grass tufts
    for i, (bx, bz, br) in enumerate([
        (-4.5, 1.4, (0.72, 0.42, 0.62)),
        (2.8, -2.4, (0.85, 0.48, 0.72)),
        (-0.8, -5.2, (1.05, 0.58, 0.82)),
        (4.2, 0.6, (0.58, 0.34, 0.50)),
    ]):
        build_rock(m, V(bx, _alpine_h(bx, bz) + 0.08, bz), br, seed=120 + i)
    for i in range(36):
        ang = rng_t.uniform(0, 2 * pi)
        dist = rng_t.uniform(2.0, 7.6)
        gx, gz = cos(ang) * dist, 1.0 + sin(ang) * dist
        if sqrt(gx * gx + (gz - 1.35) ** 2) < 1.35 or (-4.8 < gx < -1.6 and -3.4 < gz < -0.4):
            continue
        build_grass_tuft(m, V(gx, _alpine_h(gx, gz), gz), h=rng_t.uniform(0.28, 0.56), seed=700 + i)


def _build_gravel_pebbles(m, clear_prog=0.0):
    rng = np.random.default_rng(404)
    for i in range(22):
        ang = (i / 22.0) * 2 * pi + rng.uniform(-0.2, 0.2)
        base_r = rng.uniform(0.20, 0.62)
        r_now = base_r + clear_prog * rng.uniform(0.55, 0.95)
        px = STAKE_C[0] + cos(ang) * r_now
        pz = STAKE_C[2] + sin(ang) * r_now
        rad = rng.uniform(0.055, 0.115)
        build_rock(m, V(px, rad * 0.52, pz), (rad * 1.1, rad * 0.65, rad), seed=800 + i)


def _build_stake_and_guyline(m, tilt_rad=0.10, depth=0.0):
    """Chunky high-visibility yellow/red metal tent stake + taut tent guy-line rope!"""
    base = STAKE_C + V(0, 0.0, 0)
    R_s = tilt(tilt_rad) @ rot(0.3)
    d = V(0, 1, 0) @ R_s.T
    bot = base + d * (0.04 - depth)
    top = base + d * (0.86 - depth)
    # Stake shaft + safety-yellow collar + red T-cap head
    smooth_tube(m, bot, top, 0.042, 0.036, M_METAL, sides=16)
    smooth_tube(m, top - d * 0.16, top - d * 0.02, 0.058, 0.058, M_HAZARD, sides=16)
    smooth_tube(m, top - d * 0.02, top + d * 0.06, 0.072, 0.064, M_RED, sides=18)
    # Rope guy-line stretching back to tent front apex
    rope_anchor = V(-2.05, 1.55, -0.78)
    smooth_tube(m, top - d * 0.12, rope_anchor, 0.015, 0.015, M_GOLD, sides=8)
    return top


def _build_mallet(m, hand_pos, swing_a):
    """Wooden handle + heavy rubber mallet head for 'tap it down evenly'."""
    R = rot(0.15) @ tilt(swing_a)
    o = np.asarray(hand_pos, float)
    head_c = o + (V(0, 0.36, 0) @ R.T)
    smooth_tube(m, o - (V(0, 0.10, 0) @ R.T), head_c, 0.030, 0.028, M_WOOD, sides=14)
    smooth_tube(m, head_c - (V(0.18, 0, 0) @ R.T), head_c + (V(0.18, 0, 0) @ R.T), 0.095, 0.095, M_MALLET_HEAD, sides=18)


def _build_wrecking_ball(m, pivot, angle_rad):
    """Massive steel wrecking ball (32×20) on taut cable swinging straight toward STAKE_C!"""
    L = 7.45
    bx = pivot[0] + sin(angle_rad) * L
    by = pivot[1] - cos(angle_rad) * L
    ball_c = V(bx, by, STAKE_C[2])
    # Braided taut steel cable + top shackle eye
    smooth_tube(m, pivot, ball_c + V(0, 1.02, 0), 0.052, 0.052, M_GUN, sides=14)
    smooth_ball(m, ball_c + V(0, 1.08, 0), (0.22, 0.22, 0.14), M_METAL, sides=16, stacks=9)
    # Huge steel sphere + bright yellow hazard band around equator
    smooth_ball(m, ball_c, (1.05, 1.05, 1.05), M_BALL_IRON, sides=32, stacks=20)
    smooth_loft(m, [ring(ball_c + V(0, -0.14, 0), 1.062, 1.062, 32), ring(ball_c + V(0, 0.14, 0), 1.062, 1.062, 32)],
                M_HAZARD, cap_start=False, cap_end=False)
    return ball_c


def world(m):
    _build_environment(m)


def animate(m, t):
    # Locked words.json timings:
    # 0.054-2.130: "Tent stake won't go into rocky ground?"
    # 2.559-3.535: "Clear loose gravel,"
    # 3.730-5.304: "angle it at forty-five degrees,"
    # 5.354-6.854: "and tap it down evenly."
    # 7.090-7.865: "If that doesn't work,"
    # 8.065-9.170: "just use a wrecking ball." ("wrecking": 8.540, "ball.": 8.889)
    # Delayed wrecking ball reveal at 8.08s (0.46s before "wrecking"!), SLAM at 8.70s -> 10.65s!

    yaw = 0.04
    feet_l = V(-0.48, 0.0, -0.32)
    feet_r = V(0.48, 0.0, -0.22)

    if t < 2.40:
        # Shot 1: Opening hook — camper crouched over stubborn crooked tent stake in rocky ground
        _build_gravel_pebbles(m, 0.0)
        stake_top = _build_stake_and_guyline(m, tilt_rad=0.14 + 0.05 * sin(t * 9.0), depth=0.0)
        hip = V(0.0, 1.02, -0.05)
        build_camper(m, hip, yaw, 0.56, 0.36, 0.15 * sin(t * 6.0), feet_l, feet_r,
                     stake_top + V(-0.18, -0.08, -0.05), stake_top + V(0.18, -0.08, -0.05),
                     open_neg_x=True, open_pos_x=False,
                     fwd_neg_x=V(0.5, -0.3, 0.7), fwd_pos_x=V(-0.5, -0.3, 0.7))

    elif t < 8.08:
        # Shot 2: Clear gravel (2.4-3.65), angle 45° (3.65-5.35), tap evenly (5.35-6.95), shrug (6.95-8.08)
        clear_p = ease(2.55, 3.55, t)
        angle_p = ease(3.75, 4.95, t)
        clearing = 2.40 <= t < 3.65
        angling = 3.65 <= t < 5.35
        tapping = 5.35 <= t < 6.95
        shrug = ease(6.95, 7.35, t)

        _build_gravel_pebbles(m, clear_p)
        tilt_now = lerp(0.12, 0.68, angle_p)
        # Stake barely moves down despite taps!
        tiny_sink = 0.06 * ease(5.5, 6.7, t)
        stake_top = _build_stake_and_guyline(m, tilt_rad=tilt_now, depth=tiny_sink)

        hip = V(0.0, 1.00 + 0.14 * shrug, -0.05)
        lean = 0.58 - 0.22 * shrug
        head_pitch = 0.38 - 0.14 * shrug
        head_yaw = 0.24 * sin((t - 6.95) * 8.5) * shrug

        if clearing:
            cp = (t - 2.40) / 1.25
            hn = V(-0.28 - 0.42 * sin(cp * pi * 2.0), 0.22, 1.15)
            hp = V(0.28 + 0.42 * sin(cp * pi * 2.0), 0.22, 1.15)
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         hn, hp, open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=V(-0.6, -0.2, 0.6), fwd_pos_x=V(0.6, -0.2, 0.6))
        elif angling:
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         stake_top + V(-0.18, -0.10, -0.02), stake_top + V(0.18, -0.12, -0.02),
                         open_neg_x=False, open_pos_x=False,
                         fwd_neg_x=V(0.4, -0.3, 0.8), fwd_pos_x=V(-0.4, -0.3, 0.8))
        elif tapping:
            sw = abs(sin((t - 5.35) * 11.5))
            hp_m = stake_top + V(0.45, 0.12 + 0.24 * sw, 0.05)
            _build_mallet(m, hp_m, 0.45 + 0.72 * (1.0 - sw))
            build_camper(m, hip, yaw, lean, head_pitch, 0.04, feet_l, feet_r,
                         V(-0.55, 0.58, 0.92), hp_m, open_neg_x=True, open_pos_x=False,
                         fwd_neg_x=V(0.4, -0.3, 0.8), fwd_pos_x=V(-0.7, -0.2, 0.5))
        else:
            hn = lerp(V(-0.42, 0.68, 0.98), V(-1.02, 1.72, 0.72), shrug)
            hp = lerp(V(0.42, 0.68, 0.98), V(1.02, 1.72, 0.72), shrug)
            build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                         hn, hp, open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=lerp(V(0.2, -0.3, 0.9), V(-0.78, 0.45, 0.42), shrug),
                         fwd_pos_x=lerp(V(-0.2, -0.3, 0.9), V(0.78, 0.45, 0.42), shrug))

    else:
        # Shot 3: MASSIVE WRECKING BALL (revealed at 8.08s — 0.46s before "wrecking" at 8.54s!)
        swing_p = ease(8.08, 8.76, t)
        rebound = ease(8.76, 10.65, t)
        # Starts clearly visible high-left (-0.58 rad), SLAMS straight onto STAKE_C (~0.0 rad) at 8.72s!
        angle_rad = lerp(-0.58, 0.04, swing_p * swing_p) + 0.08 * sin(rebound * 8.0) * (1.0 - rebound)
        pivot = V(0.0, 8.52, STAKE_C[2])
        _build_wrecking_ball(m, pivot, angle_rad)

        slam = ease(8.66, 8.95, t)
        _build_gravel_pebbles(m, 1.0 + 1.8 * slam)
        _build_stake_and_guyline(m, tilt_rad=0.68, depth=0.06 + 0.64 * slam)

        if 8.66 < t < 10.25:
            pts = [(cos(i * 0.8) * (0.6 + slam * 2.8), 0.25 + slam * 1.35, STAKE_C[2] + sin(i * 0.8) * (0.6 + slam * 2.8)) for i in range(10)]
            m.air.emit(np.asarray(pts), 0.36 + 0.52 * slam, 0.44 * (1.0 - 0.5 * ease(9.0, 10.25, t)), 3, 0.5)
            m.uniforms["flash"] = float(0.18 * max(0.0, 1.0 - (t - 8.66) * 3.2))
            m.uniforms["burst"] = tuple(float(v) for v in STAKE_C + V(0, 0.45, 0))

        # Camper standing cleanly back-right covering both ears!
        yaw3, lean3, hp3, hy3 = -0.58, -0.06, 0.06, -0.18
        hip = V(2.35, 1.94, -0.45)
        hc3, R_h3 = head_center(hip, yaw3, lean3, hp3, hy3)
        ear_neg = hc3 + (V(-0.36, -0.02, -0.02) @ R_h3.T)
        ear_pos = hc3 + (V(0.36, -0.02, -0.02) @ R_h3.T)
        build_camper(m, hip, yaw3, lean3, hp3, hy3, V(2.12, 0.0, -0.78), V(2.58, 0.0, -0.12),
                     ear_neg, ear_pos, open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0, 1, 0), fwd_pos_x=V(0, 1, 0))


shot1 = Shot("stake_hook", 0.0, [
    (0.0, (4.35, 2.65, 6.25), (-0.08, 1.08, 0.55), 50),
    (2.40, (3.95, 2.42, 5.65), (-0.05, 1.02, 0.70), 49),
], light="alpine", shadow=((0.0, 1.0, 0.6), 14.0))

shot2 = Shot("stake_tutorial", 2.40, [
    (2.40, (4.10, 2.55, 5.75), (-0.04, 1.08, 0.76), 49),
    (5.25, (3.82, 2.38, 5.32), (-0.04, 1.02, 0.88), 48),
    (6.95, (3.92, 2.44, 5.48), (-0.04, 1.06, 0.82), 48),
    (8.08, (4.18, 2.60, 5.88), (-0.05, 1.14, 0.72), 49),
], light="alpine", shadow=((0.0, 1.0, 0.8), 11.0))

shot3 = Shot("wrecking_ball", 8.08, [
    (8.08, (9.45, 3.35, 8.20), (0.65, 2.25, 0.55), 57),
    (8.72, (9.25, 3.12, 7.95), (0.62, 1.85, 0.52), 57, 3.6),
    (9.08, (9.62, 3.34, 8.40), (0.68, 1.96, 0.58), 58, -2.8),
    (9.65, (9.45, 3.24, 8.15), (0.65, 1.92, 0.55), 57, 1.4),
    (10.65, (9.70, 3.38, 8.48), (0.66, 1.98, 0.58), 58),
], light="alpine", shadow=((0.4, 1.8, 0.4), 18.0), rush=((8.62, 9.45),), fast=((9.45, 10.65),))

scene = Scene(
    length=10.65,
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
        (2.85, "ski"),
        (3.25, "ski"),
        (4.15, "click"),
        (5.55, "click"),
        (5.85, "click"),
        (6.15, "click"),
        (7.20, "wind"),
        (8.08, "pass"),
        (8.70, "thump"),
        (8.72, "crack"),
        (8.75, "rumble"),
        (9.35, "rumble"),
    ],
)
