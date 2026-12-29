"""Ridgeline. One digit per summit. Every adjacent pair shares a slope.

The sky, ground and moving sun are separate from the 100 two-point blocks.
All the 'random' work here is engraving the blocks at build time. At shaping
time GSUB finds the lowest interval of the supplied profile, including for
profiles that have never been seen by the builder.
"""
from math import cos, pi, sin
from random import Random

import pathops
from fontTools.colorLib.builder import buildCOLR, populateCOLRv0
from fontTools.ttLib.tables.otTables import PaintFormat as PF

from press import Plate, Press, outline, star
from kit import SK, scale, stroke_path, tt

NAME = 'Ridgeline'
SAMPLES = [
    ('Alpine lake', '[468964201357642]'),
    ('The pass', '[98642100135789]'),
    ('Island', '[012489852100]'),
    ('Pi', '[3141592653589793]'),
]
DESCRIPTION = 'A mountain panorama drawn from a row of heights. The sun follows the lowest pass.'
PROMPT = 'Type 2 to 48 digits inside square brackets'
MAX_DIGITS = 48
W = 264
BLEED = 6
END = W + BLEED
WATER = 279
STEPS = 72
SKY_OVERHANG = 232  # continue beneath the following sky, short of its far edge
SHORE = (312, 326, 313, 289, 301, 321, 302, 290, 312, 295, 308, 323, 303)

# Sky high, middle, low. All other inks are spot colours.
SWATCHES = {
    'Apricot': ('554981', 'f28b76', 'ffe2a1',
                'fff6c7 ffc883 ffa074 ffc394 e68977 c06b78 965577 67486e 3b375b '
                'ffe3ab ffad83 d8797a 423962 232b49 14223b f2a284 d57878 774c6c 382f50 101d32'),
    'Blue hour': ('0c183c', '365ba2', '7ce4e3',
                  'f2fff7 aee9fa 73a9de 6398d1 579ec4 426eac 334e91 263874 18274f '
                  'd4f6ff 78cde4 558ac0 152952 0c1c40 081330 5bb0cd 386ba6 284385 142347 050e23'),
    'Evergreen': ('40858b', 'c1d58d', 'ffe8a4',
                  'fffadf fff0a5 efdc90 f4edb1 dcbc75 b19566 7b805c 496961 23484b '
                  'fff3d0 fbc976 d69e5b 315b52 183f40 0a292f e8c574 93aa76 478984 19555a 091d26'),
}
KEYS = ('sun halo1 halo2 cloud air far stone face shade snow light copper foothill forest pine '
        'water shine waves deep ink').split()


def blend(a, b, t):
    return ''.join(f'{round((1-t)*int(a[k:k+2], 16)+t*int(b[k:k+2], 16)):02x}'
                   for k in (0, 2, 4))


def sky_colours(top, middle, bottom, swatches):
    colours = swatches.split()
    for j in range(STEPS):
        t = j/(STEPS-1)
        colours.append(blend(bottom, middle, t/.57) if t < .57 else
                       blend(middle, top, (t-.57)/.43))
    return colours


def wash(first, final):
    """One section of the sky and lake, relative to its own slope."""
    # At a butt joint every band of the gradient would be antialiased on
    # the same column. Stagger their left edges inside the preceding panel.
    def left(overlap):
        return 0 if first else SKY_OVERHANG-overlap

    end = END if final else W+SKY_OVERHANG
    p = Plate()
    p.rect('water', left(48), 0, end, WATER+1)
    p.rect('waves', left(96), 226, end, WATER)
    p.rect('shine', left(144), 182, end, 235)
    p.rect('shine', left(96), 0, end, 55)
    p.rect('s0', left(48), WATER, end, 1000)
    for j in range(1, STEPS):
        p.rect(f's{j}', left(48+2*j), 430+570*j/STEPS, end, 1000)
    return p


class RidgePress(Press):
    def color_tables(self, fb, palettes):
        # Keep both formats. Modern renderers can paint a single gradient
        # and use explicit clip boxes. Older readers use the banded COLRv0
        # skyline and the same solid foreground shapes.
        fb.setupCPAL(list(palettes.values()), paletteLabels=list(palettes))
        gradient = dict(Format=PF.PaintLinearGradient,
                        ColorLine=dict(Extend='pad', ColorStop=[
                            (0, self.inks['s0'], 1), (.57, self.inks['middle'], 1),
                            (1, self.inks[f's{STEPS-1}'], 1)]),
                        x0=0, y0=280, x1=0, y1=850, x2=1000, y2=280)
        paints, clips = {}, {}
        glyf = fb.font['glyf']
        for name, layers in self.layers.items():
            group = []
            for glyph, ink in layers:
                if ink == self.inks['clear']:
                    continue
                if ink == self.inks['s0']:
                    # The bottom sky shape covers the rest of the bands.
                    group.append((PF.PaintGlyph, gradient, glyph))
                    break
                group.append((PF.PaintGlyph, (PF.PaintSolid, ink, 1), glyph))
            paints[name] = (PF.PaintColrLayers, group)
            # GPU text renderers can paint large glyphs after smaller ones.
            # Use exactly one em of height for every picture in the run.
            clips[name] = (min(glyf[g].xMin for g, _ in layers), -150,
                           max(glyf[g].xMax for g, _ in layers), 850)
        ids = fb.font.getReverseGlyphMap()
        colr = buildCOLR(paints, version=1, glyphMap=ids, clipBoxes=clips)
        populateCOLRv0(colr.table, self.layers, ids)
        fb.font['COLR'] = colr


def match_paint_bounds(f):
    # COLRv0 has no clip boxes. Share a transparent rule between the foreground
    # pictures. It gives even a tiny canoe the sky's full vertical bounds
    # without changing the black outlines, spacing or visible colour.
    rule = f.g('extent')
    f.shape[rule] = tt(outline([(0, -150), (0, 850), (1, 850), (1, -150)]))
    for name, layers in f.layers.items():
        if not name.startswith('sky'):
            layers.insert(0, (rule, f.inks['clear']))


def sun_y(score):
    return 658 + 11*score


def solar(score):
    p = Plate()
    x, y = W/2, sun_y(score)
    for colour, radius in [('halo2', 126), ('halo1', 111), ('sun', 96)]:
        p.dot(colour, x, y, radius)
    p.ring(None, x, y, 96, 6)
    for j in range(15):
        a = (j+.5)*pi/15
        p.stroke(None, [(x+107*cos(a), y+107*sin(a)), (x+120*cos(a), y+120*sin(a))], 3)
    return p


def geese():
    p = Plate()
    for x, y, k in [(38, 810, .58), (94, 851, 1.12), (175, 876, .86), (202, 810, .53)]:
        wing = [(-32, 9), (-14, 10, -7, 5, 0, 0), (6, 12, 21, 19, 35, 20),
                (17, 14, 8, 4, 1, -9), (-9, 0, -20, 5, -32, 9)]
        p.fill('ink', [tuple((x if i%2 == 0 else y)+v*k for i, v in enumerate(q))
                       for q in wing], True)
    return p


def engraving(x0, y0, x1, y1, rough, rng, depth=4):
    """Midpoint displacement with exact endpoints, including at block edges."""
    if not depth:
        return [(x0, y0), (x1, y1)]
    u = rng.uniform(.39, .61)
    x = x0+(x1-x0)*u
    y = y0+(y1-y0)*u+rng.uniform(-rough, rough)
    return (engraving(x0, y0, x, y, rough*.56, rng, depth-1)[:-1] +
            engraving(x, y, x1, y1, rough*.56, rng, depth-1))


def below(p, colour, ridge, bottom, mono=0):
    # Knock out the ink that lies behind a nearer range, leaving a short
    # overlap under its crest. Without this, all the colour separations
    # are antialiased on the same vertical pixel at the left of a slope.
    if p.layers:
        hidden = outline([(-10, bottom-10), (-10, ridge[0][1]-5)] +
                         [(x, y-5) for x, y in ridge] +
                         [(END+10, ridge[-1][1]-5), (END+10, bottom-10)])
        def trim(q):
            return pathops.op(q, hidden, pathops.PathOp.DIFFERENCE, clockwise=True)
        p.layers = [(name, q) for name, path in p.layers if (q := trim(path))]
        p.black = trim(p.black)
    p.fill(colour, ridge + [(END, ridge[-1][1]), (END, bottom), (0, bottom)])
    if mono:
        p.stroke(None, ridge + [(END, ridge[-1][1])], mono, square=True)


def height(value):
    return 437+43*value


def underlap(value):
    """Back both sides of an interior join, even at subpixel sizes."""
    p = Plate()
    for colour, y, drop in [('air', 550+12*value, 96), ('face', height(value), 96),
                            ('foothill', 364+6*value, 24)]:
        # The taper stays below both ridges even at a sharp 0-9-0 peak.
        top = y-10
        p.fill(colour, [(-48, WATER), (-48, top-drop), (0, top),
                        (48, top-drop), (48, WATER)])
    return p


def survey(value, edge):
    """A numbered guide at the exact sample point. The two end labels
    cant inwards, keeping the type inside the bounds of the print.
    """
    p = Plate()
    x, y = edge*36, height(value)
    p.stroke('ink', [(0, y), (x, y+58)], 6, True)
    p.stroke('sun', [(0, y), (x, y+58)], 2.5)
    cx = edge*7
    p.dot('ink', cx, y, 7, mono=True)
    p.dot('sun', cx, y, 4.5)
    p.dot('ink', x, y+66, 33)
    p.ring('sun', x, y+66, 30, 2.8, True)
    w, strokes = SK[str(value)]
    p.add('sun', stroke_path(scale(strokes, .056, x-w*.028, y+50), 2.9), True)
    return p


def terrain(a, b, variation=0):
    """The top of the near range touches y=437+43*d at each sample."""
    p = Plate()
    rng = Random(1729+100*variation+10*a+b)
    for base, factor, colour, variance in [(550, 12, 'air', 59), (490, 16, 'far', 70)]:
        far = engraving(0, base+factor*a, W, base+factor*b, variance, rng)
        below(p, colour, far, WATER, 2.8 if colour == 'air' else 0)
        # One bright plane on the sunward face of a distant crag.
        for j in (3, 7, 12):
            x, y = far[j]
            if y > far[j-2][1]:
                if x < 44:
                    continue
                p.fill('cloud' if colour == 'air' else 'air',
                       far[j-2:j+1] + [(x-26, y-42), (x-21, y-27), (x-43, y-48)])

    ridge = engraving(0, height(a), W, height(b), 48, rng, 5)
    below(p, 'face', ridge, WATER, 5)
    # Carve a set of buttresses from the ridgeline. A spur starts at one
    # summit and leans into the face, so there are no square-cut facets at
    # the block boundary. Its shorter snowfields use the very same spine.
    def flow(j, depth):
        x, y = ridge[j]
        u = x/W
        d = max(0, min(depth, y-337))
        k = min(1, d/174)
        bend = 31*sin(2*pi*u+b*2.7) + 13*sin(5*pi*u+a*2) + 15*cos(b+a*4)
        pos = x+(64-128*u+bend)*k + 9*sin(u*pi)*sin(d/36)*k
        return min(W, max(0, pos)), y-d

    def channel(j, drop, rough):
        q = []
        for step in range(8):
            x, y = flow(j, drop*step/7)
            if step and step < 7:
                x += rng.uniform(-rough, rough)
            q.append((max(0, min(W, x)), y))
        return q

    edges = [0, 5, 10, 16, 21, 26, 32]
    for i in range(1, len(edges)-1):
        centre = edges[i]
        edges[i] = (min if i%2 else max)(range(centre-2, centre+3), key=lambda j: ridge[j][1])
    for i, j in zip(edges, edges[1:]):
        x, y = ridge[i]
        z, h = ridge[j]
        slope = (h-y)/(z-x)
        sunward = slope > -.12
        fill = ('stone' if slope < .8 else 'copper') if sunward else 'shade'
        mid = (i+j)//2
        depth = min(y, h)-336
        long = depth*rng.uniform(.62, 1)
        short = long*rng.uniform(.18, .55)
        left = channel(i, short if sunward else long, 6)
        right = channel(j, long if sunward else short, 6)
        tail = [flow(mid, long*.57), flow(mid, long*.78), flow(i, long*.58)]
        p.fill(fill, ridge[i:j+1] + right[1:] + tail + left[:0:-1])
        if j-i > 2:
            p.fill('face' if sunward else 'stone', ridge[mid:j+1] +
                   channel(j, short*.79, 4)[1:] + [flow(mid, long*.8), flow(mid, long*.1)])
        if i and rng.random() < .8:
            p.stroke(None, left, 3)

    # Snow gathers in ragged caps, then runs down a few gullies. A single
    # contour travels back along each cap, avoiding a sawtooth for every point.
    for i, j in zip(edges, edges[1:]):
        sunny = ridge[j][1] > ridge[i][1]
        if max(y for _, y in ridge[i:j+1]) < 617:
            continue
        under = []
        for k in range(i, j+1):
            snow = max(0, ridge[k][1]-609)
            fraction = rng.uniform(.35, .96) if sunny else rng.uniform(.05, .34)
            if k == i or k == j:
                fraction *= .35
            if k == 0 or k == 32:
                fraction = 0
            drop = snow*fraction
            u, v = flow(k, drop)
            under.append((u, v))
            if drop > 38 and k%3 == 0:
                under.extend([flow(k, drop-22), flow(k, drop*1.19)])
                p.stroke(None, channel(k, drop*.66, 4)[1:], 3)
        p.fill('light' if sunny else 'stone', ridge[i:j+1]+under[::-1])
        if sunny:
            p.fill('snow', ridge[i:j+1] + [flow(k, max(0, ridge[k][1]-624)*
                   (rng.uniform(.08, .35) if k not in (0, 32) else 0))
                   for k in range(j, i-1, -1)])
        elif j-i > 2:
            p.fill('light', ridge[i:i+3] + [flow(i+2, 11), flow(i+1, 36)])
    # Slender, broken patches of scree below the cliffs.
    for j in range(2, 31, 2):
        d = rng.uniform(58, 195)
        if ridge[j][1]-d < 410:
            continue
        points = [flow(j, d), flow(j+1, d+21), flow(j+1, d+57), flow(j, d+30)]
        p.fill('stone' if j%3 else 'shade', points, j%6 == 0)
    # A low, softer ridge separates the high alpine faces from the lake.
    near = engraving(0, 364+6*a, W, 364+6*b, 28, rng)
    below(p, 'foothill', near, WATER, 3.6)
    return p


def fir(p, colour, x, y, h, rng, mono=False, detailed=False):
    """A wind-cut fir with a split, irregular edge to each bough."""
    lean = rng.uniform(-.048, .048)
    count = 12 if detailed else 6
    width = rng.uniform(.135, .208)
    points = [(0, 1)]
    for side in (1, -1):
        branch = []
        for j in range(count):
            t = (j+1)/(count+1)
            w = width*t**.77*rng.uniform(.63, 1.02)
            branch.extend([(side*w*.64, 1-t+.42/count), (side*w, 1-t)])
            if detailed:
                branch.extend([(side*w*.8, 1-t+.035), (side*w*.91, 1-t-.001),
                               (side*w*.62, 1-t+.025), (side*w*.73, 1-t-.003)])
            branch.append((side*w*.54, 1-t+.18/count))
        branch.extend([(side*.015, .13), (side*.017, 0)])
        points += branch if side > 0 else branch[::-1]
    p.fill(colour, [(min(END, max(0, x+h*(u+lean*v))), y+h*v) for u, v in points], mono)


def foreshore(index):
    p = Plate()
    rng = Random(910+index)
    # The independent shore rhythm breaks up repeated samples such as 5555.
    ja, jb = SHORE[index], SHORE[(index+1) % len(SHORE)]
    edge = engraving(0, ja, W, jb, 9, rng)
    below(p, 'forest', edge, WATER, 0)
    for j in range(36):
        x = rng.uniform(6, W-6)
        y = ja+(jb-ja)*x/W-12
        h = rng.uniform(23, 57) + 6*sin(x/24)
        fir(p, 'forest', x, max(y, WATER), h, rng)
    p.rect('pine', 0, WATER, END, WATER+9)
    for j in range(15):
        x = rng.uniform(9, W-9)
        h = rng.uniform(14, 46)
        fir(p, 'pine', x, WATER, h, rng, mono=j%3 == 0)
    p.rect(None, 0, WATER, END, WATER+5)
    # Broken horizontal reflections, lengthening towards the viewer.
    for j in range(32):
        y = rng.uniform(8, WATER-5)
        x = rng.uniform(2, W-45)
        length = min(W-x, rng.uniform(12, 138))
        col = ('deep' if j%4 == 0 else 'shine') if y > 230 else (
            'waves' if y < 76 or j%3 == 0 else 'water' if y > 170 else 'shine')
        p.fill(col, [(x, y), (x+length*.74, y+2), (x+length, y-1),
                     (x+length*.20, y-3.5)], j%6 == 0)
    # Long slivers of cloud.
    for j in range(rng.choice([0, 1, 2, 3])):
        x, y = rng.uniform(5, 104), rng.uniform(882, 961)
        w = rng.uniform(70, 152)
        p.fill('cloud', [(x, y), (x+w*.4, y+6), (x+w*.85, y+4), (x+w, y),
                         (x+w*.67, y-.5), (x+w*.48, y-4)])
    for j in range(8):
        x, y = rng.uniform(9, W-9), rng.uniform(879, 992)
        if j == 0 and index%2:
            p.fill('sun', star(x, y, 8))
        else:
            p.dot('sun', x, y, rng.uniform(.9, 2.5))
    return p


def skiff():
    p = Plate()
    rng = Random(147)
    for j in range(22):
        y = WATER-7-j*11.55
        x = W/2 + rng.uniform(-39, 39)
        w = rng.uniform(7, 53) + (23 if j < 6 else 0)
        p.fill('sun' if j%3 else 'halo1',
               [(x-w, y), (x+w*.6, y+3), (x+w, y), (x+w*.1, y-3)])
    # A little canoe, one kneeling paddler, an oar and a wake.
    p.fill('waves', [(48, 85), (203, 85), (153, 74), (96, 76)])
    p.fill('ink', [(54, 111), (95, 99, 162, 98, 212, 113),
                   (197, 94, 181, 88, 170, 87), (92, 87), (70, 90, 54, 111)], True)
    p.dot('ink', 119, 140, 6.2, mono=True)
    p.fill('ink', [(102, 103), (109, 129), (118, 135), (126, 128), (127, 115),
                   (139, 106), (138, 99)], True)
    p.stroke('ink', [(119, 126), (133, 117), (147, 128)], 5, True)
    p.stroke('ink', [(136, 136), (174, 82)], 3.9, True)
    p.fill('ink', [(158, 100), (169, 96), (181, 80), (173, 75)], True)
    p.stroke('sun', [(51, 85), (117, 85)], 3)
    p.stroke('ink', [(92, 76), (152, 76)], 3, True)
    return p


def edge_trees(right, narrow=False):
    p = Plate()
    rng = Random(701+right)
    coords = [(2, 382), (27, 225), (62, 169), (89, 95)] if right else [
        (6, 294), (46, 189), (79, 104), (101, 72)]
    x = lambda u: END-u if right else u
    p.fill('ink', [(x(0), 0), (x(0), 110), (x(29), 80), (x(72), 51),
                   (x(94), 27), (x(101), 30), (x(151), 0)], True)
    for u, h in coords:
        fir(p, 'ink', x(u), 85-.7*u, h, rng, True, True)
    if narrow:
        # Give the canoe clear water, even in a two-digit print.
        transform = (.47, 0, 0, .71, .53*END if right else 0, 0)
        p.layers = [(key, layer.transform(*transform)) for key, layer in p.layers]
        p.black = p.black.transform(*transform)
    return p


def make():
    f = RidgePress(NAME, DESCRIPTION, KEYS+[f's{j}' for j in range(STEPS)]+['middle', 'clear'],
                   {k: sky_colours(*v)+[v[1], '00000000'] for k, v in SWATCHES.items()})
    f.revision = 1.002
    num = range(10)
    sizes = range(2, MAX_DIGITS+1)
    opening = f.bracket('0123456789', sizes)
    left, right = f.m('west'), f.m('east')
    tail, foot, step = f.g('tail'), f.m('bed'), f.m('step')
    digit = [f.g(f'd{i}') for i in num]
    pin = {(i, e): f.m(f'pin{i}_{e}') for i in num for e in (-1, 0, 1)}
    last = [f.g(f'last{i}') for i in num]
    start = [f.g(f'a{i}') for i in num]
    end = [f.g(f'b{i}') for i in num]
    read = {f.t[str(i)]: digit[i] for i in num}
    read[f.t[']']] = tail
    f.ctx([(([*opening.values(), *digit],), read, ())])
    # Duplicate each interior point. One copy ends its left slope and the
    # other begins its right slope. A true two-glyph ligature joins each pair.
    f.subst({**{g: [left, start[int(c)]] for (_, c), g in opening.items()},
             **{digit[i]: [end[i], start[i]] for i in num}})
    slopes = {(a, b): f.picture(f'ridge{a}{b}', terrain(a, b)) for a in num for b in num}
    f.liga({**{(start[a], end[b]): v for (a, b), v in slopes.items()},
            **{(start[i], tail): last[i] for i in num}})
    # The sky advances with the land. If an engine rounds the advances to
    # whole pixels, the two layers still finish on exactly the same edge.
    joins = [f.picture(f'join{i}', underlap(i), x=W) for i in num]

    def panels(first, final):
        sky = f.picture(f'sky{int(first)}{int(final)}', wash(first, final))
        return {g: [sky, g] if final else [sky, joins[b], g] for (_, b), g in slopes.items()}

    f.ctx([(([left],), panels(True, True), (last,)),
           (([left],), panels(True, False), ()),
           ((), panels(False, True), (last,)),
           ((), panels(False, False), ())])

    # Find the leftmost global minimum in one prefix scan. A new record
    # survives only if there is no later record inside the same brackets.
    ranks = range(19)
    raw = [f.m(f'sum{i}') for i in ranks]
    best = [f.m(f'best{i}') for i in ranks]
    held = [f.m(f'held{i}') for i in ranks]
    f.subst({**{g: [raw[a+b], g, foot, pin[a, 0], step] for (a, b), g in slopes.items()},
             **{last[i]: [right, pin[i, -1]] for i in num}})
    f.ctx([(([left],), {pin[i, 0]: pin[i, 1] for i in num}, ())],
          ms=[left, right, *pin.values()])
    f.ctx([(([left],), dict(zip(raw, best)), ())] +
          [(([best[j], held[j]],), {raw[k]: best[k] if k < j else held[j] for k in ranks}, ())
           for j in ranks], ms=[left, right]+raw+held+best)
    f.ctx([((), dict(zip(best, held)), (best,))], ms=[left, right]+best)
    glow = f.m('glow')
    f.ctx([((list(slopes.values()), best), {foot: [foot, glow]}, ())])
    flock = f.m('flock')
    f.ctx([((best,), {g: flock for g in held}, ())], ms=[left, right, flock]+best+held)
    # Independent foreground phase, including over an unchanging skyline.
    shore = [f.m(f'coast{i}') for i in range(len(SHORE))]
    f.ctx([(([left],), {foot: shore[0]}, ())] +
          [(([g],), {foot: shore[(i+1)%len(shore)]}, ()) for i, g in enumerate(shore)],
          ms=shore+[foot, left, right])
    # Long flat runs are common in recorded data. Vary their interior
    # facets and distant peaks without changing either sampled endpoint.
    rhythm = (0, 1, 2, 0, 3, 2, 1, 3, 0, 1, 3, 2, 1)
    f.ctx([((), {slopes[i, i]: f.picture(f'ridge{i}{i}.v{k}', terrain(i, i, k)) for i in num},
            ([s for s, v in zip(shore, rhythm) if v == k],)) for k in (1, 2, 3)])
    f.subst({g: f.picture(f'strand{i}', foreshore(i)) for i, g in enumerate(shore)})
    frame = [left, right, step, glow]
    f.ctx([(([glow], [left]), {step: [f.picture('shortL', edge_trees(False, True)), step]}, ()),
           (([left],), {step: [f.picture('nearL', edge_trees(False)), step]}, ())], ms=frame)
    f.ctx([(([glow],), {step: [f.picture('shortR', edge_trees(True, True)), step]}, ([right],)),
           ((), {step: [f.picture('nearR', edge_trees(True)), step]}, ([right],))], ms=frame)

    f.adv[f.g('move')] = W
    f.adv[f.g('finish')] = BLEED
    f.alternate('ss01', {g: f.picture(f'survey{i}_{edge}', survey(i, edge),
                                      x=-BLEED if edge == -1 else 0)
                         for (i, edge), g in pin.items()})
    f.subst({left: [], right: ['finish'], step: ['move'], glow: f.picture('light', skiff()),
             **{g: [] for g in pin.values()},
             **{g: [] for g in held},
             **{g: f.picture(f'sun{i}', solar(i)) for i, g in enumerate(best)},
             'flock': f.picture('birds', geese())})
    match_paint_bounds(f)
    return f
