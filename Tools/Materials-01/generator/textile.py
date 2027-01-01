"""Procedural pressure-suit twill with a stitched, ribbed rescue webbing insert.

The diagonal repeat is exactly 96 mm in both tape coordinates. Heights
are in millimetres. Pixel centres sample a torus so there is no border pad.
"""
from math import sqrt

import numpy as np

_TAU = np.float32(2.0 * np.pi)
_PERIOD = 96.0


def _step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _bell(x, radius):
    return np.exp(-((x / radius) ** 2))


def _noise(rng, n, m):
    """Tensor-product value noise with an integer number of cells."""
    t = (np.arange(n, dtype=np.float32) + .5) * (m / n)
    i = t.astype(np.int32)
    j = (i + 1) % m
    u = _step(0, 1, t - i.astype(np.float32))
    vals = rng.standard_normal((m, m), dtype=np.float32)
    rows = vals[:, i] * (1 - u) + vals[:, j] * u
    return rows[i] * (1 - u[:, None]) + rows[j] * u[:, None]


def _dye(rgb, mask, shade, tint):
    for c, val in enumerate(tint):
        ch = rgb[:, :, c]
        ch += mask * (val / 255.0 * shade - ch)


def _weave(x, y, rng, n):
    """Two crossing yarn families and a double thread every 18 picks."""
    u = 288 * x + .070 * _noise(rng, n, 64) + .19 * _noise(rng, n, 13)
    v = 288 * y + .070 * _noise(rng, n, 64) + .19 * _noise(rng, n, 13)
    # A 2/2 twill. Soft selection keeps the crossings rounded.
    a = np.cos(_TAU * u)
    b = np.cos(_TAU * v)
    top = _step(-.50, .50, np.cos(_TAU * .25 * (u - v - .50)))
    yarn = (a * top + b * (1 - top)) * .5 + .5
    hill = .77 * yarn + .23 * (.5 + .25 * (a + b))
    # Closely paired, slightly more lustrous ripstop yarns.
    trip = _bell((u + 8.5) % 18 - 9, .95) + _bell((v + 8.5) % 18 - 9, .95)
    ridge = trip * .65 + .35 * _bell(trip - .76, .22)
    lint = rng.standard_normal((n, n), dtype=np.float32)
    grain = .023 * lint + .034 * _noise(rng, n, 445)
    return hill, ridge, grain


def build(n, seed=73):
    """Return independent sRGB, height, AO, roughness and metalness arrays."""
    rng = np.random.default_rng(seed)
    x = ((np.arange(n, dtype=np.float32) + .5) / n)[None, :]
    y = x.T
    # q points across the trim and s runs along its length. Under a UV
    # translation each coordinate advances by exactly one integer repeat.
    q = _PERIOD * (x + y - 1.0675) + .108 * _noise(rng, n, 10) + .026 * _noise(rng, n, 59)
    q = (q + 48) % 96 - 48
    s = _PERIOD * (x - y) + .068 * _noise(rng, n, 18)
    d = np.abs(q)
    # An offset flat-felled seam closes the second panel on the reverse.
    back = (q + 34 + 48) % 96 - 48
    panel = _step(-.24, .24, back) * (1 - _step(-.2, .2, q))
    macro = _noise(rng, n, 5)
    mottling = _noise(rng, n, 27)
    # Local sewing tension creates short creases which fade into the shell.
    folds = (.77 * np.sin(_TAU * (s / 9.60 + .07 * macro + .018 * d)) +
             .37 * np.sin(_TAU * (s / 4.00 - .04 * d + .013 * mottling)) +
             .32 * np.cos(_TAU * (s / 6.40 + .046 * d)))
    pleat = folds * (_bell(d - 11.5, 4.3) + .62 * _bell(back, 5.5))
    yarn, grid, grain = _weave(x + .00063 * pleat, y + .00028 * pleat, rng, n)
    rgb = np.empty((n, n, 3), dtype=np.float32)
    tint = .896 + .138 * yarn + .056 * grid + .025 * mottling + .021 * macro + grain
    for c, (a, b) in enumerate(zip((225, 76, 27), (158, 32, 29))):
        rgb[:, :, c] = tint * (a + (b - a) * panel) / 255
    del tint, panel
    h = (.059 * yarn + .031 * grid + .073 * grain + .17 * macro + .036 * mottling +
         .147 * pleat + .69 * _step(9.8, 16.5, d) - .55 * _bell(back, 4.5))
    rough = .761 - .097 * yarn - .032 * grid + .32 * grain + .019 * mottling
    ao = .844 + .133 * yarn + .016 * grid
    h += .34 * _bell(back + 1.30, 1.16) - .26 * _bell(back, .36)
    ao -= .21 * _bell(back, .79)
    # The tape sits inside a rolled opening. A fine elastic cord follows
    # each selvedge. Ribbing changes orientation at the centre of the tape.
    band = 1 - _step(6.96, 7.13, d)
    lip = _bell(d - 7.84, .61)
    groove = _bell(d - 7.13, .24)
    h += .54 * lip + .18 * _bell(d - 8.45, 1.0) - .235 * groove
    ao -= .12 * _bell(d - 7.2, 1.4) + .22 * groove
    _dye(rgb, lip, .92 + .11 * yarn + grain, (240, 74, 24))
    rib = .5 + .5 * np.cos(_TAU * (s * 2.5 + .61 * d))
    warp = np.cos(_TAU * q * 2.625)
    selv = _bell(d - 6.41, .42)
    center = _bell(d, 3.5)
    web = .183 + .25 * center + .155 * selv + .059 * rib + .008 * warp + .080 * grain
    h += band * (web - .059 * yarn - .031 * grid - .12 * pleat)
    ao += band * (.917 + .073 * rib - ao)
    rough += band * (.541 - .078 * rib + .054 * selv + .33 * grain - rough)
    _dye(rgb, band, .79 + .32 * rib + .066 * warp + grain + .038 * mottling,
         (35, 43, 52))
    del warp, web, lip, groove, selv, center, grid, folds, pleat, macro
    # A glass-bead tracer and pairs of orange directional chevrons woven
    # into the rescue tape. The reflective paint is a dielectric.
    tracer = 1 - _step(.39, .51, np.abs(d - 4.63))
    ind = ((s + .65 * d + 6) % 12) - 6
    marks = (1 - _step(2.96, 3.13, d)) * (
        1 - _step(.58, .72, np.abs(np.abs(ind) - 1.36)))
    _dye(rgb, tracer, .9 + .102 * rib + grain, (240, 223, 187))
    _dye(rgb, marks, .86 + .14 * rib + grain, (249, 113, 28))
    transfer = tracer + marks
    rough += transfer * (.345 + .078 * grain - rough)
    h += transfer * (.041 - .018 * rib)
    del tracer, marks, transfer, rib, band, yarn, ind
    # Each lockstitch has two needle dimples, a lifted filament bridge
    # and a fine helical twist. All stitch pitches divide 96 mm.
    def stitch(delta, pitch, phase, radius, color):
        z = (s + phase + .04 * mottling) / pitch
        across = delta + .048 * np.sin(_TAU * z)
        segment = (z + .5) % 1 - .5
        end = _step(.0, .17, .5 - np.abs(segment))
        arc = _bell(across, radius)
        hole = _bell((.5 - np.abs(segment)) * pitch, .29) * _bell(across, .345)
        channel = _bell(across, .515)
        slope = (.5 + .5 * np.cos(_TAU * (z * 5 + across * 1.10)))
        thread = (1 - _step(.56, 1.22, np.abs(across) / radius)) * end
        h[:] += (.293 * arc * end + .020 * slope * thread - .175 * hole - .118 * channel)
        ao[:] += .067 * thread - .212 * hole - .114 * channel
        rough[:] += thread * (.47 + .079 * slope + grain - rough)
        _dye(rgb, thread, .83 + .133 * slope + .063 * arc + .55 * grain, color)
    stitch(d - 9.62, 3.2, 0, .239, (247, 190, 121))
    stitch(d - 11.42, 3.2, 1.60, .195, (124, 36, 18))
    stitch(d - 5.89, 2.4, .23, .171, (114, 122, 121))
    stitch(back - 1.67, 3.2, .07, .205, (232, 111, 54))
    stitch(back + 1.62, 3.2, 1.67, .205, (255, 163, 67))
    return dict(width_mm=_PERIOD * sqrt(2.0), basecolor=np.clip(rgb, 0, 1, out=rgb),
                height=h, roughness=np.clip(rough, .22, .95, out=rough),
                ao=np.clip(ao, .32, 1, out=ao), metallic=np.zeros_like(h))
