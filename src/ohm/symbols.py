"""What Ohm draws. Everything is centred on 0,0 with the wire along y=0; one text cell is 1200 wide and one line 2400 high.

A body is [(filled, stroke)]. Text is [(string or WAVE name, x, y, scale)]: its place turns with the part but it always reads upright.
"""
import math
from common import poly, rect

W, ROW = 1200, 2400
BIG = 1.2                                               # parts written small below, grown to fill the line height


def circ(x, y, r): return [('A', x, y, r, 0, 360)]
def line(*p): return (0, poly(p))
def loop(*p): return (0, poly(p, True))
def fill(*p): return (1, poly(p, True))
def dot(x, y, r=140): return (1, circ(x, y, r))
def ring(x, y, r): return (0, circ(x, y, r))
def box(x, y): return loop((-x, -y), (-x, y), (x, y), (x, -y))
def head(x, y, a, n=250, h=115):                        # arrow head with its tip at x,y, pointing along a degrees
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return fill((x, y), (x - n * c - h * s, y - n * s + h * c), (x - n * c + h * s, y - n * s - h * c))
def arrow(x, y, u, v, n=250, h=115):
    a = math.degrees(math.atan2(v - y, u - x)); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [line((x, y), (u - n * .7 * c, v - n * .7 * s)), head(u, v, a, n, h)]
def bow(p, q, r):                                       # arc from p to q, bulging to the left of the way there
    (x, y), (u, v) = p, q; d = math.dist(p, q); h = math.sqrt(r * r - d * d / 4); cx, cy = (x + u) / 2 + (v - y) / d * h, (y + v) / 2 - (u - x) / d * h
    a, b = (math.degrees(math.atan2(n - cy, m - cx)) for m, n in (p, q)); return ('A', cx, cy, r, a, a - (a - b) % 360)
def grow(body, k=BIG): return [(f, [(q[0], *[v * k for v in q[1:5]]) if q[0] == 'L' else ('A', *[v * k for v in q[1:4]], *q[4:]) for q in s]) for f, s in body]


WAVE = {'sq': [[(-1, -.6), (-1, .6), (0, .6), (0, -.6), (1, -.6), (1, .6)]], 'tri': [[(-1, 0), (-.5, .7), (.5, -.7), (1, 0)]], 'pulse': [[(-1, -.6), (-.35, -.6), (-.35, .6), (.35, .6), (.35, -.6), (1, -.6)]],
        'loop': [[(-1.1, -.6), (.35, -.6), (.35, .6), (1.1, .6)], [(-.35, -.6), (-.35, .6), (.35, .6)]]}      # loop: hysteresis

# ---- parts with two ends: half length of the body, body, text
ZIG = [line((-840, 0), *[(-700 + 280 * i, 330 * (-1) ** i) for i in range(6)], (840, 0))]
ZIG7 = [line((-840, 0), *[(-700 + 1400 / 6 * i, 330 * (-1) ** i) for i in range(7)], (840, 0))]            # a tip exactly below the middle
IEC = [box(840, 290)]
COIL = [(0, [('A', -630 + 420 * i, 0, 210, 180, 0)]) for i in range(4)]
TRI = [fill((-300, 340), (300, 0), (-300, -340))]
DIODE = TRI + [line((300, -340), (300, 340))]
ZENER = TRI + [line((150, -420), (300, -340), (300, 340), (450, 420))]
def light(out, *at): return [q for x, y in at for q in (arrow(x, y, x + 280, y + 280, 170, 85) if out else arrow(x, y, x + 280, y - 280, 170, 85))]
SLASH = arrow(-500, -420, 500, 420)
TRIM = [line((-470, -400), (450, 390)), line((365, 490), (535, 290))]
FOOT = [line((-680, -450), (-440, -450), (440, 470))]
PLATES = [line((-130, -400), (-130, 400)), line((130, -400), (130, 400))]
CIRC, DIAMOND = ring(0, 0, 480), loop((-480, 0), (0, 480), (480, 0), (0, -480))
BACK2BACK = [line((x, -480), (x, 480)) for x in (-280, 280)] + [fill((-280, 470), (280, 250), (-280, 30)), fill((280, -30), (-280, -250), (280, -470))]
# resistors: what is added to the zigzag, or to the box of ss01
RES = {'r': ([], []), 'rvar': (SLASH, []), 'rtrim': (TRIM, []), 'pot': ([], []), 'ldr': (light(0, (-560, 720), (-200, 720)), []), 'therm': (FOOT, []),
       'ntc': (FOOT, [('-t°', 440, -580, .26)]), 'ptc': (FOOT, [('+t°', 440, -580, .26)]), 'mov': (FOOT, [('U', 330, -570, .3)])}
TWO = {k: (840, (ZIG7 if k == 'pot' else ZIG) + b, t) for k, (b, t) in RES.items()}
TWO.update({
    'c': (130, PLATES, []), 'cp': (130, [line((-130, -400), (-130, 400)), (0, [('A', 800, 0, 670, 143, 217)])], [('+', -400, 300, .4)]), 'cvar': (130, PLATES + SLASH, []), 'ctrim': (130, PLATES + TRIM, []),
    'l': (840, COIL, []), 'lcore': (840, COIL + [line((-760, y), (760, y)) for y in (350, 510)], []), 'lfer': (840, COIL + [line((x, y), (x + 230, y)) for y in (350, 510) for x in (-760, -375, 145, 530)], []),
    'd': (300, DIODE, []), 'zener': (300, ZENER, []), 'schottky': (300, TRI + [line((130, -230), (130, -340), (300, -340), (300, 340), (470, 340), (470, 230))], []),
    'led': (300, DIODE + light(1, (-110, 370), (180, 430)), []), 'photo': (300, DIODE + light(0, (-270, 740), (30, 800)), []),
    'varicap': (350, [fill((-350, 340), (120, 0), (-350, -340)), line((120, -340), (120, 340)), line((350, -340), (350, 340))], []),
    'tunnel': (300, TRI + [line((110, 340), (300, 340), (300, -340), (110, -340))], []),
    'tvsbi': (560, [fill((-560, 330), (0, 0), (-560, -330)), fill((560, 330), (0, 0), (560, -330)), line((-150, -420), (0, -340), (0, 340), (150, 420))], []),
    'diac': (280, BACK2BACK, []), 'crd': (370, [ring(0, 0, 370), line((370, -470), (370, 470))], []),
    'cell': (110, [line((-110, -400), (-110, 400)), (1, rect(70, -240, 150, 240, 30))], [('+', -380, 300, .4)]),
    'bat': (390, [q for x in (-390, 130) for q in (line((x, -400), (x, 400)), (1, rect(x + 220, -240, x + 300, 240, 30)))], [('+', -640, 300, .4)]),
    'solar': (110, [line((-110, -400), (-110, 400)), (1, rect(70, -240, 150, 240, 30))] + light(0, (-520, 800), (-180, 800)), [('+', -400, 230, .36)]),
    'vdc': (480, [CIRC], [('+', -240, 0, .42), ('−', 240, 0, .42)]), 'idc': (480, [CIRC] + arrow(-290, 0, 310, 0), []), 'vac': (480, [CIRC], [('~', 0, 0, .75)]),
    'vsq': (480, [CIRC], [('sq', 0, 0, 240)]), 'vtri': (480, [CIRC], [('tri', 0, 0, 270)]), 'vpulse': (480, [CIRC], [('pulse', 0, 0, 270)]),
    'vcvs': (480, [DIAMOND], [('+', -240, 0, .36), ('−', 240, 0, .36)]), 'vccs': (480, [DIAMOND] + arrow(-280, 0, 310, 0), []),
    'amp': (480, [CIRC], [('A', 0, 0, .46)]), 'volt': (480, [CIRC], [('V', 0, 0, .46)]), 'ohm': (480, [CIRC], [('Ω', 0, 0, .46)]), 'motor': (480, [CIRC], [('M', 0, 0, .46)]),
    'lamp': (480, [CIRC, line((-339, -339), (339, 339)), line((-339, 339), (339, -339))], []),
    'mult': (480, [CIRC, line((-170, -170), (170, 170)), line((-170, 170), (170, -170)), line((0, -480), (0, -500))], []), 'sum': (480, [CIRC, line((-230, 0), (230, 0)), line((0, -230), (0, 230)), line((0, -480), (0, -500))], []),
    'sw': (640, [ring(-540, 0, 100), ring(540, 0, 100), line((-450, 60), (470, 440))], []), 'swnc': (640, [ring(-540, 0, 100), ring(540, 0, 100), line((-450, 60), (640, 165))], []),
    'push': (640, [ring(-540, 0, 100), ring(540, 0, 100), line((-600, 250), (600, 250)), line((0, 250), (0, 470)), line((-180, 470), (180, 470))], []),
    'fuse': (840, [box(700, 260), line((-840, 0), (840, 0))], []), 'polyfuse': (840, [box(700, 260), line((-840, 0), (840, 0))] + FOOT, []),
    'gdt': (480, [CIRC, line((-480, 0), (-130, 0)), line((-130, -190), (-130, 190)), line((480, 0), (130, 0)), line((130, -190), (130, 190)), dot(0, -330, 65)], []),
    'xtal': (430, [line((-430, -340), (-430, 340)), line((430, -340), (430, 340)), box(230, 440)], []), 'coil': (620, [box(620, 380), line((-260, -380), (260, 380))], []),
    'spk': (320, [box(320, 220), line((-320, 220), (-580, 470), (580, 470), (320, 220))], []), 'mic': (400, [ring(0, 0, 400), line((-400, 400), (400, 400))], []),
    'buzz': (480, [(0, [('L', -480, 0, 480, 0), ('A', 0, 0, 480, 0, 180)])], []),
    'not': (640, [loop((-560, 460), (420, 0), (-560, -460)), ring(530, 0, 110)], []), 'buf': (480, [loop((-480, 460), (480, 0), (-480, -460))], []),
})
TWO = {k: (b * BIG, grow(s), [(c, x * BIG, y * BIG, z * BIG) for c, x, y, z in t]) for k, (b, s, t) in TWO.items()}
RES, IEC = {k: (grow(b), [(c, x * BIG, y * BIG, z * BIG) for c, x, y, z in t]) for k, (b, t) in RES.items()}, grow(IEC)
# A third lead: these bodies reach 600 below the middle, and the lead goes on from there to the edge of the cell
wiper = lambda y: arrow(0, -600, 0, y, 180, 130)
TWO['pot'] = (TWO['pot'][0], TWO['pot'][1] + wiper(-430), [])
RES['pot'] = (wiper(-430), [])
gate = [line((-300, 0), (0, -330), (0, -600))]
flip = lambda body: [(f, [(q[0], -q[1], q[2], -q[3], q[4]) if q[0] == 'L' else ('A', -q[1], q[2], q[3], 180 - q[4], 180 - q[5]) for q in s]) for f, s in body]
TWO.update({
    'scr': (1020, [fill((-1020, 410), (-300, 0), (-1020, -410)), line((-300, -410), (-300, 410)), line((-300, 0), (1020, 0))] + gate, []),
    'put': (1020, [fill((300, 410), (1020, 0), (300, -410)), line((1020, -410), (1020, 410)), line((-1020, 0), (300, 0))] + flip(gate), []),
    'triac': (1020, [line((x, -580), (x, 580)) for x in (-1020, -300)] + [fill((-1020, 570), (-300, 305), (-1020, 40)), fill((-300, -40), (-1020, -305), (-300, -570)), line((-300, 0), (1020, 0))] + gate, []),
    'tl431': (360, grow(ZENER) + [line((0, -204), (0, -600))], []),
    'reg': (1040, [loop((-1040, -600), (-1040, 480), (1040, 480), (1040, -600))], [('IN', -640, 130, .27), ('OUT', 520, 130, .27), ('GND', 0, -340, .27)]),
    'regadj': (1040, [loop((-1040, -600), (-1040, 480), (1040, 480), (1040, -600))], [('IN', -640, 130, .27), ('OUT', 520, 130, .27), ('ADJ', 0, -340, .27)]),
})
TAP = {'pot', 'scr', 'put', 'triac', 'tl431', 'reg', 'regadj', 'mult', 'sum'}
FLAT = {'reg', 'regadj'}                                # never drawn standing
BELOW = {'led', 'photo', 'ldr', 'solar', 'lcore', 'lfer', 'push', 'spk'}      # tall on top, so the value goes below

# ---- ends of a wire: drawn from the wire (0,0), up or down
ONE = {'gnd': (-1, [line((0, 0), (0, -350)), line((-420, -350), (420, -350)), line((-270, -540), (270, -540)), line((-110, -730), (110, -730))]),
       'chassis': (-1, [line((0, 0), (0, -400)), line((-400, -400), (400, -400))] + [line((x, -400), (x - 190, -740)) for x in (-400, 0, 400)]),
       'agnd': (-1, [line((0, 0), (0, -380)), loop((-400, -380), (400, -380), (0, -800))]),
       'vcc': (1, [line((0, 0), (0, 330)), line((-300, 330), (300, 330))]), 'vee': (-1, [line((0, 0), (0, -500)), line((-300, -500), (300, -500))]),
       'ant': (1, [line((0, 0), (0, 480)), line((-400, 480), (0, 60), (400, 480))])}
ONE = {k: (u, grow(s)) for k, (u, s) in ONE.items()}

# ---- transistors: how far the drawing reaches left of the column that carries the vertical leads, body, first free x to its right
E = ROW / 2
def bjt(p, x=-560):                                     # emitter arrow: out at the bottom (npn), in at the top (pnp)
    return [line((x, -600), (x, 600)), line((x, 200), (0, 200 - x), (0, E)), line((x, -200), (0, x - 200), (0, -E)), head(x + 95, 295, 225, 390, 205) if p else head(-55, x - 145, -45, 390, 205)]
def mos(p, solid=0, src=0, diode=0):
    s = -1 if p else 1; out = [line((-800, -560), (-800, 560)), line((-540, 500), (0, 500), (0, E)), line((-540, -500), (0, -500), (0, -E))]
    out += [line((-540, -625), (-540, 625))] if solid else [line((-540, y - 125), (-540, y + 125)) for y in (-500, 0, 500)]
    if src: return out + [head(-470, 500, 180, 370, 195) if p else head(-90, -500, 0, 370, 195)]
    out += [line((-540, 0), (0, 0), (0, -500 * s)), head(-110, 0, 0, 340, 180) if p else head(-465, 0, 180, 340, 180)]
    if diode: out += [line((0, 850), (460, 850), (460, -850), (0, -850)), dot(0, 850, 120), dot(0, -850, 120), fill((230, -190), (690, -190), (460, 200)), line((230, 200), (690, 200))]
    return out
def jfet(p): return [line((-500, -560), (-500, 560)), line((-500, 360), (0, 360), (0, E)), line((-500, -360), (0, -360), (0, -E)), head(-960, 0, 180, 370, 195) if p else head(-565, 0, 0, 370, 195)]
def darl(p):
    s = -1 if p else 1; pts = lambda *q: line(*[(x, y * s) for x, y in q])
    out = [pts((-480, -850), (-480, -50)), pts((-480, -330), (0, 150), (0, E)), pts((-480, -570), (0, -1050), (0, -E)), pts((-1200, -420), (-1200, 420)), pts((-1200, 130), (-820, 510), (-820, 800), (0, 800)), dot(0, 800 * s, 130), pts((-1200, -130), (-880, -450), (-480, -450))]
    return out + ([head(-385, 665, 225, 340, 175), head(-1105, 225, 225, 270, 145)] if p else [head(-60, -990, -45, 340, 175), head(-915, -415, -45, 270, 145)])
SIDE = {'npn': (560, bjt(0), 330), 'pnp': (560, bjt(1), 330), 'nmos': (800, mos(0), 330), 'pmos': (800, mos(1), 330), 'nmosd': (800, mos(0, 1), 330), 'pmosd': (800, mos(1, 1), 330), 'nmosp': (800, mos(0, diode=1), 930), 'pmosp': (800, mos(1, diode=1), 930),
        'nmos3': (800, mos(0, 1, 1), 330), 'pmos3': (800, mos(1, 1, 1), 330), 'njf': (500, jfet(0), 330), 'pjf': (500, jfet(1), 330), 'igbt': (800, [line((-800, -500), (-800, 500))] + bjt(0, -540), 330), 'pigbt': (800, [line((-800, -500), (-800, 500))] + bjt(1, -540), 330),
        'npnd': (1200, darl(0), 330), 'pnpd': (1200, darl(1), 330), 'npnph': (1180, bjt(0) + arrow(-1180, 780, -740, 340, 210, 105) + arrow(-1180, 380, -740, -60, 210, 105), 330),
        'ujt': (980, [line((-420, -560), (-420, 560)), line((-420, 360), (0, 360), (0, E)), line((-420, -360), (0, -360), (0, -E)), line((-980, 0), (-600, -160)), head(-480, -212, -23, 350, 185)], 330)}
NOBASE = {'npnph'}

# ---- three lines high. Gates and op-amps: inputs arrive on the lines above and below, the output leaves on this one.
# (left edge at the inputs, right edge, body, text)
back = ('A', -1400 - math.sqrt(2300 ** 2 - 1400 ** 2), 0, 2300, -math.degrees(math.asin(1400 / 2300)), math.degrees(math.asin(1400 / 2300)))
edge = -1400 - math.sqrt(2300 ** 2 - 1400 ** 2) + math.sqrt(2300 ** 2 - 800 ** 2)
def orish(r): return [(0, [back]), (0, [('L', -1400, 1400, -700, 1400), bow((-700, 1400), (r, 0), 2400)]), (0, [('L', -1400, -1400, -700, -1400)]), (0, [bow((r, 0), (-700, -1400), 2400)])]
def andish(r): return [(0, [('L', -1300, -1300, -1300, 1300), ('L', -1300, 1300, r - 1300, 1300), ('A', r - 1300, 0, 1300, 90, -90), ('L', r - 1300, -1300, -1300, -1300)])]
extra = [(0, [('A', back[1] - 300, *back[2:])])]
bub = [ring(1280, 0, 120)]
GATE = {'and': (-1300, 1300, andish(1300), []), 'nand': (-1300, 1400, andish(1160) + bub, []), 'or': (edge, 1400, orish(1400), []), 'nor': (edge, 1400, orish(1160) + bub, []),
        'xor': (edge - 300, 1400, orish(1400) + extra, []), 'xnor': (edge - 300, 1400, orish(1160) + extra + bub, [])}
SIGNS = [('−', -950, 800, .5), ('+', -950, -800, .5)]
tri = [loop((-1300, 1600), (1400, 0), (-1300, -1600))]
OP = {'op': (-1300, 1400, tri, SIGNS), 'oprail': (-1300, 1400, tri, SIGNS), 'schmitt': (-1300, 1400, tri, SIGNS), 'fda': (-1300, 1400, tri, [('+', -950, 800, .5), ('−', -950, -800, .5), ('−', -180, 520, .42), ('+', -180, -520, .42)]),
      'ota': (-1300, 1600, [loop((-1300, 1500), (800, 0), (-1300, -1500)), ring(1060, 0, 260), ring(1340, 0, 260)], [('−', -1000, 750, .5), ('+', -1000, -750, .5)])}
RAIL = [line((0, 830), (0, 1.5 * ROW)), line((0, -830), (0, -1.5 * ROW))]
BIAS = [line((W, -230), (W, -E))]

# Four corners: leads on the lines above and below at both sides. (x of the left leads, x of the right leads, body, first free x to the right)
coil = [(0, [('A', -640, 900 - 600 * i, 300, 90, -90)]) for i in range(4)]
XF = coil + flip(coil) + [dot(-960, 1060, 120)]
core = [line((x, -1180), (x, 1180)) for x in (-110, 110)]
led = [line((-800, ROW), (-800, -ROW)), fill((-1130, 360), (-470, 360), (-800, -240)), line((-1130, -240), (-470, -240))]
photo = [line((320, -600), (320, 600)), line((320, 190), (880, 750), (880, ROW)), line((320, -190), (880, -750), (880, -ROW)), head(825, -695, -45, 390, 205)]
QUAD = {'xfmr': (-640, 640, XF + core, 1180, 1200), 'xfmrair': (-640, 640, XF, 1180, 1200), 'xfmrct': (-640, 640, XF + core, 1180, 1200),
        'opto': (-800, 880, led + photo + arrow(-400, 280, 190, 280, 210, 105) + arrow(-400, -80, 190, -80, 210, 105) + [box(1750, 2750)], 1980, ROW)}
SPDT = [ring(-700, 0, 120), ring(700, 800, 120), ring(700, -800, 120), line((-600, 70), (640, 690)), line((820, 800), (1050, 800), (1050, ROW)), line((820, -800), (1050, -800), (1050, -ROW))]
def on(x, y, a, n=290, h=290):                          # a diode in the middle of a slanted side
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); at = lambda u, v: (x + u * c - v * s, y + u * s + v * c); return [fill(at(-n, h), at(n, 0), at(-n, -h)), line(at(n, h + 30), at(n, -h - 30))]
BRIDGE = [loop((-1900, 0), (0, 1900), (1900, 0), (0, -1900)), *on(-950, 950, 45), *on(-950, -950, -45), *on(950, 950, -45), *on(950, -950, 45), line((0, 1900), (0, 1.5 * ROW)), line((0, -1900), (0, -1.5 * ROW))]
BRIDGETXT = [('−', -1180, 0, .5), ('+', 1180, 0, .5), ('~', 0, 1180, .5), ('~', 0, -1180, .5)]

# ---- names. group: [(key, title, other names)]
GROUPS = {
    'Transistors': [('npn', 'NPN transistor', 'q bjt'), ('pnp', 'PNP transistor', ''), ('npnd', 'NPN Darlington', 'darl darlington'), ('pnpd', 'PNP Darlington', ''), ('npnph', 'phototransistor', 'phototransistor'),
                    ('nmos', 'N-channel MOSFET', 'nfet mosfet'), ('pmos', 'P-channel MOSFET', 'pfet'), ('nmosp', 'N MOSFET, body diode', ''), ('pmosp', 'P MOSFET, body diode', ''), ('nmosd', 'N MOSFET, depletion', ''), ('pmosd', 'P MOSFET, depletion', ''),
                    ('nmos3', 'N MOSFET, 3 leads', ''), ('pmos3', 'P MOSFET, 3 leads', ''), ('njf', 'N-channel JFET', 'njfet jfet'), ('pjf', 'P-channel JFET', 'pjfet'), ('igbt', 'IGBT', 'nigbt'), ('pigbt', 'P-type IGBT', ''), ('ujt', 'unijunction transistor', '')],
    'Diodes and thyristors': [('d', 'diode', 'diode'), ('zener', 'zener diode', 'z tvs'), ('schottky', 'Schottky diode', ''), ('led', 'LED', ''), ('photo', 'photodiode', 'photodiode pd'), ('varicap', 'varicap', 'varactor'), ('tunnel', 'tunnel diode', ''),
                              ('tvsbi', 'two-way TVS', ''), ('crd', 'current regulator diode', 'cld'), ('scr', 'SCR', 'thyristor'), ('put', 'programmable UJT', ''), ('triac', 'triac', ''), ('diac', 'diac', 'sidac'), ('bridge', 'bridge rectifier', 'rect')],
    'Amplifiers and analog chips': [('op', 'op-amp', 'opamp comp comparator'), ('oprail', 'op-amp with supplies', ''), ('schmitt', 'Schmitt comparator', ''), ('fda', 'differential amplifier', ''), ('ota', 'transconductance amp', ''), ('buf', 'buffer or gain stage', 'buffer gain'),
                                    ('tl431', 'shunt reference', 'ref'), ('reg', 'voltage regulator', 'ldo'), ('regadj', 'adjustable regulator', 'lm317'), ('opto', 'optocoupler', 'optocoupler'), ('mult', 'multiplier', 'mixer'), ('sum', 'adder', ''), ('ic', 'one-line box', 'box')],
    'Resistors, capacitors, coils': [('r', 'resistor', 'res resistor'), ('rvar', 'variable resistor', 'rheostat'), ('rtrim', 'preset resistor', ''), ('pot', 'potentiometer', 'potentiometer'), ('ldr', 'light sensor', ''), ('therm', 'thermistor', 'thermistor'), ('ntc', 'NTC thermistor', ''), ('ptc', 'PTC thermistor', ''), ('mov', 'varistor', 'varistor vdr'),
                                     ('c', 'capacitor', 'cap capacitor'), ('cp', 'electrolytic', 'ecap electrolytic'), ('cvar', 'variable capacitor', ''), ('ctrim', 'trimmer capacitor', 'trimmer'), ('l', 'inductor', 'ind inductor'), ('lcore', 'iron-cored inductor', 'choke'), ('lfer', 'ferrite inductor', 'ferrite'),
                                     ('xfmr', 'transformer', 'transformer'), ('xfmrct', 'centre-tapped transformer', ''), ('xfmrair', 'air-cored transformer', ''), ('xtal', 'crystal', 'crystal')],
    'Sources and supplies': [('vcc', 'supply', 'vdd'), ('gnd', 'ground', 'ground'), ('vee', 'negative supply', 'vss'), ('agnd', 'signal ground', ''), ('chassis', 'chassis ground', ''), ('cell', 'cell', ''), ('bat', 'battery', 'battery'), ('solar', 'solar cell', ''), ('vdc', 'DC voltage', 'v'), ('vac', 'AC voltage', 'ac'),
                             ('vsq', 'square wave', ''), ('vtri', 'triangle wave', ''), ('vpulse', 'pulse', ''), ('idc', 'current source', 'i'), ('vcvs', 'controlled voltage', 'e h ccvs'), ('vccs', 'controlled current', 'g cccs')],
    'Switches, meters and the rest': [('sw', 'switch', 'switch'), ('swnc', 'closed switch', ''), ('push', 'push button', 'pb button'), ('spdt', 'changeover switch', ''), ('coil', 'relay coil', 'relay'), ('fuse', 'fuse', 'f'), ('polyfuse', 'resettable fuse', ''), ('gdt', 'gas discharge tube', ''),
                                      ('lamp', 'lamp', 'bulb'), ('motor', 'motor', 'm'), ('spk', 'speaker', 'speaker'), ('mic', 'microphone', 'microphone'), ('buzz', 'buzzer', 'buzzer'), ('ant', 'antenna', 'antenna'), ('amp', 'ammeter', 'ammeter'), ('volt', 'voltmeter', 'voltmeter'), ('ohm', 'ohmmeter', 'ohmmeter')],
    'Logic gates': [('and', 'AND gate', ''), ('nand', 'NAND gate', ''), ('or', 'OR gate', ''), ('nor', 'NOR gate', ''), ('xor', 'XOR gate', ''), ('xnor', 'XNOR gate', ''), ('not', 'NOT gate', 'inv inverter')],
}
KIND = {**{k: 'two' for k in TWO}, **{k: 'one' for k in ONE}, **{k: 'side' for k in SIDE}, **{k: 'gate' for k in GATE}, **{k: 'op' for k in OP}, **{k: 'quad' for k in QUAD}, 'spdt': 'spdt', 'bridge': 'bridge', 'ic': 'ic'}
TITLE = {k: t for g in GROUPS.values() for k, t, _ in g}
NAMES = {n: k for g in GROUPS.values() for k, _, v in g for n in [k] + v.split() if True}
assert set(KIND) == set(TITLE), set(KIND) ^ set(TITLE)
assert len(NAMES) == sum(len({k, *v.split()}) for g in GROUPS.values() for k, _, v in g), 'a name is used twice'
def stands(k): return KIND[k] in ('two', 'one') and k not in FLAT


# ---- what each lead is called, for a part as typed without < and ^. L R: ends on its own line; U D: up and down from the lead column;
# L+ L- R+ R-: ends on the line above and below; U+ D+: up and down past the neighbouring line
ENDS = ('1', '2'); POLAR = ('+', '-'); AK = ('A', 'K')
PINS = {k: {'L': a, 'R': b} for k in TWO for a, b in [AK if k in 'd zener schottky led photo varicap tunnel crd scr put tl431'.split() else POLAR if k in 'cp cell bat solar vdc vcvs'.split() else ('IN', 'OUT') if k in 'idc vccs not buf reg regadj mult sum'.split() else ('MT2', 'MT1') if k == 'triac' else ENDS]}
for k, v in dict(pot='W', scr='G', put='G', triac='G', tl431='REF', reg='GND', regadj='ADJ', mult='IN2', sum='IN2').items(): PINS[k]['D'] = v
PINS.update({k: {'': ''} for k in ONE})
PINS.update({k: dict(zip('LUD', v.split())) for k, v in dict(npn='B C E', pnp='B E C', npnd='B C E', pnpd='B E C', nmos='G D S', pmos='G S D', nmosp='G D S', pmosp='G S D', nmosd='G D S', pmosd='G S D', nmos3='G D S', pmos3='G S D', njf='G D S', pjf='G S D', igbt='G C E', pigbt='G E C', ujt='E B2 B1').items()})
PINS['npnph'] = {'U': 'C', 'D': 'E'}
PINS.update({k: {'L+': 'A', 'L-': 'B', 'R': 'Y'} for k in GATE})
PINS.update({k: {'L+': 'IN-', 'L-': 'IN+', 'R': 'OUT'} for k in ('op', 'schmitt', 'oprail', 'ota')}); PINS['oprail'].update({'U+': 'V+', 'D+': 'V-'}); PINS['ota']['D'] = 'BIAS'
PINS['fda'] = {'L+': 'IN+', 'L-': 'IN-', 'R+': 'OUT-', 'R-': 'OUT+'}
PINS.update({k: {'L+': 'P1', 'L-': 'P2', 'R+': 'S1', 'R-': 'S2'} for k in ('xfmr', 'xfmrair', 'xfmrct')}); PINS['xfmrct']['R'] = 'CT'
PINS['opto'] = {'L+': 'A', 'L-': 'K', 'R+': 'C', 'R-': 'E'}
PINS['spdt'] = {'L': 'COM', 'R+': '1', 'R-': '2'}; PINS['bridge'] = {'L': '-', 'R': '+', 'U+': '~1', 'D+': '~2'}; PINS['ic'] = {'L': '1', 'R': '2'}
assert set(PINS) == set(KIND)
