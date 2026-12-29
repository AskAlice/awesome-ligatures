"""python tests/test_ohm_skill.py: the skill's checker agrees with the font about every lead, passes the examples and notices broken ones."""
import json, random, re, sys
from pathlib import Path
sys.path[:0] = ['src/ohm', 'src/ember', 'src', 'plugins/ohm/skills/ohm/scripts']
import uharfbuzz as hb
from fontTools.ttLib import TTFont
import ohm, package
from circuits import CIRCUITS, DEMO

A = package.A
for a, b in (('dist/Ohm.ttf', A / 'Ohm.ttf'), ('dist/Ohm.woff2', A / 'Ohm.woff2'), ('dist/OHM-LICENSE.txt', A / 'OFL.txt')): assert Path(a).read_bytes().replace(b'\r\n', b'\n') == b.read_bytes().replace(b'\r\n', b'\n'), f'{b} is old: run python src/ohm/package.py'
assert json.loads((A / 'parts.json').read_text(encoding='utf-8')) == json.loads(json.dumps(package.data())), 'parts.json is old'
F = TTFont('dist/Ohm.ttf'); gl, order = F['glyf'], F.getGlyphOrder(); font = hb.Font(hb.Face(hb.Blob.from_file_path('dist/Ohm.ttf'))); W, ROW, MID, RAD = 1200, 2400, 600, 62; n = 0
def leaf(g):
    q = gl[g]; return [(a + p.x, b + p.x, d + p.y, e + p.y) for p in q.components for a, b, d, e in leaf(p.glyphName)] if q.isComposite() else [(q.xMin, q.xMax, q.yMin, q.yMax)] if q.numberOfContours else []
def ink(s):
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(font, b, {}); x, q = 0, []
    for i, p in zip(b.glyph_infos, b.glyph_positions): q += [(a + x, c + x, d, e) for a, c, d, e in leaf(order[i.codepoint])]; x += p.x_advance
    return q
def reached(q, pt, r=5):                                # does ink end at this point? The part is on row 5, column 0
    if pt[0] == 'h': y, x = MID + (r - pt[1]) * ROW, pt[2] * W; return any(d <= y + 1 and e >= y - 1 and (abs(a + RAD - x) < 3 or abs(b - RAD - x) < 3) for a, b, d, e in q)
    y, x = MID + ROW / 2 + (r - pt[1]) * ROW, (pt[2] + .5) * W; return any(a <= x + 1 and b >= x - 1 and (abs(e - RAD - y) < 3 or abs(d + RAD - y) < 3) for a, b, d, e in q)
for name, k in ohm.NAMES.items():
    p = ohm.PARTS[k]
    if p['kind'] == 'one': continue
    for stand in (0, 1) if p['stands'] else (0,):
        for suf in ('', '<', '^', '<^') if p['kind'] != 'ic' else ('',):
            for v in ('', ' 1k'):
                t = '[{'[stand] + name + suf + v + ']}'[stand]; q = ink(t); n += 1
                for w, (pin, pt) in ohm.ports(k, 5, 0, len(t), len(name), '<' in suf, '^' in suf, stand).items(): assert reached(q, pt), (t, w, pin, pt)
clean = [*CIRCUITS.values(), *DEMO]; guide = Path('src/ohm/README.md').read_text(encoding='utf-8'); skill = (A.parent / 'SKILL.md').read_text(encoding='utf-8')
clean += [q for q in re.findall(r'```\n(.*?)\n```', skill, re.S)]; assert len(clean) > 14
for c in clean: d = ohm.Drawing(c); n += 1; assert not d.problems and d.nets or '--1!GND' in c and not d.problems, (c, d.problems)
R = random.Random(1); missed = []
for c in CIRCUITS.values():                             # push one line a column to the right: the wires up and down no longer meet
    L = c.split('\n')
    for i in range(1, len(L)): n += 1; q = L[:i] + [' ' + L[i]] + L[i + 1:]; ohm.Drawing('\n'.join(q)).problems or missed.append('\n'.join(q))
assert not missed, missed[0]
for t in ('[foo]', '[r 12345678901]', '[r 1 k]', '[r 100Ω]', '[Npn]', '{reg}', '[gnd<]', '[r 1k', '[r]--', '\t[r]--[gnd]', '[r]--[gnd]\n    |', '[op U1]--[gnd]', 'IN o--\n      [op U1]--o OUT\n      [gnd]', 'IN o--\n      [op U1]--o OUT\n      .\n      {gnd}', 'IN o[r]--[gnd]', 'IN[c 1u]--[gnd]', '[vcc]--oOUT',
          " .===.\n1!A B!2--[gnd]\n '==='", " .====+8.\n1!A    B!2--[gnd]\n '======'", ".====X====.)\n!A        !\n'========='", '      {vcc}\n!A  B!|--[r]--o X\n      {gnd}', 'A o-- o--o X  --o B\n     [xfmr T1]\nC o--         --o D', '--1!A  B!1--', ' .==10kΩ==.\n1!A       B!2\n  \'=======\''): n += 1; assert ohm.Drawing(t).problems, t
for t in ('x[i] = arr[v] + 1', "it's a note. Really", 'Hello! Stop!', 'a - b'): n += 1; assert not ohm.Drawing(t).problems, (t, ohm.Drawing(t).problems)
def nets(t): d = ohm.Drawing(t); assert not d.problems, (t, d.problems); return [(g['names'], [f'{a}.{b}' for a, b in g['pins']]) for g in d.nets]
for t, w in (("      .===U1===.\nCLK o4!CK     Q!5o OUT\n      '========'", [(['CLK'], ['U1.4(CK)']), (['OUT'], ['U1.5(Q)'])]), ('[vcc]--1!A   B!8o--[gnd]', [(['vcc'], ['A B.1(A)']), (['gnd'], ['A B.8(B)'])]), ('[vcc]--o OUT IN o--[gnd]', [(['vcc', 'OUT'], []), (['gnd', 'IN'], [])]),
             ('[vcc ISO]--[r 1k]--[gnd ISO]', [(['ISO'], ['r 1k.1']), (['gnd ISO'], ['r 1k.2'])]), ('[ant]--[r 1k]--[ant]', [(['ant'], ['r 1k.1']), (['ant'], ['r 1k.2'])]), ('       .--o X\n  o----|-----o\no--[bridge]--o\n       |\n       \'--o Y', [(['X'], ['bridge.~1']), (['Y'], ['bridge.~2'])]),
             (".====8+.\n!A     !\n'======'", [])): n += 1; g = nets(t); assert sorted(map(str, g)) == sorted(map(str, w)), (t, g)
assert ohm.chip('U1', 'VCC 3,A,B', 'C').count('3') == 1 and ohm.chip('10kΩ', 'Ünï,µA', '±') .isascii() is False and 'Uni' in ohm.chip('X', 'Ünï', 'B') and ohm.chip('X', 'A,,', 'B') == ohm.chip('X', 'A', 'B')
WORD = lambda: ''.join(R.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-/~_') for _ in range(R.randint(1, 9)))
for _ in range(400):                                    # chips typed by the script read back with the same pins
    a, b = [[R.choice([WORD(), WORD(), '-', '']) for _ in range(R.randint(1, 8))] for _ in 'ab']
    if not any(a + b): continue
    c = ohm.chip(R.choice(['NE555', '555+', 'MY AMP', '.NET', 'X']), ','.join(a), ','.join(b)); d = ohm.Drawing(c); n += 1; got = [p for q in d.parts for p, _, _ in q['pins']]
    assert not d.problems and len([q for q in d.parts if q.get('box')]) == 1, (c, d.problems); assert len(got) == sum(map(bool, a + b)) and all(any(f'({x})' in g for g in got) for x in a + b if x not in '-'), (c, got)
print(f'Ohm skill OK: {n:,} drawings')
