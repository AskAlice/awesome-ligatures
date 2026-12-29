"""Run the shipped fonts through stock HarfBuzz. No renderer or browser code.

    python tests/test_folio.py
    python tests/test_folio.py Ariadne --random 10000
"""
import argparse
from collections import deque
from fractions import Fraction
from io import BytesIO
from itertools import permutations, product
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random
from string import ascii_letters, digits
import sys

from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from build_folio import FONTS


class Shaped:
    def __init__(self, family, extension):
        src = ROOT/'dist'/f'{family}.{extension}'
        ttf = TTFont(src, recalcTimestamp=False)
        for name_id in (1, 2, 3, 4, 5, 6):
            assert ttf['name'].getDebugName(name_id), (family, name_id)
        assert len(ttf['CPAL'].palettes) == 3
        assert ttf['COLR'].version == (1 if family in ('Ridgeline', 'Clockwork') else 0)
        assert {s.FeatureTag for s in ttf['GSUB'].table.FeatureList.FeatureRecord} >= {'liga'}
        assert any(k.SubTable[0].ExtensionLookupType == 4 for k in ttf['GSUB'].table.LookupList.Lookup)
        assert set(range(32, 127)) <= ttf.getBestCmap().keys()
        self.table = ttf
        if extension == 'woff2':
            data = BytesIO()
            ttf.flavor = None
            ttf.save(data)
            blob = data.getvalue()
        else:
            blob = src.read_bytes()
        self.font = hb.Font(hb.Face(blob))

    def __call__(self, text, **features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, features)
        x, items = 0, []
        for info, pos in zip(buf.glyph_infos or [], buf.glyph_positions or []):
            assert info.codepoint, text
            items.append((self.order[info.codepoint], x+pos.x_offset, pos.y_offset))
            x += pos.x_advance
        return items, x

    def plain(self, text):
        got = self(text)
        assert got == self(text, liga=False), (text, got)


def shared(module):
    # Glyph IDs are stable, but the distributed fonts omit glyph names.
    model = module.make()
    a, b = (Shaped(module.NAME, ext) for ext in ('ttf', 'woff2'))
    for font in (a, b):
        font.order = model.order
        assert len(font.order) == font.font.face.glyph_count
        for s in ['abc [hello world] !', '[] [] [ ', 'a[b+c] = foo[bar baz]', '()', '1234', 'A-B', '']:
            font.plain(s)
        font.plain(''.join(chr(i) for i in range(32, 127)))
    for _, s in module.SAMPLES:
        assert a(s) == b(s) and a(s) != a(s, liga=False), s
        run, dx = a(s)
        # Adjacent and embedded tokens must remain independent.
        assert a(s+s) == (run + [(k, x+dx, y) for k, x, y in run], 2*dx)
        prefix, left = a('a: ')
        suffix, right = a('! ')
        assert a('a: '+s+'! ') == (prefix + [(k, x+left, y) for k, x, y in run] +
                                  [(k, x+left+dx, y) for k, x, y in suffix], left+dx+right)
    return a, b


def ridge(module, a, b, count):
    # A wide colour glyph can be painted after smaller ones by GPU text
    # renderers. Check actual COLR bounds even in CI without a graphics card.
    for font in (a, b):
        table = font.table
        colr = table['COLR'].table
        boxes = {}
        fallback = colr.BaseGlyphRecordArray.BaseGlyphRecord
        assert {r.BaseGlyph for r in fallback} == {r.BaseGlyph for r in colr.BaseGlyphList.BaseGlyphPaintRecord}
        for record in fallback:
            name, start = record.BaseGlyph, record.FirstLayerIndex
            layers = colr.LayerRecordArray.LayerRecord[start:start+record.NumLayers]
            glyphs = [table['glyf'][layer.LayerGlyph] for layer in layers]
            ink = [glyph for glyph in glyphs if glyph.numberOfContours]
            x0, x1 = min(g.xMin for g in ink), max(g.xMax for g in ink)
            y0, y1 = min(g.yMin for g in ink), max(g.yMax for g in ink)
            key = font.order[table.getGlyphID(name)]
            assert (y0, y1) == (-150, 850) and x1-x0 <= table['head'].unitsPerEm, key
            clip = colr.ClipList.clips[name]
            assert (clip.xMin, clip.yMin, clip.xMax, clip.yMax) == (x0, y0, x1, y1), key
            boxes[key] = x0, x1
        for n in range(2, module.MAX_DIGITS+1):
            run, width = font('['+'4'*n+']')
            end = 0
            panels = [(key, x, y) for key, x, y in run if key.startswith('sky')]
            assert len(panels) == n-1
            for j, (key, x, y) in enumerate(panels):
                lo, hi = boxes[key]
                assert (x, y) == (j*module.W, 0)
                assert 0 <= x+lo <= end < x+hi, (key, end, lo, hi)
                end = x+hi
            assert end == width, n
    for bad in ('[1]', '[12', '123]', '[1.2]', '[0 1]', '[3a5]', '[12-34]', '['+'1'*49+']'):
        a.plain(bad)
    rng = Random(42)
    cases = [''.join(x) for x in product(digits, repeat=3)]
    cases += [x*n for x in digits for n in range(2, 49)]
    cases += [''.join(rng.choices(digits, k=rng.randint(2, 48))) for _ in range(count)]
    for i, s in enumerate(cases):
        text = '['+s+']'
        run, width = a(text)
        if i%29 == 0:
            assert b(text) == (run, width)
        slopes = [('ridge'+s[j:j+2], j*264, 0) for j in range(len(s)-1)]
        assert [(g.split('.')[0], x, y) for g, x, y in run if g.startswith('ridge')] == slopes, text
        assert width == (len(s)-1)*264+6, text
        assert [v for v in run if v[0].startswith('join')] == [
            ('join'+digit, j*264, 0) for j, digit in enumerate(s[1:-1])], text
        # Check the minimum, including ties and least-valued pairs at the ends.
        score, j = min((int(x)+int(y), j) for j, (x, y) in enumerate(zip(s, s[1:])))
        moving = [v for v in run if v[0].startswith('sun') or v[0] in ('birds', 'light')]
        want = [('sun'+str(score), j*264, 0), ('light', j*264, 0)]
        if j < len(s)-2:
            want.append(('birds', (j+1)*264, 0))
        assert moving == want, (s, moving, want)
        assert [g for g, _, _ in run if g.startswith('strand')] == [
            f'strand{j%13}' for j in range(len(s)-1)]
        if i%7 == 0:
            labelled, span = b(text, ss01=True)
            assert span == width
            assert [(k[6], x) for k, x, y in labelled if k.startswith('survey')] == [
                (c, j*264 if j < len(s)-1 else width) for j, c in enumerate(s)]
            assert [item for item in labelled if not item[0].startswith('survey')] == run
    print(f'  {len(cases):,} profiles including every 3-digit profile and all flat runs', flush=True)


def rose(module, a, b, count):
    for bad in ('[Ada', 'Ada]', '[Anne Lee]', '[Ada7]', '[A-B]', '[abcdefghijklm]'):
        a.plain(bad)
    rng = Random(743)
    cases = [c*n for c in ascii_letters for n in range(1, 13)]
    cases += [''.join(rng.choices(ascii_letters, k=rng.randint(1, 12))) for _ in range(count)]
    encoded = {}
    for i, name in enumerate(cases):
        s = '['+name+']'
        run, width = a(s)
        assert a(s.swapcase()) == (run, width)
        if i%19 == 0:
            assert b(s) == (run, width)
        revealed, span = a(s, ss01=True)
        assert span == width
        assert [k for k, _, _ in revealed if k.startswith('read')] == [
            f'read{len(name)}_{j}_{c}' for j, c in enumerate(name.upper())]
        assert width == 1000 and all(x == y == 0 for _, x, y in run)
        n = len(name)
        assert run[:3] == [('seal', 0, 0), (f'arch{n}', 0, 0), ('mono'+name[0].upper(), 0, 0)]
        assert len(run) == 4+2*n
        occupied = []
        for j, c in enumerate(name.upper()):
            pane = run[3+j*2][0].split('_')
            inset = run[4+j*2][0].split('_')
            assert pane[:2] == [f'pane{n}', str(j)] and inset[:2] == [f'inlay{n}', str(j)]
            key = pane[2], inset[2]
            assert encoded.setdefault(key, c) == c
            if i < 26*12:
                # Read actual TrueType matrices, rather than the builder's
                # repetition formula, to check the full 360-degree spacing.
                ttf = a.table
                code = a.order.index(run[3+j*2][0])
                for comp in ttf['glyf'][ttf.getGlyphName(code)].components:
                    mat = comp.getComponentInfo()[1]
                    occupied.append(round((atan2(mat[2], mat[0])/(2*pi))%1, 4))
        if occupied:
            assert len(occupied) >= 8 and len(occupied)%n == 0
            assert sorted(occupied) == [round(j/len(occupied), 4) for j in range(len(occupied))], (s, occupied)
    assert len(encoded) == 26 and set(encoded.values()) == set(ascii_letters.upper())
    print(f'  {len(cases):,} names, 26 distinct letter designs and all lengths', flush=True)


def oracle(rows):
    # An independent queue, keyed by (row,column). Keep all distances, not
    # the font's parent pointers. Recover the expected route from the far end.
    dr = {'N': (-1, 0), 'W': (0, -1), 'E': (0, 1), 'S': (1, 0)}
    walk = {(r, c): ch.upper() for r, row in enumerate(rows) for c, ch in enumerate(row) if ch != '#'}
    start, end = (next(pt for pt, ch in walk.items() if ch == k) for k in 'SE')
    q, distance = deque([start]), {start: 0}
    while q:
        r, c = q.popleft()
        for y, x in dr.values():
            v = r+y, c+x
            if v in walk and v not in distance:
                distance[v] = distance[r, c]+1
                q.append(v)
    if end not in distance:
        return {start: 'start', end: 'blocked'}, -1
    path = [end]
    while path[-1] != start:
        r, c = path[-1]
        path.append(next((r+y, c+x) for y, x in dr.values() if
                         distance.get((r+y, c+x)) == distance[r, c]-1))
    directions = {v: k for k, v in dr.items()}
    answer = {}
    for j, (r, c) in enumerate(path):
        edges = []
        for n in (j-1, j+1):
            if 0 <= n < len(path):
                y, x = path[n]
                edges.append(directions[y-r, x-c])
        label = 'begin' if j == len(path)-1 else 'found' if j == 0 else 'path'
        answer[r, c] = label+''.join(sorted(edges))
    return answer, distance[end]


def check_maze(rows, font, plan=False, hidden=False):
    w, h = len(rows[0]), len(rows)
    s = '['+'/'.join(rows)+']'
    answer, length = oracle(rows)
    items, width = font(s, ss01=plan, ss02=hidden)
    prefix = 'plan.' if plan else ''
    assert width == 1000 and len(items) == h*(w+1)+1, (s, items)
    assert items[0] == (prefix+f'frame{w}_{h}', 0, 0) and items[-1] == ('finish', 0, 0), (s, items)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            g, x, y = items[1+r*(w+1)+c]
            u, v = c-(w-1)/2, r-(h-1)/2
            pos = (500+100*u, 350-100*v) if plan else (500+52*(u-v), 350-30*(u+v))
            assert (x, y) == pos, (s, r, c, x, y, pos)
            if ch == '#':
                assert g in (prefix+'rock', prefix+'block'), (s, r, c, g)
            else:
                expected = (dict(S='start', E='exit').get(ch.upper(), 'floor') if hidden else
                            answer.get((r, c), 'floor'))
                assert g == prefix+expected, (s, r, c, expected, g, plan, hidden)
    return length


def maze(module, a, b, count):
    for bad in ('[.##/..#]', '[S]', '[E]', '[#]', '[.S./##]', '[SS..E]', '[seE]', '[..S]',
                '[S....e/..]', '[S..xE]', '[S.E/]', '[/SE]', '[se//.#]', '[S.E', 'sE]',
                '[S # E]', '[S........E]', '[S/././././././././E]', '[s][e]', '[s.] [e.]'):
        a.plain(bad)
    for _, sample in module.SAMPLES:
        for plan, hide in product((False, True), repeat=2):
            check_maze(sample[1:-1].split('/'), b, plan, hide)
    # All 9*8 endpoint arrangements times all 2^7 patterns of other cells.
    total = blocked = maximum = 0
    for start, end in permutations(range(9), 2):
        for cells in product('.#', repeat=7):
            row = iter(cells)
            text = ''.join('S' if i == start else 'E' if i == end else next(row) for i in range(9))
            length = check_maze([text[i:i+3] for i in range(0, 9, 3)], a)
            blocked += length < 0
            total += 1
    rng = Random(126)
    inputs = []
    for w, h in product(range(1, 10), repeat=2):
        if w*h > 1:
            for first, last in ('SE', 'es'):
                raw = first+'.'*(w*h-2)+last
                inputs.append([raw[i:i+w] for i in range(0, len(raw), w)])
    tunnel = ['S........', '########.', '.........', '.########', '.........',
              '########.', '.........', '.########', '........E']
    inputs.extend([tunnel, [r[::-1] for r in tunnel[::-1]]])
    for _ in range(count):
        w, h = rng.randint(2, 9), rng.randint(2, 9)
        p = rng.uniform(.06, .65)
        cell = rng.choices('.#', weights=[1-p, p], k=w*h)
        start, end = rng.sample(range(w*h), 2)
        cell[start], cell[end] = rng.choice('sS'), rng.choice('eE')
        inputs.append([''.join(cell[i:i+w]) for i in range(0, len(cell), w)])
    for i, rows in enumerate(inputs):
        length = check_maze(rows, a, i%2 == 0)
        if i%17 == 0:
            for plan, hide in product((False, True), repeat=2):
                check_maze(rows, b, plan, hide)
        maximum = max(maximum, length)
        blocked += length < 0
        total += 1
    assert maximum >= 48
    print(f'  {total:,} mazes vs BFS, including all 9,216 three-by-three boards, '
          f'{blocked:,} blocked and a longest test route of {maximum} moves', flush=True)


def check_mesh():
    """Intersect the rounded tooth silhouettes over one complete pitch."""
    from wheels import teeth
    from press import outline
    zone = outline([(-16,-120),(16,-120),(16,120),(-16,120)])
    profiles = {(n,side):outline([(round(x),round(y)) for x,y in teeth(n,side*(1-n%2))])
                for n in range(12,49) for side in (0,1)}
    count = 0
    for tick in range(16):
        sides = [{},{}]
        for (n,side),p in profiles.items():
            sign = 2*side-1
            a = sign*2*pi*tick/(16*n)
            shifted = p.transform(cos(a),sin(a),-sin(a),cos(a),sign*8*n,0)
            sides[side][n] = pathops.op(shifted,zone,pathops.PathOp.INTERSECTION)
        for n,p in sides[0].items():
            for k,q in sides[1].items():
                assert not pathops.op(p,q,pathops.PathOp.INTERSECTION), (tick,n,k)
                count += 1
    print(f'  {count:,} tooth contact checks without overlap', flush=True)


def clockwork(module, a, b, count):
    for bad in ('[12]', '[12>]', '[05>24]', '[12>49]', '[11>13]', '[4>12]', '[25>18',
                '[12.3>14]', '[14>>21]', '[18>32>48>14>26>41>12]', '12>34>25'):
        a.plain(bad)
    for font in (a,b):
        axis, = font.table['fvar'].axes
        assert (axis.axisTag,axis.minValue,axis.maxValue) == ('TURN',0,10)
        colr = font.table['COLR'].table
        static = {e.BaseGlyph for e in colr.BaseGlyphRecordArray.BaseGlyphRecord}
        records = colr.BaseGlyphList.BaseGlyphPaintRecord
        assert len(records)==37*2*2*2
        for rec in records:
            assert rec.BaseGlyph in static
            tag = font.order[font.table.getGlyphID(rec.BaseGlyph)].removeprefix('mesh.gear').removeprefix('gear')
            teeth,flags = tag.split('.')
            layers = rec.Paint
            turn = colr.LayerList.Paint[layers.FirstLayerIndex]
            assert (turn.centerX,turn.centerY) == (int(teeth)*8,398)
            index = turn.VarIndexBase
            data = colr.VarStore.VarData[index>>16].Item
            theta = data[index & 65535][0] * 180/16384
            assert abs(theta*int(teeth)-(3600 if flags[1]=='1' else -3600)) < .3
            assert data[(index&65535)+1:(index&65535)+3] == [[0],[0]]
    rng = Random(234)
    cases = list(product(range(12,49), repeat=2))
    cases.extend(([12]*6,[48]*6,[12,36,18]))
    cases.extend([rng.randint(12,48) for _ in range(rng.randint(3,6))] for _ in range(count))
    for i,gears in enumerate(cases):
        text = '['+'>'.join(map(str,gears))+']'
        speed = Fraction(gears[0],gears[-1])
        w = sum(gears)*16+96
        want = [(f'case{sum(gears)}',0,0),(f'rate{speed.numerator}_{speed.denominator}',w//2,0),('margin',0,0)]
        pos = 48
        phase = 0
        for j,n in enumerate(gears):
            if j:
                phase = (phase+1+n)%2
            want.append((f'gear{n}.{phase}{j%2}',pos,0))
            pos += 16*n
        want.append(('margin',w-48,0))
        assert a(text)==(want,w), text
        if i%11==0:
            assert b(text,ss01=True)==([('mesh.'+g if g.startswith('gear') else g,x,y) for g,x,y in want],w)
    print(f'  {len(cases):,} trains, ratios, mesh phases and both rotation directions',flush=True)
    check_mesh()


def rainfall(grid):
    """Trace the drop from every source individually, without banding or sums."""
    order = ['S','E','W','N','SE','SW','NE','NW']
    counts = {pt:0 for pt in grid}
    dest = {}
    for (x,y),z in grid.items():
        best = 0
        dest[x,y] = ('lake' if z else 'mouth', None)
        for d in order:
            dx = int('E' in d)-int('W' in d)
            dy = int('S' in d)-int('N' in d)
            point = x+dx,y+dy
            slope = (z-grid.get(point,z))/hypot(dx,dy)
            if slope>best:
                best = slope
                dest[x,y] = d,point
    for pt in grid:
        while pt is not None:
            counts[pt] += 1
            pt = dest[pt][1]
    return counts,{pt:pair[0] for pt,pair in dest.items()}


def delta(module, a, b, count):
    for bad in ('[00]', '[9/1]', '[111/00]', '[10/1a]', '[000/200/]', '[11 /34]', '[98/00',
                '[1234567890/1111111111]', '['+'/'.join(['22']*10)+']'):
        a.plain(bad)
    rng = Random(349)
    cases = [s[1:-1].split('/') for _,s in module.SAMPLES]
    cases += [[s[:2],s[2:]] for s in product('01369',repeat=4)]
    cases += [[''.join(str(max(abs(x-4),abs(y-4))) for x in range(9)) for y in range(9)]]
    for w,h in product(range(2,10),repeat=2):
        cases += [[str(k)*w]*h for k in (0,1,9)]
    for _ in range(count):
        w,h = rng.randint(2,9),rng.randint(2,9)
        cases.append([''.join(rng.choices(digits,k=w)) for _ in range(h)])
    maximum = 0
    for i,rows in enumerate(cases):
        w,h = len(rows[0]),len(rows)
        text = '['+'/'.join(''.join(row) for row in rows)+']'
        grid = {(x,y):int(c) for y,row in enumerate(rows) for x,c in enumerate(row)}
        actual,way = rainfall(grid)
        maximum = max(maximum,max(actual.values()))
        run,advance = a(text,ss02=True)
        assert advance==1000 and run[0]==(f'chart{w}_{h}',0,0)
        assert len(run)==2+2*(w+h+1)+h+4*w*h, (text, len(run))
        labels,flows,tiles = {},{},{}
        for g,u,v in run:
            x = (u-500)/90+(w-1)*.5
            y = (350-v)/90+(h-1)*.5
            if g.startswith('read'):
                labels[x,y] = int(g[4:])
            elif g.startswith('short'):
                flows[x,y] = g[5:]
            elif g.startswith('land'):
                tiles[x,y] = g[4:]
        assert labels==actual, (text,labels,actual)
        assert sum(v for pt,v in labels.items() if way[pt] in ('lake','mouth'))==w*h
        for pt,qty in actual.items():
            assert flows[pt]==f'{way[pt]}.{round(3.6*qty**.5-1.5)}', (text,pt,flows[pt],way[pt])
        for x,y in product(range(-1,w),range(-1,h)):
            corners = [(x,y),(x+1,y),(x+1,y+1),(x,y+1)]
            assert tiles[x,y]==''.join(str(module.BANDS[grid.get(pt,0)]) for pt in corners), (text,x,y)
        if i%11==0:
            height,dx = b(text,ss01=True)
            assert dx==1000
            assert [int(g[4:]) for g,_,_ in height if g.startswith('read')]==list(grid.values())
            assert a(text) == b(text)
    assert maximum==81
    print(f'  {len(cases):,} catchment maps, exact drainage, contours and all 81 units collected', flush=True)


def main():
    args = argparse.ArgumentParser()
    args.add_argument('family', nargs='*')
    args.add_argument('--random', type=int, default=3000)
    options = args.parse_args()
    tests = {'Ariadne': maze, 'Ridgeline': ridge, 'Roseglass': rose,
             'Clockwork': clockwork, 'Delta': delta}
    assert set(options.family) <= tests.keys()
    for module in FONTS:
        if options.family and module.NAME not in options.family:
            continue
        print(f'{module.NAME} (TrueType and decoded WOFF2)', flush=True)
        a, b = shared(module)
        tests[module.NAME](module, a, b, options.random)


if __name__ == '__main__':
    main()
