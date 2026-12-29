"""Cut an atlas plate from four band heights at a time.

Coordinates in each tile start at its upper-left sampling point. Contours
leave a shared edge at right angles, so even separately shaped pieces of
coast have the same tangent and intersection on both sides.
"""
from math import pi, sqrt

import pathops

from press import Plate, outline, polar, star
from kit import stroke_path, txt, width

STEP = 90
BORDER = 46
KEYS = ('ink paper ochre sea shoal sand meadow grove hill rock summit snow '
        'coast contour dark river ripple pine sun').split()
PALETTES = {
    'Survey': ('253e39 f9eccc b67638 77bec6 b1dfcd f6d992 c4cf8a 8bb781 56896c d3b17c a37556 fff0d5 '
               '277776 667b51 074065 1687ba 93ecf9 235443 ffc052'),
    'Frost': ('132847 f0f4e9 4289a3 214974 4187a2 98d2cc b7dbdc a0c6d6 7a9db9 687698 525879 fef9d7 '
              '99ffff 455e89 082b57 12b6cf aaf8ff 224666 f0aa50'),
    'Mesa': ('442637 ffe1ac b24a37 327c90 79c0be f7d898 f7bc6e e68955 cb5d43 a54046 70344b fceebe '
             '124c66 99443a 122f50 1b8b95 9affde 6c3041 f7c541'),
}
LEVELS = [(.20,'shoal'),(.46,'sand'),(.77,'meadow'),(1.54,'grove'),(2.52,'hill'),
          (3.46,'rock'),(4.24,'summit'),(4.73,'snow')]
CORNERS = [(0,0),(STEP,0),(STEP,-STEP),(0,-STEP)]
VECTORS = {'S':(0,-1),'E':(1,0),'W':(-1,0),'N':(0,1),
           'SE':(1,-1),'SW':(-1,-1),'NE':(1,1),'NW':(-1,1)}


def chart(w,h):
    p = Plate()
    x, y = (w+1)*STEP//2, (h+1)*STEP//2
    p.rect('ink',-x-BORDER,-y-BORDER,x+BORDER,y+BORDER)
    p.rect('paper',-x-41,-y-41,x+41,y+41)
    for inset,thick in ((6,3),(34,2),(45,2)):
        p.stroke('ink',[(-x-inset,y+inset),(x+inset,y+inset),(x+inset,-y-inset),
                        (-x-inset,-y-inset)],thick,True,loop=True)
    for d in (-1,1):
        for i in range(-x,x,STEP//2):
            a = 22 if (i+x)%STEP==0 else 15
            p.rect('ink',i-1,d*(y+6),i+1,d*(y+a),True)
            if a==22:
                p.rect('ink',i,d*(y+25),i+STEP//2,d*(y+33))
        for j in range(-y,y,STEP//2):
            a = 22 if (j+y)%STEP==0 else 15
            p.rect('ink',d*(x+6),j-1,d*(x+a),j+1,True)
            if a==22:
                p.rect('ink',d*(x+25),j,d*(x+33),j+STEP//2)
        for e in (-1,1):
            u, v = d*(x+20), e*(y+20)
            p.ring('ochre',u,v,11,2.3)
            p.fill('ink',star(u,v,14),True)
    return p


def compass():
    p = Plate()
    p.dot('paper',0,0,28)
    p.ring('ink',0,0,28,2.5,True)
    p.ring('ochre',0,0,23,1.5)
    for k in range(8):
        a = k*pi/4
        r = 20 if k%2 else 36
        end = polar(r,a)
        p.fill('ink',[(0,0),polar(7,a-pi/2),end],True)
        p.fill('sun' if k==0 else 'ochre',[(0,0),polar(7,a+pi/2),end])
    p.dot('paper',0,0,4)
    return p


def contour(corners,z):
    """Return patches above z, plus the border arcs within this square."""
    inside = [h>=z for h in corners]
    def edge(i,j):
        a,b = CORNERS[i],CORNERS[j]
        f = (z-corners[i])/(corners[j]-corners[i])
        return tuple(u+f*(v-u) for u,v in zip(a,b))
    def cap(i):
        prev = (i-1)%4
        post = (i+1)%4
        start = edge(prev,i)
        end = edge(i,post)
        x,y = CORNERS[i]
        return [start,(start[0]+end[0]-x,start[1]+end[1]-y,*end)]

    # Separate diagonal peaks if the saddle itself is under water.
    n = sum(inside)
    if n==1 or (n==2 and inside[0]==inside[2] and sum(corners)<4*z):
        high = [i for i,on in enumerate(inside) if on]
        return ([[CORNERS[i],*cap(i)] for i in high],[cap(i) for i in high])
    if n==3 or (n==2 and inside[0]==inside[2]):
        pts, lines = [], []
        for i,on in enumerate(inside):
            if on:
                pts.append(CORNERS[i])
            else:
                arc = cap(i)
                pts.extend(arc)
                lines.append(arc)
        return [pts],lines
    # Opposite crossings have a common tangent at the cell boundaries.
    i = next(j for j in range(4) if inside[j] and not inside[j-1])
    a,b = edge((i+1)%4,(i+2)%4),edge((i-1)%4,i)
    mid = STEP/2
    controls = (a[0],-mid,b[0],-mid) if i%2 else (mid,a[1],mid,b[1])
    arc = [a,(*controls,*b)]
    return [[CORNERS[i],CORNERS[(i+1)%4],*arc]],[arc]


def terrain(corners):
    p = Plate()
    low,high = min(corners),max(corners)
    base = 'sea'
    for cut,colour in LEVELS:
        if cut<=low:
            base = colour
    # Bleed every colour to the right and down. Overprinting only the
    # lowest band would leave fine stripes of sea through the mountains.
    def bleed(points):
        return [tuple(u+2 if u==STEP else u-2 if u==-STEP else u for u in pt) for pt in points]
    patch = outline(bleed(CORNERS))
    strokes = []
    for cut,colour in LEVELS:
        if not low<cut<high:
            continue
        areas, lines = contour(corners,cut)
        inner = pathops.Path()
        for area in areas:
            inner.addPath(outline(bleed(area)))
        # Adjacent tiles sharing the same colour should meet just once.
        # Stacked translucent antialiased edges would reveal the tile grid.
        p.add(base,pathops.op(patch,inner,pathops.PathOp.DIFFERENCE))
        base,patch = colour,inner
        for line in lines:
            line = bleed(line)
            if colour=='sand':
                strokes.append(('coast',line,2.7,True))
            elif colour in ('grove','hill','rock','summit'):
                strokes.append(('contour',line,1.45,True))
            else:
                strokes.append((colour,line,1.5,False))
    p.add(base,patch)
    for args in strokes:
        p.stroke(*args,square=True)
    if high==0:
        for x,y in ((29,-52),(57,-52),(43,-62)):
            p.stroke('shoal',[(x-11,y),(x,y+5,x+11,y)],2)
    return p


def symbol(h):
    p = Plate()
    if h==0:
        for x,y in [(9,-13),(28,-6),(-8,7)]:
            p.stroke('shoal',[(x-8,y),(x,y+4,x+8,y)],1.9)
    elif h<4:
        for x,y in [(7,-15),(11,-19),(16,-16)]:
            p.dot('pine',x,y,1.8)
    elif h<7:
        for x,y,k in [(13,-19,1),(27,-25,.73),(-13,10,.65)][:1+(h-4)%3]:
            for j in (0,1):
                p.fill('pine',[(x,y+k*(16+j*6)),(x-7*k,y+k*(4+j*6)),(x+7*k,y+k*(4+j*6))],True)
            p.stroke('pine',[(x,y),(x,y+8*k)],2)
    else:
        peaks = [(12,8,16),(-8,4,22)] if h==9 else [(8,5,17)] if h==8 else [(-10,9,12)]
        for x,y,r in peaks:
            def v(a,b):
                return x+a*r,y+b*r
            p.fill('rock',[v(-1,-.34),v(-.36,.48),v(0,1),v(.35,.58),v(1,-.34)])
            p.fill('summit',[v(0,1),v(.35,.58),v(1,-.34),v(.43,-.18),v(.08,.34)])
            p.fill('snow',[v(-.57,.25),v(0,1),v(.35,.58),v(.5,.28),v(.15,.49),
                           v(-.12,.19),v(-.18,.45)])
            p.stroke('ink',[v(-1,-.34),v(0,1),v(.35,.58),v(1,-.34)],2,True)
            for a in (.28,.49,.70):
                p.stroke('ink',[v(a-.12,.64-a),v(a+.08,.34-a)],1.2)
    return p


def channel(direction,size,short):
    p = Plate()
    if direction=='mouth':
        if not short and size>=6:
            for i in (0,7):
                p.stroke('ripple',[(-15,-i),(0,6-i,15,-i)],2.6)
    elif direction=='lake':
        if not short and size>=4:
            def shore(r):
                return [(r*x,r*y) for x,y in [
                    (-1,0),(-.72,.52),(-.64,.84),(-.2,.75),(.31,1),(.65,.88),
                    (.73,.47),(1,.13),(.82,-.5),(.25,-.81),(-.38,-.65),(-.9,-.54)]]
            r = size*.8+10
            p.fill('dark',shore(r),True)
            p.fill('river',shore(r-2))
            p.stroke('ripple',[(-.45*r,.18*r),(.38*r,.18*r)],2)
    else:
        dx,dy = VECTORS[direction]
        length = STEP*sqrt(dx*dx+dy*dy)
        ex,ey = dx*STEP/length,dy*STEP/length
        def at(t,bend=0):
            return (ex*t-ey*bend,ey*t+ex*bend)
        gap = 19 if short else 0
        bend = (length-2*gap)*.18 * (1 if dx+dy>=0 else -1)
        if size<=3:
            river = [at(gap),(*at(length*.24,-bend),*at(length*.64,bend*.17),*at(length-gap))]
        else:
            river = [at(gap),(*at(.36*length,bend),*at(.64*length,-bend),*at(length-gap))]
        p.stroke('dark',river,size+1.6,True)
        p.stroke('river',river,size)
        if size>3:
            p.stroke('ripple',river,size*.25)
        if size>=8:
            p.fill('ripple',[at(length*.5-4,-4),at(length*.5+6,-1),at(length*.5-2,5)])
    return p


def counter(k):
    p = Plate()
    p.dot('ink',0,0,20)
    p.dot('paper',0,0,17)
    p.ring(None,0,0,18,2)
    text = str(k)
    scale = (19 if k<10 else 15)/560
    strokes,_ = txt(text,-width(text,scale)/2,-280*scale,scale)
    p.add('ink',stroke_path(strokes,1.65),True)
    return p
