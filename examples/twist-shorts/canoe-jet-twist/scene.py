"""Canoe Jet Twist — Mountain lake mud bank tutorial + twin strapped jet engines launch (10.25 s, 9:16)."""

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
    M_BARK, M_EMBER, M_FLAME_CORE, M_FLAME_DEEP, M_FLAME_OUT, M_GOLD,
    M_GRASS, M_GUN, M_HAZARD, M_METAL, M_PLUME_CORE, M_RED, M_ROCKET, M_WOOD,
    SERIES_LOOK,
    build_camper, build_flame_tongue, build_grass_tuft, build_ground_grid,
    build_peak, build_pine_tree, build_rock, flat_tris, make_shader, ring,
    rounded_box, smooth_ball, smooth_grid, smooth_loft, smooth_tube,
)

# Story-specific materials (121+)
M_MUD = 121
M_WATER = 122
M_CANOE_RED = 123
M_SPRAY = 124

EXTRA_CASES = """
    else if (k == 121) {
        // Glossy wet shoreline mud bank near water transitioning to grassy bank up-slope
        float shoreMud = 1.0 - smoothstep(-0.2, 3.2, p.x + (a - 0.5) * 1.2);
        vec3 mud = mix(vec3(0.24, 0.16, 0.095), vec3(0.36, 0.24, 0.14), sat(a * 0.65 + grit * 0.35));
        vec3 grass = mix(vec3(0.14, 0.28, 0.10), vec3(0.26, 0.38, 0.14), a) + grit * 0.03;
        base = mix(grass, mud, shoreMud);
        rough = mix(0.88, 0.36, shoreMud);
        specAmt = mix(0.05, 0.45, shoreMud);
    } else if (k == 122) {
        // Bright sunlit mountain lake water
        float wave = sin(p.x * 1.5 + tm * 2.5 + p.z * 0.8) * 0.04;
        base = mix(vec3(0.05, 0.36, 0.52), vec3(0.12, 0.58, 0.68), sat(wave * 5.0 + 0.5));
        rough = 0.12;
        specAmt = 1.55;
        reflAmt = 0.60 * fres;
    } else if (k == 123) {
        // Rich glossy crimson fiberglass canoe hull
        base = vec3(0.62, 0.075, 0.055);
        rough = 0.24;
        specAmt = 0.85;
        reflAmt = 0.28 * fres;
    } else if (k == 124) {
        // Bright white water spray droplets
        base = vec3(0.95, 0.97, 0.99);
        rough = 0.35;
        specAmt = 0.6;
    }
"""

EXTRA_LIGHTS = """
    float jetOn = smoothstep(7.60, 7.82, tm);
    vec3 jp = vec3(2.4, 1.1, 0.8) - p;
    float jDist = length(jp);
    extraLight += base * vec3(1.55, 0.72, 0.25) * exp(-jDist * 0.26) * (0.3 + 0.7 * max(0.0, dot(n, normalize(jp)))) * jetOn * 0.55;
"""

SHADER = make_shader(
    extra_cases=EXTRA_CASES,
    extra_lights=EXTRA_LIGHTS,
    sun_col="vec3(1.36, 1.24, 1.04)",
    sky_fill="vec3(0.46, 0.68, 0.92)",
    ground_bounce="vec3(0.28, 0.24, 0.18)",
)


def _shore_h(x, z):
    # Right side (+X > 0) = gently rising mud/grass bank; left side (-X < 0) = open sparkling lake!
    if x < -1.2:
        return max(-1.2, (x + 1.2) * 0.12)
    return min(4.5, (x + 1.2) * 0.08 + 0.18 * sin(z * 0.18) * cos(x * 0.12))


def _build_environment(m):
    build_ground_grid(m, _shore_h, xs=np.linspace(-42, 42, 73), zs=np.linspace(-42, 22, 61), mat=M_MUD)

    # Sparkling turquoise mountain lake covering left half (-X) and behind camp (-Z)
    lx = np.linspace(-66, 0.6, 26)
    lz = np.linspace(-62, 24, 24)
    lg = np.empty((len(lz), len(lx), 3))
    for iz, z in enumerate(lz):
        for ix, x in enumerate(lx):
            lg[iz, ix] = (x, -0.05 + 0.04 * sin(x * 0.4 + z * 0.35), z)
    ltris = []
    W = len(lx)
    for iz in range(len(lz) - 1):
        for ix in range(W - 1):
            a = iz * W + ix
            ltris.extend([(a, a + W, a + 1), (a + 1, a + W, a + W + 1)])
    flat_tris(m, lg.reshape(-1, 3), ltris, M_WATER)

    # Small rustic wooden pier pilings far back-right for lakeside character
    for pz in (-5.5, -7.2):
        smooth_tube(m, V(2.2, -0.2, pz), V(2.2, 1.35, pz), 0.16, 0.15, M_BARK, sides=16)
        smooth_tube(m, V(0.8, -0.2, pz), V(0.8, 1.25, pz), 0.16, 0.15, M_BARK, sides=16)
    rounded_box(m, V(1.5, 0.85, -6.35), (2.2, 0.16, 2.5), M_WOOD, bevel=0.18)

    # Alpine peaks & pine forest along far shore (-Z)
    for px, pz, ph, pr, sd in [
        (-48, -52, 28, 24, 61), (-22, -48, 24, 19, 63),
        (0, -56, 32, 24, 65), (24, -50, 26, 21, 67), (48, -54, 28, 25, 69),
    ]:
        build_peak(m, px, pz, ph, pr, sd)
    rng = np.random.default_rng(52)
    for i in range(62):
        x = rng.uniform(5.5, 28.0) if i % 2 else rng.uniform(-34.0, 28.0)
        z = rng.uniform(-28.0, -10.5) if i % 2 == 0 else rng.uniform(-16.0, 6.0)
        y = _shore_h(x, z)
        if y < 0.12:
            continue
        build_pine_tree(m, V(x, y - 0.18, z), rng.uniform(6.4, 12.2), seed=380 + i)
    for i, (bx, bz, br) in enumerate([(3.6, -2.2, (0.72, 0.42, 0.62)), (4.8, 2.5, (0.62, 0.34, 0.50)), (1.2, -3.5, (0.55, 0.30, 0.46))]):
        build_rock(m, V(bx, _shore_h(bx, bz) + 0.08, bz), br, seed=190 + i)
    for i in range(28):
        gx = rng.uniform(2.2, 8.8)
        gz = rng.uniform(-4.5, 5.5)
        build_grass_tuft(m, V(gx, _shore_h(gx, gz), gz), h=rng.uniform(0.30, 0.62), seed=820 + i)


def _build_canoe(m, center, yaw=0.0, roll_a=0.0, pitch_a=0.0, with_jets=False, blast=0.0, t=0.0):
    """Sculpted glossy red fiberglass canoe pointing along -X (toward the open lake!), with optional twin stern jets!"""
    R = rot(yaw) @ tilt(roll_a)
    # Apply slight pitch around Z (bow rising up slightly when jets roar!)
    cp, sp = cos(pitch_a), sin(pitch_a)
    Rz = np.array([[cp, -sp, 0], [sp, cp, 0], [0, 0, 1]])
    Rm = R @ Rz
    o = np.asarray(center, float)

    # Outer & inner sculpted canoe hull loft along X from -2.15 (bow pointing to lake) to +2.15 (stern on mud)
    ns = 17
    xs = np.linspace(-2.15, 2.15, ns)
    ang = np.linspace(-pi * 0.5, pi * 0.5, 13)  # U-shaped cross-section
    outer_g, inner_g = [], []
    for x in xs:
        u = abs(x) / 2.15
        width = 0.62 * max(0.03, (1.0 - u * u))
        depth = 0.56 - 0.14 * u * u
        rise = 0.18 * u * u * u
        o_row, i_row = [], []
        for a in ang:
            yy = (1.0 - cos(a)) * depth + rise
            zz = sin(a) * width
            o_row.append(V(x, yy, zz) @ Rm.T + o)
            i_row.append(V(x, yy + 0.045, zz * 0.89) @ Rm.T + o)
        outer_g.append(o_row)
        inner_g.append(i_row)
    outer_arr = np.asarray(outer_g, float)
    inner_arr = np.asarray(inner_g, float)
    smooth_grid(m, outer_arr, M_CANOE_RED, closed=False)
    smooth_grid(m, inner_arr, M_WOOD, closed=False, flip=True)
    # Wooden gunwale rim tubes along both sides
    for side_idx in (0, -1):
        for j in range(ns - 1):
            smooth_tube(m, outer_arr[j, side_idx], outer_arr[j + 1, side_idx], 0.032, 0.032, M_WOOD, sides=10)
    # 2 wooden crossbench seats
    for sx in (-0.85, 0.65):
        rounded_box(m, o + (V(sx, 0.34, 0.0) @ Rm.T), (0.34, 0.055, 0.88), M_WOOD, R=Rm, bevel=0.25)

    if with_jets:
        # TWIN chunky white/yellow/red jet turbines strapped right on stern (+X side), exhausting along +X!
        for sz in (-0.54, 0.54):
            jp = o + (V(1.65, 0.56, sz) @ Rm.T)
            d_ex = unit(V(1.0, 0.0, 0.0) @ Rm.T)
            Rj = align(d_ex)
            # Steel mounting bracket strut into canoe stern
            smooth_tube(m, o + (V(1.65, 0.48, sz * 0.42) @ Rm.T), jp, 0.065, 0.058, M_GUN, sides=12)
            # Red intake nose ring + white turbine body + yellow hazard band + dark nozzle
            smooth_loft(m, [ring(jp - d_ex * 0.85, 0.24, 0.24, 28, Rj), ring(jp - d_ex * 0.55, 0.32, 0.32, 28, Rj)],
                        M_RED, cap_start=True, cap_end=False)
            smooth_loft(m, [ring(jp - d_ex * 0.55, 0.32, 0.32, 28, Rj), ring(jp + d_ex * 0.15, 0.32, 0.32, 28, Rj)],
                        M_ROCKET, cap_start=False, cap_end=False)
            smooth_loft(m, [ring(jp + d_ex * 0.15, 0.326, 0.326, 28, Rj), ring(jp + d_ex * 0.42, 0.326, 0.326, 28, Rj)],
                        M_HAZARD, cap_start=False, cap_end=False)
            noz = jp + d_ex * 0.82
            smooth_loft(m, [ring(jp + d_ex * 0.42, 0.28, 0.28, 28, Rj), ring(noz, 0.20, 0.20, 28, Rj)],
                        M_GUN, cap_start=False, cap_end=True)

            if blast > 0.05:
                build_flame_tongue(m, noz, d_ex, 2.35 * blast, 0.24 * blast, t, sz * 3.0, M_PLUME_CORE, sway=0.05)
                build_flame_tongue(m, noz + d_ex * 0.05, d_ex, 3.25 * blast, 0.38 * blast, t, sz * 3.0 + 1.2, M_FLAME_OUT, sway=0.10)
                build_flame_tongue(m, noz + d_ex * 0.10, d_ex, 3.65 * blast, 0.46 * blast, t, sz * 3.0 + 2.4, M_FLAME_DEEP, sway=0.14)
                # Spray droplets & billowing smoke behind jets
                rng = np.random.default_rng(int(t * 28) % 53 + (1 if sz > 0 else 2))
                for i in range(18):
                    dt = (t * 3.6 + i * 0.11) % 1.0
                    ep = noz + d_ex * (dt * 3.2 * blast) + V(0, dt * rng.uniform(0.3, 1.5), rng.uniform(-0.6, 0.6) * dt)
                    smooth_ball(m, ep, (0.04, 0.04, 0.07), M_EMBER if i % 3 == 0 else M_SPRAY, sides=8, stacks=4)
        if blast > 0.05:
            pts = [(o[0] + 2.8 + i * 0.65, 0.45 + i * 0.26, o[2] + sin(t * 7 + i) * 0.45) for i in range(9)]
            m.air.emit(np.asarray(pts), 0.48 + 0.36 * blast, 0.45 * blast, 3, 0.6)
    return Rm


def _build_paddle(m, hand_top, tip_pos):
    d = unit(np.asarray(tip_pos, float) - np.asarray(hand_top, float))
    smooth_tube(m, hand_top, tip_pos, 0.028, 0.025, M_WOOD, sides=12)
    blade_c = np.asarray(tip_pos, float) - d * 0.28
    rounded_box(m, blade_c, (0.24, 0.56, 0.026), M_WOOD, R=align(d), bevel=0.35)


def world(m):
    _build_environment(m)


def animate(m, t):
    # Locked words.json timings:
    # 0.054-1.479: "Canoe stuck on a mud bank?"
    # 1.964-2.864: "Shift your weight back,"
    # 3.079-4.104: "rock it side to side,"
    # 4.154-5.554: "and push off with the paddle."
    # 5.829-6.579: "If that doesn't work,"
    # 6.769-8.568: "just strap on twin jet engines." ("twin": 7.494, "jet": 7.794, "engines.": 8.044)
    # Delayed reveal at 7.00s (0.49s before "twin"!), IGNITE at 7.62s -> LAUNCH across the lake to 10.25s!

    if t < 1.75:
        # Shot 1: Red canoe stuck half on wet mud bank, camper kneeling beside it pushing!
        canoe_c = V(0.35, 0.02, 0.55)
        _build_canoe(m, canoe_c, yaw=0.12)
        hip = V(0.65, 1.48, -0.35)
        build_camper(m, hip, -0.05, 0.42, 0.34, 0.14 * sin(t * 6.0),
                     V(0.22, 0.08, -0.65), V(1.05, 0.14, -0.58),
                     V(0.18, 0.72, 0.18), V(1.12, 0.72, 0.18),
                     open_neg_x=True, open_pos_x=True,
                     fwd_neg_x=V(0.2, -0.4, 0.8), fwd_pos_x=V(-0.2, -0.4, 0.8))

    elif t < 7.00:
        # Shot 2: Shift weight back (1.75-2.95), rock side to side (2.95-4.15), push paddle (4.15-5.65), shrug (5.65-7.00)
        shifting = 1.75 <= t < 2.95
        rocking = 2.95 <= t < 4.15
        pushing = 4.15 <= t < 5.65
        shrug = ease(5.65, 6.05, t)

        rock_a = 0.24 * sin((t - 2.95) * 10.5) if rocking else 0.0
        canoe_c = V(0.35 + (0.06 * sin((t - 4.15) * 12.0) if pushing else 0.0), 0.02, 0.55)
        _build_canoe(m, canoe_c, yaw=0.12, roll_a=rock_a)

        # Camper standing/crouched cleanly beside canoe facing bow/paddle
        hip = V(0.85, 1.56 + 0.18 * shrug, -0.42)
        lean = 0.32 - (0.38 if shifting else 0.0) - 0.18 * shrug
        head_pitch = 0.28 - 0.16 * shrug
        head_yaw = 0.22 * sin((t - 5.65) * 8.5) * shrug

        if pushing:
            pp = abs(sin((t - 4.15) * 9.0))
            ht = V(0.45, 1.48 - 0.12 * pp, 0.52)
            tip = V(1.38, 0.10, 1.15)
            _build_paddle(m, ht, tip)
            build_camper(m, hip, -0.15, 0.38, 0.32, 0.0,
                         V(0.42, 0.08, -0.72), V(1.25, 0.14, -0.62),
                         ht, ht + V(0.28, -0.35, 0.22),
                         open_neg_x=False, open_pos_x=False,
                         fwd_neg_x=V(0.3, -0.3, 0.8), fwd_pos_x=V(-0.3, -0.3, 0.8))
        elif shifting or rocking:
            shift_x = -0.35 * sin((t - 1.75) * 3.0) if shifting else 0.0
            build_camper(m, hip + V(shift_x, 0.0, 0.0), -0.05, lean, head_pitch, 0.0,
                         V(0.42, 0.08, -0.72), V(1.25, 0.14, -0.62),
                         V(0.28 + shift_x, 0.82 + 0.18 * sin(rock_a), 0.16),
                         V(1.28 + shift_x, 0.82 - 0.18 * sin(rock_a), 0.16),
                         open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=V(0.2, -0.3, 0.8), fwd_pos_x=V(-0.2, -0.3, 0.8))
        else:
            hn = lerp(V(0.32, 1.25, 0.35), V(-0.18, 2.28, 0.35), shrug)
            hp = lerp(V(1.38, 1.25, 0.35), V(1.88, 2.28, 0.35), shrug)
            build_camper(m, hip, -0.05, lean, head_pitch, head_yaw,
                         V(0.42, 0.08, -0.72), V(1.25, 0.14, -0.62),
                         hn, hp, open_neg_x=True, open_pos_x=True,
                         fwd_neg_x=lerp(V(0.2, -0.2, 0.9), V(-0.78, 0.45, 0.42), shrug),
                         fwd_pos_x=lerp(V(-0.2, -0.2, 0.9), V(0.78, 0.45, 0.42), shrug))

    else:
        # Shot 3: TWIN JET ENGINES (revealed at 7.00s — 0.49s before "twin" at 7.49s!)
        blast = ease(7.62, 7.84, t)
        launch_t = max(0.0, t - 7.85)
        launch_x = -2.85 * (launch_t ** 1.65)
        pitch_up = -0.14 * ease(7.62, 8.20, t)
        canoe_c = V(0.45 + launch_x, 0.06 + 0.08 * blast, 0.45)
        _build_canoe(m, canoe_c, yaw=0.0, roll_a=0.0, pitch_a=pitch_up, with_jets=True, blast=blast, t=t)

        # Camper sitting inside the canoe holding tight onto the wooden gunwales as it launches across the lake!
        hip_c = canoe_c + V(-0.20, 0.56, 0.0)
        build_camper(m, hip_c, -pi * 0.5, -0.22 * blast, 0.06, 0.0,
                     canoe_c + V(-1.25, 0.24, -0.18), canoe_c + V(-1.25, 0.24, 0.18),
                     canoe_c + V(-0.35, 0.66, -0.58), canoe_c + V(-0.35, 0.66, 0.58),
                     open_neg_x=False, open_pos_x=False,
                     fwd_neg_x=V(-0.6, -0.4, -0.4), fwd_pos_x=V(-0.6, -0.4, 0.4))

        if blast > 0.05:
            m.uniforms["flash"] = float(0.18 * blast * (0.86 + 0.16 * sin(t * 32.0)))
            m.uniforms["burst"] = tuple(float(v) for v in canoe_c + V(2.5, 0.6, 0.0))


shot1 = Shot("canoe_hook", 0.0, [
    (0.0, (0.45, 3.20, 8.45), (0.55, 1.05, 0.25), 53),
    (1.75, (0.55, 3.05, 8.00), (0.60, 1.02, 0.35), 52),
], light="noon", shadow=((0.6, 0.8, 0.4), 15.0))

shot2 = Shot("canoe_tutorial", 1.75, [
    (1.75, (0.65, 3.12, 8.15), (0.65, 1.18, 0.35), 52),
    (4.15, (0.85, 3.02, 7.92), (0.72, 1.12, 0.42), 52),
    (5.65, (0.75, 3.08, 8.08), (0.68, 1.18, 0.38), 52),
    (7.00, (0.55, 3.18, 8.38), (0.62, 1.24, 0.32), 53),
], light="noon", shadow=((0.6, 0.8, 0.4), 14.0))

shot3 = Shot("twin_jets", 7.00, [
    (7.00, (0.35, 3.35, 10.65), (0.45, 1.10, 0.45), 57),
    (7.62, (0.35, 3.32, 10.55), (0.45, 1.10, 0.45), 58),
    (7.85, (0.35, 3.35, 10.65), (0.45, 1.10, 0.45), 58, 2.4),
    (8.45, (-0.78, 3.42, 10.85), (-0.78, 1.12, 0.45), 59, -2.0),
    (9.25, (-4.52, 3.48, 11.05), (-4.52, 1.14, 0.45), 59, 1.6),
    (10.25, (-11.63, 3.55, 11.25), (-11.63, 1.16, 0.45), 60),
], light="noon", shadow=((-2.0, 1.0, 0.4), 24.0), rush=((7.60, 8.45),), fast=((8.45, 10.25),))

scene = Scene(
    length=10.25,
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
        (2.15, "click"),
        (3.25, "pass"),
        (3.75, "pass"),
        (4.45, "thump"),
        (4.95, "thump"),
        (5.95, "wind"),
        (7.00, "click"),
        (7.62, "crack"),
        (7.64, "thump"),
        (7.66, "rumble"),
        (7.68, "wind"),
        (8.45, "rumble"),
        (9.25, "rumble"),
    ],
)
