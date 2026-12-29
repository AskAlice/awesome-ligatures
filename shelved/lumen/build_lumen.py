"""Lumen: per-pixel lighting evaluated by a COLRv1 paint graph.

Gradients are exact surface normals (strokes are tubes: cylinders, tori, spheres), blend modes are
the arithmetic unit, and the variation store turns two axes into the light vector.
"""
import math, sys
import numpy as np
import contourpy, pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.tables import otTables as ot
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.varLib.models import VariationModel, normalizeLocation, piecewiseLinearMap
from fontTools.varLib.varStore import OnlineVarStoreBuilder
from fontTools.varLib.builder import buildVarRegionList
from common import skeletons, stroke_path, add_arc, tt

S = 2                    # font units per skeleton unit
UPM, RAD, PAD = 2000, 62 * S, 20
PF, CM = ot.PaintFormat, ot.CompositeMode
AZ = (-180, 125, 180)
EL = (5, 40, 90)
AMBIENT, BURN, EXPOSE = .26, .16, .22

# ---------------------------------------------------------------- palette: 0-5 roles, then 256 greys
ROLES = ['#FFFFFF', '#5B6CFF', '#800000', '#008000', '#0000FF', '#808000']
GLINT, SKY, HALF_R, HALF_G, FULL_B, MID_RG = range(6)
grey = lambda v: 6 + max(0, min(255, round(v * 255)))
BLACK, WHITE = grey(0), grey(1)


def light(az, el):
    a, e = math.radians(az), math.radians(el)
    return math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)


def half(az, el):
    x, y, z = light(az, el)
    n = math.sqrt(x * x + y * y + (z + 1) ** 2)
    return x / n, y / n, (z + 1) / n


def weights(az, el):
    out = []
    for x, y, z in (light(az, el), half(az, el)):
        out += [max(0, x), max(0, -x), max(0, y), max(0, -y), z]
    return out


class Axes:
    def __init__(self):
        az = sorted(set(range(-180, 181, 15)) | {AZ[1]})
        el = sorted({5, 15, 27, 40, 52, 65, 77, 90})
        norm = lambda v, a: 0 if v == a[1] else (v - a[1]) / (a[1] - a[0] if v < a[1] else a[2] - a[1])
        nodes = [(a, e) for a in az for e in el]
        locs = [{k: v for k, v in (('AZIM', norm(a, AZ)), ('ELEV', norm(e, EL))) if v} for a, e in nodes]
        m = VariationModel(locs, ['AZIM', 'ELEV'])
        sb = OnlineVarStoreBuilder(['AZIM', 'ELEV'])
        sb.setModel(m)
        self.idx = []
        for k in range(10):
            base, i = sb.storeMasters([round(weights(*n)[k] * 16384) for n in nodes])
            self.idx.append((base / 16384, i))
        self.store = sb.finish()


# ---------------------------------------------------------------- paint helpers
solid = lambda i, a=1: {'Format': PF.PaintSolid, 'PaletteIndex': i, 'Alpha': a}
layers = lambda *p: {'Format': PF.PaintColrLayers, 'Layers': list(p)}
clip = lambda g, p: {'Format': PF.PaintGlyph, 'Glyph': g, 'Paint': p}
ref = lambda g: {'Format': PF.PaintColrGlyph, 'Glyph': g}
comp = lambda mode, src, dst: {'Format': PF.PaintComposite, 'CompositeMode': mode, 'SourcePaint': src, 'BackdropPaint': dst}
line = lambda stops: {'ColorStop': [{'StopOffset': o, 'PaletteIndex': grey(v), 'Alpha': 1} for o, v in stops], 'Extend': 'pad'}


def linear(x0, y0, x1, y1, stops):
    x0, y0, x1, y1 = map(round, (x0, y0, x1, y1))
    return {'Format': PF.PaintLinearGradient, 'ColorLine': line(stops), 'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1,
            'x2': x0 - (y1 - y0), 'y2': y0 + (x1 - x0)}


def radial(cx, cy, r0, r1, stops, alpha_black=False):
    cl = line(stops)
    if alpha_black:
        cl = {'ColorStop': [{'StopOffset': o, 'PaletteIndex': BLACK, 'Alpha': v} for o, v in stops], 'Extend': 'pad'}
    cx, cy = round(cx), round(cy)
    return {'Format': PF.PaintRadialGradient, 'ColorLine': cl, 'x0': cx, 'y0': cy, 'r0': round(r0), 'x1': cx, 'y1': cy, 'r1': round(r1)}


add = lambda a, b: comp(CM.PLUS, a, b)
invert = lambda a: comp(CM.DIFFERENCE, solid(WHITE), a)
mul = lambda a, b: comp(CM.MULTIPLY, a, b)
threshold = lambda a, s: comp(CM.COLOR_BURN, solid(grey(s)), a)      # max(0, 1 - (1 - a) / s)
square = lambda a: comp(CM.SOFT_LIGHT, solid(BLACK), a)              # a * a


# ---------------------------------------------------------------- geometry
def dist(p, X, Y):
    if p[0] == 'L':
        _, x0, y0, x1, y1 = p
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.hypot(X - x0 - t * dx, Y - y0 - t * dy)
    _, cx, cy, r, a0, a1 = p
    lo, hi = min(a0, a1), max(a0, a1)
    th = np.degrees(np.arctan2(Y - cy, X - cx))
    on = (th - lo) % 360 <= hi - lo
    e = [np.hypot(X - cx - r * math.cos(math.radians(a)), Y - cy - r * math.sin(math.radians(a))) for a in (a0, a1)]
    return np.where(on, np.abs(np.hypot(X - cx, Y - cy) - r), np.minimum(*e))


def polygon(pts):
    p = pathops.Path(); pen = p.getPen()
    pen.moveTo(pts[0]); [pen.lineTo(q) for q in pts[1:]]; pen.closePath()
    return p


LAP = 9                  # units an earlier cell runs under the next one, so no seam shows the background


def shapes(p, r, grow=(0, 0)):
    """Area each primitive may shade, as [(path, side)]; arcs split where the normal flips."""
    if p[0] == 'L':
        _, x0, y0, x1, y1 = p
        l = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / l, (y1 - y0) / l; nx, ny = -uy * r, ux * r
        x0, y0, x1, y1 = x0 - ux * grow[0], y0 - uy * grow[0], x1 + ux * grow[1], y1 + uy * grow[1]
        return [(polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]), 0)]
    _, cx, cy, R, a0, a1 = p
    d = math.copysign(math.degrees(1 / R), a1 - a0)
    a0, a1 = a0 - d * grow[0], a1 + d * grow[1]
    a0, a1 = min(a0, a1), max(a0, a1)
    out = []
    for ri, ro, side in ((max(1, R - LAP), R + r, 1), (max(0, R - r), R, -1)):
        q = pathops.Path(); pen = q.getPen()
        at = lambda rr, a: (cx + rr * math.cos(math.radians(a)), cy + rr * math.sin(math.radians(a)))
        pen.moveTo(at(ro, a0)); add_arc(pen, cx, cy, ro, a0, a1)
        pen.lineTo(at(ri, a1))
        if ri: add_arc(pen, cx, cy, ri, a1, a0)
        pen.closePath(); out.append((q, side))
    return out


def rdp(p, eps):
    if len(p) < 3: return p
    a, b = p[0], p[-1]; d = b - a; l = np.hypot(*d)
    e = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / l if l > 1e-6 else np.hypot(*(p - a).T)
    i = int(e.argmax())
    return np.vstack([rdp(p[:i + 1], eps)[:-1], rdp(p[i:], eps)]) if e[i] > eps else np.array([a, b])


def field_path(X, Y, F):
    F = np.pad(F, 1, constant_values=-50.)
    xs = np.r_[2 * X[0, 0] - X[0, 1], X[0], 2 * X[0, -1] - X[0, -2]]
    ys = np.r_[2 * Y[0, 0] - Y[1, 0], Y[:, 0], 2 * Y[-1, 0] - Y[-2, 0]]
    out = pathops.Path(); pen = out.getPen()
    for c in contourpy.contour_generator(xs, ys, F).lines(0):
        h = len(c) // 2
        q = np.vstack([rdp(c[:h + 1], .3)[:-1], rdp(c[h:], .3)])[:-1]
        if len(q) > 2:
            pen.moveTo(tuple(q[0])); [pen.lineTo(tuple(z)) for z in q[1:]]; pen.closePath()
    out.simplify(fix_winding=True)
    return out


def cells(prims):
    """[(path, kind, primitive, side)] in paint order: end spheres, then nearest-skeleton cells."""
    out, pts = [], []
    from common import ends
    for p in prims:
        for e in ends(p):
            if all(math.dist(e, q) > 1 for q in pts): pts.append(e)
    for x, y in pts:
        q = pathops.Path(); pen = q.getPen()
        pen.moveTo((x + RAD + PAD, y)); add_arc(pen, x, y, RAD + PAD, 0, 360); pen.closePath()
        out.append((q, 'P', (x, y), 0))
    st = 6
    xs = np.arange(min(p[0] for p in pts) - RAD * 3, max(p[0] for p in pts) + RAD * 3, st)
    ys = np.arange(min(p[1] for p in pts) - RAD * 3, max(p[1] for p in pts) + RAD * 3, st)
    X, Y = np.meshgrid(xs, ys)
    D = [dist(p, X, Y) for p in prims]
    for i, p in enumerate(prims):
        F = np.full(X.shape, 50.)
        for j in range(len(prims)):
            if j != i: F = np.minimum(F, D[j] - D[i] + (.5 if j < i else 12))    # later cells repaint the overlap
        near = D[i] < RAD + PAD + 9
        whole = (F[near] >= 0).all()
        reg = None if whole else field_path(X, Y, F)
        grow = [LAP if any(math.dist(e, q) < 1 for o in prims[i + 1:] for q in ends(o)) else 0 for e in ends(p)]
        for path, side in shapes(p, RAD + PAD, grow):
            path.convertConicsToQuads(.1)
            if reg is not None: path = pathops.op(path, reg, pathops.PathOp.INTERSECTION)
            path.convertConicsToQuads(.1)
            if len(list(path.segments)): out.append((path, p[0], p, side))
    return out


ZS = [0, .2, .38, .54, .68, .79, .87, .93, .975, 1]
zv = lambda s: math.sqrt(max(0, 1 - s * s))


def normal_paint(kind, p, side, ch):
    """Paint for one channel: 0 x+, 1 x-, 2 y+, 3 y-, 4 z."""
    sgn = 1 if ch in (0, 2) else -1
    if kind == 'P':
        x, y = p
        if ch == 4: return radial(x, y, 0, RAD, [(s, zv(s)) for s in ZS])
        ux, uy = (RAD * sgn, 0) if ch < 2 else (0, RAD * sgn)
        return linear(x, y, x + ux, y + uy, [(0, 0), (1, 1)])
    if kind == 'L':
        _, x0, y0, x1, y1 = p
        l = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / l, (x1 - x0) / l
        g = lambda st: linear(x0 - nx * RAD, y0 - ny * RAD, x0 + nx * RAD, y0 + ny * RAD, st)
        if ch == 4: return g([((1 - s) / 2, zv(s)) for s in ZS[::-1]] + [((1 + s) / 2, zv(s)) for s in ZS[1:]])
        c = (nx if ch < 2 else ny) * sgn
        if abs(c) < .004: return solid(BLACK)
        return g([(0, max(0, -c)), (.5, 0), (1, max(0, c))])
    _, cx, cy, R, *_ = p
    if side > 0: ring = lambda f: ([(0, f(0))] + [(s, f(s)) for s in ZS[1:]], R, R + RAD)
    else:
        lo = max(0, R - RAD); top = (R - lo) / RAD
        ring = lambda f: ([(1 - min(s, top) / top, f(min(s, top))) for s in ZS[::-1] if s <= top or s == 1] , lo, R)
    if ch == 4:
        st, r0, r1 = ring(zv); return radial(cx, cy, r0, r1, st)
    f = (math.cos if ch < 2 else math.sin)
    sweep = {'Format': PF.PaintSweepGradient, 'centerX': round(cx), 'centerY': round(cy), 'startAngle': 0, 'endAngle': 360,
             'ColorLine': line([(k / 24, max(0, side * sgn * f(math.radians(15 * k)))) for k in range(25)])}
    st, r0, r1 = ring(lambda s: 1 - s)
    # sweep * |s|. A composite, not plain layers: the group must be finished before its edge is antialiased.
    return comp(CM.SRC_OVER, radial(cx, cy, r0, r1, st, alpha_black=True), sweep)


# ---------------------------------------------------------------- shader
def shader(nm, ax):
    var = lambda k: {'Format': PF.PaintVarSolid, 'PaletteIndex': WHITE, 'Alpha': ax.idx[k][0], 'VarIndexBase': ax.idx[k][1]}
    B = [ref(f'{nm}.{c}') for c in ('xp', 'xm', 'yp', 'ym', 'z')]
    term = lambda ch, k: comp(CM.SRC_IN, B[ch], var(k))
    lit = solid(BLACK)
    for ch in range(5): lit = add(term(ch, ch), lit)
    inv = invert(lit)
    for ch, k in ((0, 1), (1, 0), (2, 3), (3, 2)): inv = add(term(ch, k), inv)
    diffuse = invert(inv)                                                   # max(0, N.L)
    h = solid(BLACK)
    for ch in range(5): h = add(term(ch, 5 + ch), h)
    spec = square(threshold(h, BURN))                                       # ((N.H - t) / (1 - t))^2
    shade = layers(comp(CM.COLOR_DODGE, solid(grey(EXPOSE)), diffuse), solid(SKY, AMBIENT))   # dodge = divide by (1 - e)
    final = add(mul(solid(GLINT), spec), mul(solid(0xFFFF), shade))
    n = solid(MID_RG)
    for ch, c in ((0, HALF_R), (2, HALF_G), (4, FULL_B)): n = add(mul(solid(c), B[ch]), n)
    n = invert(n)
    for ch, c in ((1, HALF_R), (3, HALF_G)): n = add(mul(solid(c), B[ch]), n)
    return {'': final, '.normal': invert(n), '.diffuse': diffuse, '.spec': spec, '.x': B[0], '.y': B[2], '.zed': B[4]}


VIEWS = {'ss01': '.normal', 'ss02': '.diffuse', 'ss03': '.spec', 'ss04': '.x', 'ss05': '.y', 'ss06': '.zed'}


def main(out='dist/Lumen', chars=None):
    ax = Axes()
    sk = skeletons()
    chars = chars or list(sk)
    glyphs, adv, cmap, colr, box = {'.notdef': None, 'space': None}, {'.notdef': 600, 'space': 520}, {32: 'space', 160: 'space'}, {}, {}
    SIDE = 46 * S
    from fontTools.ttLib.tables._g_l_y_f import Glyph
    for c in chars:
        w, strokes = sk[c]
        nm = f'u{ord(c):04X}'
        off = SIDE + RAD
        prims, moved = [], []
        for s in strokes:
            m = []
            for p in s:
                q = [v * S for v in p[1:]]
                if p[0] == 'L': q[0] += off; q[2] += off
                else: q[0] += off; q[3], q[4] = p[4], p[5]
                m.append((p[0], *q))
            moved.append(m); prims += m
        outline = tt(stroke_path(moved, RAD))
        cmap[ord(c)] = nm
        a = round(w * S + 2 * off)
        glyphs[nm] = outline; adv[nm] = a
        cs = cells(prims)
        for k, (path, *_r) in enumerate(cs):
            glyphs[f'{nm}.c{k}'] = tt(path); adv[f'{nm}.c{k}'] = a
        outline.recalcBounds(None)
        bb = (outline.xMin - 4, outline.yMin - 4, outline.xMax + 4, outline.yMax + 4)
        for ch, tag in enumerate(('xp', 'xm', 'yp', 'ym', 'z')):
            g = f'{nm}.{tag}'
            glyphs[g] = Glyph(); adv[g] = a; box[g] = bb
            colr[g] = layers(solid(BLACK), *[clip(f'{nm}.c{k}', normal_paint(kind, p, side, ch)) for k, (_, kind, p, side) in enumerate(cs)])
        for suf, paint in shader(nm, ax).items():
            g = nm + suf
            if suf: glyphs[g] = tt(stroke_path(moved, RAD)); adv[g] = a
            colr[g] = comp(CM.SRC_IN, paint, clip(nm, solid(BLACK))); box[g] = bb
    for g in ('.notdef', 'space'): glyphs[g] = Glyph()
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(list(glyphs)); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
    gl = fb.font['glyf']
    fb.setupHorizontalMetrics({g: (adv[g], getattr(gl[g], 'xMin', 0) or 0) for g in glyphs})
    fb.setupHorizontalHeader(ascent=1640, descent=-560)
    nmtab = {'familyName': 'Lumen', 'styleName': 'Regular', 'version': 'Version 1.000', 'description': 'Per-pixel lighting inside a COLRv1 paint graph.'}
    fb.setupNameTable(nmtab)
    fb.setupOS2(sTypoAscender=1640, sTypoDescender=-560, sTypoLineGap=0, usWinAscent=1640, usWinDescent=560, sxHeight=(390 + 62) * S, sCapHeight=(560 + 62) * S)
    fb.setupPost(keepGlyphNames=False)
    inst = [('Studio', 125, 40), ('Noon', 90, 65), ('Raking', 180, 8), ('Footlight', -90, 22), ('Backlit', 45, 10)]
    fb.setupFvar([('AZIM', *AZ, 'Light direction'), ('ELEV', *EL, 'Light height')],
                 [dict(location={'AZIM': a, 'ELEV': e}, stylename=n) for n, a, e in inst])
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    fea = ''.join(f"feature {t} {{ {' '.join(f'sub {cmap[ord(c)]} by {cmap[ord(c)]}{s};' for c in chars)} }} {t};\n" for t, s in VIEWS.items())
    pair = {'AV': -90, 'VA': -90, 'LT': -120, 'TA': -110, 'AT': -80, 'LY': -110, 'LV': -100, 'TO': -40, 'PA': -80, 'FA': -70, 'To': -150, 'Te': -150, 'Ta': -150, 'Vo': -60, 'Yo': -100, 'RT': -30, 'KO': -40, 'rt': -20}
    fea += 'feature kern {' + ''.join(f"pos {cmap[ord(a)]} {cmap[ord(b)]} {v};" for (a, b), v in pair.items() if a in chars and b in chars) + '} kern;' if len(chars) > 60 else ''
    addOpenTypeFeaturesFromString(fb.font, fea)
    f = fb.font
    f['COLR'] = buildCOLR(colr, version=1, varStore=ax.store, clipBoxes=box, glyphMap=f.getReverseGlyphMap())
    rgb = lambda h: tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)) + (1,)
    warm = ['#FFF1D6', '#7A2BD6'] + ROLES[2:]
    f['CPAL'] = buildCPAL([[rgb(c) for c in r] + [(k / 255,) * 3 + (1,) for k in range(256)] for r in (ROLES, warm)])
    f.save(out + '.ttf'); f.flavor = 'woff2'; f.save(out + '.woff2')
    print(f'{len(glyphs)} glyphs, {len(colr)} paint graphs')
    return ax


if __name__ == '__main__':
    main(*( ['dist/_LumenSpike', list(sys.argv[1])] if len(sys.argv) > 1 else []))
