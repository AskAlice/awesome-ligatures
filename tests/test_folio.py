"""Run the shipped fonts through stock HarfBuzz. No renderer or browser code.

    python tests/test_folio.py
    python tests/test_folio.py Ariadne --random 10000
"""
import argparse
from collections import deque
from io import BytesIO
from itertools import permutations, product
from math import atan2, pi
from pathlib import Path
from random import Random
from string import ascii_letters, digits
import sys

from fontTools.ttLib import TTFont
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
        assert ttf['COLR'].version == 0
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
        assert width == (len(s)-1)*264+6 and run[0] == ('sky'+str(len(s)), 0, 0), text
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


def main():
    args = argparse.ArgumentParser()
    args.add_argument('family', nargs='*')
    args.add_argument('--random', type=int, default=3000)
    options = args.parse_args()
    tests = {'Ariadne': maze, 'Ridgeline': ridge, 'Roseglass': rose}
    assert set(options.family) <= tests.keys()
    for module in FONTS:
        if options.family and module.NAME not in options.family:
            continue
        print(f'{module.NAME} (TrueType and decoded WOFF2)', flush=True)
        a, b = shared(module)
        tests[module.NAME](module, a, b, options.random)


if __name__ == '__main__':
    main()
