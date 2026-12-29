"""Roseglass. A word becomes a ring of illuminated radial lancets.

Rotation happens exactly once per piece at build time, using TrueType component
matrices. GSUB chooses an arrangement of those pieces when the word is typed.
A pane has two independent parts, a coloured leaf and a cut-glass centre.
"""
from math import ceil, cos, pi, sin, tan
from string import ascii_letters, ascii_uppercase

from initials import capital
from press import Plate, Press, polar, star, tt

NAME = 'Roseglass'
SAMPLES = [('Alice', '[Alice]'), ('Iris', '[Iris]'), ('Solstice', '[Solstice]'),
           ('Celestine', '[Celestine]'), ('M', '[M]')]
DESCRIPTION = 'A stained-glass rose window spelled out in letters.'
PROMPT = 'Type a name in brackets, using 1 to 12 letters'
LIMIT = 12

# The first nine inks belong to the tracery. Each of the six glass colours
# then has a shadow, a body and a highlight. They change together with CPAL.
FIXED = 'lead midnight deep blue sky brass gold ivory pearl'.split()
KEYS = FIXED + [f'{h}{t}' for h in range(6) for t in range(3)]
PALETTES = {
    'Cathedral': (
        '10112b 18224a 213978 305aaa 58afd2 b16934 f6b844 fff3c4 fffdea '
        '8b163d e23a4f ff9978   0b5a6d 10acac 92efd4   2e3897 446be1 82d4ff '
        'b0461b f89426 ffdf6b   562472 9954b2 eaa7e1   08666e 26988b 9be7af'),
    'Pomegranate': (
        '290f25 411533 681b3b 9a274b d36a72 a14522 e79b42 ffe6b5 fff6d8 '
        '8d1235 db254d ff9b8e   9a3f11 ec7820 ffd460   652044 a63164 f89baa '
        '953a1e f16d34 ffbe60   681543 b32363 f27280   995030 e49a49 ffea96'),
    'Lagoon': (
        '071f2e 0b3448 09536a 0e7482 5cbeaf 8f7343 e3b85c fbf4cf eaffe7 '
        '0d525d 26ab9d b9f795   164b7c 168fb7 73e5e1   212f6b 3757ae 92bede '
        '8e5e2c c9974e f8e18f   085a68 1c8e83 bbf2b0   194e62 3697bb 95f8f4')
}
# Arrange common letters in different colours. No two have the same pair
# of glass colour and cut. For a four-letter name the word repeats twice.
ORDER = 'AIBNOULRSTYCEHKMPWDFGJVXQZ'


def signature(letter):
    k = ORDER.index(letter.upper())
    return k % 6, k // 6


def repeats(n):
    return 2*ceil(4/n)


def roundel():
    """The continuous outer fillet and centre seal lie behind all sectors."""
    p = Plate()
    c = 500
    p.dot('lead', c, c, 494)
    for radius, ink, weight in [(489, 'brass', 4), (481, 'gold', 4), (472, 'deep', 8),
                                (459, 'ivory', 3), (444, 'blue', 20),
                                (426, 'brass', 4), (112, 'gold', 8), (101, 'brass', 3),
                                (87, 'ivory', 4)]:
        p.ring(ink, c, c, radius, weight)
    for radius, weight in [(490, 7), (480, 2), (458, 5), (425, 3), (112, 6), (87, 4)]:
        p.ring(None, c, c, radius, weight)
    for i in range(96):
        angle = i*pi/48
        x, y = polar(471, angle)
        p.dot('ivory' if i%4 else 'gold', c+x, c+y, 3 if i%4 else 5, mono=i%2 == 0)
    for i in range(48):
        a, b = i*pi/24, (i+1)*pi/24
        def pt(r, t):
            u, v = polar(r, t)
            return u+c, v+c
        gem = [pt(440, a), pt(455, (a+b)/2), pt(440, b), pt(429, (a+b)/2)]
        p.fill('sky' if i%2 else 'gold', gem)
        p.fill('blue' if i%2 else 'brass', [gem[0], gem[2], gem[3]])
        p.stroke('lead', gem, 4, True, loop=True)
    p.dot('midnight', c, c, 81)
    for i in range(24):
        x, y = polar(98, i*pi/12)
        p.fill('gold', star(c+x, c+y, 7 if i%3 else 10, 4, .42, i*pi/12), True)
    for y in (432, 568):
        p.fill('gold', star(500, y, 7), True)
    return p


class Pane(Plate):
    """Local coordinates. +/-1 are the rays that bound one wedge, r is the
    distance along its axis. The taper automatically adapts to the word."""
    def __init__(self, count):
        super().__init__()
        self.half = pi/count
        self.factor = tan(self.half)
        self.lead = 6.5 if count < 15 else 4.8

    def point(self, u, r):
        return u*r*self.factor, r

    def path(self, coords):
        return [tuple(k for u, r in zip(seg[::2], seg[1::2]) for k in self.point(u, r))
                for seg in coords]

    def glass(self, key, path, rim='', weight=None):
        pts = self.path(path)
        self.fill(key, pts)
        if rim:
            self.stroke(rim, pts, weight or self.lead, True, loop=True)

    def vein(self, colour, path, w, mono=False):
        self.stroke(colour, self.path(path), w, mono)


def tracery(count):
    """A fixed web of lead, blue glass and stars, drawn once for each pitch."""
    p = Pane(count)
    r = cos(p.half)
    outer = 423*r
    # Dark enamel on the outside of the arch and a fan of cut blue panes.
    p.glass('deep', [(-1, 117*r), (-1, outer), (0, 423/r, 1, outer),
                     (1, 117*r), (0, 117/r, -1, 117*r)])
    for side in (-1, 1):
        s = side
        p.glass('blue', [(s, 210), (.82*s, 254, .60*s, 326, .12*s, 375),
                         (.53*s, 346), (s, 368)], 'lead')
        p.glass('sky', [(s, 236), (.79*s, 299), (.71*s, 339), (.94*s, 303)])
        p.glass('midnight', [(s, outer), (s, 352), (.65*s, 330), (0, 396),
                             (0, 421)], 'lead')
        p.glass('blue', [(s*.85, outer-4), (s*.75, 358), (s*.45, 377),
                         (s*.16, 416)])
        p.glass('sky', [(s*.75, outer-3), (s*.35, outer+2), (s*.55, 386)])
        # Gold rib between neighbouring leaves.
        p.vein('lead', [(s, 119*r), (s, outer)], p.lead+2, True)
        p.vein('brass', [(.94*s, 132*r), (.94*s, 245)], 3.2)
    # Only the clockwise rib carries a jewel, exactly once per boundary.
    x, y = polar(363, p.half)
    rad = min(29, 115*p.factor)
    for ink, k in [('lead', 1.2), ('gold', 1), ('lead', .8), ('blue', .65)]:
        p.dot(ink, x, y, rad*k)
    p.fill('ivory', star(x, y, rad*.61, 4, .35, p.half), True)
    p.ring(None, x, y, rad, 4)
    return p


def leaf(count):
    """Four colour channels are remapped per letter. The dark and golden
    outlines separating the lights are also the single-ink outline."""
    p = Pane(count)
    blade = [(0, 119), (-1.19, 208, -1.22, 323, 0, 407),
             (1.22, 323, 1.19, 208, 0, 119)]
    p.glass('body', blade, 'lead', p.lead*1.8)
    p.glass('shadow', [(0, 126), (.96, 216, 1.01, 307, 0, 400)])
    for s in (-1, 1):
        p.vein('gold', [(0, 131), (1.02*s, 211, 1.11*s, 313, 0, 399)], 3.7)
        p.glass('shine', [(.16*s, 165), (.73*s, 218, .84*s, 267, .60*s, 302),
                          (.67*s, 260, .34*s, 202, .16*s, 165)])
        p.vein('lead', [(.17*s, 163), (.53*s, 214, .71*s, 251, .58*s, 311)],
               p.lead*.75, True)
        p.glass('shine', [(.14*s, 377), (.46*s, 340), (.56*s, 306),
                          (.36*s, 328)])
        p.glass('accent', [(.9*s, 141), (.78*s, 175), (.68*s, 191),
                            (.32*s, 143), (.59*s, 124)], 'lead', 3.7)
    p.glass('shadow', [(0, 125), (-.48, 157), (0, 199), (.48, 157)], 'lead')
    p.glass('ivory', [(0, 137), (-.19, 157), (0, 170), (.19, 157)])
    p.glass('accent', [(0, 390), (-.24, 360), (0, 341), (.24, 360)], 'lead', 5)
    p.glass('ivory', [(0, 379), (-.10, 361), (0, 354), (.10, 361)])
    return p


def cut(count, kind):
    p = Pane(count)
    rad = min(41, 138*p.factor)
    centre = 263
    if kind == 0:  # a many-pointed star in a field of midnight glass
        p.glass('midnight', [(0, 170), (-.76, 246, -.57, 302, 0, 348),
                             (.57, 302, .76, 246, 0, 170)], 'lead')
        p.fill('gold', star(0, centre, rad*1.04, 8, .48), True)
        p.fill('ivory', star(0, centre, rad*.9, 4, .36))
        p.dot('lead', 0, centre, rad*.25)
        for y in (205, 319):
            p.dot('sky', 0, y, 5, mono=True)
    elif kind == 1:  # fleur-de-lis
        for s in (-1, 1):
            p.glass('ivory', [(0, 211), (.22*s, 257, .51*s, 237, .49*s, 223),
                              (.82*s, 278, .27*s, 274, 0, 247)], 'lead', 4)
        p.glass('gold', [(0, 198), (-.1, 237, -.52, 265, 0, 330),
                         (.52, 265, .1, 237, 0, 198)], 'lead')
        p.glass('ivory', [(0, 234), (-.12, 269), (0, 310), (.12, 269)])
        p.vein('lead', [(-.32, 218), (.32, 218)], 13, True)
        p.vein('gold', [(-.32, 218), (.32, 218)], 4)
    elif kind == 2:  # a pair of faceted lozenges
        for y, h in [(220, 40), (296, 50)]:
            diamond = [(0, y-h), (-.49, y), (0, y+h), (.49, y)]
            p.glass('blue', diamond, 'lead')
            p.glass('sky', [diamond[0], diamond[1], diamond[2]])
            p.glass('ivory', [(0, y-h*.64), (-.22, y), (0, y+h*.64), (.22, y)])
    elif kind == 3:  # three circles of coloured glass in a roundel
        for y, rr in [(199, rad*.43), (318, rad*.53), (258, rad*.97)]:
            p.dot('lead', 0, y, rr+4)
            p.dot('gold', 0, y, rr)
            p.dot('midnight', 0, y, rr*.74)
            p.ring(None, 0, y, rr, 5)
            p.fill('ivory', star(0, y, rr*.62, 6, .46), True)
    else:  # laurel
        for y in (189, 231, 273):
            for s in (-1, 1):
                p.glass('sky' if s == 1 else 'ivory',
                        [(0, y), (0, y+45, .4*s, y+43, .48*s, y+47),
                         (.41*s, y+22, .32*s, y+7, 0, y)], 'lead', 4)
        p.vein('lead', [(0, 179), (0, 336)], 6, True)
        p.vein('gold', [(0, 181), (0, 331)], 2)
    return p


def matrix(a):
    """Clockwise around the window centre, from twelve o'clock."""
    return cos(a), -sin(a), sin(a), cos(a), 500, 350


def stencil(f, name, plate):
    """One outline per ink for the rotating stencils."""
    components = []
    for i, (colour, path) in enumerate([(None, plate.black)] + plate.layers):
        if path:
            key = f.g(f'{name}.{i}')
            f.shape[key] = tt(path)
            components.append((colour, key))
    return components


def stamp(f, name, master, angles, colours=None):
    transforms = [matrix(a) for a in angles]
    layers = []
    for i, (ink, key) in enumerate(master):
        segment = f.composite(name if ink is None else f'{name}.{i}',
                              [(key, tr) for tr in transforms])
        if ink:
            layers.append((segment, ink))
    f.layers[name] = [(glyph, f.inks[(colours or {}).get(c, c)]) for glyph, c in layers]
    return name


def build_ring(f, n, capitals):
    copies = repeats(n)
    pitch = n*copies
    turn = 2*pi/pitch
    rib = stencil(f, f'rib{n}', tracery(pitch))
    arch = stamp(f, f'arch{n}', rib, [i*turn for i in range(pitch)])
    pane = stencil(f, f'leaf{n}', leaf(pitch))
    centres = [stencil(f, f'cut{n}.{k}', cut(pitch, k)) for k in range(5)]
    # The optional reading layer uses the same engraved initials as the
    # seal. Each little roundel is tangent to the ring of petals.
    radius = min(57, 260*tan(pi/pitch)*.83)
    disk = Plate()
    disk.dot('lead', 0, 260, radius+4)
    disk.ring('gold', 0, 260, radius-2, 3.8, True)
    badge = stencil(f, f'badge{n}', disk)
    cells, readable = {}, {}
    for i in range(n):
        angles = [turn*(i+j*n) for j in range(copies)]
        # Copy colour references, never the actual contours of a lancet.
        shades = []
        for h in range(6):
            colours = dict(shadow=f'{h}0', body=f'{h}1', shine=f'{h}2', accent=f'{(h+3)%6}1')
            label = f'pane{n}_{i}_{h}'
            if not h:
                stamp(f, label, pane, angles, colours)
            else:
                source = shades[0]
                f.g(label)
                f.shape[label] = f.shape[source]
                f.layers[label] = [(glyph, f.inks[colours.get(c, c)])
                                   for (glyph, _), (c, _) in zip(f.layers[source], pane[1:])]
            shades.append(label)
        details = [stamp(f, f'inlay{n}_{i}_{k}', pattern, angles)
                   for k, pattern in enumerate(centres)]
        setting = stamp(f, f'seat{n}_{i}', badge, angles)
        k = radius/80
        rotations = [(k*cos(a), -k*sin(a), k*sin(a), k*cos(a),
                      round(500+260*sin(a)), round(350+260*cos(a))) for a in angles]
        for c in ascii_uppercase:
            hue, design = signature(c)
            cells[i, c] = [shades[hue], details[design]]
            letter = f.composite(f'read{n}_{i}_{c}', [(capitals[c], tr) for tr in rotations])
            f.layers[letter] = [(letter, f.inks['ivory'])]
            readable[i, c] = [shades[hue], setting, letter]
    return arch, cells, readable


def make():
    f = Press(NAME, DESCRIPTION, KEYS, {k: v.split() for k, v in PALETTES.items()})
    seal = f.picture('seal', roundel())
    letters = {c: f.picture(f'mono{c}', capital(c), x=500, y=500) for c in ascii_uppercase}
    capitals = {c: f.picture(f'letter{c}', capital(c), y=150) for c in ascii_uppercase}
    lengths = range(1, LIMIT+1)
    opening = f.bracket(ascii_letters, lengths)
    stop = f.g('finish')
    f.adv[stop] = 1000
    rules, render, decode = [], {}, {}

    def register(code, idx, c, prefix):
        key = idx, c.upper()
        decode[code] = f.g('show.'+code)
        render[code] = prefix + panels[key]
        render[decode[code]] = prefix + readable[key]

    for n in lengths:
        arch, panels, readable = build_ring(f, n, capitals)
        prev = [opening[n, c] for c in ascii_letters]
        for c in ascii_letters:
            register(opening[n, c], 0, c, [seal, arch, letters[c.upper()]])
        # Each character knows its angular position from the previous one.
        for i in range(1, n):
            code = {f.t[c]: f.g(f'p{n}_{i}_{c.upper()}') for c in ascii_letters}
            rules.append(((prev,), code, ()))
            for c in ascii_uppercase:
                register(code[f.t[c]], i, c, [])
            prev = list(dict.fromkeys(code.values()))
        rules.append(((prev,), {f.t[']']: stop}, ()))
    f.ctx(rules)
    f.alternate('ss01', decode)
    f.subst(render)
    return f
