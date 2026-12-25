"""Higher-poly realistic 3D campfire bamboo-trick Short with rocket-booster-only twist (12.05 s, 9:16)."""

from math import cos, pi, sin, sqrt
from pathlib import Path

import numpy as np

from engine.camera import Shot
from engine.core import V, align, ease, eye3, lerp, normals, rot, tilt, unit
from engine.look import Look
from engine.scene import Scene

SHADER = (Path(__file__).parent / "campfire.glsl").read_text(encoding="utf-8")

# Exact approved mid-poly realistic look from fishing-grip, bumped up in mesh smoothness!
LOOK = Look(
    name="midpoly-realistic",
    outline=0.0,
    warmth=0.14,
    saturation=1.08,
    paper=0.0,
)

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
M_BAMBOO = 121
M_TINDER = 122

PIT_C = V(0.0, 0.0, 1.38)
BAMBOO_C = V(0.0, 0.72, 1.24)


def _flat_tris(m, verts, tris, k, c=0.0):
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


def _smooth_grid(m, pts, k, c=0.0, closed=True, flip=False, n_override=None):
    p = np.asarray(pts, float)
    n = n_override if n_override is not None else normals(p, closed=closed)
    if flip:
        n = -n
    m.add(p, k, c=c, n=n, uv=p, closed=closed)


def _ring(center, rx, rz, sides=24, R=eye3, rot_offset=0.0):
    ang = np.linspace(0, 2 * pi, sides, endpoint=False) + rot_offset
    local = np.stack([rx * np.cos(ang), np.zeros(sides), rz * np.sin(ang)], axis=1)
    return local @ R.T + center


def _smooth_loft(m, rings, k, c=0.0, cap_start=True, cap_end=True, flip=False):
    closed_rings = [np.vstack([r, r[0:1]]) for r in rings]
    grid = np.stack(closed_rings, axis=0)
    n = normals(grid, closed=True)
    c0 = grid[len(grid) // 2, :-1].mean(axis=0)
    rad = unit(grid[len(grid) // 2, :-1] - c0)
    dot_mean = float(np.mean(np.sum(n[len(grid) // 2, :-1] * rad, axis=1)))
    if (dot_mean < 0 and not flip) or (dot_mean > 0 and flip):
        n = -n
    _smooth_grid(m, grid, k, c=c, closed=True, n_override=n)
    N = len(rings[0])
    if cap_start:
        ctr = rings[0].mean(axis=0)
        _flat_tris(m, np.vstack([rings[0], ctr]), [(N, (j + 1) % N, j) for j in range(N)], k, c)
    if cap_end:
        ctr = rings[-1].mean(axis=0)
        _flat_tris(m, np.vstack([rings[-1], ctr]), [(N, j, (j + 1) % N) for j in range(N)], k, c)


def _smooth_tube(m, a, b, ra, rb, k, sides=22, c=0.0, cap=True):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    if np.linalg.norm(d) < 1e-5:
        return
    R = align(d)
    r0 = _ring(a, ra, ra, sides, R)
    rm = _ring((a + b) * 0.5, (ra + rb) * 0.515, (ra + rb) * 0.515, sides, R)
    r1 = _ring(b, rb, rb, sides, R)
    _smooth_loft(m, [r0, rm, r1], k, c=c, cap_start=cap, cap_end=cap)


def _smooth_ball(m, center, radii, k, sides=24, stacks=14, R=eye3, c=0.0):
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
    _smooth_grid(m, world, k, c=c, closed=True, n_override=wn)


def _rounded_box(m, center, size, k, R=eye3, c=0.0, bevel=0.18):
    """Slightly beveled smooth-edged pocket/flap/strap block (no razor-sharp cube edges)."""
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    b = min(hx, hy, hz) * bevel
    cx, cy, cz = np.asarray(center, float)
    # 4-station chamfered prism along Y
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
    _smooth_loft(m, rings, k, c=c, cap_start=True, cap_end=True)


def _ik_two_bone(a, target, l1, l2, pole):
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


def _pine_tree(m, pos, h, seed=0):
    rng = np.random.default_rng(seed)
    base = np.asarray(pos, float)
    trunk_h = h * 0.25
    _smooth_tube(m, base, base + V(0, trunk_h + 0.55, 0), h * 0.056, h * 0.026, M_BARK, sides=16)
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
        ring = np.stack([
            base[0] + r * jr * np.cos(ang),
            np.full(sides, y0) + droop,
            base[2] + r * jr * np.sin(ang),
        ], axis=1)
        apex = np.array([[base[0] + rng.uniform(-0.06, 0.06), y1, base[2] + rng.uniform(-0.06, 0.06)]])
        verts = np.vstack([ring, apex, np.array([[base[0], y0 + 0.16, base[2]]])])
        tris = []
        for j in range(sides):
            jn = (j + 1) % sides
            tris.append((j, jn, sides))
            tris.append((sides + 1, jn, j))
        _flat_tris(m, verts, tris, M_PINE, c=float(seed % 5))


def _rock(m, pos, radii, seed=0):
    """Smooth sculpted granite boulder (16×9 smooth-lofted organic rock)."""
    rng = np.random.default_rng(seed)
    rx, ry, rz = radii
    sides = 16
    stacks = 9
    rings = []
    # Shared angular wobble so adjacent stacks flow naturally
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
    _smooth_loft(m, rings, M_ROCK, c=float(seed % 4), cap_start=True, cap_end=True)


def _ground_h(x, z):
    d = sqrt(x * x + (z - 0.8) ** 2)
    if d < 5.2:
        return 0.0
    rise = (d - 5.2) * 0.10
    return rise + 0.45 * sin(x * 0.14) * cos(z * 0.12) + 0.20 * sin(x * 0.29 + z * 0.24)


def _build_peak(m, px, pz, ph, pr, sd):
    """Higher-detail sculpted alpine peak (24 sides × 5 elevation rings)."""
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
    _flat_tris(m, verts, ptris, M_PEAK, c=float(sd % 5))


def _flame_tongue(m, base, dir_vec, length, radius, t, phase, k, sway=0.14):
    """Smooth high-poly sculpted tapered curved flame tongue (16 sides × 9 stations)."""
    d = unit(dir_vec)
    up_ref = V(0, 1, 0) if abs(d[1]) < 0.90 else V(0, 0, 1)
    r_ax = unit(np.cross(up_ref, d))
    u_ax = np.cross(d, r_ax)
    R = np.column_stack((r_ax, d, u_ax))
    stations = [
        (0.00, 0.44),
        (0.10, 0.84),
        (0.22, 1.00),
        (0.36, 0.92),
        (0.50, 0.78),
        (0.65, 0.58),
        (0.79, 0.36),
        (0.91, 0.16),
        (1.00, 0.02),
    ]
    rings = []
    for f, rf in stations:
        wob_r = sin(t * 19.0 + phase - f * 5.2) * sway * f * length
        wob_u = cos(t * 16.0 + phase * 1.3 - f * 4.4) * sway * 0.65 * f * length
        c = np.asarray(base, float) + d * (f * length) + r_ax * wob_r + u_ax * wob_u
        r = radius * rf * (0.91 + 0.14 * sin(t * 25.0 + phase + f * 3.0))
        rings.append(_ring(c, r, r * 0.92, sides=16, R=R))
    _smooth_loft(m, rings, k, cap_start=True, cap_end=False)


def _grass_tuft(m, pos, h=0.45, seed=0):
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
        _flat_tris(m, [p0, p1, m0, m1, tip], [(0, 1, 2), (1, 3, 2), (2, 3, 4), (0, 2, 1), (1, 2, 3), (2, 4, 3)], M_GRASS, c=float(seed % 5))


def _build_tent(m, pos, yaw=0.52):
    """Cozy orange A-frame camping tent with ridge pole, awning frame, guy-lines, and rolled sleeping pad."""
    R = rot(yaw)
    o = np.asarray(pos, float)
    w, h, l = 1.48, 2.08, 2.85
    verts = np.array([
        [-w, 0, -l / 2], [w, 0, -l / 2], [0, h, -l / 2],
        [-w, 0, l / 2], [w, 0, l / 2], [0, h, l / 2],
    ]) @ R.T + o
    tris = [
        (0, 3, 2), (2, 3, 5),
        (1, 2, 4), (4, 2, 5),
        (0, 2, 1),
        (3, 4, 5),
    ]
    _flat_tris(m, verts, tris, M_TENT)
    door = np.array([[-0.68, 0.05, l / 2 + 0.03], [0.68, 0.05, l / 2 + 0.03], [0, h * 0.70, l / 2 + 0.03]]) @ R.T + o
    _flat_tris(m, door, [(0, 1, 2), (0, 2, 1)], M_GLOW)
    # Ridge pole + front A-frame poles
    _smooth_tube(m, V(0, h + 0.03, -l / 2 - 0.14) @ R.T + o, V(0, h + 0.03, l / 2 + 0.14) @ R.T + o, 0.042, 0.042, M_METAL, sides=14)
    for sx in (-w, w):
        _smooth_tube(m, V(sx, 0, l / 2 + 0.01) @ R.T + o, V(0, h + 0.02, l / 2 + 0.01) @ R.T + o, 0.028, 0.028, M_METAL, sides=10)
    # Guy-lines & brass stakes
    for sz in (-l / 2, l / 2):
        top = V(0, h * 0.92, sz) @ R.T + o
        stake = V(0, 0.04, sz * 1.46) @ R.T + o
        _smooth_tube(m, top, stake, 0.012, 0.012, M_WOOD, sides=8)
        _smooth_tube(m, stake, stake + V(0, 0.18, 0), 0.026, 0.012, M_GOLD, sides=10)
    # Rolled sleeping pad with leather tie straps
    pad = V(0.95, 0.125, l / 2 + 0.36) @ R.T + o
    _smooth_tube(m, pad - V(0.38, 0, 0) @ R.T, pad + V(0.38, 0, 0) @ R.T, 0.125, 0.125, M_VEST, sides=20)
    for ox in (-0.18, 0.18):
        p0 = pad + V(ox - 0.02, 0, 0) @ R.T
        p1 = pad + V(ox + 0.02, 0, 0) @ R.T
        _smooth_tube(m, p0, p1, 0.132, 0.132, M_BELT, sides=18)


def _build_environment(m):
    # Higher-resolution rolling forest clearing ground (73×61 grid)
    xs = np.linspace(-64, 64, 73)
    zs = np.linspace(-58, 22, 61)
    grid = np.empty((len(zs), len(xs), 3))
    for iz, z in enumerate(zs):
        for ix, x in enumerate(xs):
            grid[iz, ix] = (x, _ground_h(x, z), z)
    tris = []
    W = len(xs)
    for iz in range(len(zs) - 1):
        for ix in range(W - 1):
            a = iz * W + ix
            b, d, e = a + 1, a + W, a + W + 1
            tris.append((a, d, b))
            tris.append((b, d, e))
    _flat_tris(m, grid.reshape(-1, 3), tris, M_GROUND)

    # Smooth sculpted stone fire ring around PIT_C
    rng = np.random.default_rng(77)
    for i in range(13):
        ang = (i / 13.0) * 2 * pi
        rp = PIT_C + V(cos(ang) * 0.90, 0.15, sin(ang) * 0.90)
        _rock(m, rp, (rng.uniform(0.22, 0.28), rng.uniform(0.16, 0.22), rng.uniform(0.22, 0.27)), seed=20 + i)
    # Dark ash/charcoal bed inside ring
    _smooth_ball(m, PIT_C + V(0, 0.03, 0), (0.78, 0.095, 0.78), M_CHAR, sides=24, stacks=10)
    # Damp base logs crossed inside pit
    for ang, dz in ((0.45, -0.05), (-0.52, 0.05), (1.42, 0.0)):
        R = rot(ang)
        _smooth_tube(m, PIT_C + V(-0.60, 0.14, dz) @ R.T, PIT_C + V(0.60, 0.16, dz) @ R.T, 0.105, 0.095, M_CHAR, sides=18)

    # Cozy A-frame tent left-back (positioned so rocket booster pops cleanly against dark pines in Shot 3!)
    _build_tent(m, V(-4.25, 0.0, -3.55), yaw=0.66)

    # Tree stump table + detailed brass camp lantern (with cage bars & wire handle) + red mug (with handle)
    stump = V(-1.42, 0.0, 0.72)
    _smooth_tube(m, stump, stump + V(0, 0.62, 0), 0.36, 0.32, M_BARK, sides=22)
    _smooth_tube(m, stump + V(0, 0.62, 0), stump + V(0, 0.645, 0), 0.31, 0.31, M_WOOD, sides=22)
    lp = stump + V(0.0, 0.645, 0.0)
    _smooth_tube(m, lp, lp + V(0, 0.085, 0), 0.145, 0.132, M_GOLD, sides=20)
    _smooth_tube(m, lp + V(0, 0.085, 0), lp + V(0, 0.37, 0), 0.106, 0.106, M_GLOW, sides=20)
    _smooth_tube(m, lp + V(0, 0.37, 0), lp + V(0, 0.455, 0), 0.155, 0.082, M_GOLD, sides=20)
    for bi in range(4):
        ba = bi * pi * 0.5 + 0.4
        b0 = lp + V(cos(ba) * 0.125, 0.075, sin(ba) * 0.125)
        b1 = lp + V(cos(ba) * 0.125, 0.38, sin(ba) * 0.125)
        _smooth_tube(m, b0, b1, 0.010, 0.010, M_GOLD, sides=8)
    # Lantern bail arch
    arch_pts = [lp + V(cos(a) * 0.14, 0.42 + sin(a) * 0.16, 0.0) for a in np.linspace(0, pi, 9)]
    for i in range(len(arch_pts) - 1):
        _smooth_tube(m, arch_pts[i], arch_pts[i + 1], 0.010, 0.010, M_GOLD, sides=8)
    # Red camp mug with metal rim & loop handle
    mp = stump + V(0.19, 0.645, 0.15)
    _smooth_tube(m, mp, mp + V(0, 0.145, 0), 0.066, 0.068, M_RED, sides=20)
    _smooth_tube(m, mp + V(0, 0.14, 0), mp + V(0, 0.152, 0), 0.070, 0.070, M_METAL, sides=20)
    h_pts = [mp + V(0.062 + sin(a) * 0.044, 0.032 + (a / pi) * 0.082, 0.0) for a in np.linspace(0, pi, 7)]
    for i in range(len(h_pts) - 1):
        _smooth_tube(m, h_pts[i], h_pts[i + 1], 0.011, 0.011, M_RED, sides=8)

    # Firewood log stack + log bench
    for row in range(2):
        for col in range(3 - row):
            x = -2.35 + col * 0.24 + row * 0.12
            _smooth_tube(m, V(x, 0.10 + row * 0.18, -0.55), V(x, 0.10 + row * 0.18, 0.15), 0.10, 0.095, M_WOOD, sides=16)
    _smooth_tube(m, V(2.55, 0.24, -2.35), V(3.85, 0.24, -1.45), 0.24, 0.23, M_BARK, sides=20)

    # Dusk alpine mountain peaks behind clearing
    for px, pz, ph, pr, sd in [
        (-46, -52, 26, 24, 21),
        (-22, -48, 22, 18, 23),
        (-2, -55, 31, 23, 25),
        (22, -50, 25, 21, 27),
        (46, -54, 28, 25, 29),
    ]:
        _build_peak(m, px, pz, ph, pr, sd)

    # Dense pine forest encircling the clearing (including directly behind camper in side-view Shot 3)
    rng_t = np.random.default_rng(42)
    for i in range(88):
        ang = rng_t.uniform(-pi * 1.05, 0.08)
        dist = rng_t.uniform(7.2, 29.0)
        x = cos(ang) * dist
        z = sin(ang) * dist
        if -5.0 < x < -1.6 and -4.8 < z < -0.5:
            continue
        y = _ground_h(x, z)
        _pine_tree(m, V(x, y - 0.18, z), rng_t.uniform(6.2, 12.2), seed=200 + i)

    for i, (px, pz, ph) in enumerate([(-8.2, -3.6, 9.8), (-10.5, 0.8, 10.6), (-7.6, -7.8, 8.8), (-12.5, -5.2, 11.4), (-6.2, -11.5, 9.6)]):
        _pine_tree(m, V(px, _ground_h(px, pz) - 0.18, pz), ph, seed=400 + i)
    for i in range(44):
        ang = rng_t.uniform(0, 2 * pi)
        dist = rng_t.uniform(1.6, 7.6)
        gx, gz = cos(ang) * dist, 1.0 + sin(ang) * dist
        if sqrt(gx * gx + (gz - 1.38) ** 2) < 1.35 or (-4.8 < gx < -1.8 and -3.8 < gz < -0.8):
            continue
        _grass_tuft(m, V(gx, _ground_h(gx, gz), gz), h=rng_t.uniform(0.28, 0.58), seed=600 + i)
    for i, (bx, bz, br) in enumerate([(-4.8, 1.6, (0.65, 0.38, 0.55)), (-5.6, 2.2, (0.42, 0.25, 0.38)), (3.4, -2.2, (0.72, 0.42, 0.62)), (-0.8, -5.8, (0.95, 0.55, 0.78))]):
        _rock(m, V(bx, _ground_h(bx, bz) + 0.08, bz), br, seed=80 + i)


def _split_bamboo_hearth(m, center, length=1.42, r_out=0.17, r_in=0.125, notch_show=0.0):
    """True hollow half-cylinder split bamboo hearth log running along Z with raised nodal ridges & carved cross-notch!"""
    cx, cy, cz = np.asarray(center, float)
    z0, z1 = cz - length * 0.5, cz + length * 0.5
    ang = np.linspace(0.0, pi, 15)  # curved top arch facing up (+Y)
    nz = 15
    zs = np.linspace(z0, z1, nz)
    outer_pts = []
    inner_pts = []
    for z in zs:
        # Raised bamboo nodal ridge rings near z = cz ± 0.44
        node_bump = 0.015 * max(
            max(0.0, 1.0 - abs(z - (cz - 0.44)) / 0.055),
            max(0.0, 1.0 - abs(z - (cz + 0.44)) / 0.055),
        )
        # Carve dipped V-notch at center top once notch_show > 0
        dz = abs(z - cz)
        notch_dip = (0.075 * notch_show * max(0.0, 1.0 - dz / 0.065)) if notch_show > 0.02 else 0.0
        ro = r_out + node_bump
        ri = r_in + node_bump * 0.3
        o_row, i_row = [], []
        for a in ang:
            # Notch cuts sharpest near top crest (sin(a) ≈ 1)
            nd = notch_dip * (sin(a) ** 2)
            o_row.append([cx + cos(a) * ro, cy + sin(a) * (ro - nd), z])
            i_row.append([cx + cos(a) * ri, cy + sin(a) * (ri - nd * 0.5), z])
        outer_pts.append(o_row)
        inner_pts.append(i_row)
    outer_grid = np.asarray(outer_pts, float)
    inner_grid = np.asarray(inner_pts, float)
    _smooth_grid(m, outer_grid, M_BAMBOO, closed=False)
    _smooth_grid(m, inner_grid, M_TINDER, closed=False, flip=True)
    # Build solid rim walls along both split edges + front/back end-caps
    edge_tris = []
    verts = []
    for j in range(nz - 1):
        for side_idx in (0, -1):
            base = len(verts)
            verts.extend([outer_grid[j, side_idx], inner_grid[j, side_idx],
                          outer_grid[j + 1, side_idx], inner_grid[j + 1, side_idx]])
            if side_idx == 0:
                edge_tris.extend([(base, base + 1, base + 2), (base + 1, base + 3, base + 2)])
            else:
                edge_tris.extend([(base, base + 2, base + 1), (base + 1, base + 2, base + 3)])
    for end_idx, rev in ((0, False), (-1, True)):
        for i in range(len(ang) - 1):
            base = len(verts)
            verts.extend([outer_grid[end_idx, i], outer_grid[end_idx, i + 1],
                          inner_grid[end_idx, i], inner_grid[end_idx, i + 1]])
            if rev:
                edge_tris.extend([(base, base + 1, base + 2), (base + 1, base + 3, base + 2)])
            else:
                edge_tris.extend([(base, base + 2, base + 1), (base + 1, base + 2, base + 3)])
    _flat_tris(m, verts, edge_tris, M_BAMBOO)

    # Dark charred V-notch groove right across top crest so the carved notch reads immediately!
    if notch_show > 0.05:
        w = 0.036 + 0.028 * notch_show
        y_top = cy + r_out * 0.90
        _rounded_box(m, V(cx, y_top, cz), (0.28, 0.055 * notch_show, w * 2.1), M_CHAR, bevel=0.25)


def _build_bamboo_saw(m, notch_show=0.0, tinder_show=0.0, saw_x=0.0, saw_y=0.0,
                      saw_on=True, smoke_strength=0.0, ember_strength=0.0, t=0.0):
    """Complete mid-high-poly bamboo fire-saw setup elevated cleanly on two smooth stones at BAMBOO_C."""
    # Two smooth supporting rocks holding the split bamboo hearth with an open gap underneath for dry tinder!
    for sz in (-0.48, 0.48):
        _rock(m, V(BAMBOO_C[0], 0.36, BAMBOO_C[2] + sz), (0.24, 0.36, 0.21), seed=310 if sz < 0 else 311)

    # Split bamboo base hearth log (oriented front-to-back along Z so camera sees hollow interior + notch + tinder!)
    _split_bamboo_hearth(m, BAMBOO_C, length=1.44, r_out=0.17, r_in=0.125, notch_show=notch_show)

    # Dense messy shredded dry tinder nest packed right underneath the notch!
    if tinder_show > 0.04:
        rng = np.random.default_rng(55)
        n_strands = 44
        base_t = V(BAMBOO_C[0], BAMBOO_C[1] - 0.16, BAMBOO_C[2])
        _smooth_ball(m, base_t + V(0, -0.13, 0), (0.16 * tinder_show, 0.08 * tinder_show, 0.15 * tinder_show),
                     M_WOOD, sides=14, stacks=8)
        for i in range(n_strands):
            ang = rng.uniform(0, 2 * pi)
            tilt_a = rng.uniform(-0.55, 0.55)
            d = unit(V(cos(ang), tilt_a, sin(ang)))
            ln = rng.uniform(0.24, 0.48) * tinder_show
            off = V(rng.uniform(-0.18, 0.18), rng.uniform(-0.20, 0.06), rng.uniform(-0.16, 0.16)) * tinder_show
            p0 = base_t + off - d * (ln * 0.5)
            p1 = base_t + off + d * (ln * 0.5)
            _smooth_tube(m, p0, p1, rng.uniform(0.010, 0.018), rng.uniform(0.006, 0.012),
                         M_TINDER if i % 4 else M_WOOD, sides=8)

    # Left-to-right thinner bamboo sawing strip crossing cleanly across the top notch!
    saw_center = V(BAMBOO_C[0] + saw_x, BAMBOO_C[1] + 0.195 + saw_y, BAMBOO_C[2])
    if saw_on:
        p_neg = saw_center + V(-0.62, 0.0, 0.0)
        p_pos = saw_center + V(0.62, 0.0, 0.0)
        # Flattened smooth elliptical bamboo strip profile with nodal rings
        R_strip = align(V(1, 0, 0))
        rings = []
        for fx in np.linspace(-0.62, 0.62, 13):
            bump = 0.008 * max(0.0, 1.0 - abs(abs(fx) - 0.32) / 0.04)
            rings.append(_ring(saw_center + V(fx, 0.0, 0.0), 0.028 + bump, 0.056 + bump, sides=16, R=R_strip))
        _smooth_loft(m, rings, M_BAMBOO, cap_start=True, cap_end=True)
    else:
        p_neg = saw_center + V(-0.62, 0.0, 0.0)
        p_pos = saw_center + V(0.62, 0.0, 0.0)

    # Glowing tiny ember deep inside notch/tinder once friction heats up!
    if ember_strength > 0.03:
        ep = BAMBOO_C + V(0.0, 0.02, 0.04)
        er = 0.045 + 0.055 * ember_strength * (0.85 + 0.25 * sin(t * 24.0))
        _smooth_ball(m, ep, (er, er * 1.1, er), M_EMBER, sides=14, stacks=8)
        m.uniforms["flash"] = float(0.08 * ember_strength)
        m.uniforms["burst"] = tuple(float(v) for v in ep)

    # Thin wisps of grey friction smoke curling up right out of the carved notch!
    if smoke_strength > 0.03:
        pts = [(BAMBOO_C[0] + sin(t * 4.2 + i * 0.9) * 0.11,
                BAMBOO_C[1] + 0.14 + ((t * 1.1 + i * 0.24) % 1.45),
                BAMBOO_C[2] + cos(t * 3.1 + i) * 0.08) for i in range(8)]
        m.air.emit(np.asarray(pts), 0.18 + 0.14 * smoke_strength, 0.36 * smoke_strength, 3, 0.38)
    return p_neg, p_pos


def _build_carving_knife(m, hand_pos, blade_dir):
    """Crisp steel bushcraft knife clearly visible during 'Carve a notch' beat."""
    d = unit(blade_dir)
    R = align(d)
    o = np.asarray(hand_pos, float)
    _smooth_tube(m, o - d * 0.10, o + d * 0.10, 0.036, 0.032, M_WOOD, sides=16)
    _smooth_tube(m, o + d * 0.10, o + d * 0.14, 0.040, 0.036, M_GOLD, sides=16)
    _rounded_box(m, o + d * 0.31, (0.018, 0.34, 0.072), M_METAL, R=R, bevel=0.35)


def _build_hand(m, pos, fwd, up_dir, mat, open_palm=False, grip_r=0.09):
    y = unit(fwd)
    z = unit(np.cross(up_dir, y))
    if np.linalg.norm(z) < 1e-4:
        z = V(0, 0, 1)
    x = np.cross(y, z)
    R = np.column_stack((x, y, z))
    _smooth_ball(m, pos, (0.115, 0.125, 0.062), mat, sides=18, stacks=10, R=R)
    if open_palm:
        for fx in (-0.070, -0.023, 0.023, 0.070):
            f0 = pos + (V(fx, 0.09, 0.0) @ R.T)
            f1 = pos + (V(fx, 0.255, 0.025) @ R.T)
            _smooth_tube(m, f0, f1, 0.025, 0.020, mat, sides=12)
        t0 = pos + (V(-0.095, -0.02, 0.02) @ R.T)
        t1 = pos + (V(-0.175, 0.115, 0.055) @ R.T)
        _smooth_tube(m, t0, t1, 0.027, 0.021, mat, sides=12)
    else:
        for fx in (-0.066, -0.022, 0.022, 0.066):
            f0 = pos + (V(fx, 0.09, 0.0) @ R.T)
            f1 = pos + (V(fx, 0.175, grip_r * 1.1) @ R.T)
            f2 = pos + (V(fx, 0.095, grip_r * 1.6) @ R.T)
            _smooth_tube(m, f0, f1, 0.026, 0.023, mat, sides=12)
            _smooth_ball(m, f1, (0.024, 0.024, 0.024), mat, sides=10, stacks=6)
            _smooth_tube(m, f1, f2, 0.023, 0.019, mat, sides=12)
        t0 = pos + (V(-0.095, 0.0, 0.04) @ R.T)
        t1 = pos + (V(-0.08, 0.115, grip_r * 1.3) @ R.T)
        _smooth_tube(m, t0, t1, 0.028, 0.022, mat, sides=12)


def _build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                  hand_neg_x, hand_pos_x, open_neg_x=False, open_pos_x=False,
                  fwd_neg_x=None, fwd_pos_x=None):
    """Upgraded higher-poly smooth organic camper rig (maintaining exact approved fishing-grip character look!)."""
    R_base = rot(yaw)
    R_body = R_base @ tilt(lean)
    hip_v = np.asarray(hip, float)

    _smooth_ball(m, hip_v, (0.50, 0.28, 0.34), M_PANTS, sides=28, stacks=14, R=R_base)
    belt_r0 = _ring(hip_v + (V(0, 0.075, 0.0) @ R_base.T), 0.495, 0.335, sides=28, R=R_base)
    belt_r1 = _ring(hip_v + (V(0, 0.19, 0.0) @ R_base.T), 0.498, 0.338, sides=28, R=R_base)
    _smooth_loft(m, [belt_r0, belt_r1], M_BELT, cap_start=False, cap_end=False)
    _rounded_box(m, hip_v + (V(0, 0.132, 0.346) @ R_base.T), (0.145, 0.115, 0.042), M_GOLD, R=R_base, bevel=0.30)

    hip_neg = hip_v + (V(-0.27, -0.06, 0.0) @ R_base.T)
    hip_pos = hip_v + (V(0.27, -0.06, 0.0) @ R_base.T)
    for h_pt, f_pt, side in ((hip_neg, feet_l, -1), (hip_pos, feet_r, 1)):
        ankle = np.asarray(f_pt, float) + V(0, 0.24, 0)
        pole = h_pt + (V(side * 0.20, 0.20, 2.4) @ R_base.T)
        knee = _ik_two_bone(h_pt, ankle, 1.06, 1.02, pole)
        _smooth_tube(m, h_pt, knee, 0.235, 0.185, M_PANTS, sides=22)
        _smooth_ball(m, knee, (0.185, 0.185, 0.185), M_PANTS, sides=20, stacks=12)
        _smooth_tube(m, knee, ankle, 0.180, 0.138, M_PANTS, sides=22)
        _smooth_tube(m, ankle, np.asarray(f_pt, float) + V(0, 0.14, 0), 0.150, 0.158, M_BOOT, sides=22)
        toe = np.asarray(f_pt, float) + (V(0, 0.10, 0.38) @ R_base.T)
        boot_c = (np.asarray(f_pt, float) + toe) * 0.5 + V(0, 0.055, 0)
        _smooth_ball(m, boot_c, (0.165, 0.118, 0.31), M_BOOT, sides=22, stacks=12, R=R_base)
        # Subtle boot sole welt ring
        _smooth_loft(m, [
            _ring(boot_c + V(0, -0.052, 0), 0.172, 0.318, sides=20, R=R_base),
            _ring(boot_c + V(0, -0.015, 0), 0.170, 0.315, sides=20, R=R_base),
        ], M_BELT, cap_start=True, cap_end=False)

    chest = hip_v + (V(0, 0.90, 0.0) @ R_body.T)
    sh_c = hip_v + (V(0, 1.48, 0.0) @ R_body.T)
    rings = [
        _ring(hip_v + (V(0, 0.04, 0) @ R_body.T), 0.48, 0.32, sides=28, R=R_body),
        _ring(hip_v + (V(0, 0.28, 0) @ R_body.T), 0.492, 0.33, sides=28, R=R_body),
        _ring(hip_v + (V(0, 0.54, 0) @ R_body.T), 0.515, 0.348, sides=28, R=R_body),
        _ring(chest + (V(0, 0.05, 0) @ R_body.T), 0.562, 0.362, sides=28, R=R_body),
        _ring(chest + (V(0, 0.24, 0) @ R_body.T), 0.605, 0.352, sides=28, R=R_body),
        _ring(chest + (V(0, 0.42, 0) @ R_body.T), 0.625, 0.336, sides=28, R=R_body),
        _ring(sh_c, 0.618, 0.308, sides=28, R=R_body),
    ]
    _smooth_loft(m, rings, M_VEST)

    _smooth_ball(m, sh_c + (V(0, 0.02, 0) @ R_body.T), (0.43, 0.18, 0.32), M_SHIRT, sides=24, stacks=12, R=R_body)
    _rounded_box(m, chest + (V(0, 0.06, 0.312) @ R_body.T), (0.24, 1.20, 0.075), M_SHIRT, R=R_body, bevel=0.22)
    for sx in (-0.30, 0.30):
        _rounded_box(m, chest + (V(sx, -0.22, 0.33) @ R_body.T), (0.25, 0.27, 0.09), M_VEST, R=R_body, bevel=0.28)
        _rounded_box(m, chest + (V(sx, -0.09, 0.345) @ R_body.T), (0.26, 0.065, 0.095), M_VEST, R=R_body, bevel=0.32)
        _rounded_box(m, chest + (V(sx, 0.18, 0.32) @ R_body.T), (0.21, 0.21, 0.085), M_VEST, R=R_body, bevel=0.28)
        _smooth_ball(m, chest + (V(sx, -0.09, 0.398) @ R_body.T), (0.025, 0.025, 0.015), M_GOLD, sides=14, stacks=8, R=R_body)

    neck_b = sh_c + (V(0, 0.02, 0.02) @ R_body.T)
    neck_t = sh_c + (V(0, 0.32, 0.05) @ R_body.T)
    _smooth_tube(m, neck_b, neck_t, 0.195, 0.172, M_SKIN, sides=22)

    R_head = R_body @ rot(head_yaw) @ tilt(head_pitch)
    hc = neck_t + (V(0, 0.32, 0.04) @ R_head.T)
    _smooth_ball(m, hc, (0.305, 0.365, 0.325), M_SKIN, sides=32, stacks=18, R=R_head)
    _smooth_ball(m, hc + (V(0, -0.17, 0.09) @ R_head.T), (0.24, 0.125, 0.21), M_HAIR, sides=24, stacks=12, R=R_head)
    _smooth_tube(m, hc + (V(0, 0.06, 0.29) @ R_head.T), hc + (V(0, -0.05, 0.345) @ R_head.T), 0.036, 0.046, M_SKIN, sides=16)
    _smooth_ball(m, hc + (V(0, -0.05, 0.342) @ R_head.T), (0.046, 0.038, 0.036), M_SKIN, sides=14, stacks=8, R=R_head)
    for sx in (-0.108, 0.108):
        _smooth_ball(m, hc + (V(sx, 0.068, 0.278) @ R_head.T), (0.038, 0.028, 0.026), M_EYE, sides=16, stacks=10, R=R_head)
        _smooth_tube(m, hc + (V(sx - 0.045, 0.125, 0.292) @ R_head.T), hc + (V(sx + 0.045, 0.122, 0.292) @ R_head.T), 0.020, 0.017, M_HAIR, sides=12)
    for sx in (-0.30, 0.30):
        _smooth_ball(m, hc + (V(sx, 0.01, -0.01) @ R_head.T), (0.042, 0.088, 0.055), M_SKIN, sides=14, stacks=9, R=R_head)
    _smooth_ball(m, hc + (V(0, 0.04, -0.175) @ R_head.T), (0.295, 0.195, 0.175), M_HAIR, sides=24, stacks=12, R=R_head)
    _smooth_ball(m, hc + (V(0, 0.175, -0.01) @ R_head.T), (0.345, 0.238, 0.365), M_CAP, sides=28, stacks=14, R=R_head)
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
        _flat_tris(m, [p0, p1, p2, p3, p0 + th, p1 + th, p2 + th, p3 + th],
                   [(4, 5, 6), (5, 7, 6), (0, 2, 1), (1, 2, 3), (1, 3, 5), (5, 3, 7)], M_CAP)

    sh_neg = sh_c + (V(-0.62, -0.06, 0.0) @ R_body.T)
    sh_pos = sh_c + (V(0.62, -0.06, 0.0) @ R_body.T)
    for sh, target, side, open_p, h_fwd in (
        (sh_neg, hand_neg_x, -1, open_neg_x, fwd_neg_x),
        (sh_pos, hand_pos_x, 1, open_pos_x, fwd_pos_x),
    ):
        pole = sh + (V(side * 1.25, -0.55, -0.45) @ R_body.T)
        elbow = _ik_two_bone(sh, target, 0.92, 0.88, pole)
        _smooth_ball(m, sh, (0.235, 0.235, 0.225), M_SHIRT, sides=22, stacks=12)
        _smooth_tube(m, sh, elbow, 0.192, 0.155, M_SHIRT, sides=22)
        _smooth_ball(m, elbow, (0.148, 0.148, 0.148), M_SHIRT, sides=20, stacks=12)
        cuff_end = lerp(elbow, target, 0.20)
        _smooth_tube(m, elbow, cuff_end, 0.156, 0.152, M_SHIRT, sides=22)
        _smooth_tube(m, cuff_end, target, 0.132, 0.098, M_SKIN, sides=22)
        fwd = h_fwd if h_fwd is not None else unit(np.asarray(target, float) - elbow)
        _build_hand(m, np.asarray(target, float), fwd, V(0, 1, 0), M_SKIN, open_palm=open_p)


def _build_rocket_booster(m, base_pos, aim_dir, t, blast=0.0):
    """High-detail solid rocket booster on steel A-frame tripod with cradle ring, rivets & Mach-diamond plume!"""
    d = unit(aim_dir)
    up_ref = V(0, 1, 0) if abs(d[1]) < 0.92 else V(0, 0, 1)
    r_ax = unit(np.cross(up_ref, d))
    u_ax = np.cross(d, r_ax)
    R = np.column_stack((r_ax, d, u_ax))
    o = np.asarray(base_pos, float)

    # Sturdy dark steel A-frame tripod legs anchored to y=0 + cradle collar
    for sx in (-0.52, 0.52):
        _smooth_tube(m, o + r_ax * sx * 0.68, V(o[0] + r_ax[0] * sx * 1.48, 0.0, o[2] + r_ax[2] * sx * 1.48 - 0.35), 0.062, 0.052, M_GUN, sides=14)
    _smooth_tube(m, o - d * 0.58, V(o[0] - d[0] * 0.88, 0.0, o[2] - d[2] * 0.88), 0.062, 0.052, M_GUN, sides=14)
    _smooth_loft(m, [_ring(o - d * 0.14, 0.448, 0.448, 32, R), _ring(o + d * 0.14, 0.448, 0.448, 32, R)], M_GUN, cap_start=False, cap_end=False)

    # Rocket fuselage body (facing exhaust along +d toward PIT_C)
    noz = o + d * 0.96
    aft = o + d * 0.50
    mid = o - d * 0.72
    fwd = o - d * 1.38
    nose = o - d * 2.10

    _smooth_loft(m, [
        _ring(nose, 0.025, 0.025, 32, R),
        _ring(lerp(nose, fwd, 0.32), 0.17, 0.17, 32, R),
        _ring(lerp(nose, fwd, 0.65), 0.31, 0.31, 32, R),
        _ring(fwd, 0.42, 0.42, 32, R),
    ], M_RED, cap_start=True, cap_end=False)
    _smooth_loft(m, [_ring(fwd, 0.42, 0.42, 32, R), _ring(mid, 0.42, 0.42, 32, R)], M_ROCKET, cap_start=False, cap_end=False)
    _smooth_loft(m, [_ring(mid, 0.426, 0.426, 32, R), _ring(lerp(mid, aft, 0.28), 0.426, 0.426, 32, R)], M_HAZARD, cap_start=False, cap_end=False)
    _smooth_loft(m, [_ring(lerp(mid, aft, 0.28), 0.42, 0.42, 32, R), _ring(aft, 0.42, 0.42, 32, R)], M_ROCKET, cap_start=False, cap_end=False)
    # Brass seam rivet collar near forward seam
    for ri in range(12):
        ra = (ri / 12.0) * 2 * pi
        rp = fwd + (r_ax * cos(ra) + u_ax * sin(ra)) * 0.425
        _smooth_ball(m, rp, (0.022, 0.022, 0.022), M_GOLD, sides=8, stacks=5)
    # 4 stabilizer fins near nozzle end
    for ang in (0.0, pi / 2, pi, 3 * pi / 2):
        fd = r_ax * cos(ang) + u_ax * sin(ang)
        p0 = aft - d * 0.12 + fd * 0.38
        p1 = aft - d * 0.68 + fd * 0.38
        p2 = aft - d * 0.06 + fd * 0.88
        p3 = aft + d * 0.05 + fd * 0.82
        th = (np.cross(d, fd)) * 0.028
        _flat_tris(m, [p0 + th, p1 + th, p2 + th, p3 + th, p0 - th, p1 - th, p2 - th, p3 - th],
                   [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 3, 7), (0, 7, 4), (1, 5, 6), (1, 6, 2)], M_RED)
    # Smooth parabolic bell nozzle
    _smooth_loft(m, [
        _ring(aft, 0.36, 0.36, 32, R),
        _ring(lerp(aft, noz, 0.25), 0.21, 0.21, 32, R),
        _ring(lerp(aft, noz, 0.55), 0.35, 0.35, 32, R),
        _ring(lerp(aft, noz, 0.80), 0.44, 0.44, 32, R),
        _ring(noz, 0.48, 0.48, 32, R),
    ], M_GUN, cap_start=False, cap_end=True)

    if blast > 0.05:
        rng = np.random.default_rng(int(t * 30) % 101 + 3)
        _flame_tongue(m, noz, d, 2.45 * blast, 0.36 * blast, t, 0.0, M_PLUME_CORE, sway=0.05)
        for dm in (0.35, 0.88, 1.42):
            _smooth_ball(m, noz + d * (dm * blast), (0.24 * blast, 0.24 * blast, 0.16 * blast), M_PLUME_CORE, sides=16, stacks=9, R=R)
        _flame_tongue(m, noz + d * 0.04, d, 3.35 * blast, 0.56 * blast, t, 1.1, M_FLAME_OUT, sway=0.11)
        _flame_tongue(m, noz + d * 0.08, d + u_ax * 0.08, 3.75 * blast, 0.68 * blast, t, 2.6, M_FLAME_DEEP, sway=0.15)
        for i in range(4):
            off = r_ax * sin(t * 25.0 + i * 1.9) * 0.24 + u_ax * (0.14 + 0.12 * i)
            _flame_tongue(m, noz + d * (0.7 + 0.55 * i) * blast + off, d + u_ax * 0.32, 1.38 * blast, 0.28 * blast, t, i * 2.1, M_FLAME_OUT if i % 2 else M_FLAME_DEEP, sway=0.22)
        for i in range(44):
            dt = (t * 3.8 + i * 0.09) % 1.0
            sp = rng.uniform(0.35, 1.95)
            ang = rng.uniform(0, 2 * pi)
            ep = noz + d * (dt * 3.8 * blast) + (r_ax * cos(ang) + u_ax * sin(ang)) * (dt * sp) + V(0, dt * 1.4, 0)
            _smooth_ball(m, ep, (0.024, 0.024, 0.055), M_EMBER if i % 3 else M_FLAME_CORE, sides=8, stacks=5, R=R)
        pts = [noz + d * (0.6 + i * 0.55) + V(sin(t * 6 + i) * 0.45, 0.35 + i * 0.38, cos(t * 5 + i) * 0.35) for i in range(10)]
        m.air.emit(np.asarray(pts), 0.45 + 0.38 * blast, 0.44 * blast, 3, 0.6)
    return noz


def _build_roaring_campfire(m, t, strength):
    """High-poly sculpted multi-tongue roaring campfire."""
    if strength <= 0.02:
        return
    for i in range(9):
        ang = (i / 9.0) * 2 * pi + 0.2
        r = 0.22 + 0.18 * (i % 2)
        _smooth_ball(m, PIT_C + V(cos(ang) * r, 0.14, sin(ang) * r), (0.14, 0.08, 0.12), M_EMBER, sides=12, stacks=7)
    for i in range(6):
        ang = (i / 6.0) * 2 * pi + 0.3
        base = PIT_C + V(cos(ang) * 0.24, 0.22, sin(ang) * 0.24)
        dv = unit(V(cos(ang) * 0.22, 1.0, sin(ang) * 0.22))
        _flame_tongue(m, base, dv, (1.48 + 0.35 * (i % 2)) * strength, 0.26 * strength, t, i * 1.3, M_FLAME_DEEP, sway=0.16)
    for i in range(4):
        ang = (i / 4.0) * 2 * pi + 0.7
        base = PIT_C + V(cos(ang) * 0.12, 0.26, sin(ang) * 0.12)
        _flame_tongue(m, base, V(cos(ang) * 0.1, 1.0, sin(ang) * 0.1), 1.98 * strength, 0.22 * strength, t, 4.0 + i * 1.7, M_FLAME_OUT, sway=0.14)
    _flame_tongue(m, PIT_C + V(0, 0.24, 0), V(0, 1, 0), 1.52 * strength, 0.20 * strength, t, 2.2, M_FLAME_CORE, sway=0.10)
    pts = [(PIT_C[0] + sin(t * 4 + i) * 0.32, 1.55 + i * 0.45, PIT_C[2] + cos(t * 3 + i) * 0.26) for i in range(7)]
    m.air.emit(np.asarray(pts), 0.34 + 0.26 * strength, 0.32 * strength, 3, 0.5)


def world(m):
    _build_environment(m)


def animate(m, t):
    # Locked words.json timings:
    # 0.058-2.058: "Campfire won't light without matches?"
    # 2.508-3.758: "Try the bamboo trick."
    # 4.093-4.818: "Carve a notch,"
    # 5.033-6.258: "pack dry tinder underneath,"
    # 6.308-8.083: "and saw fast until it smokes."
    # 8.333-9.083: "If that doesn't work,"
    # 9.273-10.527: "just use a rocket booster." ("rocket": 9.723)
    # 9.68-12.05: MASSIVE rocket booster ignition + campfire roar -> hard cut at 12.05!

    yaw = 0.04
    feet_l = V(-0.48, 0.0, -0.32)
    feet_r = V(0.48, 0.0, -0.24)

    if t < 2.45:
        # Shot 1: Opening hook ALREADY showing the split bamboo fire-saw rig over the unlit stone pit!
        p_neg, p_pos = _build_bamboo_saw(m, notch_show=0.25, tinder_show=0.0,
                                         saw_x=0.0, saw_y=0.06 + 0.03 * sin(t * 4.5),
                                         saw_on=True, smoke_strength=0.35, ember_strength=0.0, t=t)
        hip = V(0.0, 0.90, -0.08)
        lean = 0.56
        head_pitch = 0.36
        head_yaw = 0.14 * sin(t * 6.0)
        hand_neg = p_neg + V(0.14, 0.03, -0.02)
        hand_pos = p_pos + V(-0.14, 0.03, -0.02)
        _build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                      hand_neg, hand_pos, open_neg_x=False, open_pos_x=False,
                      fwd_neg_x=V(0.25, -0.3, 0.9), fwd_pos_x=V(-0.25, -0.3, 0.9))

    elif t < 9.25:
        # Shot 2: Full bamboo fire-saw tutorial + "If that doesn't work," fail shrug (8.25-9.25)!
        # 2.45-4.05: show split bamboo trick ready
        # 4.05-4.95: carve notch (pocket knife sweeps across center crest!)
        # 4.95-6.28: pack dry golden tinder underneath split hearth!
        # 6.28-8.10: saw fast back-and-forth until smoke & tiny ember pulse!
        # 8.10-9.25: ember fizzles out, camper stops & shrugs in frustration as "If that doesn't work," plays!
        notch_show = ease(4.05, 4.70, t)
        tinder_show = ease(4.95, 5.95, t)
        saw_active = ease(6.28, 6.45, t) * (1.0 - ease(7.92, 8.18, t))
        saw_x = 0.25 * sin((t - 6.30) * 26.0) * saw_active
        saw_y = 0.04 if t < 6.25 else 0.0
        carving = 4.05 <= t <= 4.95
        tucking = 4.95 < t < 6.28
        shrug = ease(8.18, 8.52, t)
        smoke_s = ease(6.95, 7.60, t) * (1.0 - 0.35 * ease(8.40, 9.20, t))
        ember_s = ease(7.25, 7.65, t) * (1.0 - ease(7.92, 8.20, t))

        p_neg, p_pos = _build_bamboo_saw(
            m,
            notch_show=max(0.20, notch_show),
            tinder_show=tinder_show,
            saw_x=saw_x,
            saw_y=saw_y,
            saw_on=(not carving and not tucking),
            smoke_strength=smoke_s,
            ember_strength=ember_s,
            t=t,
        )

        hip = V(0.0, 0.88 - 0.04 * saw_active + 0.08 * shrug, -0.06)
        lean = 0.60 + 0.06 * saw_active - 0.16 * shrug
        head_pitch = 0.42 - 0.14 * shrug
        head_yaw = 0.06 * sin(t * 14.0) * saw_active + 0.22 * sin((t - 8.18) * 8.5) * shrug

        if carving:
            ct = (t - 4.05) / 0.90
            hand_neg = V(-0.34, 0.72, 1.08)
            hand_pos = V(0.26 + 0.14 * sin(ct * pi * 5.0), 1.04, 1.24)
            _build_carving_knife(m, hand_pos, V(-0.68, -0.52, 0.08))
            _build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                          hand_neg, hand_pos, open_neg_x=False, open_pos_x=False,
                          fwd_neg_x=V(0.3, -0.3, 0.8), fwd_pos_x=V(-0.65, -0.45, 0.25))
        elif tucking:
            pk = (t - 4.95) / 1.33
            hand_neg = V(-0.36 + 0.10 * sin(pk * pi * 4.0), 0.56, 1.16)
            hand_pos = V(0.36 - 0.10 * sin(pk * pi * 4.0), 0.56, 1.16)
            _build_camper(m, hip, yaw, lean + 0.06, head_pitch + 0.04, 0.0, feet_l, feet_r,
                          hand_neg, hand_pos, open_neg_x=True, open_pos_x=True,
                          fwd_neg_x=V(0.55, -0.25, 0.65), fwd_pos_x=V(-0.55, -0.25, 0.65))
        else:
            hand_neg = lerp(p_neg + V(0.14, 0.03, -0.02), V(-1.02, 1.68, 0.78), shrug)
            hand_pos = lerp(p_pos + V(-0.14, 0.03, -0.02), V(1.02, 1.68, 0.78), shrug)
            is_open = shrug > 0.35
            _build_camper(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                          hand_neg, hand_pos, open_neg_x=is_open, open_pos_x=is_open,
                          fwd_neg_x=lerp(V(0.20, -0.35, 0.9), V(-0.78, 0.45, 0.42), shrug),
                          fwd_pos_x=lerp(V(-0.20, -0.35, 0.9), V(0.78, 0.45, 0.42), shrug))

    else:
        # Shot 3: ROCKET-BOOSTER-ONLY TWIST (revealed at 9.25s — 0.47s before "rocket" at 9.72s!)
        blast = ease(9.70, 9.90, t)
        # Keep split bamboo base resting inside the stone fire ring for continuity!
        _split_bamboo_hearth(m, PIT_C + V(0.0, 0.30, 0.0), length=1.18, r_out=0.14, r_in=0.10, notch_show=1.0)

        rocket_pos = V(-1.12, 1.44, -0.84)
        aim_dir = unit(PIT_C + V(0.0, 0.28, 0.0) - rocket_pos)
        noz = _build_rocket_booster(m, rocket_pos, aim_dir, t, blast=blast)

        # Camper standing solidly behind-right in wide braced stance covering BOTH ears directly in head-local space!
        yaw3 = -0.62
        lean3 = -0.05 * blast
        hp3 = 0.06
        hy3 = -0.18
        hip = V(1.48, 1.94 - 0.05 * blast, -0.88)
        R_head3 = (rot(yaw3) @ tilt(lean3) @ rot(hy3) @ tilt(hp3))
        hc3 = hip + (V(0, 1.48, 0) @ (rot(yaw3) @ tilt(lean3)).T) + (V(0, 0.32, 0.05) @ (rot(yaw3) @ tilt(lean3)).T) + (V(0, 0.32, 0.04) @ R_head3.T)
        fl3 = V(1.22, 0.0, -1.16)
        fr3 = V(1.68, 0.0, -0.52)
        ear_neg = hc3 + (V(-0.36, -0.02, -0.02) @ R_head3.T)
        ear_pos = hc3 + (V(0.36, -0.02, -0.02) @ R_head3.T)
        _build_camper(m, hip, yaw3, lean3, hp3, hy3, fl3, fr3,
                      ear_neg, ear_pos, open_neg_x=True, open_pos_x=True,
                      fwd_neg_x=V(0, 1, 0), fwd_pos_x=V(0, 1, 0))

        if blast > 0.05:
            m.uniforms["flash"] = float(0.22 * blast * (0.86 + 0.16 * sin(t * 34.0)))
            m.uniforms["burst"] = tuple(float(v) for v in lerp(noz, PIT_C + V(0, 0.65, 0), 0.5))
            _build_roaring_campfire(m, t, 1.15 + 0.48 * blast)


# Clean 9:16 framing keeping full camper head, bamboo rig, rocket, and feet cleanly inside frame above captions (~68.5%)
shot1 = Shot("bamboo_hook", 0.0, [
    (0.0, (4.35, 2.55, 6.45), (-0.12, 1.14, 0.45), 50),
    (2.45, (3.85, 2.30, 5.65), (-0.06, 1.12, 0.62), 48),
], light="dusk", shadow=((0.0, 1.0, 0.5), 14.0))

shot2 = Shot("bamboo_trick", 2.45, [
    (2.45, (3.95, 2.42, 5.55), (-0.06, 1.24, 0.72), 48),
    (4.65, (3.45, 2.15, 4.88), (-0.04, 1.18, 0.88), 47),
    (6.25, (3.65, 2.24, 5.10), (-0.04, 1.22, 0.82), 47),
    (8.20, (3.50, 2.18, 4.92), (-0.04, 1.20, 0.86), 47),
    (9.25, (3.78, 2.34, 5.32), (-0.05, 1.28, 0.76), 48),
], light="dusk", shadow=((0.0, 1.0, 0.8), 11.0))

shot3 = Shot("rocket_twist", 9.25, [
    (9.25, (9.45, 3.12, 5.85), (0.34, 1.62, 0.02), 56),
    (9.68, (9.52, 3.18, 5.96), (0.35, 1.64, 0.04), 57),
    (9.90, (9.35, 3.08, 5.75), (0.32, 1.60, 0.02), 56, 2.2),
    (10.32, (9.75, 3.28, 6.15), (0.36, 1.68, 0.06), 58, -2.0),
    (10.90, (9.45, 3.14, 5.90), (0.34, 1.64, 0.04), 57, 2.2),
    (11.50, (9.80, 3.34, 6.28), (0.36, 1.70, 0.08), 58, -1.8),
    (12.10, (9.95, 3.42, 6.40), (0.36, 1.74, 0.10), 59, 1.6),
], light="dusk", shadow=((0.0, 1.4, 0.2), 16.0), rush=((9.68, 10.50),), fast=((10.50, 12.10),))

scene = Scene(
    length=12.10,
    fps=30,
    shots=[shot1, shot2, shot3],
    world=world,
    animate=animate,
    cast=(),
    look=LOOK,
    shader=SHADER,
    music=0.52,
    cues=[
        (0.0, "wind"),
        (2.65, "click"),
        (4.15, "click"),
        (4.55, "click"),
        (5.25, "click"),
        (6.40, "ski"),
        (6.72, "ski"),
        (7.04, "ski"),
        (7.36, "ski"),
        (7.68, "ski"),
        (8.42, "wind"),
        (9.25, "click"),
        (9.70, "crack"),
        (9.70, "thump"),
        (9.72, "rumble"),
        (9.74, "wind"),
        (10.55, "rumble"),
        (11.25, "thump"),
        (11.30, "rumble"),
    ],
)
