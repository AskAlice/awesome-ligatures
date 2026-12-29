"""Parallax. Two orthographic shadows, one isometric sculpture.

Each row of a letter pair defines a Cartesian product of occupied voxels.
Because no scanline is empty, its two projections recover both letters
exactly. Instances are translated along a diagonal so both words read
left to right on the facing walls.
"""
from itertools import product
from math import pi, sin, cos
from string import ascii_letters, ascii_uppercase

import pathops

from press import Plate, Press, outline, star


NAME = 'Parallax'
DESCRIPTION = 'One sculpture casts two different words on perpendicular walls.'
PROMPT = 'Two words of equal length, 1 to 8 letters each, separated by |'
SAMPLES = [('At sea', '[WAVE|TIDE]'), ('Daybreak', '[DUSK|DAWN]'),
           ('Illusion', '[LIGHT|SHADE]'), ('Two ways', '[YES|NOW]'),
           ('A pair', '[A|B]'), ('Refraction', '[SPECTRUM|COLOURED]')]
LIMIT = 8
# Five columns by seven rows, written from the top down.
ROWS = dict(
    A=[14,17,17,31,17,17,17], B=[30,17,17,30,17,17,30],
    C=[15,16,16,16,16,16,15], D=[30,17,17,17,17,17,30],
    E=[31,16,16,30,16,16,31], F=[31,16,16,30,16,16,16],
    G=[15,16,16,23,17,17,14], H=[17,17,17,31,17,17,17],
    I=[31,4,4,4,4,4,31], J=[7,2,2,2,2,18,12],
    K=[17,18,20,24,20,18,17], L=[16,16,16,16,16,16,31],
    M=[17,27,21,21,17,17,17], N=[17,25,21,21,19,17,17],
    O=[14,17,17,17,17,17,14], P=[30,17,17,30,16,16,16],
    Q=[14,17,17,17,21,18,13], R=[30,17,17,30,20,18,17],
    S=[15,16,16,14,1,1,30], T=[31,4,4,4,4,4,4],
    U=[17,17,17,17,17,17,14], V=[17,17,17,17,17,10,4],
    W=[17,17,17,21,21,21,10], X=[17,17,10,4,10,17,17],
    Y=[17,17,10,4,4,4,4], Z=[31,1,2,4,8,16,31])
X, Y, Z = 24, 8, 30
INSET = 15
KEYS = 'ink night tile seam rail gold white wallL wallR litL litR castL castR edge facetL facetR facetT flash'.split()
PALETTES = {
    'Solstice': '111832 1b2550 273966 415284 9c6041 f5b553 fff2bd 663547 3d2946 ffd784 f28b68 6e2935 49203e 10142c ef6345 197690 ffd56d a5faf2',
    'Cyanotype': '070e27 0d1a40 132957 284881 2361ae 6bdffe d7fffa 153475 094a72 86dcfa 65e1da 172f66 003753 040c26 3794ed 3c47a7 b1fff7 7ae7ff',
    'Orchid': '220e33 381445 52214d 81405c b85c78 ffaa84 fff2bf 702351 4a225a ffbfc0 d5b2ff 851650 521465 290b33 fd4576 9745d5 ffdb8b ff9dea',
}


def pixels(letter):
    return {(i, 6-j) for j, row in enumerate(ROWS[letter]) for i in range(5) if row & (16 >> i)}


def blocks(a, b):
    return {(x, 4-i, z) for i, z in pixels(a) for x, k in pixels(b) if z == k}


def projected(cells, right):
    return {(x if right else 4-y, z) for x, y, z in cells}


def geometry(n):
    r = INSET+6*n+2
    depth = 2*INSET+6*n+7
    top = 16+Y*depth+286
    return r, depth, (1000-top)//2+16+Y*depth


def room(n):
    p = Plate()
    r, depth, rise = geometry(n)
    mid = r*X
    def at(x, y, z=0):
        return mid+(x-y)*X, rise-(x+y)*Y+z

    # Floor cut along the front of the row of exhibits.
    lip = [at(0,r), at(depth-r,r), at(r,depth-r), at(r,0)]
    p.fill('ink', lip+[(x,y-16) for x,y in lip[::-1]])
    p.fill('night', [at(0,0), *lip])
    p.stroke('rail', [(x,y-8) for x,y in lip], 2, True)
    p.stroke(None, lip, 3)
    floor = outline([at(0,0), *lip])
    tiles = pathops.Path()
    for x in range(0,r,6):
        for y in range(x%12,r,12):
            tiles.addPath(outline([at(x,y),at(x+6,y),at(x+6,y+6),at(x,y+6)]))
    p.add('tile', pathops.op(floor,tiles,pathops.PathOp.INTERSECTION))
    for q in range(0, r, 6):
        far = min(r, depth-q)
        p.stroke('seam', [at(q,far), at(q,0)], 1.6)
        p.stroke('seam', [at(far,q), at(0,q)], 1.6)

    for right in (False, True):
        side = 'R' if right else 'L'
        def wall(q, z):
            return at(q,0,z) if right else at(0,q,z)

        def panel(a, b, lo, hi):
            return [wall(a,lo), wall(b,lo), wall(b,hi), wall(a,hi)]
        p.fill('night', panel(0,r,0,286))
        p.fill('wall'+side, panel(.15,r-.15,14,276))
        p.fill('night', panel(0,INSET-2.5,0,282))
        p.stroke(None, panel(0,r,0,286), 3, loop=True)
        for z in (9, 278):
            p.stroke('gold', [wall(.05,z), wall(r-.1,z)], 3)
        # A pair of luminous screens, each normal to the projection axis.
        near = INSET-1.7
        p.fill('ink', panel(near-.35,r-.95,17,273))
        p.fill('lit'+side, panel(near,r-1.3,22,268))
        p.stroke('white', panel(near,r-1.3,22,268), 3, True, loop=True)
        for v in (near+.3,r-1.6):
            for z in (31,259):
                p.dot('cast'+side, *wall(v,z), 2.5)
        for v in (1,3,5,7,9,11):
            p.stroke('tile', [wall(v,12),wall(v,276)], 1.8)
        p.stroke('gold', [wall(INSET-3,28),wall(INSET-3,262)], 2.5)
        # The optical axis from each end of the sculpture, engraved in the floor.
        for i in range(n):
            q = INSET+6*i+2.5
            for s in range(1, int(2*INSET+6*n-q-5), 2):
                a, b = (at(q,s),at(q,s+1)) if right else (at(s,q),at(s+1,q))
                p.stroke('rail', [a,b], 2.5)
            p.dot('gold', *wall(q,5), 3.5, 2.2)

    # A brass sun marks the corner between the screens.
    x, y = mid, rise+123
    for j in range(48):
        a = j*pi/24
        tip = 144 if j%4 == 0 else 116 if j%2 == 0 else 98
        p.stroke('gold' if j%4 == 0 else 'rail', [
            (x+74*sin(a),y+74*cos(a)), (x+tip*sin(a),y+tip*cos(a))], 3 if j%4 == 0 else 2, j%4==0)
    for rr, w in ((70,3), (59,1.5)):
        p.ring('gold', x, y, rr, w, rr==70)
    p.fill('gold', star(x,y,53,4,.31), True)
    p.fill('white', star(x,y,34,4,.22,pi/4))
    p.dot('white', x,y,9)
    for s in (-1,1):
        for dx, dy, radius in ((212,32,16), (253,-123,10), (168,-68,8), (264,-27,6)):
            p.fill('white', star(x+dx*s,y+dy,radius), True)

    # Chamfered bases cast onto the tiled floor.
    for i in range(n):
        a, b = INSET+i*6, INSET+(n-i-1)*6
        corners = [(a-.4,b-.4),(a+5.4,b-.4),(a+5.4,b+5.4),(a-.4,b+5.4)]
        def top(z):
            return [at(x,y,z) for x,y in corners]
        p.fill('ink', [(mid+(x-mid)*1.01,y-6) for x,y in top(0)])
        for lo, hi, ink in ((0,10,'rail'),(10,14,'gold'),(14,34,'night'),(34,40,'gold')):
            p.fill(ink, top(lo)[1:]+top(hi)[3:0:-1])
        p.fill('ink',[top(14)[1],top(14)[2],top(34)[2],top(34)[1]])
        p.dot('flash',*top(24)[2],3)
        p.fill('tile', top(40))
        p.stroke('white', top(40), 2, True, loop=True)
        p.stroke(None, top(0)[1:], 3)
    return p


def sculpture(a, b):
    """Clip each visible face against nearer cubes before grouping by ink.
    COLRv0 then needs only four layers per pair, even for dense letters.
    """
    cells = blocks(a,b)
    def at(x,y,z):
        return X*(x-y), Y*(5-x-y)+z*Z

    inks = {k:pathops.Path() for k in ('facetL','facetR','facetT')}
    mask = pathops.Path()
    for x,y,z in sorted(cells, key=lambda v: (sum(v),v), reverse=True):
        cap = [at(x,y,z+1), at(x+1,y,z+1), at(x+1,y+1,z+1), at(x,y+1,z+1)]
        toe = [at(x+1,y,z),at(x+1,y+1,z),at(x,y+1,z)]
        faces = [((x,y,z+1), 'facetT', cap),
                 ((x+1,y,z), 'facetR', [cap[1],cap[2],toe[1],toe[0]]),
                 ((x,y+1,z), 'facetL', [cap[2],cap[3],toe[2],toe[1]])]
        for neighbour, key, quad in faces:
            if neighbour in cells:
                continue
            cx, cy = (sum(v)/4 for v in zip(*quad))
            inset = outline([(cx+(u-cx)*.925,cy+(v-cy)*.925) for u,v in quad])
            inks[key].addPath(pathops.op(inset,mask,pathops.PathOp.DIFFERENCE))
        silhouette = outline([*cap[:2], *toe, cap[3]])
        mask = pathops.op(mask,silhouette,pathops.PathOp.UNION)
    p = Plate()
    p.add('edge',mask)
    for ink,path in inks.items():
        p.add(ink,path)
    # Solid shaded side, two open sides in the monochrome engraving.
    p.black = pathops.op(mask, inks['facetT'], pathops.PathOp.DIFFERENCE)
    p.black = pathops.op(p.black, inks['facetL'], pathops.PathOp.DIFFERENCE)
    return p


def shadow(letter, right, flat=False):
    p = Plate()
    side = 'R' if right else 'L'
    def point(u,z):
        return (u*Z,z*Z) if flat else (u*X, z*Z+(-Y if right else Y)*u)
    path = pathops.Path()
    for x,z in sorted(pixels(letter)):
        path.addPath(outline([point(x,z),point(x+1,z),point(x+1,z+1),point(x,z+1)]))
    path.simplify(fix_winding=True)
    p.add('white',path.transform(1,0,0,1,1,-3))
    p.add('cast'+side,path,True)
    return p


def flat_screen(n, right):
    p = Plate()
    w = (n*6+2)*Z
    p.rect('ink',0,350,w,650)
    p.rect('litR' if right else 'litL',6,356,w-6,644)
    for x in (18, w-18):
        for y in (367,633):
            p.dot('rail',x,y,4)
    return p


def make():
    f = Press(NAME, DESCRIPTION, KEYS, {k:v.split() for k,v in PALETTES.items()})
    t, letters = f.t, ascii_uppercase
    sizes = range(1,LIMIT+1)
    glyphs = [t[c] for c in ascii_letters]
    heads = {n:f.g(f'head{n}') for n in sizes}
    f.ctx([((), {t['[']:g}, [glyphs]*n + [[t['|']]] + [glyphs]*n + [[t[']']]]) for n,g in heads.items()])
    opened = {(n,c):f.g(f'open{n}.{c}') for n in sizes for c in letters}
    left = {(n,c):f.g(f'left{n}.{c}') for n in sizes for c in letters}
    right = {c:f.g('right.'+c) for c in letters}
    bar, end = f.g('bar'), f.g('end')
    f.liga({(heads[n],t[c]):opened[n,c.upper()] for n in sizes for c in ascii_letters})
    f.ctx([(([g[n,c] for c in letters for g in (opened,left)],),
            {**{t[c]:left[n,c.upper()] for c in ascii_letters},t['|']:bar}, ()) for n in sizes] +
          [(([bar,*right.values()],),{**{t[c]:right[c.upper()] for c in ascii_letters}, t[']']:end},())])
    frames = {n:f.m(f'room{n}') for n in sizes}
    f.subst({g:[frames[n],left[n,c]] for (n,c),g in opened.items()})
    forms = {(a,b):f.g('pair.'+a+b) for a,b in product(letters,repeat=2)}
    # Matching letters are always n+1 slots apart. Record the pair in
    # the first word, then consume the second word in the closing ligature.
    bridge = [*left.values(),bar,*right.values()]
    f.ctx([((), {left[n,a]:forms[a,b] for a in letters}, [bridge]*n+[[right[b]]])
           for n in sizes for b in letters])
    tail = {n:f.g(f'finish{n}') for n in sizes}
    blank = f.g('spent')
    f.subst({g:blank for g in right.values()})
    f.liga({(bar,)+(blank,)*n+(end,):tail[n] for n in sizes})

    parts = {}
    # Three independent pen positions walk the two walls and the diagonal.
    for k in (0,1,2):
        ids = letters if k<2 else [a+b for a,b in forms]
        names = {}
        for key in ids:
            name = f.m(('L.','R.','block.')[k]+key)
            image = shadow(key,bool(k)) if k<2 else sculpture(*key)
            names[key] = f.picture(name,image,y=150)
        parts[k] = names
        step = (6*X,6*Y) if k==0 else (6*X,-6*Y) if k==1 else (12*X,0)
        anchors = {g:step for g in names.values()}
        for n,frame in frames.items():
            r, depth, rise = geometry(n)
            center = r*X
            q = INSET+6*n-1
            anchors[frame] = ((center-q*X,rise-q*Y+40-150),
                              (center+INSET*X,rise-INSET*Y+40-150),
                              (center-(n-1)*6*X,rise-(depth-8)*Y+40-150))[k]
        f.attach(names.values(), anchors, anchors)

    for n in sizes:
        f.picture(frames[n],room(n))
        f.adv[tail[n]] = 2*geometry(n)[0]*X
    for k in (0,1):
        tag = f'ss0{k+1}'
        flats = {c:f.picture(tag+c,shadow(c,k,True),advance=6*Z,y=395) for c in letters}
        swap = {g:flats[pair[k]] for pair,g in forms.items()}
        for n in sizes:
            swap[frames[n]] = f.picture(f'{tag}.wall{n}',flat_screen(n,k),advance=Z*1.5)
            swap[tail[n]] = f.g('margin')
            f.adv['margin'] = Z//2
        f.alternate(tag,swap)
    f.subst({g:[parts[0][a],parts[1][b],parts[2][a+b]] for (a,b),g in forms.items()})
    return f
