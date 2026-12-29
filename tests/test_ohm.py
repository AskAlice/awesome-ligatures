"""python tests/test_ohm.py: every part draws, keeps its typed width and reaches its wires; boxes read their pins; ordinary text is left alone.

Runs its parts side by side; name one (parts0..parts3, plain, boxes, fuzz0, fuzz1) to run it alone."""
import os, random, subprocess, sys
sys.path[:0] = ['src/ohm', 'src/ember', 'src']
import uharfbuzz as hb
from fontTools.ttLib import TTFont
import build_ohm as B
from circuits import CIRCUITS, DEMO

RUN = sys.argv[1] if len(sys.argv) > 1 else ''
if not RUN:
    kids = [subprocess.Popen([sys.executable, __file__, q], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', env={**os.environ, 'PYTHONUTF8': '1'}) for q in 'parts0 parts1 parts2 parts3 plain boxes fuzz0 fuzz1'.split()]
    out = [k.communicate()[0].strip() for k in kids]; print('\n'.join(out)); bad = any(k.returncode for k in kids); print('Ohm FAILED' if bad else f'Ohm OK: {len(B.KIND)} parts, {len(B.NAMES)} names, {sum(int(o.split()[-1]) for o in out):,} texts'); sys.exit(bad)

F = TTFont('dist/Ohm.ttf'); gl, order, cm = F['glyf'], F.getGlyphOrder(), F.getBestCmap(); font = hb.Font(hb.Face(hb.Blob.from_file_path('dist/Ohm.ttf'))); W, ROW, MID, RAD = B.W, B.ROW, B.MID, B.RAD
CM = {c: F.getGlyphID(g) for c, g in cm.items()}; n = 0; memo = {}
def shape(s, **k):
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(font, b, k); return [(i.codepoint, p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]
plain = lambda s: [(CM[ord(c)], W) for c in s]
def wide(s):
    global n; n += 1; r = shape(s); assert sum(a for _, a in r) == W * len(s), (s, r); return r
def leaf(g):                                            # boxes of the outlines a glyph is made of
    if g not in memo:
        q = gl[g]; memo[g] = [(c, q, r, s, t) for p in q.components for (c, a, b, d, e) in leaf(p.glyphName) for q, r, s, t in [(a + p.x, b + p.x, d + p.y, e + p.y)]] if q.isComposite() else [(g, q.xMin, q.xMax, q.yMin, q.yMax)] if q.numberOfContours else []
    return memo[g]
def ink(r):
    x, q = 0, []
    for g, a in r: q += [(c, x + p, x + s, y, z) for c, p, s, y, z in leaf(order[g])]; x += a
    return q
def ends(s):                                            # which edges of the text does a wire reach, on its own line or the ones above and below?
    T = W * len(s); q = ink(wide(s)); on = lambda y, b: b[3] <= y + 1 and b[4] >= y - 1; out = set()
    for b in q:
        for name, y in ('', MID), ('+', MID + ROW), ('-', MID - ROW):
            if on(y, b) and (name or b[4] - b[3] < 2400) and abs(b[1] + RAD) < 3: out.add('L' + name)
            if on(y, b) and (name or b[4] - b[3] < 2400) and abs(b[2] - T - RAD) < 3: out.add('R' + name)
        for name, y in ('U', 1200), ('U+', 3600):
            if abs(b[4] - MID - y - RAD) < 3 and b[2] - b[1] < 4000: out.add(name)
            if abs(b[3] - MID + y + RAD) < 3 and b[2] - b[1] < 4000: out.add(name.replace('U', 'D'))
    return out
swap = lambda e, a, b: {{a: b, b: a}.get(x[0], x[0]) + x[1:] for x in e}
def want(k, stand):
    kind = B.KIND[k]
    if kind == 'two': return ({'U', 'D'} | ({'L'} if k in B.TAP else set())) if stand else {'L', 'R'} | ({'D'} if k in B.TAP else set())
    if kind == 'one': return {'U' if B.ONE[k][0] < 0 else 'D'} if stand else set()
    if kind == 'side': return {'U', 'D'} | (set() if k in B.NOBASE else {'L'})
    if kind == 'gate' or k in ('op', 'schmitt'): return {'L+', 'L-', 'R'}
    return {'oprail': {'L+', 'L-', 'R', 'U+', 'D+'}, 'ota': {'L+', 'L-', 'R', 'D'}, 'fda': {'L+', 'L-', 'R+', 'R-'}, 'spdt': {'L', 'R+', 'R-'}, 'bridge': {'L', 'R', 'U+', 'D+'}, 'ic': {'L', 'R'}, 'xfmrct': {'L+', 'L-', 'R+', 'R-', 'R'}}.get(k, {'L+', 'L-', 'R+', 'R-'})
R = random.Random(RUN); drawn = {}
for nm, k in list(B.NAMES.items())[int(RUN[-1])::4] if RUN[:5] == 'parts' else []:
    for stand in (0, 1) if B.stands(k) else (0,):
        for suf, (fx, fy) in B.SUFFIX.items() if B.KIND[k] not in ('one', 'ic') else [('', (0, 0))]:
            e = want(k, stand); a, z = '{}' if stand else '[]'
            if fx: e = swap(e, 'L', 'R')
            if fy and k != 'ota': e = swap(e, 'U', 'D')
            for i in range(B.KMAX + 1):
                if i and len(nm + suf) + 3 + i > B.WIDEST: continue
                v = ''.join(R.choice(B.VALUE) for _ in range(i)); s = nm.upper() if i % 2 else nm; t = f'{a}{s}{suf}{" " + v if v else ""}{z}'; r = shape(t)
                assert len(r) == (2 + i if v else 1), t; got = ends(t); assert e <= got and not {x for x in got - e if len(x) == 1 and x in 'LR'}, (t, e, got)
            drawn.setdefault(k, set()).add(shape(a + nm + suf + z)[0][0])
if RUN == 'plain':
    drawn = {k: shape('[' + nm + ']')[0][0] for nm, k in B.NAMES.items()}; assert len(set(drawn.values())) == len(B.KIND)
    for a, b, same in (('{d<}', '{d}', 1), ('{d^}', '{d}', 0), ('[d<]', '[d]', 0), ('[xtal<]', '[xtal^]', 1), ('[op^]', '[op<]', 0), ('{led<}', '{led}', 0)): assert (gl[order[shape(a)[0][0]]] == gl[order[shape(b)[0][0]]]) == bool(same), (a, b)
    for t in [g for g, k in B.NAMES.items() if B.KIND[k] == 'side' and k not in B.NOBASE]:          # a wire on the right only turns the transistor round
        for v in ('', ' Q1', ' BC547'): m = len(f'[{t}{v}]'); g = lambda s: wide(s); assert g(f'[{t}{v}]--')[0] != g(f'[{t}{v}]')[0] == g(f'--[{t}{v}]--')[2] == g(f'--[{t}{v}]')[2], t
    for nm in [g for g, k in B.NAMES.items() if B.KIND[k] == 'one']:                                # wires only on the sides that have one
        for v in ('', ' 5V'):
            t = f'[{nm}{v}]'; T = W * len(t)
            for a, z in (('--', ''), ('', '--'), ('--', '--')):
                o = W * len(a); w = [b for b in ink(wide(a + t + z)) if b[1] < o + T - 300 and b[2] > o + 300 and b[4] < 700 and b[3] > 500]; assert (min([b[1] for b in w] or [9e9]) <= o - RAD + 1) == bool(a) and (max([b[2] for b in w] or [0]) >= o + T + RAD - 1) == bool(z), a + t + z

    PLAIN = ['a-b', '10-20', 'x + y', "it's. ok", 'to do', '[foo]', '[r', '[r 12', '{gnd', '[r 12345678901]', '[r  1]', '{npn}', '{and}', '{reg}', '[R 1}', 'a.b', "o'clock", '5 * 3', '[Res]', '[gnd<]', '[r>]', 'Hello! Stop!', 'wow!!', '!!', '! !!', '!a && !b', 'a != b && c != d', "'!': '!'", '5! = 120', 'Route 66!', 'v2!A  B!', '3.3!A  B!', '1234!A  B!', 'VCC!5V', "'=='", "'==='", '.==.', 'a.====.', 'f(".====.")', "'====.", '.====', '=====', 'a == b', '==== x ====', "print('====')", '!GND    VCC', '1!GND    VCC', 'x[i]', 'arr[v]', 'a_[d]', 'f(x[c], 1)', '$r[1]', 'data[l] = 0', "'!'", 'Hi.!x  !']
    for s in PLAIN: assert shape(s) == plain(s), (s, [order[g] for g, _ in shape(s)]); n += 1

    DRAWN = ['IN o--[r 1k]--.-o', '+-o', 'o-o', '.-o', 'o-+-o', '-|-', '--|--', '.=NE555=.', '.+====+.', '.=8+====.', '.====8+.', '.8+====.', '.=====..=====.', '{r}.=====.', '[r].=====.', '.=====.[r]', '.===.NET===.', '!A  B!.', '.!A  B!', '+!A  B!+', '*!A  B!*', '--.!A  B!.--', "--'!A  B!'--", '[npn Q1][r 1k]', '{pot< 10k}[npn Q1]--']
    for s in DRAWN: got = {g for g, _ in wide(s)}; assert not got & {CM[ord(c)] for c in "[]{}|+.'!=~-"}, (s, [order[g] for g in got])
    turned = lambda s, i=0: shape(s)[i][0]; assert turned('[npn Q1][r 1k]') == turned('[npn Q1]--') != turned('[npn Q1]') and turned('{pot< 10k}[npn Q1]--', 5) == turned('[npn Q1]')
    assert shape('[ic ATMEGA32u4]') != shape('[ic ATMEGA32µ4]') and shape('[c 4u7]') == shape('[c 4µ7]') and CM[0x3BC] == CM[0xB5]
    assert shape('[r 100u]')[1:-1] == shape('[r 100µ]')[1:-1] and shape('[r 1k]', ss01=True) != shape('[r 1k]') and shape('[c]', ss01=True) == shape('[c]')
if RUN == 'boxes':
    # ---- boxes: names hug their wall whatever their length, numbers and wires sit outside, nothing typed is left over
    raw = lambda s, r, chars: [c for c in chars if CM[ord(c)] in {g for g, _ in r}]
    INNER = [c for c in B.INSIDE if c not in '~<>= ']; bare = {'nm.' + cm[ord(c)] for c in B.INSIDE}; ids = {}
    def names_in(r): return [(b[1], b[2]) for b in ink(r) if b[4] - b[3] < 1100 and MID - 700 < b[3] and b[2] - b[1] < 700]
    row = lambda a, b, w, l='', r='': f'{l}!{a}{" " * (w - len(a) - len(b))}{b}!{r}'
    word = lambda m: ''.join(R.choice(INNER) for _ in range(m))
    def comps(r):                                           # small letters with their place on the line
        x, q = 0, []
        for g, a in r:
            g = gl[order[g]]; q += [(p.glyphName, x + p.x) for p in g.components] if g.isComposite() else []; x += a
        return q
    small = {}
    for c in B.INSIDE: g = gl[order[shape('!' + c + '  !')[1][0]]]; small[g.components[0].glyphName] = c
    def read(r): return [(small[g], x) for g, x in comps(r) if g in small]
    for _ in range(4000):
        a, b = word(R.randint(0, 14)), word(R.randint(0, 14)); w = len(a) + len(b) + R.randint(1, 12); l = R.choice(['', '--', '--1', '-10', '---o', '--3o', '-A12', '[r 1k]7', 'IN o1']); z = R.choice(['', '--', '8--', '12-', 'o---', 'o3--', 'A1--', '8[led]', '6o OUT'])
        s = row(a, b, w, l, z); r = wide(s); assert not raw(s, r, '!'), s; o = W * len(l) + 600; q = [x for x in read(r)]
        assert ''.join(c for c, _ in q) == a + b, (s, q); assert all(abs(x - (o + 200 + 600 * i)) < 2 for i, (_, x) in enumerate(q[:len(a)])), s
        end = o + W * (w + 1) - 200; assert all(abs(x - (end - 600 * (len(b) - i))) < 2 for i, (_, x) in enumerate(q[len(a):])), s
    for s, c in (('--1!SHUTDOWN!', 'L'), ('!SHUTDOWN!8--', 'R'), ('!SHUTDOWN!', 'M'), ('--1!SHUTDOWN!8--', 'M')):
        o = W * s.index('!') + 600; T = 9 * W; x = read(wide(s))[0][1] - o; assert abs(x - {'L': 200, 'R': T - 200 - 4800, 'M': (T - 4800) / 2}[c]) < 2, (s, x)
    for s in ('!  VCC   RST  !', '! LM358 !'):              # middle words stay centred on what was typed
        for m in s.strip('! ').split(): q = read(wide(s)); i = s.index(m); x = [x for c, x in q]; j = len(s[:i].replace(' ', '').replace('!', '')); assert abs((x[j] + x[j + len(m) - 1] + 600) / 2 - W * (i + len(m) / 2)) < 2, s
    over = lambda s: [(b[1], b[2]) for b in ink(wide(s)) if b[3] > MID + 400 and b[4] - b[3] < 130]
    for s, w in (('--1!ABCDEFGHI~JK     !', 2), ('--1!~ABCDEFGHIJKLMNOP  !', 16), ('!~A_B  !', 3), ('!  ~A_B!', 3), ('!~RST/VPP!', 3), ('--1!~RST/VPP!', 3), ('--1!~RST  !', 3), ('!  ~RST!8--', 3), ('!R/~W   !', 1), ('!   R/~W!', 1), ('!~RST/VPP  !', 3), ('!  ~RST/VPP!', 3), ('!  ~CS  !', 2), ('--1!~RESET!8--', 5)): assert [round((b - a + 16) / 600) for a, b in over(s)] == [w], (s, over(s))
    assert not over('--1!~     +!3--') and not over('!A~  B!')
    for m in (17, 20, 24, 26):                              # long names stay in one piece on either side
        nm = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:m]
        for s in (f'--1!{nm}   !', f'!   {nm}!8--', f'!AB   {nm}!8--'): x = read(wide(s))[-m:]; assert ''.join(c for c, _ in x) == nm and all(abs(b[1] - a[1] - 600) < 2 for a, b in zip(x, x[1:])), (s, x)
    wedges = lambda s: sum(order[g] in EDGE for g, _ in wide(s)); EDGE = {order[shape('!>CLK  !')[1][0]], order[shape('!  CLK<!')[6][0]]}
    for s in ('!CLK<!', '--1!CLK<!', '!CLK<!8--', '!>CLK!', '!  CLK<!8--'): assert wedges(s) == 1, s
    TITLE = [c for c in B.INSIDE if c not in "=!'."]
    for _ in range(1500):
        c = R.choice(".'"); t = ''.join(R.choice(TITLE) for _ in range(R.randint(0, 9))); s = c + '=' * R.randint(2, 5) + t + '=' * R.randint(2, 5) + c
        if len(s) < 6: continue
        r = wide(R.choice(['', '  ', '| ']) + s); assert len(r) >= len(s); q = ink(r); T = W * len(s); assert min(b[1] for b in q if b[3] > 500 and b[4] < 700) >= 0 and not raw(s, r, '=')
    full = ".==8+====AMP====4+==.\n!   VCC     GND     !"; assert sum(1 for b in ink(wide('.==8+====AMP====4+==.')) if abs(b[4] - MID - 1200 - RAD) < 3) == 2 and sum(1 for b in ink(wide("'===+==C++===+='")) if abs(b[3] - MID + 1200 + RAD) < 3) == 2
    for c in list(CIRCUITS.values()) + [full]:              # half-typed boxes: widths hold, and no wall before its partner is there
        for l in c.split('\n'):
            for i in range(1, len(l) + 1): r = wide(l[:i]); assert '!' not in l or l[:i].count('!') != 1 or raw(l, r, '!'), l[:i]
    for s in [l for c in CIRCUITS.values() for l in c.split('\n') if l] + DEMO: got = {g for g, _ in wide(s.replace('IN+ ', 'IN  ').replace('IN-', 'IN '))}; assert not got & {CM[ord(c)] for c in "[]{}|+.'!=~"}, (s, [order[g] for g in got])
TOK = ["-", "--", "[r]", "[r 1k]", "[gnd]", "{c 1u}", "{led}", "[npn Q1]", "[npn<]", "[op^ U1]", "{pot<}", "[and]", ".", "'", "+", "|", "*", "o", " ", "A", "[", "]", "{", "}", "r", "1u", "[vcc 5V]", "!", "!", "==", "=", "~", "<", ">", "8", ".==", "==.", "'==", "NAME"]
if RUN[:4] == 'fuzz':
    for _ in range(20000): wide(''.join(R.choice(TOK) for _ in range(R.randint(1, 12))))
print(RUN, 'OK', n)
