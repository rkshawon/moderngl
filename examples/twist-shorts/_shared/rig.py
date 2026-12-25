"""Shared high-mid-poly realistic 3D character rig & environment primitives for the Twist Shorts series.

Guarantees 100% consistent polygon density, material IDs, and character proportions across every Short.
"""

from math import cos, pi, sin, sqrt
from pathlib import Path
import numpy as np

from engine.core import V, align, eye3, lerp, normals, rot, tilt, unit
from engine.look import Look

_BASE_GLSL = (Path(__file__).parent / "base.glsl").read_text(encoding="utf-8")


def make_shader(extra_cases="", extra_lights="",
                sun_col="vec3(1.26, 0.84, 0.54)",
                sky_fill="vec3(0.30, 0.36, 0.56)",
                ground_bounce="vec3(0.16, 0.12, 0.10)"):
    return (
        _BASE_GLSL
        .replace("__SUN_COL__", sun_col)
        .replace("__SKY_FILL__", sky_fill)
        .replace("__GROUND_BOUNCE__", ground_bounce)
        .replace("__EXTRA_CASES__", extra_cases)
        .replace("__EXTRA_LIGHTS__", extra_lights)
    )

SERIES_LOOK = Look(
    name="midpoly-realistic",
    outline=0.0,
    warmth=0.14,
    saturation=1.08,
    paper=0.0,
)

# Shared core material IDs (81..120 identical across every Short; 121+ reserved for story-specific props)
M_WOOD = 81
M_ROCK = 82
M_GROUND = 83
M_PEAK = 84
M_PINE = 85
M_BARK = 86
M_SKIN = 87
M_VEST = 88
M_SHIRT = 89
M_CAP = 90
M_PANTS = 91
M_BOOT = 92
M_HAIR = 93
M_EYE = 97
M_GOLD = 98
M_METAL = 100
M_RED = 101
M_GUN = 106
M_FLAME_CORE = 107
M_BELT = 109
M_CHAR = 110
M_FLAME_OUT = 111
M_BLUE_FLAME = 112
M_GLOW = 113
M_TENT = 114
M_EMBER = 115
M_FLAME_DEEP = 116
M_GRASS = 117
M_ROCKET = 118
M_HAZARD = 119
M_PLUME_CORE = 120


def flat_tris(m, verts, tris, k, c=0.0):
    v = np.asarray(verts, dtype="f4")
    f = np.asarray(tris, dtype="i4")
    tri_v = v[f]
    e1 = tri_v[:, 1] - tri_v[:, 0]
    e2 = tri_v[:, 2] - tri_v[:, 0]
    fn = unit(np.cross(e1, e2)).astype("f4")
    nf = len(f)
    out = np.empty((nf * 3, 11), "f4")
    pts = tri_v.reshape(-1, 3)
    out[:, :3] = pts
    out[:, 3:6] = np.repeat(fn, 3, axis=0)
    out[:, 6:9] = pts
    out[:, 9] = k
    out[:, 10] = c
    idx = np.arange(nf * 3, dtype="i4") + m.count
    m.v.append(out)
    m.i.append(idx)
    m.count += nf * 3


def smooth_grid(m, pts, k, c=0.0, closed=True, flip=False, n_override=None):
    p = np.asarray(pts, float)
    n = n_override if n_override is not None else normals(p, closed=closed)
    if flip:
        n = -n
    m.add(p, k, c=c, n=n, uv=p, closed=closed)


def ring(center, rx, rz, sides=24, R=eye3, rot_offset=0.0):
    ang = np.linspace(0, 2 * pi, sides, endpoint=False) + rot_offset
    local = np.stack([rx * np.cos(ang), np.zeros(sides), rz * np.sin(ang)], axis=1)
    return local @ R.T + center


def smooth_loft(m, rings, k, c=0.0, cap_start=True, cap_end=True, flip=False):
    closed_rings = [np.vstack([r, r[0:1]]) for r in rings]
    grid = np.stack(closed_rings, axis=0)
    n = normals(grid, closed=True)
    c0 = grid[len(grid) // 2, :-1].mean(axis=0)
    rad = unit(grid[len(grid) // 2, :-1] - c0)
    dot_mean = float(np.mean(np.sum(n[len(grid) // 2, :-1] * rad, axis=1)))
    if (dot_mean < 0 and not flip) or (dot_mean > 0 and flip):
        n = -n
    smooth_grid(m, grid, k, c=c, closed=True, n_override=n)
    N = len(rings[0])
    if cap_start:
        ctr = rings[0].mean(axis=0)
        flat_tris(m, np.vstack([rings[0], ctr]), [(N, (j + 1) % N, j) for j in range(N)], k, c)
    if cap_end:
        ctr = rings[-1].mean(axis=0)
        flat_tris(m, np.vstack([rings[-1], ctr]), [(N, j, (j + 1) % N) for j in range(N)], k, c)


def smooth_tube(m, a, b, ra, rb, k, sides=22, c=0.0, cap=True):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    if np.linalg.norm(d) < 1e-5:
        return
    R = align(d)
    r0 = ring(a, ra, ra, sides, R)
    rm = ring((a + b) * 0.5, (ra + rb) * 0.515, (ra + rb) * 0.515, sides, R)
    r1 = ring(b, rb, rb, sides, R)
    smooth_loft(m, [r0, rm, r1], k, c=c, cap_start=cap, cap_end=cap)


def smooth_ball(m, center, radii, k, sides=24, stacks=14, R=eye3, c=0.0):
    cx, cy, cz = np.asarray(center, float)
    rx, ry, rz = radii
    phi = np.linspace(-pi / 2 + 0.02, pi / 2 - 0.02, stacks)
    ang = np.linspace(0, 2 * pi, sides + 1)
    rr = np.cos(phi)[:, None]
    yy = np.sin(phi)[:, None] * ry
    local = np.stack([
        rx * rr * np.cos(ang)[None, :],
        np.broadcast_to(yy, (stacks, sides + 1)),
        rz * rr * np.sin(ang)[None, :],
    ], axis=-1)
    n_local = unit(local / np.array([rx * rx, ry * ry, rz * rz]))
    world = local @ R.T + np.array([cx, cy, cz])
    wn = unit(n_local @ R.T)
    smooth_grid(m, world, k, c=c, closed=True, n_override=wn)


def rounded_box(m, center, size, k, R=eye3, c=0.0, bevel=0.22):
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    b = min(hx, hy, hz) * bevel
    cx, cy, cz = np.asarray(center, float)

    def rect_ring(y, rx, rz, rad):
        pts = []
        for cx0, cz0, a0 in ((rx - rad, rz - rad, 0.0), (-rx + rad, rz - rad, pi * 0.5),
                             (-rx + rad, -rz + rad, pi), (rx - rad, -rz + rad, pi * 1.5)):
            for a in (a0, a0 + pi * 0.25, a0 + pi * 0.5):
                pts.append([cx0 + rad * cos(a), y, cz0 + rad * sin(a)])
        return np.asarray(pts) @ R.T + np.array([cx, cy, cz])

    rings = [
        rect_ring(-hy, hx * 0.88, hz * 0.88, b * 0.7),
        rect_ring(-hy + b, hx, hz, b),
        rect_ring(hy - b, hx, hz, b),
        rect_ring(hy, hx * 0.88, hz * 0.88, b * 0.7),
    ]
    smooth_loft(m, rings, k, c=c, cap_start=True, cap_end=True)


def ik_two_bone(a, target, l1, l2, pole):
    a = np.asarray(a, float)
    target = np.asarray(target, float)
    d = target - a
    dist = float(np.linalg.norm(d))
    max_d = (l1 + l2) * 0.985
    min_d = abs(l1 - l2) + 0.05
    dist_c = max(min_d, min(max_d, dist))
    dir_v = d / max(dist, 1e-6)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + dist_c * dist_c - l2 * l2) / (2.0 * l1 * dist_c)))
    sin_a = sqrt(max(0.0, 1.0 - cos_a * cos_a))
    p = np.asarray(pole, float) - a
    p_perp = p - dir_v * np.dot(p, dir_v)
    if np.linalg.norm(p_perp) < 1e-5:
        p_perp = V(0, 0, 1)
    return a + dir_v * (l1 * cos_a) + unit(p_perp) * (l1 * sin_a)


def build_hand(m, pos, fwd, up_dir, mat, open_palm=False, grip_r=0.09):
    y = unit(fwd)
    z = unit(np.cross(up_dir, y))
    if np.linalg.norm(z) < 1e-4:
        z = V(0, 0, 1)
    x = np.cross(y, z)
    R = np.column_stack((x, y, z))
    smooth_ball(m, pos, (0.115, 0.125, 0.062), mat, sides=18, stacks=10, R=R)
    if open_palm:
        for fx in (-0.070, -0.023, 0.023, 0.070):
            f0 = pos + (V(fx, 0.09, 0.0) @ R.T)
            f1 = pos + (V(fx, 0.255, 0.025) @ R.T)
            smooth_tube(m, f0, f1, 0.025, 0.020, mat, sides=12)
        t0 = pos + (V(-0.095, -0.02, 0.02) @ R.T)
        t1 = pos + (V(-0.175, 0.115, 0.055) @ R.T)
        smooth_tube(m, t0, t1, 0.027, 0.021, mat, sides=12)
    else:
        for fx in (-0.066, -0.022, 0.022, 0.066):
            f0 = pos + (V(fx, 0.09, 0.0) @ R.T)
            f1 = pos + (V(fx, 0.175, grip_r * 1.1) @ R.T)
            f2 = pos + (V(fx, 0.095, grip_r * 1.6) @ R.T)
            smooth_tube(m, f0, f1, 0.026, 0.023, mat, sides=12)
            smooth_ball(m, f1, (0.024, 0.024, 0.024), mat, sides=10, stacks=6)
            smooth_tube(m, f1, f2, 0.023, 0.019, mat, sides=12)
        t0 = pos + (V(-0.095, 0.0, 0.04) @ R.T)
        t1 = pos + (V(-0.08, 0.115, grip_r * 1.3) @ R.T)
        smooth_tube(m, t0, t1, 0.028, 0.022, mat, sides=12)


def head_center(hip, yaw, lean, head_pitch, head_yaw):
    R_base = rot(yaw)
    R_body = R_base @ tilt(lean)
    R_head = R_body @ rot(head_yaw) @ tilt(head_pitch)
    hip_v = np.asarray(hip, float)
    sh_c = hip_v + (V(0, 1.48, 0.0) @ R_body.T)
    neck_t = sh_c + (V(0, 0.32, 0.05) @ R_body.T)
    return neck_t + (V(0, 0.32, 0.04) @ R_head.T), R_head


def build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                 hand_neg_x, hand_pos_x, open_neg_x=False, open_pos_x=False,
                 fwd_neg_x=None, fwd_pos_x=None):
    """Standard high-mid-poly organic character rig matching campfire-twist exactly."""
    R_base = rot(yaw)
    R_body = R_base @ tilt(lean)
    hip_v = np.asarray(hip, float)

    smooth_ball(m, hip_v, (0.50, 0.28, 0.34), M_PANTS, sides=28, stacks=14, R=R_base)
    belt_r0 = ring(hip_v + (V(0, 0.075, 0.0) @ R_base.T), 0.495, 0.335, sides=28, R=R_base)
    belt_r1 = ring(hip_v + (V(0, 0.19, 0.0) @ R_base.T), 0.498, 0.338, sides=28, R=R_base)
    smooth_loft(m, [belt_r0, belt_r1], M_BELT, cap_start=False, cap_end=False)
    rounded_box(m, hip_v + (V(0, 0.132, 0.346) @ R_base.T), (0.145, 0.115, 0.042), M_GOLD, R=R_base, bevel=0.30)

    hip_neg = hip_v + (V(-0.27, -0.06, 0.0) @ R_base.T)
    hip_pos = hip_v + (V(0.27, -0.06, 0.0) @ R_base.T)
    for h_pt, f_pt, side in ((hip_neg, feet_l, -1), (hip_pos, feet_r, 1)):
        ankle = np.asarray(f_pt, float) + V(0, 0.24, 0)
        pole = h_pt + (V(side * 0.20, 0.20, 2.4) @ R_base.T)
        knee = ik_two_bone(h_pt, ankle, 1.06, 1.02, pole)
        smooth_tube(m, h_pt, knee, 0.235, 0.185, M_PANTS, sides=22)
        smooth_ball(m, knee, (0.185, 0.185, 0.185), M_PANTS, sides=20, stacks=12)
        smooth_tube(m, knee, ankle, 0.180, 0.138, M_PANTS, sides=22)
        smooth_tube(m, ankle, np.asarray(f_pt, float) + V(0, 0.14, 0), 0.150, 0.158, M_BOOT, sides=22)
        toe = np.asarray(f_pt, float) + (V(0, 0.10, 0.38) @ R_base.T)
        boot_c = (np.asarray(f_pt, float) + toe) * 0.5 + V(0, 0.055, 0)
        smooth_ball(m, boot_c, (0.165, 0.118, 0.31), M_BOOT, sides=22, stacks=12, R=R_base)
        smooth_loft(m, [
            ring(boot_c + V(0, -0.052, 0), 0.172, 0.318, sides=20, R=R_base),
            ring(boot_c + V(0, -0.015, 0), 0.170, 0.315, sides=20, R=R_base),
        ], M_BELT, cap_start=True, cap_end=False)

    chest = hip_v + (V(0, 0.90, 0.0) @ R_body.T)
    sh_c = hip_v + (V(0, 1.48, 0.0) @ R_body.T)
    rings = [
        ring(hip_v + (V(0, 0.04, 0) @ R_body.T), 0.48, 0.32, sides=28, R=R_body),
        ring(hip_v + (V(0, 0.28, 0) @ R_body.T), 0.492, 0.33, sides=28, R=R_body),
        ring(hip_v + (V(0, 0.54, 0) @ R_body.T), 0.515, 0.348, sides=28, R=R_body),
        ring(chest + (V(0, 0.05, 0) @ R_body.T), 0.562, 0.362, sides=28, R=R_body),
        ring(chest + (V(0, 0.24, 0) @ R_body.T), 0.605, 0.352, sides=28, R=R_body),
        ring(chest + (V(0, 0.42, 0) @ R_body.T), 0.625, 0.336, sides=28, R=R_body),
        ring(sh_c, 0.618, 0.308, sides=28, R=R_body),
    ]
    smooth_loft(m, rings, M_VEST)

    smooth_ball(m, sh_c + (V(0, 0.02, 0) @ R_body.T), (0.43, 0.18, 0.32), M_SHIRT, sides=24, stacks=12, R=R_body)
    rounded_box(m, chest + (V(0, 0.06, 0.312) @ R_body.T), (0.24, 1.20, 0.075), M_SHIRT, R=R_body, bevel=0.22)
    for sx in (-0.30, 0.30):
        rounded_box(m, chest + (V(sx, -0.22, 0.33) @ R_body.T), (0.25, 0.27, 0.09), M_VEST, R=R_body, bevel=0.28)
        rounded_box(m, chest + (V(sx, -0.09, 0.345) @ R_body.T), (0.26, 0.065, 0.095), M_VEST, R=R_body, bevel=0.32)
        rounded_box(m, chest + (V(sx, 0.18, 0.32) @ R_body.T), (0.21, 0.21, 0.085), M_VEST, R=R_body, bevel=0.28)
        smooth_ball(m, chest + (V(sx, -0.09, 0.398) @ R_body.T), (0.025, 0.025, 0.015), M_GOLD, sides=14, stacks=8, R=R_body)

    neck_b = sh_c + (V(0, 0.02, 0.02) @ R_body.T)
    neck_t = sh_c + (V(0, 0.32, 0.05) @ R_body.T)
    smooth_tube(m, neck_b, neck_t, 0.195, 0.172, M_SKIN, sides=22)

    R_head = R_body @ rot(head_yaw) @ tilt(head_pitch)
    hc = neck_t + (V(0, 0.32, 0.04) @ R_head.T)
    smooth_ball(m, hc, (0.305, 0.365, 0.325), M_SKIN, sides=32, stacks=18, R=R_head)
    smooth_ball(m, hc + (V(0, -0.17, 0.09) @ R_head.T), (0.24, 0.125, 0.21), M_HAIR, sides=24, stacks=12, R=R_head)
    smooth_tube(m, hc + (V(0, 0.06, 0.29) @ R_head.T), hc + (V(0, -0.05, 0.345) @ R_head.T), 0.036, 0.046, M_SKIN, sides=16)
    smooth_ball(m, hc + (V(0, -0.05, 0.342) @ R_head.T), (0.046, 0.038, 0.036), M_SKIN, sides=14, stacks=8, R=R_head)
    for sx in (-0.108, 0.108):
        smooth_ball(m, hc + (V(sx, 0.068, 0.278) @ R_head.T), (0.038, 0.028, 0.026), M_EYE, sides=16, stacks=10, R=R_head)
        smooth_tube(m, hc + (V(sx - 0.045, 0.125, 0.292) @ R_head.T), hc + (V(sx + 0.045, 0.122, 0.292) @ R_head.T), 0.020, 0.017, M_HAIR, sides=12)
    for sx in (-0.30, 0.30):
        smooth_ball(m, hc + (V(sx, 0.01, -0.01) @ R_head.T), (0.042, 0.088, 0.055), M_SKIN, sides=14, stacks=9, R=R_head)
    smooth_ball(m, hc + (V(0, 0.04, -0.175) @ R_head.T), (0.295, 0.195, 0.175), M_HAIR, sides=24, stacks=12, R=R_head)
    smooth_ball(m, hc + (V(0, 0.175, -0.01) @ R_head.T), (0.345, 0.238, 0.365), M_CAP, sides=28, stacks=14, R=R_head)
    brim_pts = []
    for t_b in np.linspace(-1, 1, 15):
        bx = t_b * 0.27
        by = -0.035 * (t_b * t_b)
        bz_back, bz_front = 0.18, 0.56 - 0.12 * (t_b * t_b)
        Rm = (R_head @ tilt(0.14)).T
        brim_pts.append([V(bx, by + 0.15, bz_back) @ Rm + hc, V(bx, by + 0.115, bz_front) @ Rm + hc])
    for i in range(len(brim_pts) - 1):
        p0, p1 = brim_pts[i]
        p2, p3 = brim_pts[i + 1]
        th = V(0, 0.028, 0) @ (R_head @ tilt(0.14)).T
        flat_tris(m, [p0, p1, p2, p3, p0 + th, p1 + th, p2 + th, p3 + th],
                  [(4, 5, 6), (5, 7, 6), (0, 2, 1), (1, 2, 3), (1, 3, 5), (5, 3, 7)], M_CAP)

    sh_neg = sh_c + (V(-0.62, -0.06, 0.0) @ R_body.T)
    sh_pos = sh_c + (V(0.62, -0.06, 0.0) @ R_body.T)
    for sh, target, side, open_p, h_fwd in (
        (sh_neg, hand_neg_x, -1, open_neg_x, fwd_neg_x),
        (sh_pos, hand_pos_x, 1, open_pos_x, fwd_pos_x),
    ):
        pole = sh + (V(side * 1.25, -0.55, -0.45) @ R_body.T)
        elbow = ik_two_bone(sh, target, 0.92, 0.88, pole)
        smooth_ball(m, sh, (0.235, 0.235, 0.225), M_SHIRT, sides=22, stacks=12)
        smooth_tube(m, sh, elbow, 0.192, 0.155, M_SHIRT, sides=22)
        smooth_ball(m, elbow, (0.148, 0.148, 0.148), M_SHIRT, sides=20, stacks=12)
        cuff_end = lerp(elbow, target, 0.20)
        smooth_tube(m, elbow, cuff_end, 0.156, 0.152, M_SHIRT, sides=22)
        smooth_tube(m, cuff_end, target, 0.132, 0.098, M_SKIN, sides=22)
        fwd = h_fwd if h_fwd is not None else unit(np.asarray(target, float) - elbow)
        build_hand(m, np.asarray(target, float), fwd, V(0, 1, 0), M_SKIN, open_palm=open_p)


def build_rock(m, pos, radii, seed=0, mat=M_ROCK):
    rng = np.random.default_rng(seed)
    rx, ry, rz = radii
    sides = 16
    stacks = 9
    rings = []
    base_ang = np.linspace(0, 2 * pi, sides, endpoint=False)
    ridge = 1.0 + 0.11 * np.sin(base_ang * 3.0 + rng.uniform(0, 6)) + 0.06 * np.cos(base_ang * 5.0 + rng.uniform(0, 6))
    for i in range(1, stacks):
        phi = -pi / 2 + pi * i / stacks
        rr = cos(phi)
        yy = sin(phi) * ry
        jit = ridge * rng.uniform(0.94, 1.06, sides)
        pts = np.stack([rx * rr * jit * np.cos(base_ang), np.full(sides, yy) * rng.uniform(0.94, 1.05, sides),
                        rz * rr * jit * np.sin(base_ang)], axis=1)
        rings.append(pts + pos)
    smooth_loft(m, rings, mat, c=float(seed % 4), cap_start=True, cap_end=True)


def build_pine_tree(m, pos, h, seed=0):
    rng = np.random.default_rng(seed)
    base = np.asarray(pos, float)
    trunk_h = h * 0.25
    smooth_tube(m, base, base + V(0, trunk_h + 0.55, 0), h * 0.056, h * 0.026, M_BARK, sides=16)
    tiers = 7
    for i in range(tiers):
        f = i / tiers
        y0 = base[1] + trunk_h + f * h * 0.58
        y1 = y0 + h * (0.34 - 0.026 * i)
        r = h * (0.37 - 0.046 * i) * rng.uniform(0.92, 1.08)
        sides = 18
        ang = np.linspace(0, 2 * pi, sides, endpoint=False) + rng.uniform(0, 0.8)
        jr = np.array([1.10 if j % 2 == 0 else 0.78 for j in range(sides)]) * rng.uniform(0.90, 1.12, sides)
        droop = np.array([-0.16 if j % 2 == 0 else 0.09 for j in range(sides)])
        ring_p = np.stack([
            base[0] + r * jr * np.cos(ang),
            np.full(sides, y0) + droop,
            base[2] + r * jr * np.sin(ang),
        ], axis=1)
        apex = np.array([[base[0] + rng.uniform(-0.06, 0.06), y1, base[2] + rng.uniform(-0.06, 0.06)]])
        verts = np.vstack([ring_p, apex, np.array([[base[0], y0 + 0.16, base[2]]])])
        tris = []
        for j in range(sides):
            jn = (j + 1) % sides
            tris.append((j, jn, sides))
            tris.append((sides + 1, jn, j))
        flat_tris(m, verts, tris, M_PINE, c=float(seed % 5))


def build_peak(m, px, pz, ph, pr, sd, mat=M_PEAK):
    rng = np.random.default_rng(sd)
    sides = 24
    ang = np.linspace(0, 2 * pi, sides, endpoint=False)
    ridge_shape = 1.0 + 0.14 * np.sin(ang * 4.0 + sd) + 0.09 * np.cos(ang * 7.0 + sd * 1.7)
    rings = []
    levels = [
        (1.00, -0.6, 0.08),
        (0.76, ph * 0.28, 0.10),
        (0.54, ph * 0.54, 0.12),
        (0.32, ph * 0.76, 0.12),
        (0.14, ph * 0.91, 0.10),
    ]
    for k, (rf, hf, jit) in enumerate(levels):
        rr = pr * rf * ridge_shape * rng.uniform(1.0 - jit, 1.0 + jit, sides)
        yy = np.full(sides, hf) + (0.0 if k == 0 else rng.uniform(-1.1, 1.3, sides))
        rings.append(np.stack([px + rr * np.cos(ang + k * 0.09), yy, pz + rr * np.sin(ang + k * 0.09)], axis=1))
    apex = np.array([[px + rng.uniform(-0.8, 0.8), ph, pz + rng.uniform(-0.8, 0.8)]])
    verts = np.vstack([*rings, apex])
    ptris = []
    nr = len(rings)
    for k in range(nr - 1):
        b0 = k * sides
        b1 = (k + 1) * sides
        for j in range(sides):
            jn = (j + 1) % sides
            ptris.append((b0 + j, b1 + j, b0 + jn))
            ptris.append((b0 + jn, b1 + j, b1 + jn))
    bt = (nr - 1) * sides
    for j in range(sides):
        ptris.append((bt + j, nr * sides, bt + (j + 1) % sides))
    flat_tris(m, verts, ptris, mat, c=float(sd % 5))


def build_grass_tuft(m, pos, h=0.45, seed=0, mat=M_GRASS):
    rng = np.random.default_rng(seed)
    o = np.asarray(pos, float)
    for i in range(7):
        ang = (i / 7.0) * 2 * pi + rng.uniform(-0.28, 0.28)
        lean = rng.uniform(0.14, 0.34)
        bh = h * rng.uniform(0.72, 1.28)
        w = 0.042
        side = V(-sin(ang), 0.0, cos(ang))
        out = V(cos(ang), 0.0, sin(ang))
        p0, p1 = o - side * w, o + side * w
        m0 = o + out * (lean * 0.35) + V(0, bh * 0.55, 0) - side * (w * 0.65)
        m1 = o + out * (lean * 0.35) + V(0, bh * 0.55, 0) + side * (w * 0.65)
        tip = o + out * lean + V(0, bh, 0)
        flat_tris(m, [p0, p1, m0, m1, tip], [(0, 1, 2), (1, 3, 2), (2, 3, 4), (0, 2, 1), (1, 2, 3), (2, 4, 3)], mat, c=float(seed % 5))


def build_tent(m, pos, yaw=0.52):
    R = rot(yaw)
    o = np.asarray(pos, float)
    w, h, l = 1.48, 2.08, 2.85
    verts = np.array([
        [-w, 0, -l / 2], [w, 0, -l / 2], [0, h, -l / 2],
        [-w, 0, l / 2], [w, 0, l / 2], [0, h, l / 2],
    ]) @ R.T + o
    tris = [(0, 3, 2), (2, 3, 5), (1, 2, 4), (4, 2, 5), (0, 2, 1), (3, 4, 5)]
    flat_tris(m, verts, tris, M_TENT)
    door = np.array([[-0.68, 0.05, l / 2 + 0.03], [0.68, 0.05, l / 2 + 0.03], [0, h * 0.70, l / 2 + 0.03]]) @ R.T + o
    flat_tris(m, door, [(0, 1, 2), (0, 2, 1)], M_GLOW)
    smooth_tube(m, V(0, h + 0.03, -l / 2 - 0.14) @ R.T + o, V(0, h + 0.03, l / 2 + 0.14) @ R.T + o, 0.042, 0.042, M_METAL, sides=14)
    for sx in (-w, w):
        smooth_tube(m, V(sx, 0, l / 2 + 0.01) @ R.T + o, V(0, h + 0.02, l / 2 + 0.01) @ R.T + o, 0.028, 0.028, M_METAL, sides=10)
    for sz in (-l / 2, l / 2):
        top = V(0, h * 0.92, sz) @ R.T + o
        stake = V(0, 0.04, sz * 1.46) @ R.T + o
        smooth_tube(m, top, stake, 0.012, 0.012, M_WOOD, sides=8)
        smooth_tube(m, stake, stake + V(0, 0.18, 0), 0.026, 0.012, M_GOLD, sides=10)
    pad = V(0.95, 0.125, l / 2 + 0.36) @ R.T + o
    smooth_tube(m, pad - V(0.38, 0, 0) @ R.T, pad + V(0.38, 0, 0) @ R.T, 0.125, 0.125, M_VEST, sides=20)
    for ox in (-0.18, 0.18):
        p0 = pad + V(ox - 0.02, 0, 0) @ R.T
        p1 = pad + V(ox + 0.02, 0, 0) @ R.T
        smooth_tube(m, p0, p1, 0.132, 0.132, M_BELT, sides=18)


def build_lantern(m, pos):
    lp = np.asarray(pos, float)
    smooth_tube(m, lp, lp + V(0, 0.085, 0), 0.145, 0.132, M_GOLD, sides=20)
    smooth_tube(m, lp + V(0, 0.085, 0), lp + V(0, 0.37, 0), 0.106, 0.106, M_GLOW, sides=20)
    smooth_tube(m, lp + V(0, 0.37, 0), lp + V(0, 0.455, 0), 0.155, 0.082, M_GOLD, sides=20)
    for bi in range(4):
        ba = bi * pi * 0.5 + 0.4
        b0 = lp + V(cos(ba) * 0.125, 0.075, sin(ba) * 0.125)
        b1 = lp + V(cos(ba) * 0.125, 0.38, sin(ba) * 0.125)
        smooth_tube(m, b0, b1, 0.010, 0.010, M_GOLD, sides=8)
    arch_pts = [lp + V(cos(a) * 0.14, 0.42 + sin(a) * 0.16, 0.0) for a in np.linspace(0, pi, 9)]
    for i in range(len(arch_pts) - 1):
        smooth_tube(m, arch_pts[i], arch_pts[i + 1], 0.010, 0.010, M_GOLD, sides=8)


def build_mug(m, pos):
    mp = np.asarray(pos, float)
    smooth_tube(m, mp, mp + V(0, 0.145, 0), 0.066, 0.068, M_RED, sides=20)
    smooth_tube(m, mp + V(0, 0.14, 0), mp + V(0, 0.152, 0), 0.070, 0.070, M_METAL, sides=20)
    h_pts = [mp + V(0.062 + sin(a) * 0.044, 0.032 + (a / pi) * 0.082, 0.0) for a in np.linspace(0, pi, 7)]
    for i in range(len(h_pts) - 1):
        smooth_tube(m, h_pts[i], h_pts[i + 1], 0.011, 0.011, M_RED, sides=8)


def build_knife(m, hand_pos, blade_dir):
    d = unit(blade_dir)
    R = align(d)
    o = np.asarray(hand_pos, float)
    smooth_tube(m, o - d * 0.10, o + d * 0.10, 0.036, 0.032, M_WOOD, sides=16)
    smooth_tube(m, o + d * 0.10, o + d * 0.14, 0.040, 0.036, M_GOLD, sides=16)
    rounded_box(m, o + d * 0.31, (0.018, 0.34, 0.072), M_METAL, R=R, bevel=0.35)


def build_flame_tongue(m, base, dir_vec, length, radius, t, phase, k, sway=0.14):
    d = unit(dir_vec)
    up_ref = V(0, 1, 0) if abs(d[1]) < 0.90 else V(0, 0, 1)
    r_ax = unit(np.cross(up_ref, d))
    u_ax = np.cross(d, r_ax)
    R = np.column_stack((r_ax, d, u_ax))
    stations = [(0.00, 0.44), (0.10, 0.84), (0.22, 1.00), (0.36, 0.92), (0.50, 0.78),
                (0.65, 0.58), (0.79, 0.36), (0.91, 0.16), (1.00, 0.02)]
    rings = []
    for f, rf in stations:
        wob_r = sin(t * 19.0 + phase - f * 5.2) * sway * f * length
        wob_u = cos(t * 16.0 + phase * 1.3 - f * 4.4) * sway * 0.65 * f * length
        c = np.asarray(base, float) + d * (f * length) + r_ax * wob_r + u_ax * wob_u
        r = radius * rf * (0.91 + 0.14 * sin(t * 25.0 + phase + f * 3.0))
        rings.append(ring(c, r, r * 0.92, sides=16, R=R))
    smooth_loft(m, rings, k, cap_start=True, cap_end=False)


def build_ground_grid(m, height_fn, xs=None, zs=None, mat=M_GROUND):
    if xs is None:
        xs = np.linspace(-64, 64, 73)
    if zs is None:
        zs = np.linspace(-58, 22, 61)
    grid = np.empty((len(zs), len(xs), 3))
    for iz, z in enumerate(zs):
        for ix, x in enumerate(xs):
            grid[iz, ix] = (x, height_fn(x, z), z)
    tris = []
    W = len(xs)
    for iz in range(len(zs) - 1):
        for ix in range(W - 1):
            a = iz * W + ix
            b, d, e = a + 1, a + W, a + W + 1
            tris.append((a, d, b))
            tris.append((b, d, e))
    flat_tris(m, grid.reshape(-1, 3), tris, mat)
