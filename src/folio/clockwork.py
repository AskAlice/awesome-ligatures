"""Clockwork. A variable font for trains of two to six external spur gears.

GSUB recognises the train, advances tooth phase and rotation direction, sums
the pitch diameters, and reduces the endpoint speed ratio. A single variable
COLRv1 rotation per wheel then advances every rim by the same tooth travel.
"""
from fractions import Fraction
from itertools import product

from fontTools.colorLib.builder import buildCOLR, populateCOLRv0
from fontTools.ttLib.tables.otTables import PaintFormat as PF
from fontTools.varLib.builder import buildVarData, buildVarRegionList, buildVarStore

from press import Press
from wheels import KEYS, PALETTES, CY, MARGIN, case, wheel, pitch_circle, plaque


NAME = 'Clockwork'
DESCRIPTION = 'Meshing gears with direction arrows and the reduced output speed.'
PROMPT = 'Two to six tooth counts from 12 to 48, separated by >'
SAMPLES = [('Reduction', '[12>36>18]'), ('Reverse', '[42>21]'), ('Odd teeth', '[19>31>23>27]'),
           ('Equal speeds', '[16>24>48>24>16]'), ('Speed up', '[48>12>16]')]
COUNTS = range(12,49)
LIMIT = 6
TRAVEL = 10


class ClockPress(Press):
    def __init__(self):
        super().__init__(NAME, DESCRIPTION, KEYS, {k:v.split() for k,v in PALETTES.items()})
        self.rotors = {}

    def color_tables(self, fb, palettes):
        super().color_tables(fb, palettes)
        fb.setupFvar([('TURN', 0, 0, TRAVEL, 'Tooth travel')], [])
        fb.setupGvar({})
        fb.setupStat([dict(tag='TURN',name='Tooth travel',values=[
            dict(value=0,name='At rest',flags=2),dict(value=TRAVEL,name='Ten teeth')])])
        # A single axis in units of teeth, not degrees. Angles in the
        # variation store are half-turns encoded as signed 2.14 numbers.
        paints, clip, deltas, indices = {}, {}, [], {}
        def group(layers):
            return (PF.PaintColrLayers, [(PF.PaintGlyph,(PF.PaintSolid,ink,1),g) for g,ink in layers])
        for name, (n, direction, split) in self.rotors.items():
            if (n,direction) not in indices:
                indices[n,direction] = len(deltas)
                delta = round(32768*TRAVEL/n) * (1 if direction else -1)
                deltas.extend([[delta],[0],[0]])  # angle, fixed x centre, fixed y centre
            radius = 8*n
            layers = self.layers[name]
            rotate = dict(Format=PF.PaintVarRotateAroundCenter,Paint=group(layers[:split]),
                          angle=0,centerX=radius,centerY=CY-150,VarIndexBase=indices[n,direction])
            paints[name] = (PF.PaintColrLayers, [rotate,group(layers[split:])])
            bound = radius+20
            clip[name] = (radius-bound,CY-150-bound,radius+bound,CY-150+bound)
        store = buildVarStore(buildVarRegionList([{'TURN':(0,1,1)}],['TURN']),
                              [buildVarData([0],deltas)])
        ids = fb.font.getReverseGlyphMap()
        colr = buildCOLR(paints, version=1, glyphMap=ids, varStore=store, clipBoxes=clip)
        # Preserve static colour in older engines, and ink outlines in glyf.
        populateCOLRv0(colr.table,self.layers,ids)
        fb.font['COLR'] = colr


def parse(f):
    t = f.t
    tens = {i:f.g(f'ten{i}') for i in range(1,5)}
    valid = {i:f.g(f'valid{i}') for i in tens}
    before, after = [t['['],t['>']], [t['>'],t[']']]
    units = [t[str(i)] for i in range(10)]
    # Tag a tens digit provisionally. All characters can be restored
    # exactly until the closing bracket and every count have matched.
    f.ctx([((before,), {t[str(i)]:tens[i]}, ([units[n%10] for n in COUNTS if n//10==i],after))
           for i in tens])
    start, sep, end = f.m('head'), f.g('separator'), f.m('end')
    f.ctx([((), {t['[']:start}, ([list(tens.values()),units,[t['>']]]*(k-1)+[list(tens.values()),units,[t[']']]]))
           for k in range(2,LIMIT+1)])
    f.ctx([(([start,sep],), {tens[i]:valid[i] for i in tens}, ()),
           ((units, list(valid.values())), {t['>']:sep,t[']']:end}, ())])
    f.subst({g:t[str(i)] for i,g in tens.items()})
    raw = {n:f.g(f'count{n}') for n in COUNTS}
    f.liga({(valid[n//10],units[n%10]):raw[n] for n in COUNTS})
    # Phase 0 has a tooth pointing right. Left and right have opposite
    # phases on odd gears. The next left face must meet tooth with gap.
    states = list(product(range(2), repeat=2))
    join = {(p,d):f.g(f'join{p}{d}') for p,d in states}
    gears = {(n,p,d):f.g(f'gear{n}.{p}{d}') for n in COUNTS for p,d in states}
    rules = [(([start],), {g:gears[n,0,0] for n,g in raw.items()}, ())]
    for p,d in states:
        rules.append((([gears[n,p,d] for n in COUNTS],), {sep:join[p,d]}, ()))
        rules.append((([join[p,d]],), {g:gears[n,p^1^(n%2),1-d] for n,g in raw.items()}, ()))
    f.ctx(rules)
    return start, end, join, gears


def measure(f, start, end, join, gears):
    # The size and speed registers read the same teeth through separate
    # mark-filtering sets. Intermediate wheels cancel in the speed ratio.
    size = {n:f.m(f'width{n}') for n in COUNTS}
    value = {n:f.m(f'value{n}') for n in COUNTS}
    f.subst({g:[value[n],g,size[n]] for (n,_,_),g in gears.items()})
    totals = range(min(COUNTS),max(COUNTS)*LIMIT+1)
    sums = {i:f.m(f'sum{i}') for i in totals}
    all_sizes = [start,end,*size.values(),*sums.values()]
    f.ctx([(([start],),{size[n]:sums[n] for n in COUNTS},())]+
          [(([sums[i]],),{size[n]:sums[i+n] for n in COUNTS if i+n in sums},())
           for i in totals if i<=max(COUNTS)*(LIMIT-1)], ms=all_sizes)
    spent = f.g('spent')
    f.ctx([((), {g:spent for g in sums.values()}, (list(sums.values()),))], ms=all_sizes)
    frames = {i:f.m(f'case{i}') for i in totals if i>=2*min(COUNTS)}
    f.ctx([((), {start:frame}, ([sums[i]],)) for i,frame in frames.items()], ms=all_sizes)

    first = {n:f.m(f'in{n}') for n in COUNTS}
    last = {n:f.m(f'out{n}') for n in COUNTS}
    limits = [*frames.values(),end]
    f.ctx([((list(frames.values()),),{value[n]:first[n] for n in COUNTS},()),
           ((),{value[n]:last[n] for n in COUNTS},([end],))],
          ms=[*limits,*value.values(),*first.values(),*last.values()])
    fractions = sorted({Fraction(x,y) for x,y in product(COUNTS,repeat=2)})
    ratio = {q:f.m(f'rate{q.numerator}_{q.denominator}') for q in fractions}
    f.ctx([((), {first[x]:ratio[Fraction(x,y)] for x in COUNTS}, ([last[y]],)) for y in COUNTS],
          ms=[*limits,*first.values(),*last.values()])
    # Consume every scratch glyph, including on desktop engines that
    # retain empty substitutions. The remaining row has ordinary advances.
    f.subst({g:spent for dic in (sums, value, last, join) for g in dic.values()})
    f.liga({(g,)+(spent,)*k:g for g in gears.values() for k in (3,1)})
    pad = f.g('margin')
    f.subst({**{g:[g,pad] for g in ratio.values()}, end:pad})
    f.adv[pad] = MARGIN
    anchors = {frame:(MARGIN+i*8,0) for i,frame in frames.items()}
    f.attach(ratio.values(), anchors, [*anchors,*ratio.values()])
    for i,frame in frames.items():
        f.picture(frame, case(2*MARGIN+i*16))
    for q,code in ratio.items():
        f.picture(code,plaque(q))


def make():
    f = ClockPress()
    start, end, join, gears = parse(f)
    measure(f,start,end,join,gears)
    pitch = {n:f.picture(f'pitch{n}',pitch_circle(n),x=8*n,y=CY) for n in COUNTS}
    alternate = {}
    for (n,phase,d),g in gears.items():
        art, split = wheel(n, phase, d)
        f.picture(g,art,advance=16*n,x=8*n,y=CY)
        overlay = f.composite('mesh.'+g,[(k,(1,0,0,1,0,0)) for k in (g,pitch[n])])
        f.layers[overlay] = f.layers[g]+f.layers[pitch[n]]
        f.adv[overlay] = f.adv[g]
        f.rotors[g] = f.rotors[overlay] = n,d,split
        alternate[g] = overlay
    f.alternate('ss01',alternate)
    return f
