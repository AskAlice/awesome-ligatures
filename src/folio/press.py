"""Shared drawing and typesetting tools for the bracket fonts.

A Plate has a stack of colour separations plus an independent black drawing.
Only the latter lives in the default glyf outline. An app without COLR can
therefore still show the picture, even when it uses an opaque sky or ground.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ten'))
from kit import Font, line, scale, SK, tt


def outline(points, close=True):
    """A point is (x, y), (cx, cy, x, y) or two controls and an endpoint."""
    p = pathops.Path()
    p.moveTo(*points[0])
    for point in points[1:]:
        if len(point) == 2:
            p.lineTo(*point)
        elif len(point) == 4:
            p.quadTo(*point)
        else:
            p.cubicTo(*point)
    if close:
        p.close()
        if not p.clockwise:
            p.reverse()
    return p


def disc(x, y, rx, ry=None):
    ry = rx if ry is None else ry
    k = .55228475
    return [(x, y+ry), (x+k*rx, y+ry, x+rx, y+k*ry, x+rx, y),
            (x+rx, y-k*ry, x+k*rx, y-ry, x, y-ry),
            (x-k*rx, y-ry, x-rx, y-k*ry, x-rx, y),
            (x-rx, y+k*ry, x-k*rx, y+ry, x, y+ry)]


def polar(r, a):
    return r * sin(a), r * cos(a)


def star(x, y, r, arms=4, waist=.29, angle=0):
    return [(x+u, y+v) for u, v in
            (polar(r * (waist if j % 2 else 1), angle+j*pi/arms) for j in range(2*arms))]


class Plate:
    def __init__(self):
        self.layers = []
        self.black = pathops.Path()

    def add(self, colour, p, mono=False):
        if colour is not None:
            if not self.layers or self.layers[-1][0] != colour:
                self.layers.append((colour, pathops.Path()))
            self.layers[-1][1].addPath(p)
        if colour is None or mono:
            self.black.addPath(p)

    def fill(self, colour, points, mono=False):
        self.add(colour, outline(points), mono)

    def rect(self, colour, x0, y0, x1, y1, mono=False):
        self.fill(colour, [(x0, y0), (x0, y1), (x1, y1), (x1, y0)], mono)

    def dot(self, colour, x, y, r, ry=None, mono=False):
        self.fill(colour, disc(x, y, r, ry), mono)

    def stroke(self, colour, points, width, mono=False, *, loop=False, square=False):
        p = outline(points, loop)
        cap = pathops.LineCap.BUTT_CAP if square else pathops.LineCap.ROUND_CAP
        p.stroke(width, cap, pathops.LineJoin.ROUND_JOIN, 4)
        p.convertConicsToQuads(.1)
        if not p.clockwise:
            p.reverse()
        self.add(colour, p, mono)

    def ring(self, colour, x, y, r, width, mono=False):
        self.stroke(colour, disc(x, y, r), width, mono, loop=True)


def rgba(c):
    c = c.lstrip('#')
    if len(c) == 6:
        c += 'ff'
    assert len(c) == 8
    return tuple(int(c[i:i+2], 16) / 255 for i in range(0, 8, 2))


class Press(Font):
    """Pictures use the square y=0..1000, with baseline at 150."""
    def __init__(self, name, desc, colours, palettes):
        super().__init__(name, desc, 850, -150)
        self.inks = {c: i for i, c in enumerate(colours)}
        self.palettes = {k: [rgba(c) for c in v] for k, v in palettes.items()}
        assert all(len(v) == len(self.inks) for v in self.palettes.values())
        self.t = self.ascii()

    def ascii(self):
        # Fill in the punctuation missing from the project's monoline alphabet.
        more = {
            '[': (175, [[(175, 640), (0, 640), (0, -120), (175, -120)]]),
            ']': (175, [[(0, 640), (175, 640), (175, -120), (0, -120)]]),
            '<': (320, [[(320, 480), (0, 260), (320, 40)]]),
            '>': (320, [[(0, 480), (320, 260), (0, 40)]]),
            '_': (380, [[(0, -110), (380, -110)]]),
            '\\': (300, [[(0, 600), (300, -40)]]),
            '~': (400, [[(0, 220), (110, 330, 48), (290, 190, 48), (400, 300)]]),
            '$': (300, [[(150, 630), (150, -70)]]),
            '%': (410, [[(0, 0), (410, 560)], [(60, 500), (60, 402)], [(350, 154), (350, 56)]]),
            '@': (530, [[(380, 30), (0, 30, 146), (0, 540, 146), (530, 540, 146),
                          (530, 150, 85), (340, 150, 85), (340, 410)],
                         [(335, 380), (150, 380, 86), (150, 150, 86), (335, 150)]]),
            '{': (210, [[(210, 640), (90, 640, 80), (90, 350), (0, 260), (90, 170), (90, -120, 80), (210, -120)]]),
            '}': (210, [[(0, 640), (120, 640, 80), (120, 350), (210, 260), (120, 170), (120, -120, 80), (0, -120)]]),
            chr(96): (96, [[(0, 600), (96, 506)]])
        }
        alphabet = {' ': 'space'}
        for code in range(33, 127):
            c = chr(code)
            if c in more:
                w, paths = more[c]
                strokes = [line(*p) for p in paths]
                if c == '$':
                    strokes += SK['S'][1]
            else:
                w, strokes = SK[c]
            n = f't{code:02X}'
            self.ink(n, w*.8+142, (scale(strokes, .8, 71, 16), 30, None))
            self.cmap[code] = alphabet[c] = n
        self.ink('.notdef', 500, ([line((64, 0), (64, 500), (436, 500), (436, 0), (64, 0)),
                                    line((64, 0), (436, 500))], 20, None))
        return alphabet

    def picture(self, name, plate, advance=0, x=0, y=0):
        self.g(name)
        self.adv[name] = advance
        if plate.black:
            self.shape[name] = tt(plate.black, dx=x, dy=y-150)
        if plate.layers:
            self.layers[name] = []
            for i, (key, path) in enumerate(plate.layers):
                layer = self.g(f'{name}.{i}')
                self.shape[layer] = tt(path, dx=x, dy=y-150)
                self.layers[name].append((layer, self.inks[key]))
        return name

    def composite(self, name, parts):
        """Reuse e.g. a rotated pane rather than baking its curves repeatedly."""
        pen = TTGlyphPen(self.adv)
        for key, transform in parts:
            pen.addComponent(key, transform)
        self.g(name)
        self.shape[name] = pen.glyph()
        return name

    def bracket(self, alphabet, sizes):
        """Bind '[' to the first character only for a complete, valid token.
        The opening ligature carries the first value and the length.
        """
        t = self.t
        glyphs = [t[c] for c in alphabet]
        heads = {k: self.g(f'head{k}') for k in sizes}
        self.ctx([((), {t['[']: h}, [glyphs]*k + [[t[']']]]) for k, h in heads.items()])
        pairs = {(k, c): self.g(f'initial{k}.'+t[c]) for k in heads for c in alphabet}
        self.liga({(heads[k], t[c]): v for (k, c), v in pairs.items()})
        return pairs

    def write(self, out):
        # Fixed OpenType time (2026-01-01) so rebuilding doesn't churn binaries.
        ps = self.family + '-Regular'
        return self.build(str(out), feature='liga', palettes=self.palettes,
                          timestamp=3850070400,
                          names={'psName': ps, 'fullName': self.family + ' Regular',
                                 'uniqueFontIdentifier': f'{self.revision:.3f};AwesomeLigatures;{ps}'})
