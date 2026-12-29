"""Shared monoline skeletons. Every stroke is only straight lines and circular arcs."""
import math
import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

H = 560          # skeleton cap height
XH = 390         # skeleton x-height


def poly(pts, closed=False):
    """Rounded polyline -> [('L',x0,y0,x1,y1) | ('A',cx,cy,R,a0,a1)]; points are (x,y[,radius])."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else 0) for p in pts]
    n = len(pts)
    corners = {}
    for i in range(n):
        if not closed and i in (0, n - 1):
            continue
        (x, y, r), a, b = pts[i], pts[i - 1], pts[(i + 1) % n]
        if not r:
            continue
        ux, uy = a[0] - x, a[1] - y
        vx, vy = b[0] - x, b[1] - y
        lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
        ux, uy, vx, vy = ux / lu, uy / lu, vx / lv, vy / lv
        phi = math.acos(max(-1, min(1, ux * vx + uy * vy)))
        t = r / math.tan(phi / 2)
        p0, p1 = (x + ux * t, y + uy * t), (x + vx * t, y + vy * t)
        bx, by = ux + vx, uy + vy
        bl = math.hypot(bx, by)
        d = r / math.sin(phi / 2)
        cx, cy = x + bx / bl * d, y + by / bl * d
        a0 = math.degrees(math.atan2(p0[1] - cy, p0[0] - cx))
        a1 = math.degrees(math.atan2(p1[1] - cy, p1[0] - cx))
        da = (a1 - a0 + 180) % 360 - 180
        corners[i] = (p0, p1, ('A', cx, cy, r, a0, a0 + da))
    out = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        s = corners[i][1] if i in corners else pts[i][:2]
        e = corners[j][0] if j in corners else pts[j][:2]
        if math.hypot(e[0] - s[0], e[1] - s[1]) > .5:
            out.append(('L', *s, *e))
        if j in corners:
            out.append(corners[j][2])
    return out


def rect(x0, y0, x1, y1, r):
    return poly([(x0, y0, r), (x0, y1, r), (x1, y1, r), (x1, y0, r)], True)


def dot(x, y):
    return [('L', x, y, x + .6, y)]


def ends(p):
    if p[0] == 'L':
        return (p[1], p[2]), (p[3], p[4])
    _, cx, cy, r, a0, a1 = p
    return tuple((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (a0, a1))


def _S(w, h):
    r = h / 4
    return poly([(w - 10, h), (0, h, r), (0, h / 2, r), (w, h / 2, r), (w, 0, r), (0, 0)])


def skeletons():
    h, m, x = H, H / 2, XH
    G = {}

    def g(c, w, *strokes):
        G[c] = (w, list(strokes))
    # capitals
    g('A', 400, poly([(0, 0), (0, h, 200), (400, h, 200), (400, 0)]), poly([(0, 200), (400, 200)]))
    g('B', 380, poly([(0, 0), (0, h), (350, h, 139), (350, m + 1, 139), (0, m + 1)]), poly([(200, m + 1), (380, m + 1, 140), (380, 0, 140), (0, 0)]))
    g('C', 390, poly([(390, h - 130), (390, h, 129), (0, h, 195), (0, 0, 195), (390, 0, 129), (390, 130)]))
    g('D', 400, poly([(0, 0), (0, h), (400, h, 210), (400, 0, 210), (0, 0)]))
    g('E', 330, poly([(330, h), (0, h, 60), (0, 0, 60), (330, 0)]), poly([(0, m), (290, m)]))
    g('F', 320, poly([(320, h), (0, h, 60), (0, 0)]), poly([(0, m - 10), (270, m - 10)]))
    g('G', 410, poly([(400, h - 120), (400, h, 119), (0, h, 195), (0, 0, 195), (410, 0, 150), (410, m - 20), (230, m - 20)]))
    g('H', 390, poly([(0, 0), (0, h)]), poly([(390, 0), (390, h)]), poly([(0, m), (390, m)]))
    g('I', 0, poly([(0, 0), (0, h)]))
    g('J', 290, poly([(290, h), (290, 0, 145), (0, 0, 145), (0, 150)]))
    g('K', 370, poly([(0, 0), (0, h)]), poly([(355, h), (0, 185)]), poly([(150, 343), (370, 0)]))
    g('L', 310, poly([(0, h), (0, 0, 60), (310, 0)]))
    g('M', 480, poly([(0, 0), (0, h + 80, 34), (240, 130, 50), (480, h + 80, 34), (480, 0)]))
    g('N', 400, poly([(0, 0), (0, h + 72, 34), (400, -72, 34), (400, h)]))
    g('O', 430, rect(0, 0, 430, h, 215))
    g('P', 370, poly([(0, 0), (0, h), (370, h, 160), (370, h - 322, 160), (0, h - 322)]))
    g('Q', 430, rect(0, 0, 430, h, 215), poly([(270, 150), (440, -20)]))
    g('R', 375, poly([(0, 0), (0, h), (370, h, 150), (370, h - 302, 150), (0, h - 302)]), poly([(200, h - 302), (375, 0)]))
    g('S', 370, _S(370, h))
    g('T', 400, poly([(0, h), (400, h)]), poly([(200, h), (200, 0)]))
    g('U', 400, poly([(0, h), (0, 0, 200), (400, 0, 200), (400, h)]))
    g('V', 420, poly([(0, h), (210, -90, 50), (420, h)]))
    g('W', 600, poly([(0, h), (150, -124, 44), (300, h + 40, 44), (450, -124, 44), (600, h)]))
    g('X', 390, poly([(0, 0), (390, h)]), poly([(0, h), (390, 0)]))
    g('Y', 400, poly([(0, h), (200, m - 40, 60), (400, h)]), poly([(200, m - 10), (200, 0)]))
    g('Z', 370, poly([(0, h), (370, h, 36), (0, 0, 36), (370, 0)]))
    # lowercase
    bowl = rect(0, 0, 340, x, 170)
    g('a', 340, bowl, poly([(340, x), (340, 0)]))
    g('b', 340, bowl, poly([(0, h + 40), (0, 0)]))
    g('c', 310, poly([(310, x - 90), (310, x, 89), (0, x, 160), (0, 0, 160), (310, 0, 89), (310, 90)]))
    g('d', 340, bowl, poly([(340, h + 40), (340, 0)]))
    g('e', 340, poly([(0, x / 2), (340, x / 2), (340, x, 168), (0, x, 168), (0, 0, 168), (310, 0, 80), (320, 70)]))
    g('f', 230, poly([(230, h + 40), (90, h + 40, 120), (90, 0)]), poly([(0, x), (220, x)]))
    g('g', 340, bowl, poly([(340, x), (340, -170, 150), (30, -170)]))
    g('h', 320, poly([(0, h + 40), (0, 0)]), poly([(0, x - 170), (0, x, 159), (320, x, 159), (320, 0)]))
    g('i', 0, poly([(0, 0), (0, x)]), dot(0, h + 20))
    g('j', 110, poly([(110, x), (110, -170, 105), (0, -170)]), dot(110, h + 20))
    g('k', 290, poly([(0, h + 40), (0, 0)]), poly([(275, x), (0, 120)]), poly([(118, 236), (290, 0)]))
    g('l', 90, poly([(0, h + 40), (0, 0, 88), (90, 0)]))
    g('m', 500, poly([(0, 0), (0, x)]), poly([(0, x - 130), (0, x, 124), (250, x, 124), (250, 0)]), poly([(250, x - 130), (250, x, 124), (500, x, 124), (500, 0)]))
    g('n', 320, poly([(0, x), (0, 0)]), poly([(0, x - 170), (0, x, 159), (320, x, 159), (320, 0)]))
    g('o', 360, rect(0, 0, 360, x, 180))
    g('p', 340, bowl, poly([(0, x), (0, -170)]))
    g('q', 340, bowl, poly([(340, x), (340, -170)]))
    g('r', 200, poly([(0, x), (0, 0)]), poly([(0, x - 170), (0, x, 159), (200, x)]))
    g('s', 290, poly([(280, x), (0, x, x / 4), (0, x / 2, x / 4), (290, x / 2, x / 4), (290, 0, x / 4), (0, 0)]))
    g('t', 230, poly([(80, h - 20), (80, 0, 120), (230, 0)]), poly([(0, x), (220, x)]))
    g('u', 320, poly([(0, x), (0, 0, 159), (320, 0, 159), (320, 170)]), poly([(320, x), (320, 0)]))
    g('v', 340, poly([(0, x), (170, -64, 44), (340, x)]))
    g('w', 500, poly([(0, x), (125, -84, 38), (250, x + 40, 38), (375, -84, 38), (500, x)]))
    g('x', 310, poly([(0, 0), (310, x)]), poly([(0, x), (310, 0)]))
    g('y', 340, poly([(0, x), (178, 0)]), poly([(340, x), (130, -110, 110), (0, -170)]))
    g('z', 300, poly([(0, x), (300, x, 32), (0, 0, 32), (300, 0)]))
    # figures
    g('0', 370, rect(0, 0, 370, h, 185))
    g('1', 150, poly([(0, h - 110), (150, h, 26), (150, 0)]))
    g('2', 350, poly([(0, h - 130), (0, h, 129), (350, h, 160), (350, 250, 110), (0, 0, 36), (350, 0)]))
    g('3', 350, poly([(0, h, 0), (330, h, 139), (330, m + 1, 139), (120, m + 1)]), poly([(200, m + 1), (350, m + 1, 140), (350, 0, 140), (0, 0)]))
    g('4', 390, poly([(290, 0), (290, h, 30), (0, 150, 30), (390, 150)]))
    g('5', 350, poly([(320, h), (20, h, 30), (20, m + 50, 30), (350, m + 50, 164), (350, 0, 164), (0, 0)]))
    g('6', 360, rect(0, 0, 360, 330, 164), poly([(0, 170), (0, h, 220), (300, h)]))
    g('7', 350, poly([(0, h), (350, h, 36), (110, 0)]))
    g('8', 360, rect(20, m + 1, 340, h, 138), rect(0, 0, 360, m + 1, 139))
    g('9', 360, rect(0, h - 330, 360, h, 164), poly([(360, h - 170), (360, 0, 220), (60, 0)]))
    # punctuation
    g('.', 0, dot(0, 0))
    g(',', 40, poly([(40, 10), (0, -90)]))
    g('!', 0, poly([(0, h), (0, 190)]), dot(0, 0))
    g('?', 330, poly([(0, h - 120), (0, h, 119), (330, h, 150), (330, 290, 110), (165, 290, 80), (165, 180)]), dot(165, 0))
    g(':', 0, dot(0, 40), dot(0, x - 40))
    g('-', 220, poly([(0, 250), (220, 250)]))
    g('+', 320, poly([(0, 250), (320, 250)]), poly([(160, 90), (160, 410)]))
    g('=', 320, poly([(0, 170), (320, 170)]), poly([(0, 340), (320, 340)]))
    g('/', 300, poly([(0, -40), (300, h + 40)]))
    g("'", 0, poly([(0, h), (0, h - 120)]))
    g('(', 130, poly([(130, h + 60), (0, h + 60 - 130, 160), (0, 70, 160), (130, -60)]))
    g(')', 130, poly([(0, h + 60), (130, h + 60 - 130, 160), (130, 70, 160), (0, -60)]))
    g('&', 430, poly([(430, 0), (70, h - 170, 90), (70, h, 105), (290, h, 105), (290, m + 40, 90), (0, 170, 100), (0, 0, 120), (400, 0, 130), (430, 230)]))
    return G


def add_arc(pen, cx, cy, r, a0, a1):
    n = max(1, math.ceil(abs(a1 - a0) / 45))
    d = math.radians((a1 - a0) / n)
    k = 4 / 3 * math.tan(d / 4) * r
    for i in range(n):
        a = math.radians(a0) + i * d
        b = a + d
        pen.curveTo((cx + r * math.cos(a) - k * math.sin(a), cy + r * math.sin(a) + k * math.cos(a)),
                    (cx + r * math.cos(b) + k * math.sin(b), cy + r * math.sin(b) - k * math.cos(b)),
                    (cx + r * math.cos(b), cy + r * math.sin(b)))


def stroke_path(strokes, rad):
    """Union of all strokes expanded to radius rad with round ends."""
    out = pathops.Path()
    for s in strokes:
        p = pathops.Path()
        pen = p.getPen()
        first, last = ends(s[0])[0], ends(s[-1])[1]
        pen.moveTo(first)
        for q in s:
            if q[0] == 'L':
                pen.lineTo((q[3], q[4]))
            else:
                add_arc(pen, *q[1:])
        if len(s) > 1 and math.dist(first, last) < 1:
            pen.closePath()
        else:
            pen.endPath()
        p.stroke(rad * 2, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        p.convertConicsToQuads(.05)
        p.simplify(fix_winding=True)
        out = pathops.op(out, p, pathops.PathOp.UNION)
    out.simplify(fix_winding=True)
    return out


def overlay(strokes, rad):
    """Like stroke_path, but the strokes only overlap. Merging many strokes makes pathops drop some."""
    out = pathops.Path()
    for s in strokes: stroke_path([s], rad).draw(out.getPen())
    return out


def tt(path, sx=1, dx=0, dy=0):
    from fontTools.pens.transformPen import TransformPen
    pen = TTGlyphPen(None)
    path.draw(TransformPen(Cu2QuPen(pen, .5), (sx, 0, 0, sx, dx, dy)))
    q = pen.glyph()
    if len(getattr(q, 'flags', ())): q.flags[0] |= 0x40       # contours may overlap
    return q
