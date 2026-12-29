"""Delta. A small drainage model inside OpenType layout tables.

Each real cell contributes one unit. Water follows the steepest strictly
descending slope. Processing the ten heights in descending order guarantees
that each cell knows its complete catchment before sending it downstream.
"""
from itertools import product
from string import digits

from press import Press
from atlas import KEYS, PALETTES, STEP, chart, terrain, symbol, channel, counter, compass


NAME = 'Delta'
DESCRIPTION = 'A contour map that routes rain downhill and widens the rivers where they meet.'
PROMPT = 'A rectangular grid of 2 to 9 digits per row, 2 to 9 rows, separated by /'
SAMPLES = [
    ('East outlet', '[079879897/798767898/987656789/876545678/765434567/654323456/543141345/432050234/210040012]'),
    ('West outlet', '[079879897/798767898/987656789/876545678/765434567/654323456/543142345/432050234/210040012]'),
    ('Estuary', '[089767890/976556679/865345568/754234457/763324356/874312346/765421235/554320123/342100012]'),
    ('Crater', '[2466642/4799974/6985896/6951596/6985896/4799974/2466642]'),
    ('Divide', '[976897679/865786568/754675457/643564346/532453235/421342124/310230013]'),
    ('Spit', '[000120000/124565200/257985410/003456530/000031000]'),
]
LIMIT = 9
SIZES = range(2,LIMIT+1)
PITCH = LIMIT+2
BOARDS = list(product(SIZES, repeat=2))
# Ties prefer the earlier entry, clockwise choices are not implied.
STEPS = {'S':(0,1), 'E':(1,0), 'W':(-1,0), 'N':(0,-1),
         'SE':(1,1), 'SW':(-1,1), 'NE':(1,-1), 'NW':(-1,-1)}
CELLS = range(1,LIMIT*LIMIT+1)
BANDS = (0,1,1,2,2,3,3,4,4,5)


def offset(direction):
    x,y = STEPS[direction]
    return x+y*PITCH


def neighbour(distance, inside, targets, change):
    around = [inside]*(abs(distance)-1)+[targets]
    return (around,change,()) if distance<0 else ((),change,around)


def parse(f):
    t = f.t
    frames = {(w,h):f.m(f'chart{w}_{h}') for w,h in BOARDS}
    done = f.g('finish')
    f.adv[done] = 1000
    raw = [f.g(f'h{i}') for i in range(10)]
    sea, pad = f.m('sea'), f.m('pad')
    breaks = {w:f.m(f'row{w}') for w in SIZES}
    heads = {(w,h):f.m(f'head{w}.{h}') for w,h in BOARDS}
    numbers = [t[k] for k in digits]
    f.ctx([((),{t['[']:g},([numbers]*w+[[t['/']]])*(h-1)+[numbers]*w+[[t[']']]])
           for (w,h),g in heads.items()])
    # The opening ligature seeds both the map width and the first height.
    first = {(w,h,k):f.m(f'first{w}.{h}.{k}') for w,h in BOARDS for k in range(10)}
    f.liga({(g,t[str(k)]):first[w,h,k] for (w,h),g in heads.items() for k in range(10)})
    slash, stop = f.m('slash'), f.m('stop')
    f.ctx([(([*first.values(), *raw,slash],),
            {**{t[str(i)]:g for i,g in enumerate(raw)}, t['/']:slash,t[']']:stop},())])
    marks = [*first.values(),slash,stop,*breaks.values()]
    f.ctx([(([v for (j,_,_),v in first.items() if j==w]+[br],),{slash:br},())
           for w,br in breaks.items()],ms=marks)
    # The one-cell ocean margin is purely cartographic. It never enters
    # the catchment or lets water escape through a row boundary.
    row = {w:[br]+[pad]*(LIMIT-w)+[sea] for w,br in breaks.items()}
    f.subst({**{g:[frames[w,h]]+[sea]*(w+1)+row[w]+[raw[k]] for (w,h,k),g in first.items()},
             **{g:row[w] for w,g in breaks.items()}})
    return raw, frames, breaks, pad, sea, stop, done


def route(f, raw, spaces):
    # Squared grade is exact here. Orthogonal samples are one unit away
    # and diagonal samples are sqrt(2) away. Keep the chosen cell's height
    # available to the remainder of the same left-to-right scan.
    tags = {(h,d):f.g(f'h{h}.{d}') for h in range(1,10) for d in STEPS}
    levels = [[raw[h]]+[v for (k,_),v in tags.items() if k==h] for h in range(10)]
    inside = [*spaces,*raw,*tags.values()]
    rules = []
    for h in range(1,10):
        options = [(d,z) for d in STEPS for z in range(h)]
        options.sort(key=lambda q: -(h-q[1])**2/len(q[0]))
        for d,z in options:
            rules.append(neighbour(offset(d),inside,levels[z],{raw[h]:tags[h,d]}))
    f.ctx(rules)
    return {**tags,**{(h,'lake' if h else 'mouth'):g for h,g in enumerate(raw)}}


def rain(f, tags, spaces, bounds):
    volume = {k:f.m(f'water{k}') for k in CELLS}
    take = {k:f.m(f'receive{k}') for k in CELLS}
    send = {(d,k):f.m(f'send{d}{k}') for d in STEPS for k in CELLS}
    f.subst({g:[g,volume[1]] for g in tags.values()})
    # Only the water register of each cell is visible to the addition
    # passes. In particular the direction and elevation never change.
    grid = [*spaces,*volume.values(),*send.values(),*take.values()]
    scope = grid+bounds
    plus = {j:{take[i]:volume[i+j] for i in CELLS if i+j<=LIMIT**2} for j in CELLS}
    ready = {g:take[k] for k,g in volume.items()}
    for level in range(9,0,-1):
        f.ctx([(([tags[level,d]],),{g:send[d,k] for k,g in volume.items()},()) for d in STEPS])
        for d in STEPS:
            # Test for a tributary once. Only the receiving glyph needs
            # to go through the table of all possible incoming volumes.
            f.ctx([neighbour(-offset(d),grid,[send[d,k] for k in CELLS],ready)],ms=scope)
            f.ctx([neighbour(-offset(d),grid,[send[d,k]],plus[k]) for k in CELLS if plus[k]],ms=scope)
        f.subst({g:volume[k] for (_,k),g in send.items()})
    return volume


def rivers(f, tags, volume):
    directions = [*STEPS,'lake','mouth']
    paths, labelled, masks = {}, {}, {}
    # Identical widths share outlines. The separate gauge register keeps
    # the exact amount even when two volumes print the same line weight.
    for d in directions:
        for k in CELLS:
            key = d,round(3.6*k**.5-1.5)
            if key not in paths:
                g = f.m('flow%s.%d'%key)
                paths[key] = f.picture(g,channel(*key,False),y=150)
                alt = f.m('short%s.%d'%key)
                labelled[g] = f.picture(alt,channel(*key,True),y=150)
            masks[d,k] = paths[key]
    read = {k:f.m(f'read{k}') for k in range(82)}
    for k,g in read.items():
        f.picture(g,counter(k),y=150)
    f.ctx([(([g for (_,a),g in tags.items() if a==d],),
            {v:[masks[d,k],v] for k,v in volume.items()},()) for d in directions])
    show = f.m('show')
    f.alternate('ss01',{**labelled,**{v:show for v in volume.values()}})
    # Catchment view leaves the plate's heights and topology unchanged.
    f.alternate('ss02',{**labelled,**{v:read[k] for k,v in volume.items()}})
    f.ctx([((list(labelled.values()),[g for (z,_),g in tags.items() if z==h]),{show:read[h]},())
           for h in range(10)])
    step = f.m('next')
    f.subst({v:step for v in volume.values()})
    return step,{g:(STEP,0) for g in [step,*read.values()]},[*paths.values(),*labelled.values()]


def land(f, tags, sea, step, spaces, bounds):
    # Each contour tile is painted by its north-west sample BEFORE that
    # sample draws its channel. The other three corners are read through
    # a separate filter; the missing outer edge has sea level zero.
    base = {(k,):f.m(f'band{k}') for k in range(6)}
    decor = {k:f.m(f'key{k}') for k in range(10)}
    for k,name in decor.items():
        f.picture(name,symbol(k),y=150)
    f.subst({**{g:[base[BANDS[h],],decor[h]] for (h,_),g in tags.items()},
             sea:[base[0,],step]})
    for distance in (1,PITCH+1,PITCH):
        following = {seq+(k,):f.m('land'+''.join(map(str,seq+(k,)))) for seq in base for k in range(6)}
        inside = [*base.values(),*following.values(),*spaces]
        rules = [neighbour(distance,inside,[g for seq,g in base.items() if seq[0]==k],
                           {g:following[seq+(k,)] for seq,g in base.items()}) for k in range(1,6)]
        rules.append(((),{g:following[seq+(0,)] for seq,g in base.items()},()))
        f.ctx(rules,ms=[*bounds,*inside])
        base = following
    for seq,name in base.items():
        f.picture(name,terrain(seq),y=150)
    return [*base.values(),*decor.values()]


def make():
    f = Press(NAME,DESCRIPTION,KEYS,{k:v.split() for k,v in PALETTES.items()})
    raw,frames,breaks,pad,sea,stop,done = parse(f)
    spaces = [*breaks.values(),pad]
    bounds = [*frames.values(),stop]
    tags = route(f,raw,[sea,*spaces])
    volume = rain(f,tags,[sea,*spaces],bounds)
    step,steps,streams = rivers(f,tags,volume)
    tiles = land(f,tags,sea,step,spaces,bounds)
    north = f.picture(f.m('compass'),compass(),x=43,y=107)
    f.ctx([((tiles,list(frames.values())),{step:north},())])
    steps[north] = (STEP,0)
    f.liga({(g,)+(pad,)*(LIMIT-w):g for w,g in breaks.items() if w<LIMIT})
    f.subst({stop:done})
    # March in reading order. A label (or its invisible spacer) advances
    # one column. The row break returns the pen to the western border.
    steps.update({g:(0,0) for g in [*tiles,*streams]})
    steps.update({br:(-STEP*(w+1),-STEP) for w,br in breaks.items()})
    origins = {}
    for (w,h),g in frames.items():
        f.picture(g,chart(w,h),x=500,y=500)
        origins[g] = (500-(w+1)*STEP//2,350+(h+1)*STEP//2)
    anchors = {**origins,**steps}
    f.attach(steps,anchors,anchors)
    return f
