"""The two projections of Ariadne. No search or routing lives here.

An exit anchor on each tile carries the next tile one step east. The slash
takes the pen back to the start of the next row. The same arrow pairs can
therefore be set as a plan or an isometric floor simply by changing glyphs.
"""
from itertools import combinations
from math import pi

from press import Plate, star

KEYS = (
    'dark rim rim2 joint slab edge moss floor fleck '
    'wall side shadow inset top shine '
    'bronze amber gold light red cherry start pearl').split()
PALETTES = {
    'Jade': (
        '0c1728 133342 235761 142d39 1d4750 66b3a9 318479 236565 53a18f '
        'd2b677 a57a44 604132 c69b56 fadd9a fff7cb '
        'a35c22 fb9824 ffd75e fff8a7 ae2333 ff5841 39dac3 ffffe1'),
    'Porcelain': (
        '101e48 293e7b 4463ab 7889b5 bdcde7 ffffff d7e5f6 ece7d6 a4badd '
        '2349a2 1b3b7e 15254e 4473cc 577ecb 9ed3ef '
        '903335 ec4e32 ff653a ffd378 a50d42 ea2159 16989c ffffff'),
    'Amethyst': (
        '140f2e 2e1e49 543876 291842 402364 8051a3 572f89 442567 905ba9 '
        '9366ba 684184 3b295d ac6fda cd8aec ffe2ff '
        '096693 32d1df 79f9fa eefffe c51c55 ff508d ffa12e fff6fa')
}
VECTORS = {'W': (-1, 0), 'E': (1, 0), 'N': (0, -1), 'S': (0, 1)}


class Tile(Plate):
    def __init__(self, flat):
        super().__init__()
        self.flat = flat

    def at(self, x, y, z=0):
        if self.flat:
            return 100*x, -100*y
        return 52*(x-y), -30*(x+y)+z

    def box(self, w, h, level=0):
        return [self.at(i*w/2, j*h/2, level) for i, j in
                [(-1, -1), (1, -1), (1, 1), (-1, 1)]]

    def stone(self, w, h, z, bottom, face, side, shadow):
        a, b = self.box(w, h, z), self.box(w, h, bottom)
        if not self.flat:
            self.fill(shadow, [a[1], b[1], b[2], a[2]])
            self.fill(side, [a[3], b[3], b[2], a[2]])
        self.fill(face, a)

    def border(self, ink, w, h, line, z=0, mono=False):
        self.stroke(ink, self.box(w, h, z), line, mono, loop=True)


def board(w, h, flat):
    p = Tile(flat)
    a, b = w+.47, h+.47
    if flat:
        p.fill('dark', p.box(a+.21, b+.21))
        p.fill('rim', p.box(a, b))
    else:
        p.stone(a-.17, b-.17, -29, -49, 'rim', 'rim', 'dark')
        p.stone(a-.08, b-.08, -24, -33, 'rim2', 'rim2', 'rim')
        p.stone(a-.18, b-.18, -7, -26, 'rim', 'rim', 'dark')
        p.stone(a, b, 0, -9, 'rim2', 'bronze', 'side')
        # A row of brass studs along the two visible edges.
        for i in range(w):
            x, y = p.at(i-(w-1)/2, b/2-.085, -18)
            p.fill('gold', star(x, y, 5, 4, .45))
        for j in range(h):
            x, y = p.at(a/2-.085, j-(h-1)/2, -18)
            p.fill('bronze', star(x, y, 5, 4, .45))
        p.stroke(None, p.box(a-.17, b-.17, -49)[1:], 4)
        for i in (1, 2, 3):
            p.stroke(None, [p.box(a, b)[i], p.box(a-.17, b-.17, -49)[i]], 4)
    p.border('gold', a-.043, b-.043, 3, mono=True)
    p.fill('joint', p.box(w+.1, h+.1))
    p.border('dark', w+.1, h+.1, 4, mono=True)
    for pt in p.box(w+.26, h+.26):
        p.fill('gold', star(*pt, 9, 4, .5, pi/4))
        p.dot('light', *pt, 3)
    return p


def floor(flat, plain):
    p = Tile(flat)
    p.fill('slab', p.box(.974, .974))
    p.fill('floor', p.box(.91, .91, 1))
    p.stroke('moss', p.box(.9, .9, 1)[:2], 3)
    p.stroke('edge', p.box(.9, .9, 1)[3:]+p.box(.9, .9, 1)[:1], 2)
    if plain:
        p.fill('moss', p.box(.26, .26))
        p.fill('fleck', p.box(.112, .112))
        p.dot(None, 0, 0, 3.2)
    return p


def wall(flat, single):
    p = Tile(flat)
    p.fill('shadow', p.box(.996, .996))
    p.stone(.96, .96, 6, 0, 'inset', 'side', 'shadow')
    p.stone(.81, .81, 20, 6, 'top', 'side', 'shadow')
    p.stone(.943, .943, 26, 20, 'wall', 'wall', 'inset')
    p.fill('top', p.box(.83, .83, 26))
    p.stroke('shine', [p.box(.85, .85, 26)[3], *p.box(.85, .85, 26)[:2]], 3.9)
    p.border('inset', .65, .65, 2, 26)
    if single:
        x, y = p.at(0, 0, 26)
        p.fill('side', star(x, y, 23 if flat else 15, 4, .51))
        p.fill('shine', star(x, y, 14 if flat else 9, 4, .4))
    else:
        p.fill('wall', p.box(.53, .53, 26))
        p.fill('top', p.box(.39, .39, 26))
    # In line art the sides stay open and the solid cap is unmistakable.
    p.fill(None, p.box(.85, .85, 26))
    if not flat:
        p.stroke(None, p.box(.96, .96, 2)[1:], 4)
    return p


def thread(p, dirs):
    def tip(letter, r):
        x, y = VECTORS[letter]
        return p.at(r*x, r*y, 1)
    points = [tip(dirs[0], .57)]
    if len(dirs) == 1:
        points.append(p.at(0, 0, 1))
    else:
        a, b = dirs
        points += [tip(a, .24), (*p.at(0, 0, 1), *tip(b, .24)), tip(b, .57)]
    for ink, weight in [('slab', 29), ('bronze', 22), ('amber', 18), ('gold', 12), ('light', 5)]:
        p.stroke(ink, points, weight, mono=ink == 'gold', square=True)


def landmark(flat, name, direction=''):
    p = floor(flat, False)
    if direction:
        thread(p, direction)
    y = 0 if flat else 4
    if name == 'start':
        for colour, r in [('dark', 28), ('pearl', 23), ('start', 18), ('rim', 10)]:
            p.dot(colour, 0, y, r, r if flat else r*.73)
        p.dot('pearl', 0, y, 5)
        p.ring(None, 0, y, 23, 6)
    elif name == 'blocked':
        p.dot('red', 0, y, 28)
        for i in (-1, 1):
            p.stroke('pearl', [(-13, y+13*i), (13, y-13*i)], 8, True)
    else:
        if not flat:
            p.dot('joint', 0, 0, 24, 12)
            p.dot('gold', 0, 0, 13, 6)
            y = 21
        gem = [(0, y+28), (23, y+4), (0, y-25), (-23, y+4)]
        p.fill('red', gem)
        p.fill('cherry', [gem[0], gem[1], gem[2]])
        p.fill('light', [gem[0], (0, y+4), gem[3]])
        p.stroke('pearl', gem, 4, True, loop=True)
        p.fill('pearl', star(6, y+7, 10))
    return p


def draw(f, boards, sizes, directions):
    shapes = {}
    for flat in (False, True):
        names, origin, steps = {}, {}, {}
        prefix = 'plan.' if flat else ''
        dx, dy = Tile(flat).at(1, 0), Tile(flat).at(0, 1)

        def place(key, plate=None, anchor=dx):
            g = names[key] = f.m(prefix+key)
            if plate is not None:
                f.picture(g, plate, y=150)
            steps[g] = anchor

        for w, h in boards:
            key = f'frame{w}_{h}'
            g = names[key] = f.m(prefix+key)
            f.picture(g, board(w, h, flat), x=500, y=500)
            origin[g] = (500-((w-1)*dx[0]+(h-1)*dy[0])/2,
                         350-((w-1)*dx[1]+(h-1)*dy[1])/2)
        for w in sizes:
            place(f'break{w}', anchor=(dy[0]-w*dx[0], dy[1]-w*dx[1]))
        place('floor', floor(flat, True))
        place('rock', wall(flat, True))
        place('block', wall(flat, False))
        for name in ('start', 'blocked', 'exit'):
            place(name, landmark(flat, name))
        for d in directions:
            place('begin'+d, landmark(flat, 'start', d))
            place('found'+d, landmark(flat, 'exit', d))
        for a, b in combinations(sorted(directions), 2):
            p = floor(flat, False)
            thread(p, a+b)
            place('path'+a+b, p)
        anchors = {**origin, **steps}
        f.attach(steps, anchors, anchors)
        shapes[flat] = names

    # Solve first, optionally conceal the thread (including the blocked
    # indicator), and then project the same tiles into a different view.
    iso, plan = shapes[False], shapes[True]
    f.alternate('ss02', {g: ('floor' if k.startswith('path') else
                             'start' if k.startswith('begin') else 'exit')
                         for k, g in iso.items() if k.startswith(('path', 'begin', 'found', 'blocked'))})
    f.alternate('ss01', {g: plan[k] for k, g in iso.items()})
