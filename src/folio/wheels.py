"""Clockwork engraving. Dimensions are in 1/1000 em. Every wheel uses
the same module, pressure angle and pitch, including the two end wheels.
"""
from functools import lru_cache
from math import acos, cos, pi, radians, sin, tan

from press import Plate, star, outline
from kit import stroke_path, txt, width


MARGIN = 48
CY = 548
TAU = 2*pi
PRESSURE = radians(25)
KEYS = ('edge body well grid brass gold light deep steel silver pale '
        'red jewel ivory target').split()
PALETTES = {
    'Marine': '091c25 102e37 081e2a 284650 875027 eab254 fff1ac 204052 467985 8fc9c0 e3fff2 ad392d f76843 fff4cf e0fa49',
    'Enamel': '342037 432838 2b182d 694453 953854 e57171 ffd4ad 58324c 9e6352 f7b36e ffeab0 1d7f88 5ff7ea fff5d9 88ffda',
    'Blueprint': '101738 162454 111d43 243d78 2378b6 65c9f3 e9ffff 1d3d78 536ecc 9eaaff f9f7ff af6035 ffc76e e1faff ffed5a',
}


def xy(r,a):
    return r*cos(a),r*sin(a)


def arc(r,a,b,steps):
    return [xy(r,a+(b-a)*i/steps) for i in range(steps+1)]


@lru_cache(maxsize=128)
def engraving(text, x, y, size, stroke, space):
    k = size/560
    x -= width(text,k,space)/2
    strokes, _ = txt(text,x,y-size/2,k,space)
    return stroke_path(strokes,size*stroke)


def label(p, text, x, y, size, ink, stroke=.065, space=145):
    p.add(ink,engraving(text,x,y,size,stroke,space),True)


def box(x0,y0,x1,y1,cut):
    return [(x0,y0+cut),(x0+cut,y0),(x1-cut,y0),(x1,y0+cut),
            (x1,y1-cut),(x1-cut,y1),(x0+cut,y1),(x0,y1-cut)]


def case(w):
    p = Plate()
    p.fill('edge',box(0,0,w,1000,35))
    p.fill('body',box(12,12,w-12,988,30))
    p.stroke('brass',box(8,8,w-8,992,31),5,True,loop=True)
    p.stroke('gold',box(18,18,w-18,982,25),2,loop=True)
    p.fill('well',box(26,118,w-26,970,41))
    p.stroke('grid',box(32,124,w-32,964,36),4,True,loop=True)
    for y in range(CY-400,CY+401,80):
        p.rect('grid',41,y-1,w-41,y+1)
    for x in range(w//2%80+48,w-45,80):
        p.rect('grid',x-1,137,x+1,950)
    # A finely divided scale, corner fasteners and bezel.
    for x in range(68,w-56,16):
        p.rect('steel',x-1,945 if (x-68)%80==0 else 951,x+1,958)
    for x in (44,w-44):
        for y in (45,955):
            p.dot('edge',x,y,20)
            p.dot('brass',x,y,15)
            p.ring('light',x,y,12,2.7,True)
            p.stroke('edge',[(x-6,y-6),(x+6,y+6)],4,True)
    for d in (1,-1):
        a,b = 74 if d==1 else w-74,w/2-214*d
        if (b-a)*d>0:
            p.stroke('brass',[(a,65),(b,65)],3,True)
            p.fill('gold',star(b,65,10),True)
    p.fill('brass',box(w/2-196,24,w/2+196,106,16))
    p.fill('well',box(w/2-192,28,w/2+192,102,13))
    p.stroke(None,box(w/2-194,26,w/2+194,104,14),3,loop=True)
    return p


def plaque(q):
    p = Plate()
    value = str(q)
    label(p,'OUT',-130,66,33,'silver',.062)
    label(p,value+' ×',49,66,min(48,207*560/width(value+' ×')), 'ivory',.067)
    return p


def teeth(n,phase,inset=0):
    """Involute plate with clearance at the root and slight backlash.
    Phase 1 is half a tooth from phase 0. At the pitch radius the flank
    is just under a quarter of a circular pitch from the tooth centre.
    """
    r = n*8
    tip,root,base = r+15-inset,r-20+inset,r*cos(PRESSURE)
    h = pi/(2*n) - (1.4+inset)/r + tan(PRESSURE)-PRESSURE
    def flank(v):
        a = acos(min(1,base/v))
        return h-(tan(a)-a)

    first = max(root,base)
    radii = [first+(tip-first)*i/6 for i in range(7)]
    if root<first:
        radii.insert(0,root)
    points = []
    for i in range(n):
        a = TAU*(i+phase*.5)/n
        points.extend(xy(v,a-flank(v)) for v in radii)
        points.append(xy(tip,a))
        points.extend(xy(v,a+flank(v)) for v in reversed(radii))
        points.append(xy(root,a+pi/n))
    return points


def wheel(n,phase,direction):
    p = Plate()
    r = n*8
    shade,mid,high = ('steel','silver','pale') if direction else ('brass','gold','light')
    hub,inner = min(.44*r,73),r-40
    spokes = 6 if n<=24 else 8 if n<=36 else 10
    # Coloured rotating part. The order is also the paint order for the
    # non-variable COLR version, where the wheel rests at zero travel.
    # Keep every layer within the involute. A stroke centred on its
    # outline would spill into the meshing wheel's tooth space.
    skin, bevel = outline(teeth(n,phase)), outline(teeth(n,phase,2.8))
    p.add(shade,skin,True)
    p.add(mid,bevel)
    bevel.reverse()
    p.black.addPath(bevel)
    for i in range(n):
        angle = TAU*(i+phase*.5)/n
        p.fill(shade,[xy(r-16,angle-5/r),xy(r+7,angle),xy(r-16,angle+5/r)])
    for i in range(n):
        angle = TAU*(i+phase*.5)/n
        p.stroke(high, [xy(r+10,angle-2/r),xy(r+10,angle+2/r)],2.2)
    p.ring(high,0,0,r-23,3)
    p.ring(shade,0,0,inner+8,4,True)
    p.dot('edge',0,0,inner+2)
    p.dot('well',0,0,inner-2)
    if inner-hub>22:
        for i in range(spokes):
            a = i*TAU/spokes
            # Tapered, swept arms with a curved shoulder at the rim.
            p.fill(mid,[xy(hub-6,a-.19), xy(hub+12,a-.23),
                        (*xy(inner*.82,a-.19),*xy(inner+4,a-.32)),
                        xy(inner+4,a-.015),
                        (*xy(inner*.84,a-.065),*xy(hub+12,a+.1)),xy(hub-5,a+.19)],True)
        for i in range(spokes):
            a = i*TAU/spokes
            p.stroke(high,[xy(hub+5,a+.055),(*xy((inner+hub)*.5,a-.015),*xy(inner,a-.065))],3)
            p.stroke(shade,[xy(hub+9,a-.08),(*xy((inner+hub)*.5,a-.15),*xy(inner-5,a-.17))],3.4)
        for i in range(spokes):
            a = i*TAU/spokes
            p.dot('edge',*xy(inner+10,a-.17),4)
        for i in range(spokes):
            a = i*TAU/spokes
            p.dot(high,*xy(inner+10,a-.17),2)
    else:
        for i in range(10):
            p.stroke(mid,[xy(hub-1,i*TAU/10),xy(inner+3,i*TAU/10)],10,True)
    p.ring(high,0,0,inner,2.8)
    # The ruby index makes small turns easy to follow.
    p.dot('edge',0,r-30,10)
    p.dot('red',0,r-30,8)
    p.dot('jewel',0,r-28,6,mono=True)
    p.dot('ivory',-2,r-26,2)
    split = len(p.layers)

    # Bearing, number of teeth and rotation arrow stay legible as the rim turns.
    p.dot('edge',0,0,hub+3)
    p.dot(mid,0,0,hub)
    p.dot('body',0,0,hub-6)
    p.ring(high,0,0,hub-4,2,True)
    label(p,str(n),0,-hub*.11,hub*.65,'ivory',.073)
    turn = 1 if direction else -1
    start, end = pi/2-turn*.88, pi/2+turn*.79
    h = hub*.67
    p.stroke(mid,arc(h,start,end,14),max(3.6,hub*.082),True)
    p.fill(mid,[xy(h,end+turn*.22),xy(hub*.50,end-turn*.1),xy(hub*.83,end-turn*.1)],True)
    return p, split


def pitch_circle(n):
    p = Plate()
    r = n*8
    for i in range(2*n):
        p.stroke('target',arc(r,i*pi/n,(i+.64)*pi/n,3),4.4,True)
    for k in (-1,1):
        p.dot('target',r*k,0,5.5)
    return p
