"""Stylized mid-poly realistic 3D fishing grip tutorial Short with twist ending (12.82 s, 9:16)."""

from math import cos, pi, sin, sqrt
from pathlib import Path

import numpy as np

from engine.camera import Shot
from engine.core import V, align, ease, eye3, lerp, normals, roll, rot, sat, tilt, unit
from engine.look import Look
from engine.scene import Scene

SHADER = (Path(__file__).parent / "fishing.glsl").read_text(encoding="utf-8")

LOOK = Look(
    name="midpoly-realistic",
    outline=0.0,
    warmth=0.14,
    saturation=1.08,
    paper=0.0,
)

# Material IDs matched to fishing.glsl (all >= 80 -> zero toon outline shell)
M_WATER = 80
M_WOOD = 81
M_ROCK = 82
M_SHORE = 83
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
M_WET_HAND = 94
M_FISH = 95
M_FIN = 96
M_EYE = 97
M_GOLD = 98
M_ROD = 99
M_METAL = 100
M_RED = 101
M_ROPE = 102
M_NET = 103
M_DROP = 104
M_LINE = 105
M_GUN = 106
M_FLASH = 107
M_GRIP = 108
M_BELT = 109

DOCK_Y = 0.48


def _flat_tris(m, verts, tris, k, c=0.0):
    """Add crisp flat-shaded triangles (dock planks, hard edges, peaks, fins)."""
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
    """Add a smooth-shaded mid-poly structured surface `(rows, cols, 3)`."""
    p = np.asarray(pts, float)
    n = n_override if n_override is not None else normals(p, closed=closed)
    if flip:
        n = -n
    m.add(p, k, c=c, n=n, uv=p, closed=closed)


def _ring(center, rx, rz, sides=16, R=eye3, rot_offset=0.0, closed=False):
    ang = np.linspace(0, 2 * pi, sides + (1 if closed else 0), endpoint=not closed) + rot_offset
    local = np.stack([rx * np.cos(ang), np.zeros(len(ang)), rz * np.sin(ang)], axis=1)
    return local @ R.T + center


def _smooth_loft(m, rings, k, c=0.0, cap_start=True, cap_end=True, flip=False):
    """Smooth-shaded loft of equal-length 3D rings (computed vertex normals, mid-poly clean!)."""
    # Append closing column matching column 0 so seam wraps smoothly
    closed_rings = [np.vstack([r, r[0:1]]) for r in rings]
    grid = np.stack(closed_rings, axis=0)  # (R, N+1, 3)
    n = normals(grid, closed=True)
    # Cross product orientation check against radial vector from ring center
    c0 = grid[len(grid) // 2, :-1].mean(axis=0)
    rad = unit(grid[len(grid) // 2, :-1] - c0)
    dot_mean = float(np.mean(np.sum(n[len(grid) // 2, :-1] * rad, axis=1)))
    if (dot_mean < 0 and not flip) or (dot_mean > 0 and flip):
        n = -n
    _smooth_grid(m, grid, k, c=c, closed=True, n_override=n)

    if cap_start or cap_end:
        # Flat caps for crisp end silhouettes
        N = len(rings[0])
        if cap_start:
            ctr = rings[0].mean(axis=0)
            verts = np.vstack([rings[0], ctr])
            tris = [(N, (j + 1) % N, j) for j in range(N)]
            _flat_tris(m, verts, tris, k, c)
        if cap_end:
            ctr = rings[-1].mean(axis=0)
            verts = np.vstack([rings[-1], ctr])
            tris = [(N, j, (j + 1) % N) for j in range(N)]
            _flat_tris(m, verts, tris, k, c)


def _faceted_loft(m, rings, k, c=0.0, cap_start=True, cap_end=True):
    R = len(rings)
    N = len(rings[0])
    verts = np.vstack(rings)
    tris = []
    for r in range(R - 1):
        base0 = r * N
        base1 = (r + 1) * N
        for j in range(N):
            jn = (j + 1) % N
            a, b, d, e = base0 + j, base0 + jn, base1 + j, base1 + jn
            tris.append((a, b, d))
            tris.append((b, e, d))
    if cap_start:
        c0 = verts[:N].mean(axis=0)
        ci = len(verts)
        verts = np.vstack([verts, c0])
        for j in range(N):
            tris.append((ci, (j + 1) % N, j))
    if cap_end:
        base = (R - 1) * N
        c1 = verts[base:base + N].mean(axis=0)
        ci = len(verts)
        verts = np.vstack([verts, c1])
        for j in range(N):
            tris.append((ci, base + j, base + (j + 1) % N))
    _flat_tris(m, verts, tris, k, c)


def _smooth_tube(m, a, b, ra, rb, k, sides=14, c=0.0, cap=True):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    if np.linalg.norm(d) < 1e-5:
        return
    R = align(d)
    r0 = _ring(a, ra, ra, sides, R)
    rm = _ring((a + b) * 0.5, (ra + rb) * 0.52, (ra + rb) * 0.52, sides, R)
    r1 = _ring(b, rb, rb, sides, R)
    _smooth_loft(m, [r0, rm, r1], k, c=c, cap_start=cap, cap_end=cap)


def _smooth_ball(m, center, radii, k, sides=18, stacks=10, R=eye3, c=0.0):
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


def _ik_two_bone(a, target, l1, l2, pole):
    a = np.asarray(a, float)
    target = np.asarray(target, float)
    d = target - a
    dist = float(np.linalg.norm(d))
    max_d = (l1 + l2) * 0.985
    min_d = abs(l1 - l2) + 0.05
    dist_c = max(min_d, min(max_d, dist))
    dir_v = d / max(dist, 1e-6)
    cos_a = (l1 * l1 + dist_c * dist_c - l2 * l2) / (2.0 * l1 * dist_c)
    cos_a = max(-1.0, min(1.0, cos_a))
    sin_a = sqrt(max(0.0, 1.0 - cos_a * cos_a))
    p = np.asarray(pole, float) - a
    p_perp = p - dir_v * np.dot(p, dir_v)
    if np.linalg.norm(p_perp) < 1e-5:
        p_perp = np.array([0.0, 0.0, 1.0])
    p_perp = unit(p_perp)
    return a + dir_v * (l1 * cos_a) + p_perp * (l1 * sin_a)


def _pine_tree(m, pos, h, seed=0):
    rng = np.random.default_rng(seed)
    base = np.asarray(pos, float)
    trunk_h = h * 0.28
    _smooth_tube(m, base, base + V(0, trunk_h + 0.45, 0), h * 0.055, h * 0.028, M_BARK, sides=10)
    tiers = 5
    for i in range(tiers):
        f = i / tiers
        y0 = base[1] + trunk_h + f * h * 0.56
        y1 = y0 + h * (0.40 - 0.045 * i)
        r = h * (0.36 - 0.062 * i) * rng.uniform(0.92, 1.08)
        sides = 12
        ang = np.linspace(0, 2 * pi, sides, endpoint=False) + rng.uniform(0, 0.8)
        # Alternating subtle bough scallops (stylish mid-poly evergreen!)
        jr = np.array([1.08 if j % 2 == 0 else 0.80 for j in range(sides)]) * rng.uniform(0.90, 1.12, sides)
        droop = np.array([-0.14 if j % 2 == 0 else 0.08 for j in range(sides)])
        ring = np.stack([
            base[0] + r * jr * np.cos(ang),
            np.full(sides, y0) + droop,
            base[2] + r * jr * np.sin(ang),
        ], axis=1)
        apex = np.array([[base[0] + rng.uniform(-0.07, 0.07), y1, base[2] + rng.uniform(-0.07, 0.07)]])
        verts = np.vstack([ring, apex, np.array([[base[0], y0 + 0.18, base[2]]])])
        tris = []
        for j in range(sides):
            jn = (j + 1) % sides
            tris.append((j, jn, sides))
            tris.append((sides + 1, jn, j))
        _flat_tris(m, verts, tris, M_PINE, c=float(seed % 5))


def _rock(m, pos, radii, seed=0):
    rng = np.random.default_rng(seed)
    rx, ry, rz = radii
    sides = 12
    stacks = 6
    rings = []
    for i in range(1, stacks):
        phi = -pi / 2 + pi * i / stacks
        rr = cos(phi)
        yy = sin(phi) * ry
        ang = np.linspace(0, 2 * pi, sides, endpoint=False) + i * 0.25
        jit = rng.uniform(0.84, 1.14, sides)
        pts = np.stack([rx * rr * jit * np.cos(ang), np.full(sides, yy) * rng.uniform(0.90, 1.08, sides), rz * rr * jit * np.sin(ang)], axis=1)
        rings.append(pts + pos)
    _faceted_loft(m, rings, M_ROCK, c=float(seed % 4))


def _build_dock(m):
    x_half = 2.05
    plank_w = 0.30
    z_vals = np.arange(-8.5, 2.76, plank_w)
    rng = np.random.default_rng(11)
    for idx, z in enumerate(z_vals):
        dy = rng.uniform(-0.007, 0.007)
        dz = rng.uniform(-0.005, 0.005)
        m.box(V(0, DOCK_Y - 0.06 + dy, z + dz), (x_half * 2.0, 0.12, plank_w - 0.038), M_WOOD, c=float(idx % 5))
    for sx in (-1.75, 0.0, 1.75):
        m.box(V(sx, DOCK_Y - 0.22, -2.9), (0.20, 0.24, 11.4), M_WOOD, c=2.0)
    for px in (-1.92, 1.92):
        for pz in (-5.5, -1.5, 2.45):
            top = DOCK_Y + (0.68 if pz > 0 else 0.55)
            _smooth_tube(m, V(px, -1.2, pz), V(px, top, pz), 0.19, 0.17, M_ROCK, sides=14)
            _smooth_tube(m, V(px, top, pz), V(px, top + 0.07, pz), 0.17, 0.11, M_WOOD, sides=14)
    # Coiled mooring rope (smooth 10-sided tubes)
    for i in range(4):
        yy = DOCK_Y + 0.15 + i * 0.068
        ring = _ring(V(1.92, yy, 2.45), 0.21, 0.21, sides=16)
        for j in range(16):
            _smooth_tube(m, ring[j], ring[(j + 1) % 16], 0.034, 0.034, M_ROPE, sides=8, cap=False)
    for rx in (-1.92, 1.92):
        _smooth_tube(m, V(rx, DOCK_Y + 0.55, -5.5), V(rx, DOCK_Y + 0.55, -1.5), 0.06, 0.06, M_WOOD, sides=10)
    # Red-and-cream tackle box
    tb = V(-1.28, DOCK_Y + 0.22, 1.35)
    R_tb = rot(0.32)
    m.box(tb, (0.78, 0.36, 0.44), M_ROPE, R=R_tb)
    m.box(tb + V(0, 0.19, 0), (0.81, 0.14, 0.46), M_RED, R=R_tb)
    m.box(tb + V(0, 0.28, 0), (0.28, 0.05, 0.07), M_METAL, R=R_tb)
    for lx in (-0.22, 0.22):
        m.box(tb + (V(lx, 0.13, 0.23) @ R_tb.T), (0.07, 0.08, 0.03), M_GOLD, R=R_tb)
    # Landing net resting on dock
    n_start = V(-1.58, DOCK_Y + 0.06, -0.2)
    n_end = V(-1.12, DOCK_Y + 0.09, 1.95)
    _smooth_tube(m, n_start, n_end, 0.032, 0.032, M_NET, sides=10)
    hoop_c = n_end + unit(n_end - n_start) * 0.42 + V(0, 0.02, 0)
    ang = np.linspace(0, 2 * pi, 16, endpoint=False)
    hp = np.stack([0.38 * np.cos(ang), np.zeros(16), 0.44 * np.sin(ang)], axis=1) + hoop_c
    for j in range(16):
        _smooth_tube(m, hp[j], hp[(j + 1) % 16], 0.024, 0.024, M_METAL, sides=8, cap=False)
    bot = hoop_c + V(0, -0.10, 0.02)
    for j in range(0, 16, 2):
        _smooth_tube(m, hp[j], bot, 0.013, 0.013, M_NET, sides=6, cap=False)


def _shore_height(x, z):
    if z < -3.8:
        h = (-3.8 - z) * 0.14 + 0.18
    else:
        h = -0.35
    side = max(0.0, abs(x) - (13.0 + max(0.0, abs(z)) * 0.18))
    h = max(h, -0.3 + side * 0.14)
    if z > 42.0:
        h = max(h, (z - 42.0) * 0.18 - 0.2)
    if h > -0.1:
        h += 0.55 * sin(x * 0.13) * cos(z * 0.11) + 0.25 * sin(x * 0.31 + z * 0.23)
    return h


def _build_peak(m, px, pz, ph, pr, sd):
    """Multi-tier sculpted mid-poly mountain peak (14 sides x 3 ridge bands)."""
    rng = np.random.default_rng(sd)
    sides = 14
    ang = np.linspace(0, 2 * pi, sides, endpoint=False)
    rings = []
    for k, (rf, hf, jit) in enumerate([(1.0, -0.5, 0.16), (0.64, ph * 0.42, 0.18), (0.32, ph * 0.76, 0.20)]):
        rr = pr * rf * rng.uniform(1.0 - jit, 1.0 + jit, sides)
        yy = np.full(sides, hf) + (0.0 if k == 0 else rng.uniform(-1.6, 1.9, sides))
        rings.append(np.stack([px + rr * np.cos(ang + k * 0.18), yy, pz + rr * np.sin(ang + k * 0.18)], axis=1))
    apex = np.array([[px + rng.uniform(-1.0, 1.0), ph, pz + rng.uniform(-1.0, 1.0)]])
    verts = np.vstack([*rings, apex])
    ptris = []
    for k in range(2):
        b0 = k * sides
        b1 = (k + 1) * sides
        for j in range(sides):
            jn = (j + 1) % sides
            ptris.append((b0 + j, b1 + j, b0 + jn))
            ptris.append((b0 + jn, b1 + j, b1 + jn))
    bt = 2 * sides
    for j in range(sides):
        ptris.append((bt + j, 3 * sides, bt + (j + 1) % sides))
    _flat_tris(m, verts, ptris, M_PEAK, c=float(sd % 5))


def _build_environment(m):
    _build_dock(m)

    # Smooth-ish mid-poly shoreline terrain
    xs = np.linspace(-88, 88, 53)
    zs = np.linspace(-62, 70, 45)
    grid = np.empty((len(zs), len(xs), 3))
    for iz, z in enumerate(zs):
        for ix, x in enumerate(xs):
            grid[iz, ix] = (x, _shore_height(x, z), z)
    tris = []
    W = len(xs)
    for iz in range(len(zs) - 1):
        for ix in range(W - 1):
            a = iz * W + ix
            b = a + 1
            d = a + W
            e = d + 1
            ys = max(grid[iz, ix, 1], grid[iz, ix + 1, 1], grid[iz + 1, ix, 1], grid[iz + 1, ix + 1, 1])
            if ys > -0.22:
                tris.append((a, d, b))
                tris.append((b, d, e))
    _flat_tris(m, grid.reshape(-1, 3), tris, M_SHORE)

    for px, pz, ph, pr, sd in [
        (-46, -56, 26, 24, 21),
        (-22, -52, 21, 18, 23),
        (-4, -58, 30, 22, 25),
        (20, -54, 24, 20, 27),
        (46, -58, 29, 25, 29),
        (-68, -32, 22, 22, 31),
        (-48, 92, 26, 26, 3),
        (-16, 98, 32, 24, 5),
        (18, 96, 29, 25, 9),
        (52, 90, 24, 26, 13),
    ]:
        _build_peak(m, px, pz, ph, pr, sd)

    rng = np.random.default_rng(2026)
    for i in range(64):
        if i < 34:
            x = rng.uniform(-34, 26)
            z = rng.uniform(-34, -8.5)
            if -2.5 < x < 2.5 and z > -14.0:
                x += 5.5 if x >= 0 else -5.5
        elif i < 48:
            x = rng.uniform(-32, -11)
            z = rng.uniform(-8, 28)
        else:
            x = rng.uniform(-40, 40)
            z = rng.uniform(44, 62)
        y = _shore_height(x, z)
        if y > 0.12:
            _pine_tree(m, V(x, y - 0.18, z), rng.uniform(5.8, 10.6), seed=100 + i)

    for i, (bx, bz, br) in enumerate([
        (-2.85, 1.8, (0.75, 0.45, 0.65)),
        (-3.6, 2.5, (0.55, 0.34, 0.50)),
        (2.75, 1.9, (0.68, 0.42, 0.58)),
        (3.5, 2.7, (0.50, 0.30, 0.44)),
        (-2.6, -4.4, (0.95, 0.58, 0.82)),
        (2.8, -4.1, (0.88, 0.54, 0.78)),
    ]):
        _rock(m, V(bx, 0.08, bz), br, seed=50 + i)


def _animate_water(m, t, fish_splash_xy, splash_amp):
    """Smooth mid-poly animated lake surface with subtle sheen."""
    xs = np.concatenate([
        np.linspace(-92, -10, 11, endpoint=False),
        np.linspace(-10, 10, 34, endpoint=False),
        np.linspace(10, 92, 12),
    ])
    zs = np.concatenate([
        np.linspace(-10, 0, 7, endpoint=False),
        np.linspace(0, 10, 30, endpoint=False),
        np.linspace(10, 118, 16),
    ])
    XX, ZZ = np.meshgrid(xs, zs)
    sx, sz = fish_splash_xy
    dist = np.sqrt((XX - sx) ** 2 + (ZZ - sz) ** 2)
    ripple = splash_amp * np.sin(dist * 3.8 - t * 9.0) * np.exp(-dist * 0.28)
    swell = (
        0.044 * np.sin(XX * 0.45 + t * 1.1)
        + 0.036 * np.cos(ZZ * 0.58 - t * 0.85)
        + 0.020 * np.sin((XX + ZZ) * 0.90 + t * 1.6)
    )
    near = np.exp(-np.maximum(0.0, ZZ - 8.0) * 0.045)
    YY = (swell * near) + ripple
    pts = np.stack([XX, YY, ZZ], axis=-1)
    n = normals(pts, closed=False)
    # Ensure water normals point upward (+Y)
    if float(np.mean(n[:, :, 1])) < 0:
        n = -n
    _smooth_grid(m, pts, M_WATER, closed=False, n_override=n)


def _fish_transform(u, flex_amp, phase, tail_whip):
    w = sat((0.65 - u) / 1.65)
    return flex_amp * (w ** 1.45) * sin(phase - u * 2.5) + tail_whip * (w ** 2.1)


def _build_fish(m, center, R, flex_amp=0.0, phase=0.0, tail_whip=0.0, scale=1.0):
    """Smooth mid-poly realistic rainbow trout (18 stations x 22 sides)."""
    stations = [
        (1.25, 0.025, 0.025, 0.028),
        (1.18, 0.075, 0.070, 0.075),
        (1.08, 0.125, 0.115, 0.115),
        (0.96, 0.175, 0.160, 0.145),
        (0.84, 0.228, 0.208, 0.176),
        (0.70, 0.285, 0.260, 0.208),
        (0.56, 0.330, 0.300, 0.228),
        (0.40, 0.362, 0.338, 0.240),
        (0.24, 0.372, 0.352, 0.242),
        (0.08, 0.366, 0.348, 0.232),
        (-0.08, 0.348, 0.330, 0.214),
        (-0.24, 0.314, 0.295, 0.188),
        (-0.40, 0.268, 0.248, 0.160),
        (-0.56, 0.212, 0.195, 0.130),
        (-0.72, 0.155, 0.142, 0.098),
        (-0.88, 0.112, 0.102, 0.074),
        (-0.98, 0.118, 0.110, 0.064),
        (-1.05, 0.142, 0.132, 0.056),
    ]
    sides = 22
    ang = np.linspace(0, 2 * pi, sides, endpoint=False)
    rings = []
    for u, ryt, ryb, rz in stations:
        off_z = _fish_transform(u, flex_amp, phase, tail_whip)
        local = np.empty((sides, 3))
        for j, th in enumerate(ang):
            sy = sin(th)
            cz = cos(th)
            yy = sy * (ryt if sy >= 0 else ryb)
            zz = cz * rz + off_z
            local[j] = (u * scale, yy * scale, zz * scale)
        rings.append(local @ R.T + center)
    _smooth_loft(m, rings, M_FISH)

    def wp(lx, ly, lz):
        off_z = _fish_transform(lx, flex_amp, phase, tail_whip)
        return (V(lx, ly, lz + off_z) * scale) @ R.T + center

    # Refined multi-ray forked caudal tail fin
    base_pts = [wp(-1.00, y, 0.0) for y in np.linspace(0.12, -0.12, 5)]
    tip_pts = [
        wp(-1.52, 0.45, 0.0),
        wp(-1.42, 0.22, 0.0),
        wp(-1.25, 0.0, 0.0),
        wp(-1.42, -0.22, 0.0),
        wp(-1.52, -0.43, 0.0),
    ]
    for side in (-1, 1):
        th = V(0, 0, side * 0.012 * scale) @ R.T
        verts = [p + th for p in base_pts] + tip_pts
        tris = []
        for i in range(4):
            if side > 0:
                tris.extend([(i, 5 + i, 5 + i + 1), (i, 5 + i + 1, i + 1)])
            else:
                tris.extend([(i, 5 + i + 1, 5 + i), (i, i + 1, 5 + i + 1)])
        _flat_tris(m, verts, tris, M_FIN)

    # Dorsal fin with subtle curved ridge
    d_pts = [wp(0.20, 0.34, 0.0), wp(0.06, 0.56, 0.0), wp(-0.14, 0.52, 0.0), wp(-0.34, 0.34, 0.0), wp(-0.20, 0.28, 0.0)]
    _flat_tris(m, d_pts, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 2, 1), (0, 3, 2), (0, 4, 3)], M_FIN)
    a_pts = [wp(-0.62, 0.17, 0.0), wp(-0.74, 0.30, 0.0), wp(-0.81, 0.13, 0.0)]
    _flat_tris(m, a_pts, [(0, 1, 2), (0, 2, 1)], M_FIN)
    for s in (-1, 1):
        p_pts = [wp(0.54, -0.14, s * 0.20), wp(0.32, -0.35, s * 0.40), wp(0.20, -0.28, s * 0.34), wp(0.20, -0.20, s * 0.22)]
        _flat_tris(m, p_pts, [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)], M_FIN)
    for x0, x1, y1 in [(0.02, -0.18, -0.44), (-0.42, -0.66, -0.34)]:
        f_pts = [wp(x0, -0.24, 0.0), wp((x0 + x1) * 0.5, y1, 0.0), wp(x1, -0.18, 0.0)]
        _flat_tris(m, f_pts, [(0, 1, 2), (0, 2, 1)], M_FIN)

    # Smooth glossy fish eyes & curved gill plate seam
    for s in (-1, 1):
        ep = wp(0.86, 0.08, s * 0.162)
        _smooth_ball(m, ep, (0.052 * scale, 0.052 * scale, 0.032 * scale), M_GOLD, sides=14, stacks=8, R=R)
        _smooth_ball(m, wp(0.86, 0.08, s * 0.178), (0.035 * scale, 0.035 * scale, 0.026 * scale), M_EYE, sides=12, stacks=6, R=R)
        _smooth_tube(m, wp(0.58, 0.18, s * 0.208), wp(0.51, -0.02, s * 0.228), 0.013 * scale, 0.013 * scale, M_EYE, sides=6)
        _smooth_tube(m, wp(0.51, -0.02, s * 0.228), wp(0.50, -0.18, s * 0.212), 0.013 * scale, 0.010 * scale, M_EYE, sides=6)

    return {
        "nose": wp(1.25, -0.02, 0.0),
        "tail_wrist": wp(-0.88, 0.0, 0.0),
        "belly": wp(0.24, -0.37, 0.0),
        "mid_front": wp(0.06, 0.0, 0.27),
        "mid_back": wp(0.06, 0.0, -0.27),
        "mid_center": wp(0.06, -0.04, 0.0),
    }


def _build_hand(m, pos, fwd, up_dir, mat, open_palm=False, grip_r=0.09):
    y = unit(fwd)
    z = unit(np.cross(up_dir, y))
    if np.linalg.norm(z) < 1e-4:
        z = V(0, 0, 1)
    x = np.cross(y, z)
    R = np.column_stack((x, y, z))
    _smooth_ball(m, pos, (0.115, 0.125, 0.060), mat, sides=12, stacks=7, R=R)
    if open_palm:
        for fx in (-0.070, -0.023, 0.023, 0.070):
            f0 = pos + (V(fx, 0.09, 0.0) @ R.T)
            f1 = pos + (V(fx, 0.25, 0.025) @ R.T)
            _smooth_tube(m, f0, f1, 0.025, 0.020, mat, sides=8)
        t0 = pos + (V(-0.095, -0.02, 0.02) @ R.T)
        t1 = pos + (V(-0.175, 0.115, 0.055) @ R.T)
        _smooth_tube(m, t0, t1, 0.027, 0.021, mat, sides=8)
    else:
        for fx in (-0.066, -0.022, 0.022, 0.066):
            f0 = pos + (V(fx, 0.09, 0.0) @ R.T)
            f1 = pos + (V(fx, 0.175, grip_r * 1.1) @ R.T)
            f2 = pos + (V(fx, 0.095, grip_r * 1.6) @ R.T)
            _smooth_tube(m, f0, f1, 0.026, 0.023, mat, sides=8)
            _smooth_tube(m, f1, f2, 0.023, 0.019, mat, sides=8)
        t0 = pos + (V(-0.095, 0.0, 0.04) @ R.T)
        t1 = pos + (V(-0.08, 0.115, grip_r * 1.3) @ R.T)
        _smooth_tube(m, t0, t1, 0.028, 0.022, mat, sides=8)


def _build_angler(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                  hand_neg_x, hand_pos_x, wet_hands=False, open_neg_x=False, open_pos_x=False,
                  fwd_neg_x=None, fwd_pos_x=None, hand_up=None):
    """Balanced mid-poly realistic angler rig (smooth organic body, crisp tailored details)."""
    R_base = rot(yaw)
    R_body = R_base @ tilt(lean)
    hand_mat = M_WET_HAND if wet_hands else M_SKIN

    hip_v = np.asarray(hip, float)
    _smooth_ball(m, hip_v, (0.50, 0.28, 0.34), M_PANTS, sides=18, stacks=10, R=R_base)
    # Leather belt + brass buckle
    belt_r0 = _ring(hip_v + (V(0, 0.08, 0.0) @ R_base.T), 0.495, 0.335, sides=18, R=R_base)
    belt_r1 = _ring(hip_v + (V(0, 0.19, 0.0) @ R_base.T), 0.498, 0.338, sides=18, R=R_base)
    _smooth_loft(m, [belt_r0, belt_r1], M_BELT, cap_start=False, cap_end=False)
    m.box(hip_v + (V(0, 0.135, 0.345) @ R_base.T), (0.14, 0.11, 0.04), M_GOLD, R=R_base)

    hip_neg = hip_v + (V(-0.27, -0.06, 0.0) @ R_base.T)
    hip_pos = hip_v + (V(0.27, -0.06, 0.0) @ R_base.T)

    # Smooth tapered legs & sculpted rubber boots
    for h_pt, f_pt, side in ((hip_neg, feet_l, -1), (hip_pos, feet_r, 1)):
        ankle = np.asarray(f_pt, float) + V(0, 0.24, 0)
        pole = h_pt + (V(side * 0.20, 0.20, 2.4) @ R_base.T)
        knee = _ik_two_bone(h_pt, ankle, 1.06, 1.02, pole)
        _smooth_tube(m, h_pt, knee, 0.235, 0.185, M_PANTS, sides=14)
        _smooth_ball(m, knee, (0.185, 0.185, 0.185), M_PANTS, sides=14, stacks=8)
        _smooth_tube(m, knee, ankle, 0.180, 0.138, M_PANTS, sides=14)
        # Sculpted boot collar, foot & rounded toe
        _smooth_tube(m, ankle, np.asarray(f_pt, float) + V(0, 0.14, 0), 0.150, 0.158, M_BOOT, sides=14)
        toe = np.asarray(f_pt, float) + (V(0, 0.10, 0.38) @ R_base.T)
        _smooth_ball(m, (np.asarray(f_pt, float) + toe) * 0.5 + V(0, 0.05, 0), (0.165, 0.115, 0.31), M_BOOT, sides=14, stacks=8, R=R_base)

    # Contoured smooth torso + olive utility vest
    chest = hip_v + (V(0, 0.90, 0.0) @ R_body.T)
    sh_c = hip_v + (V(0, 1.48, 0.0) @ R_body.T)
    rings = [
        _ring(hip_v + (V(0, 0.04, 0) @ R_body.T), 0.48, 0.32, sides=18, R=R_body),
        _ring(hip_v + (V(0, 0.44, 0) @ R_body.T), 0.50, 0.34, sides=18, R=R_body),
        _ring(chest + (V(0, 0.05, 0) @ R_body.T), 0.56, 0.36, sides=18, R=R_body),
        _ring(chest + (V(0, 0.36, 0) @ R_body.T), 0.62, 0.34, sides=18, R=R_body),
        _ring(sh_c, 0.62, 0.31, sides=18, R=R_body),
    ]
    _smooth_loft(m, rings, M_VEST)

    # Flannel collar & button strip
    _smooth_ball(m, sh_c + (V(0, 0.02, 0) @ R_body.T), (0.43, 0.18, 0.32), M_SHIRT, sides=16, stacks=8, R=R_body)
    m.box(chest + (V(0, 0.06, 0.34) @ R_body.T), (0.26, 1.22, 0.08), M_SHIRT, R=R_body)
    # Tailored vest pockets with flaps & brass snaps
    for sx in (-0.30, 0.30):
        m.box(chest + (V(sx, -0.22, 0.33) @ R_body.T), (0.25, 0.27, 0.09), M_VEST, R=R_body)
        m.box(chest + (V(sx, -0.09, 0.345) @ R_body.T), (0.26, 0.065, 0.095), M_VEST, R=R_body)
        m.box(chest + (V(sx, 0.18, 0.32) @ R_body.T), (0.21, 0.21, 0.085), M_VEST, R=R_body)
        _smooth_ball(m, chest + (V(sx, -0.09, 0.398) @ R_body.T), (0.025, 0.025, 0.015), M_GOLD, sides=10, stacks=5, R=R_body)

    # Smooth neck & sculpted realistic head
    neck_b = sh_c + (V(0, 0.02, 0.02) @ R_body.T)
    neck_t = sh_c + (V(0, 0.32, 0.05) @ R_body.T)
    _smooth_tube(m, neck_b, neck_t, 0.195, 0.172, M_SKIN, sides=14)

    R_head = R_body @ rot(head_yaw) @ tilt(head_pitch)
    hc = neck_t + (V(0, 0.32, 0.04) @ R_head.T)
    _smooth_ball(m, hc, (0.305, 0.365, 0.325), M_SKIN, sides=20, stacks=12, R=R_head)
    # Sculpted jaw & trimmed beard
    _smooth_ball(m, hc + (V(0, -0.17, 0.09) @ R_head.T), (0.24, 0.125, 0.21), M_HAIR, sides=16, stacks=9, R=R_head)
    # Sculpted nose bridge & tip
    _smooth_tube(m, hc + (V(0, 0.06, 0.29) @ R_head.T), hc + (V(0, -0.05, 0.345) @ R_head.T), 0.036, 0.046, M_SKIN, sides=10)
    # Eyes & natural brow ridges
    for sx in (-0.108, 0.108):
        _smooth_ball(m, hc + (V(sx, 0.068, 0.278) @ R_head.T), (0.038, 0.028, 0.026), M_EYE, sides=10, stacks=6, R=R_head)
        _smooth_tube(m, hc + (V(sx - 0.045, 0.125, 0.292) @ R_head.T), hc + (V(sx + 0.045, 0.122, 0.292) @ R_head.T), 0.020, 0.017, M_HAIR, sides=8)
    for sx in (-0.30, 0.30):
        _smooth_ball(m, hc + (V(sx, 0.01, -0.01) @ R_head.T), (0.042, 0.088, 0.055), M_SKIN, sides=10, stacks=6, R=R_head)
    _smooth_ball(m, hc + (V(0, 0.04, -0.175) @ R_head.T), (0.295, 0.195, 0.175), M_HAIR, sides=16, stacks=8, R=R_head)
    # Smooth curved khaki fishing cap + curved visor
    _smooth_ball(m, hc + (V(0, 0.175, -0.01) @ R_head.T), (0.345, 0.238, 0.365), M_CAP, sides=20, stacks=10, R=R_head)
    brim_pts = []
    for t_b in np.linspace(-1, 1, 9):
        bx = t_b * 0.27
        by = -0.035 * (t_b * t_b)
        bz_back = 0.18
        bz_front = 0.56 - 0.12 * (t_b * t_b)
        brim_pts.append([V(bx, by + 0.15, bz_back) @ (R_head @ tilt(0.14)).T + hc,
                         V(bx, by + 0.115, bz_front) @ (R_head @ tilt(0.14)).T + hc])
    for i in range(len(brim_pts) - 1):
        p0, p1 = brim_pts[i]
        p2, p3 = brim_pts[i + 1]
        th = V(0, 0.028, 0) @ (R_head @ tilt(0.14)).T
        _flat_tris(m, [p0, p1, p2, p3, p0 + th, p1 + th, p2 + th, p3 + th],
                   [(4, 5, 6), (5, 7, 6), (0, 2, 1), (1, 2, 3), (1, 3, 5), (5, 3, 7)], M_CAP)

    # Smooth arms with rolled flannel cuffs
    sh_neg = sh_c + (V(-0.62, -0.06, 0.0) @ R_body.T)
    sh_pos = sh_c + (V(0.62, -0.06, 0.0) @ R_body.T)
    for sh, target, side, open_p, h_fwd in (
        (sh_neg, hand_neg_x, -1, open_neg_x, fwd_neg_x),
        (sh_pos, hand_pos_x, 1, open_pos_x, fwd_pos_x),
    ):
        pole = sh + (V(side * 1.25, -0.55, -0.45) @ R_body.T)
        elbow = _ik_two_bone(sh, target, 0.92, 0.88, pole)
        _smooth_ball(m, sh, (0.235, 0.235, 0.225), M_SHIRT, sides=16, stacks=9)
        _smooth_tube(m, sh, elbow, 0.192, 0.155, M_SHIRT, sides=14)
        _smooth_ball(m, elbow, (0.148, 0.148, 0.148), M_SHIRT, sides=14, stacks=8)
        # Rolled cuff ring just below elbow
        cuff_end = lerp(elbow, target, 0.20)
        _smooth_tube(m, elbow, cuff_end, 0.156, 0.152, M_SHIRT, sides=14)
        _smooth_tube(m, cuff_end, target, 0.132, 0.098, hand_mat if wet_hands else M_SKIN, sides=14)
        fwd = h_fwd if h_fwd is not None else unit(np.asarray(target, float) - elbow)
        upv = hand_up if hand_up is not None else V(0, 1, 0)
        _build_hand(m, np.asarray(target, float), fwd, upv, hand_mat, open_palm=open_p)

    return hc


def _build_rod_and_line(m, grip_pos, rod_dir, bend, target_jaw):
    p0 = np.asarray(grip_pos, float)
    d = unit(rod_dir)
    length = 4.4
    p1 = p0 + d * (length * 0.56) + V(0, 1.05, 0)
    p2 = p0 + d * length + V(0, -bend * 1.65, 0)
    prev = p0
    segs = 16
    for i in range(1, segs + 1):
        s = i / segs
        cur = (1 - s) ** 2 * p0 + 2 * (1 - s) * s * p1 + s ** 2 * p2
        r0 = 0.055 * (1 - 0.72 * ((i - 1) / segs))
        r1 = 0.055 * (1 - 0.72 * s)
        _smooth_tube(m, prev, cur, r0, r1, M_ROD if i > 1 else M_ROPE, sides=10, cap=False)
        if i in (6, 11, 16):
            _smooth_ball(m, cur + V(0, -0.05, 0), (0.025, 0.025, 0.025), M_METAL, sides=8, stacks=5)
        prev = cur
    reel_p = p0 + d * 0.56 + V(0, -0.14, 0)
    _smooth_tube(m, reel_p - V(0.11, 0, 0), reel_p + V(0.11, 0, 0), 0.13, 0.13, M_METAL, sides=16)
    _smooth_ball(m, reel_p + V(0.14, 0.02, 0), (0.05, 0.05, 0.05), M_GOLD, sides=10, stacks=6)
    if target_jaw is not None:
        tip = prev
        mid = lerp(tip, target_jaw, 0.5) + V(0, -0.06, 0)
        _smooth_tube(m, tip, mid, 0.011, 0.011, M_LINE, sides=6, cap=False)
        _smooth_tube(m, mid, target_jaw, 0.011, 0.011, M_LINE, sides=6, cap=False)


def _build_pistol(m, grip_pos, aim_dir, recoil=0.0, flash_amt=0.0):
    d = unit(aim_dir)
    up_ref = V(0, 1, 0) if abs(d[1]) < 0.92 else V(0, 0, 1)
    right = unit(np.cross(up_ref, d))
    up_v = np.cross(d, right)
    ang = recoil
    d_r = d * cos(ang) + up_v * sin(ang)
    up_r = -d * sin(ang) + up_v * cos(ang)
    R = np.column_stack((right, up_r, d_r))

    gp = np.asarray(grip_pos, float)
    m.box(gp + (V(0, -0.04, -0.02) @ R.T), (0.09, 0.28, 0.14), M_GRIP, R=R @ tilt(-0.22))
    m.box(gp + (V(0, 0.12, 0.18) @ R.T), (0.096, 0.13, 0.48), M_GUN, R=R)
    _smooth_tube(m, gp + (V(0, 0.14, 0.36) @ R.T), gp + (V(0, 0.14, 0.57) @ R.T), 0.036, 0.036, M_METAL, sides=12)
    m.box(gp + (V(0, 0.02, 0.12) @ R.T), (0.05, 0.07, 0.12), M_GUN, R=R)
    m.box(gp + (V(0, 0.205, 0.38) @ R.T), (0.025, 0.035, 0.04), M_GUN, R=R)
    m.box(gp + (V(0, 0.205, -0.02) @ R.T), (0.06, 0.032, 0.03), M_GUN, R=R)

    muzzle = gp + (V(0, 0.14, 0.59) @ R.T)
    if flash_amt > 0.02:
        s = 0.28 + 0.52 * flash_amt
        _smooth_ball(m, muzzle + d_r * (0.14 * s), (0.16 * s, 0.16 * s, 0.42 * s), M_FLASH, sides=10, stacks=5, R=R)
        for ray_a in (0.0, 1.05, 2.09, 3.14, 4.19, 5.24):
            rd = right * cos(ray_a) + up_r * sin(ray_a)
            _smooth_tube(m, muzzle, muzzle + rd * (0.48 * s) + d_r * (0.10 * s), 0.055 * s, 0.008, M_FLASH, sides=6)
    return muzzle


def _splash_burst(m, origin, t, start, strength=1.0, count=34):
    dt = t - start
    if dt < 0.0 or dt > 1.25:
        return
    rng = np.random.default_rng(int(start * 100) + 17)
    for i in range(count):
        az = rng.uniform(0, 2 * pi)
        sp = rng.uniform(0.6, 2.3) * strength
        vy0 = rng.uniform(1.5, 3.8) * strength
        px = origin[0] + cos(az) * sp * dt
        pz = origin[2] + sin(az) * sp * dt
        py = origin[1] + vy0 * dt - 5.2 * dt * dt
        if py < -0.02:
            continue
        rad = rng.uniform(0.016, 0.036) * (1.0 - 0.35 * (dt / 1.25))
        _smooth_ball(m, V(px, py, pz), (rad, rad * 1.5, rad), M_DROP, sides=8, stacks=5)
    pts = []
    for i in range(16):
        az = (i / 16.0) * 2 * pi + start
        r = 0.22 + dt * 1.15 * strength
        pts.append((origin[0] + cos(az) * r, origin[1] + max(0.02, dt * 1.3 - 1.2 * dt * dt), origin[2] + sin(az) * r))
    op = 0.36 * (1.0 - dt / 1.25)
    m.air.emit(np.asarray(pts), 0.12 + 0.14 * dt, op, 1, 0.3)


def world(m):
    _build_environment(m)


def animate(m, t):
    yaw = 0.08
    feet_l = V(-0.42, DOCK_Y, 1.88)
    feet_r = V(0.42, DOCK_Y, 1.96)
    wet_hands = t >= 5.90

    if t < 2.65:
        thrash = 0.32 + 0.20 * ease(0.9, 2.2, t)
        slip_drop = ease(1.25, 2.35, t) * 0.65
        hip = V(0.0, DOCK_Y + 1.80 - 0.12 * slip_drop, 1.92)
        lean = 0.24 + 0.16 * ease(1.0, 2.1, t)
        head_pitch = 0.28 + 0.10 * slip_drop
        head_yaw = 0.06
        fish_pos = V(0.06 + 0.12 * sin(t * 9.5), 1.48 - slip_drop + 0.09 * sin(t * 13.0), 3.22)
        fish_R = rot(0.18 + 0.14 * sin(t * 8.5)) @ roll(-0.20 + 0.16 * cos(t * 11.0)) @ tilt(0.14 * sin(t * 10.0))
        fish_info = _build_fish(m, fish_pos, fish_R, flex_amp=thrash, phase=t * 16.0, tail_whip=0.18 * sin(t * 14.0), scale=0.90)
        hand_pos_x = V(0.68, DOCK_Y + 2.28, 2.32)
        hand_neg_x = lerp(V(-0.48, DOCK_Y + 2.02, 2.55), fish_info["tail_wrist"] + V(0.0, 0.18 * slip_drop, -0.04), ease(0.45, 1.35, t))
        _build_rod_and_line(m, hand_pos_x, V(0.32, 0.50, 0.85), bend=0.88 + 0.22 * sin(t * 11.0), target_jaw=fish_info["nose"])
        _build_angler(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                      hand_neg_x, hand_pos_x, wet_hands=False)
        splash_xy = (fish_pos[0], fish_pos[2])
        splash_amp = 0.095
        for st in (0.15, 0.85, 1.50, 2.05):
            _splash_burst(m, V(0.06, 0.08, 3.22), t, st, strength=1.05, count=34)

    elif t < 5.45:
        sqz = ease(3.05, 4.05, t)
        slip = ease(4.15, 5.20, t)
        flex = 0.26 + 0.28 * sin(sat((t - 3.6) / 1.4) * pi)
        hip = V(0.0, DOCK_Y + 1.68, 1.98)
        lean = 0.34 + 0.12 * slip
        head_pitch = 0.34 + 0.10 * slip
        head_yaw = 0.0
        fish_pos = V(0.02 + 0.06 * sin(t * 12.0), 2.12 - 1.05 * slip, 2.94 + 0.10 * slip)
        fish_R = rot(0.08) @ roll(-0.14 - 0.52 * slip) @ tilt(0.10 * sin(t * 13.0))
        fish_info = _build_fish(m, fish_pos, fish_R, flex_amp=flex, phase=t * 18.0, tail_whip=0.22 * sin(t * 17.0), scale=0.88)
        squeeze_z = lerp(0.35, 0.26, sqz)
        hand_pos_x = V(0.24, 2.14 - 0.08 * slip, 2.94 + squeeze_z)
        hand_neg_x = V(-0.20, 2.14 - 0.08 * slip, 2.94 - squeeze_z)
        _build_angler(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                      hand_neg_x, hand_pos_x, wet_hands=False, open_neg_x=False, open_pos_x=False,
                      fwd_neg_x=V(0, 0, 1), fwd_pos_x=V(0, 0, -1))
        splash_xy = (0.05, 3.05)
        splash_amp = 0.085
        for st in (3.35, 4.18, 4.82):
            _splash_burst(m, fish_pos + V(0.0, -0.18, 0.0), t, st, strength=0.85, count=28)

    elif t < 9.52:
        dip = ease(5.45, 5.85, t) * (1.0 - ease(6.22, 6.60, t))
        lock_t = ease(6.52, 7.12, t)
        belly_t = ease(7.68, 8.42, t)
        lift = ease(8.10, 9.30, t)

        hip = V(0.0, lerp(DOCK_Y + 0.96, DOCK_Y + 1.72, lift) - 0.16 * dip, 2.02)
        lean = lerp(0.58, 0.16, lift) + 0.24 * dip
        head_pitch = lerp(0.42, 0.18, lift)
        head_yaw = 0.04

        fish_x = lerp(0.10, 0.08, lock_t)
        fish_y = lerp(0.95, 2.18, lift) - 0.38 * dip
        fish_z = lerp(2.96, 2.84, lift) + 0.35 * dip
        fish_pos = V(fish_x, fish_y, fish_z)
        fish_R = rot(0.06) @ roll(lerp(-0.12, 0.0, lift))
        calm_flex = lerp(0.14, 0.035, lock_t)
        fish_info = _build_fish(m, fish_pos, fish_R, flex_amp=calm_flex, phase=t * 7.5, tail_whip=0.0, scale=0.88)

        wet_neg_x = V(-0.34, 0.22, 2.98)
        wet_pos_x = V(0.34, 0.22, 2.98)
        hold_neg_x = fish_info["tail_wrist"] + V(0.0, 0.0, 0.02)
        hold_pos_x = fish_info["belly"] + V(0.0, -0.04, 0.04)
        ready_neg_x = V(-0.44, 1.32, 2.66)
        ready_pos_x = V(0.44, 1.32, 2.66)

        hand_neg_x = lerp(lerp(ready_neg_x, wet_neg_x, dip), hold_neg_x, lock_t)
        hand_pos_x = lerp(lerp(ready_pos_x, wet_pos_x, dip), hold_pos_x, belly_t)
        _build_angler(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                      hand_neg_x, hand_pos_x, wet_hands=wet_hands,
                      open_neg_x=(lock_t < 0.25 and dip > 0.25),
                      open_pos_x=(belly_t > 0.35 or dip > 0.25),
                      fwd_neg_x=V(0.15, -0.05, 0.95) if lock_t > 0.35 else None,
                      fwd_pos_x=V(-0.15, 0.05, 0.95) if belly_t > 0.35 else None)
        splash_xy = (0.0, 3.00)
        splash_amp = 0.095 if dip > 0.05 else 0.030
        if 5.55 <= t <= 6.85:
            _splash_burst(m, V(0.0, 0.14, 2.98), t, 5.72, strength=0.68, count=26)

    else:
        lower = ease(9.52, 10.12, t)
        draw = ease(10.32, 10.94, t)
        stand = ease(9.52, 10.12, t)

        shot_times = (11.02, 11.28, 11.54, 11.80, 12.06, 12.32, 12.58)
        recoil = 0.0
        flash_amt = 0.0
        for st in shot_times:
            dt = t - st
            if 0.0 <= dt < 0.22:
                recoil += np.exp(-dt * 20.0) * 0.30
            if 0.0 <= dt < 0.095:
                flash_amt = max(flash_amt, 1.0 - dt / 0.095)

        hip = V(0.0, lerp(DOCK_Y + 1.72, DOCK_Y + 1.88, stand), 1.94)
        lean = lerp(0.16, 0.05, stand) - 0.05 * recoil
        head_pitch = lerp(0.18, 0.26, draw)
        head_yaw = lerp(0.06, -0.05, draw)

        fish_y = lerp(2.18, DOCK_Y + 0.28, lower)
        fish_z = lerp(2.84, 3.05, lower)
        fish_hop = 0.0
        for st in shot_times:
            dt = t - st
            if 0.0 <= dt < 0.18:
                fish_hop = max(fish_hop, 0.17 * (1.0 - dt / 0.18))
        fish_pos = V(0.08, fish_y + fish_hop, fish_z)
        fish_R = rot(0.08) @ tilt(lerp(0.0, -1.25, lower) + 0.14 * fish_hop)
        fish_flex = 0.04 + 0.28 * (1.0 if any(0 <= t - st < 0.16 for st in shot_times) else 0.0)
        fish_info = _build_fish(m, fish_pos, fish_R, flex_amp=fish_flex, phase=t * 18.0, tail_whip=0.0, scale=0.88)

        hand_pos_x = lerp(fish_info["belly"] + V(0.0, -0.04, 0.04), V(0.72, DOCK_Y + 1.85, 2.22), lower)
        hip_holster = V(-0.62, DOCK_Y + 1.92, 2.02)
        aim_hand = V(-0.56, DOCK_Y + 2.52 + 0.15 * recoil, 2.86)
        hand_neg_x = lerp(hip_holster, aim_hand, draw)

        aim_dir = unit(fish_info["mid_center"] + V(0.0, 0.04, 0.0) - aim_hand)
        muzzle = _build_pistol(m, hand_neg_x, aim_dir, recoil=recoil, flash_amt=flash_amt)

        if flash_amt > 0.0:
            m.uniforms["flash"] = float(0.16 * flash_amt)
            m.uniforms["burst"] = tuple(float(v) for v in muzzle)

        for st in shot_times:
            dt = t - st
            if 0.0 <= dt < 1.1:
                m.air.emit(
                    np.array([muzzle + V(0.0, dt * 0.65, 0.0), muzzle + V(0.10, dt * 0.9, 0.08)]),
                    0.18 + 0.44 * dt,
                    0.44 * (1.0 - dt / 1.1),
                    3,
                    0.4,
                )
                _splash_burst(m, fish_pos + V(-0.18, 0.02, 0.12), t, st, strength=0.76, count=16)

        _build_angler(m, hip, yaw, lean, head_pitch, head_yaw, feet_l, feet_r,
                      hand_neg_x, hand_pos_x, wet_hands=True,
                      open_neg_x=False, open_pos_x=True,
                      fwd_neg_x=aim_dir if draw > 0.25 else None)
        splash_xy = (0.08, 3.10)
        splash_amp = 0.065 if any(0 <= t - st < 0.45 for st in shot_times) else 0.018

    _animate_water(m, t, splash_xy, splash_amp)


shot1 = Shot("hook", 0.0, [
    (0.0, (5.4, 2.85, 8.2), (0.05, 2.15, 1.95), 54),
    (2.65, (4.4, 2.55, 7.2), (0.05, 2.00, 2.25), 52),
], light="dawn", shadow=((0.0, 1.2, 2.2), 14.0), fast=((0.9, 2.4),))

shot2 = Shot("slip", 2.65, [
    (2.65, (3.85, 2.75, 7.15), (0.05, 2.28, 2.35), 50),
    (5.45, (3.55, 2.50, 6.75), (0.05, 2.05, 2.45), 48),
], light="dawn", shadow=((0.0, 1.2, 2.4), 11.0), fast=((4.1, 5.2),))

shot3 = Shot("technique", 5.45, [
    (5.45, (4.35, 2.35, 7.05), (0.05, 1.50, 2.55), 50),
    (6.45, (4.05, 2.15, 6.70), (0.05, 1.38, 2.65), 48),
    (7.65, (3.95, 2.45, 6.65), (0.05, 1.75, 2.55), 48),
    (9.52, (4.05, 2.80, 6.95), (0.05, 2.20, 2.45), 50),
], light="dawn", shadow=((0.0, 1.0, 2.4), 12.0))

shot4 = Shot("twist", 9.52, [
    (9.52, (4.85, 2.95, 7.95), (0.0, 2.38, 2.35), 52),
    (10.90, (4.35, 2.72, 7.35), (-0.08, 2.26, 2.40), 50),
    (11.04, (4.46, 2.82, 7.45), (-0.11, 2.32, 2.38), 51, 2.2),
    (11.30, (4.24, 2.68, 7.22), (-0.05, 2.24, 2.42), 50, -2.0),
    (11.56, (4.44, 2.80, 7.42), (-0.10, 2.33, 2.39), 51, 2.4),
    (11.82, (4.26, 2.69, 7.24), (-0.05, 2.24, 2.42), 50, -2.1),
    (12.08, (4.46, 2.82, 7.44), (-0.11, 2.34, 2.39), 51, 2.5),
    (12.34, (4.24, 2.68, 7.22), (-0.04, 2.23, 2.42), 50, -2.2),
    (12.60, (4.44, 2.81, 7.42), (-0.10, 2.33, 2.40), 51, 2.6),
    (12.82, (4.34, 2.74, 7.32), (-0.08, 2.28, 2.40), 50),
], light="dawn", shadow=((0.0, 1.5, 2.2), 14.0), rush=((10.95, 12.82),))

scene = Scene(
    length=12.82,
    fps=30,
    shots=[shot1, shot2, shot3, shot4],
    world=world,
    animate=animate,
    cast=(),
    look=LOOK,
    shader=SHADER,
    music=0.52,
    cues=[
        (0.0, "wind"),
        (0.35, "pass"),
        (1.35, "thump"),
        (1.55, "pass"),
        (3.40, "click"),
        (4.25, "thump"),
        (4.35, "pass"),
        (5.75, "ski"),
        (7.05, "click"),
        (8.35, "click"),
        (10.35, "click"),
        (11.02, "crack"), (11.02, "thump"),
        (11.28, "crack"), (11.28, "thump"),
        (11.54, "crack"), (11.54, "thump"),
        (11.80, "crack"), (11.80, "thump"),
        (12.06, "crack"), (12.06, "thump"),
        (12.32, "crack"), (12.32, "thump"),
        (12.58, "crack"), (12.58, "thump"),
    ],
)
