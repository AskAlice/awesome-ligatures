#!/usr/bin/env python3
"""Check, list and render circuits typed for the Ohm font. Needs only Python 3.8+.

  ohm.py check  circuit.txt            problems with line and column, then every connection (--json for a machine)
  ohm.py render circuit.txt out.html   a page that carries the font with it; .svg needs: pip install uharfbuzz fonttools
                                       .png needs Chrome, Chromium or Edge
  ohm.py chip "NAME" "IN+,IN-,~MUTE,GND" "VCC,OUT,VREF,GAIN"    types a box: left pins, right pins, both top to bottom
  ohm.py parts [word]                  part names, their pins and how to type them

Use - for standard input. check exits with 1 if anything is wrong.
"""
import argparse, base64, difflib, html, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
DATA = json.loads((ASSETS / 'parts.json').read_text(encoding='utf-8'))
PARTS, NAMES = DATA['parts'], {n: k for k, p in DATA['parts'].items() for n in p['names']}
VALUE, LONGEST, WIDEST = set(DATA['value']), DATA['longest'], DATA['widest']
TOKEN = re.compile(r'([\[{])([A-Za-z][A-Za-z0-9]*)(<\^|\^<|<|\^)?(?: ([^\s\[\]{}]*))?([\]}])')
FLIPX, FLIPY = {'L': 'R', 'R': 'L'}, {'U': 'D', 'D': 'U', '+': '-', '-': '+'}


def ports(key, row, start, end, short, fx=0, fy=0, stand=0):
    """{lead: (pin name, point)}. A point is ('h', row, boundary left of column) or ('v', boundary above row, column)."""
    p = PARTS[key]; kind = p['kind']; out = {}
    lead = start if stand else start + (short + 2) // 2
    for at, pin in p['pins'].items():
        if not at: continue
        if stand: at = {'L': 'U', 'R': 'D', 'U': 'R', 'D': 'L'}[at]
        if fx: at = FLIPX.get(at[0], at[0]) + at[1:]
        if fy and kind != 'gate' and not key.startswith('xfmr'):
            if at[0] in 'LR': at = at[0] + FLIPY.get(at[1:], '')
            elif key != 'ota': at = FLIPY[at[0]] + at[1:]
        side, far = at[0], at[1:]
        if side in 'LR': pt = ('h', row + {'+': -1, '-': 1, '': 0}[far], start if side == 'L' else end)
        else: pt = ('v', (row - (1 if far else 0)) if side == 'U' else row + (2 if far else 1), lead + ((-1 if fx else 1) if key == 'ota' else 0))
        out[at] = (pin, pt)
    return out


def outside(q, flip):
    """May this "!" be a wall? q: the text beyond it, nearest first. These are the font's own rules."""
    near = set(' -]}+*|') if not flip else set(' -[{+*|'); far = near | set(".'o"); at = lambda i: q[i] if i < len(q) else None; dg = lambda x: x is not None and x in '0123456789'; wordy = lambda x: x is not None and x.isalnum()
    caps = lambda x: x is not None and x in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    for b in (0, 1):
        if b and at(0) != 'o': break
        for k in (1, 2):
            if flip: ok = caps(at(b)) and all(dg(at(b + 1 + i)) for i in range(k)) and at(b + 1 + k) == '-'
            else: ok = all(dg(at(b + i)) for i in range(k)) and caps(at(b + k)) and at(b + k + 1) == '-'
            if ok: return True
        for k in (1, 2, 3):
            if all(dg(at(b + i)) for i in range(k)) and at(b + k) in ('.', "'") and wordy(at(b + k + 1)): return False
        for k in range(4):
            if not all(dg(at(b + i)) for i in range(k)): break
            x = at(b + k)
            if x is None: continue
            if x in (far if b or k else near) or (k < 3 and dg(x)) or (not (b or k) and x in "o.'"): continue
            return False
    if at(0) == '.' and (wordy(at(1)) or at(1) == '.'): return False
    if at(0) == "'": return at(1) == '-'
    return True


def corners(l):
    """[(start, end)] of the edges on a line, by the font's own rules."""
    kind = {}
    for i, c in enumerate(l):
        if c not in ".'": continue
        L = l[i - 1] if i else None; back = l[:i]; ahead = l[i + 1:]; badl = L is not None and L not in ' -|]}'; badr = ahead[:1] and ahead[0] not in ' -|[{'
        m = re.match(r'={1,3}' + re.escape(c) + r'(.?)', ahead)
        if m and m[1].isalnum():
            if badl: continue
            kind[i] = 'l'; continue
        if m: continue
        if re.match(r'(\d{0,3}\+)?=', ahead):
            if back[-2:] == '=' + c: kind[i] = 'l'; continue
            if badl: continue
            kind[i] = 'l'; continue
        if re.search(r'=(\d{0,3}\+)?$', back):
            if re.match(re.escape(c) + '=', ahead): kind[i] = 'r'; continue
            if badr: continue
            kind[i] = 'r'
    out = []; ks = sorted(kind); i = 0
    while i + 1 < len(ks):
        a, b = ks[i], ks[i + 1]
        if kind[a] == 'l' and kind[b] == 'r' and l[a] == l[b]: out.append((a, b)); i += 2
        else: i += 1
    return out


class Drawing:
    def __init__(self, text):
        self.lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n'); self.problems, self.notes = [], []
        for r, l in enumerate(self.lines):
            if '\t' in l: self.bad(r, l.index('\t'), 'a tab: columns will not line up. Use spaces'); self.lines[r] = l.expandtabs(8)
            for c, ch in enumerate(self.lines[r]):
                if unicodedata.combining(ch) or unicodedata.east_asian_width(ch) in 'WF': self.bad(r, c, f'{ch!r} is not one column wide'); break
        self.width = max([len(l) for l in self.lines] + [1]); self.grid = [list(l.ljust(self.width)) for l in self.lines]
        self.used = [[None] * self.width for _ in self.lines]       # what owns a cell
        self.at = {}                                                 # point -> [node]
        self.up, self.labels, self.parts, self.stubs, self.through = [], {}, [], set(), set()
        self.boxes(); self.boxn = set(range(len(self.up))); self.tokens(); self.wires(); self.joints(); self.words(); self.review()

    def bad(self, r, c, s): self.problems.append((r + 1, c + 1, s))
    def get(self, r, c): return self.grid[r][c] if 0 <= r < len(self.grid) and 0 <= c < self.width else ' '
    def node(self, what, r, c, pts=()):
        self.up.append(len(self.up)); n = len(self.up) - 1; self.labels[n] = (what, r, c)
        for p in pts: self.at.setdefault(p, []).append(n)
        return n
    def find(self, n):
        while self.up[n] != n: self.up[n] = self.up[self.up[n]]; n = self.up[n]
        return n
    def part(self, name, r, c, pins, optional=False):
        """pins: [(pin name, point)]"""
        q = dict(name=name, row=r, col=c, pins=[], optional=optional)
        for pin, pt in pins: q['pins'].append((pin, self.node(('pin', name, pin), r, c, [pt] if pt else []), pt))
        self.parts.append(q); return q

    # ---- chips
    def boxes(self):
        left = re.compile(r"(?:^|(?<=[ \-\]}+*|.']))([A-Z]\d{1,2}|\d{0,3})(o?)$"); right = re.compile(r"^(o?)([A-Z]\d{1,2}|\d{0,3})(?=$|[ \-\[{+*|.'])"); rows = {}
        for r, l in enumerate(self.lines):
            bang = [i for i, ch in enumerate(l) if ch == '!']; i = 0
            lone = lambda x: l[x - 1:x] != '!' and l[x + 1:x + 2] != '!'
            while i + 1 < len(bang):
                a, b = bang[i], bang[i + 1]
                if lone(a) and lone(b) and outside(l[:a][::-1], 0) and outside(l[b + 1:], 1):
                    m = re.search(r'([A-Z]\d{1,2}|\d{0,3})(o?)$', l[:a]); n = re.match(r'(o?)([A-Z]\d{1,2}(?=-)|\d{0,3})', l[b + 1:])
                    rows.setdefault(r, []).append((a, b, m, n)); i += 2
                else: i += 1
        edges = {}
        for r, l in enumerate(self.lines):
            for a, b in corners(l): edges.setdefault(r, []).append((a, b, l[a], l[a + 1:b]))
        for r, l in enumerate(self.lines):                             # looks like an edge, but the font leaves it as text
            for m in re.finditer(r"([.'])[\d+]*==.*=[\d+]*\1", l):
                if not any(a <= m.end() - 1 and b >= m.start() for a, b, _, _ in edges.get(r, [])) and any('!' in self.lines[q] for q in (r - 1, r + 1) if 0 <= q < len(self.lines)): self.bad(r, m.start(), 'this edge is not drawn: it needs a name or at least four "=", a space or a wire beside each corner, and pin numbers left of their "+"')
        done = set()
        for r in sorted(edges):
            for a, b, c, body in edges[r]:
                if c != '.': continue
                k, box = r + 1, dict(name=re.sub(r'\d*\+\d*(?==|$)|=', ' ', body).strip(), top=r, a=a, b=b, rows=[], pins=[]); self.edge(box, r, a, body, 1)
                while k in rows and (hit := next((w for w in rows[k] if w[0] <= b and w[1] >= a), None)):
                    if (hit[0], hit[1]) != (a, b): self.bad(k, hit[0] if hit[0] != a else hit[1], f'this wall does not stand under the corner of the box: the walls are in columns {hit[0] + 1} and {hit[1] + 1}, the corners in {a + 1} and {b + 1}')
                    box['rows'].append((k, hit)); done.add((k, hit[0])); k += 1
                foot = next((e for e in edges.get(k, []) if e[2] == "'" and e[0] <= b and e[1] >= a), None)
                if not foot: self.bad(min(k, len(self.lines) - 1), a, 'this line is not drawn as a row of the box. It needs one "!" in column %d and one in %d; outside them only a pin number of at most 3 digits, then a wire or a space' % (a + 1, b + 1) if self.get(k, a) == '!' or self.get(k, b) == '!' else "the box has no bottom edge here, such as '====='")
                else:
                    if (foot[0], foot[1]) != (a, b): self.bad(k, foot[0], f'the bottom edge runs from column {foot[0] + 1} to {foot[1] + 1}, the top edge from {a + 1} to {b + 1}')
                    self.edge(box, k, foot[0], foot[3], 0)
                self.finish(box)
        for r in edges:
            for a, b, c, body in edges[r]:
                if self.used[r][a] is None: self.bad(r, a, 'a bottom edge without a box above it')
        for r in rows:                                                # a box of one line, or lines with walls but no edges
            for w in rows[r]:
                if (r, w[0]) not in done: self.finish(dict(name=re.sub(r'\s+', ' ', self.lines[r][w[0] + 1:w[1]]).strip(), top=r, a=w[0], b=w[1], rows=[(r, w)], pins=[]))

    def edge(self, box, r, a, body, top):
        for i in range(a, a + len(body) + 2): self.used[r][i] = 'box'
        for m in re.finditer(r'(\d{0,3})\+(\d{0,3})(?==|$)', body):
            if m.start() and body[m.start() - 1] != '=': continue      # a plus inside the title
            c = a + 1 + m.start() + len(m[1]); near = self.get(r + (1 if top else -1), c); word = ''
            if near.strip():
                l = self.lines[r + (1 if top else -1)]; s = c
                while s > 0 and l[s - 1] not in ' !': s -= 1
                word = re.match(r'[^ !]*', l[s:])[0]
            box['pins'].append((self.pinname(m[1] or m[2], word) or f'{"top" if top else "bottom"} column {c + 1}', ('v', r if top else r + 1, c)))

    @staticmethod
    def pinname(num, name): return f'{num}({name})' if num and name else num or name
    def finish(self, box):
        for r, (a, b, lm, rm) in box['rows']:
            text = self.lines[r][a + 1:b]; words = text.split(); first = words[0].lstrip('>') if words and text[:1] != ' ' else ''; last = words[-1] if words and text[-1:] != ' ' else ''
            if last.endswith('<') and len(last) > 1: last = last[:-1]
            for i in range(a, b + 1): self.used[r][i] = 'box'
            ln, rn = lm[1] + lm[2], rm[1] + rm[2]; x, y = a - len(ln), b + 1 + len(rn)
            for i in [*range(x, a), *range(b + 1, y)]: self.used[r][i] = 'box'
            lp, rp = bool(ln) or self.get(r, a - 1) in "-]}+*.'", bool(rn) or self.get(r, b + 1) in "-[{+*.'"
            if len(words) == 1 and first and last:                     # one word that touches both walls names the pin that is there
                if lp and not rp: last = ''
                elif rp and not lp: first = ''
            if '=' * 3 in text: first = last = ''
            if lp: box['pins'].append((self.pinname(lm[1], first) or f'left row {r - box["top"]}', ('h', r, x)))
            if rp: box['pins'].append((self.pinname(rm[2], last) or f'right row {r - box["top"]}', ('h', r, y)))
            for side, name in (('left', first), ('right', last)):
                if len(name) > DATA['pin']: self.bad(r, a, f'the {side} pin name is longer than {DATA["pin"]} characters')
        for r, a, b in {(box['top'], box['a'], box['b']), *((r, w[0], w[1]) for r, w in box['rows'])}:
            odd = sorted(set(self.lines[r][a + 1:b]) - set(DATA['inside']) - {' ', '!'} | set(self.lines[r][a + 1:b]) & set('Ω'))
            if odd: self.bad(r, next(i for i in range(a, b) if self.lines[r][i] in odd), 'these characters cannot be in a chip: ' + ' '.join(odd))
        nums = [m[0] for p, _ in box['pins'] for m in [re.match(r'[A-Z]?\d+(?=\(|$)', p)] if m]
        for x in sorted({x for x in nums if nums.count(x) > 1}): self.bad(box['top'], box['a'], f'pin number {x} is used twice in this chip')
        q = self.part(box['name'] or 'box', box['top'], box['a'], box['pins']); q['box'] = True

    # ---- parts
    def tokens(self):
        for r, l in enumerate(self.lines):
            spans, c = [], 0
            while (m := TOKEN.search(l, c)):
                if any(self.used[r][i] for i in range(m.start(), m.end())): c = m.start() + 1; continue
                a, z = m.start(), m.end(); o, nm, suf, val, cl = m.groups(); suf = suf or ''; c = z; key = NAMES.get(nm.lower()) if nm in (nm.lower(), nm.upper()) else None; stand = o == '{'
                code = len(nm) == 1 and not suf and val is None and a and (l[a - 1].isalnum() or l[a - 1] in '_$"')
                if code:
                    if l[a - 1] == 'o' and (a < 2 or not l[a - 2].isalnum()): self.bad(r, a - 1, f'put a "-" between the "o" and {m[0]}: written together they stay text')
                    continue
                if (o + cl) not in ('[]', '{}'): self.bad(r, a, f'{m[0]} opens with {o} and closes with {cl}'); continue
                if not key:
                    near = difflib.get_close_matches(nm.lower(), NAMES, 3, .5); self.bad(r, a, f'no part is called "{nm}"' + (f'. Close: {", ".join(near)}' if near else '') + (' (all small or all capital letters)' if nm.lower() in NAMES else '')); self.block(r, a, z); continue
                p = PARTS[key]; why = None
                if stand and not p['stands']: why = f'"{nm}" cannot stand. Use square brackets'
                elif suf and p['kind'] in ('one', 'ic'): why = f'"{nm}" cannot be turned with {suf}'
                elif val is not None and not val: why = 'a space but no value'
                elif val and len(val) > LONGEST: why = f'the value {val} has {len(val)} characters; at most {LONGEST} fit'
                elif val and set(val) - VALUE: why = 'these characters cannot be in a value: ' + ' '.join(sorted(set(val) - VALUE)) + (' (type u for micro, leave out the ohm sign)' if set(val) & set('Ωμ\u2126') else '')
                elif z - a > WIDEST: why = f'{m[0]} is {z - a} characters long; at most {WIDEST} fit'
                if why: self.bad(r, a, why); self.block(r, a, z); continue
                if val and set(val) & set('Ω\u2126μ'): self.bad(r, a, 'browsers break the part at Greek letters: type u for micro, leave out the ohm sign')
                spans.append([key, r, a, z, len(nm), int('<' in suf), int('^' in suf), int(stand), val or '', m[0]]); self.block(r, a, z)
            for i in re.finditer(r'[\[{][^\]}]*(?:[\]}]|$)', l):
                if self.used[r][i.start()] is None and NAMES.get(re.split(r'[\s<^\]}]', i[0][1:].lower() + ' ')[0]) and not (i.start() and l[i.start() - 1].isalnum()): self.bad(r, i.start(), f'{i[0]} is not drawn: ' + ('it is not closed' if i[0][-1] not in ']}' else 'one space, then a value without spaces or brackets'))
            self.row(r, spans)

    def block(self, r, a, z):
        for i in range(a, z): self.used[r][i] = 'part'

    def row(self, r, spans):
        starts = {s[2]: s for s in spans}
        for s in spans:                                                # a transistor with a wire only on its right turns round
            key, _, a, z, short, fx, fy, stand, val, txt = s
            if PARTS[key]['kind'] == 'side' and 'L' in PARTS[key]['pins'] and not fx:
                before, after = self.get(r, a - 1), self.get(r, z); nxt = starts.get(z); prev = next((q for q in spans if q[3] == a), None)
                lw = before in ".'+*o-" and self.used[r][a - 1] is None or before == ']' or (a and self.used[r][a - 1] == 'box') or bool(prev and any(w == 'R' for w in ports(prev[0], r, *prev[2:8])))
                rw = after in ".'+*o-" and self.used[r][z] is None or (z < self.width and self.used[r][z] == 'box') or bool(nxt and (PARTS[nxt[0]]['kind'] != 'one') and any(w == 'L' for w in ports(nxt[0], r, *nxt[2:8])))
                if rw and not lw: s[5] = 1
        for key, _, a, z, short, fx, fy, stand, val, txt in spans:
            p = PARTS[key]; name = f'{p["names"][0]} {val}'.strip()
            if p['kind'] == 'one':
                q = self.part(name, r, a, [('', ('v', r, a) if stand and p['up'] < 0 else ('v', r + 1, a) if stand else None)], True); q['lying'] = not stand; q['ends'] = (('h', r, a), ('h', r, z)); q['net'] = p['names'][0] if not val else val if key == 'vcc' or key == 'vee' and val[0] == '-' else f'{p["names"][0]} {val}'; q['same'] = (key, val)
            else:
                ps = ports(key, r, a, z, short, fx, fy, stand); q = self.part(name, r, a, list(ps.values()))
                mid = (a + z) // 2 if p['kind'] in ('quad', 'spdt') else a + (short + 2) // 2
                for w, (pin, pt) in ps.items():                        # leads that pass the neighbouring line need its cells empty
                    if w[0] in 'LR' and w[1:]:
                        cells = range(a, mid + 1) if w[0] == 'L' else range(mid, z)
                        if p['kind'] in ('op', 'gate') and pin[:3] != 'OUT': cells = [a if w[0] == 'L' else z - 1]
                        hit = next((c for c in cells if self.get(pt[1], c) != ' '), None)
                        if hit is not None: self.bad(pt[1], hit, f'the {pin} lead of {txt} runs through here: leave this cell empty. Wires on this line stop right before column {a + 1} or start in column {z + 1}')
                    if w in ('U+', 'D+'):
                        rr = r - 1 if w == 'U+' else r + 1
                        if self.get(rr, pt[2]) not in ' |': self.bad(rr, pt[2], f'the {pin} lead of {txt} runs through here: leave this cell empty and connect one line further {"up" if w == "U+" else "down"}')
                        elif self.get(rr, pt[2]) == '|': self.through.add((rr, pt[2]))      # typed over the lead itself

    # ---- wires
    def own(self, n, r): return self.labels[n][1] == r or n in self.boxn
    def ends(self, r, c, side):                                        # does a part or chip have a lead at this boundary?
        return any(self.labels[n][0][0] == 'pin' and self.own(n, r) for n in self.at.get(('h', r, c), [])) or any(q.get('lying') and ('h', r, c) in q['ends'] for q in self.parts if q['row'] == r)
    def wires(self):
        self.wire = [[False] * self.width for _ in self.lines]
        free = lambda r, c: 0 <= c < self.width and self.used[r][c] is None
        def joint(r, c, d):
            ch = self.get(r, c) if free(r, c) else ' '
            return ch in ".'+*|" or ch == 'o' and not self.get(r, c + d).isalnum()
        for r, l in enumerate(self.lines):
            for m in re.finditer('-+', l):
                a, z = m.span()
                if not free(r, a): continue
                if z - a > 1 or self.ends(r, a, 'R') or self.ends(r, z, 'L') or joint(r, a - 1, -1) and joint(r, z, 1) or l[z:z + 2] == '|-' or l[max(0, a - 2):a] == '-|':
                    for c in range(a, z): self.wire[r][c] = True; self.used[r][c] = 'wire'
                    self.node(('wire',), r, a, [('h', r, a), ('h', r, z)])
    def joints(self):
        lead = lambda r, c: any(self.own(n, r) for n in self.at.get(('h', r, c), [])) or self.ends(r, c, '')
        todo = []
        for r in range(len(self.grid)):
            for c in range(self.width):
                ch = self.grid[r][c]
                if self.used[r][c] is None and ch in ".'+*|o":
                    if ch == 'o' and self.get(r, c - 1).isalnum() and self.used[r][c - 1] is None and not (lead(r, c) and lead(r, c + 1)): continue
                    if ch == 'o' and self.get(r, c + 1).isalnum() and not lead(r, c + 1): continue
                    todo.append((r, c, ch, lead(r, c), lead(r, c + 1)))
        for r, l in enumerate(self.lines):
            for m in re.finditer(r'(?<=-)o(?=[A-Z0-9])|(?<=[A-Z0-9])o(?=-)', l):
                c = m.start()
                if self.used[r][c] is None and (r, c) not in {q[:2] for q in todo}: self.bad(r, c, 'put a space between this "o" and the word: written together it is no terminal')
        for r, c, ch, L, R in todo:
            sides = [('h', r, c)] * L + [('h', r, c + 1)] * R; vert = {'.': [1], "'": [0], '+': [0, 1], '|': [0, 1]}.get(ch, [])
            if ch != '|' and not sides:
                if ch in ".'+" and (self.vertical(r - 1, c) and ch != '.' or self.vertical(r + 1, c) and ch != "'"): self.bad(r, c, f'"{ch}" is not drawn: it needs a wire or a part directly to its left or right. For a plain bend use a wire of at least one "-"; for a straight wire use |')
                continue
            self.used[r][c] = 'joint'; up = [('v', r + i, c) for i in vert]
            if ch == '|' and L and R: self.node(('wire',), r, c, sides)
            if (r, c) in self.through: continue
            if ch == '|' and L and R: self.node(('wire',), r, c, up)
            elif ch == '|': self.node(('wire',), r, c, up)
            else: self.node(('end',) if ch == 'o' else ('wire',), r, c, sides + up)
        for q in self.parts:                                           # lying grounds and supplies join the wires beside them
            if q.get('lying'):
                pin, n, _ = q['pins'][0]
                for p in q['ends']:
                    if any(m != n and self.own(m, q['row']) for m in self.at.get(p, [])): self.at[p].append(n)
                q['loose'] = not any(n in self.at.get(p, []) for p in q['ends'])
    def vertical(self, r, c): return self.get(r, c) == '|' or any(q['row'] == r and any(pt and pt[0] == 'v' and pt[2] == c for _, _, pt in q['pins']) for q in self.parts)
    def words(self):
        self.net = {}
        for r, l in enumerate(self.lines):
            for m in re.finditer(r'[^\s]+(?: [^\s]+)*', ''.join(ch if self.used[r][c] is None else ' ' for c, ch in enumerate(l))):
                if not any(ch.isalnum() for ch in m[0]): continue
                sides = []
                for way, c in ((-1, m.start()), (1, m.end())):
                    if self.get(r, c if way > 0 else c - 1) == ' ' and 0 <= c + way < self.width: c += way
                    cell = c if way > 0 else c - 1
                    if 0 <= cell < self.width and (self.used[r][cell] == 'wire' or self.used[r][cell] == 'joint' and (self.get(r, cell) == 'o' or c in m.span())): sides.append((way, c, cell))
                if len(sides) > 1 and ' ' not in m[0]: sides.pop()         # one word between two wires names the left one
                for way, c, cell in sides:
                    word = m[0] if len(sides) < 2 else m[0].split()[0 if way < 0 else -1]
                    if 0 <= cell < self.width and self.used[r][cell] in ('joint', 'wire'):
                        for p in (('h', r, cell), ('h', r, cell + 1)):
                            for n in self.at.get(p, []):
                                if self.labels[n][1] == r and self.labels[n][0][0] in ('end', 'wire'): self.net.setdefault(n, word)
                        if self.used[r][cell] == 'wire': self.stubs.add(('h', r, c))
    def review(self):
        for p, ns in self.at.items():
            for n in ns[1:]: self.up[self.find(n)] = self.find(ns[0])
        chips = {id(q) for q in self.parts if q.get('box')}; pin = {n: q for q in self.parts for _, n, _ in q['pins']}
        for p, ns in sorted(self.at.items(), key=lambda q: (q[0][1], q[0][2])):
            if len(set(ns)) > 1 or p in self.stubs: continue
            what, r, c = self.labels[ns[0]]
            if what[0] == 'end': continue
            if what[0] == 'wire':
                mates = [m for q in self.at.values() for m in q if self.find(m) == self.find(ns[0])]
                if len({m for m in mates if m != ns[0]}) == 1 and any(id(pin.get(m)) in chips for m in mates): self.notes.append((p, 'pin')); continue
                side = ('left' if p[2] == c else 'right') if p[0] == 'h' else ('upper' if p[1] == r else 'lower'); hint = ''
                if p[0] == 'v': hint = self.near(p)
                self.bad(r, c if p[0] == 'v' or p[2] == c else p[2] - 1, f'the {side} end of this wire touches nothing{hint}')
            else:
                if id(pin[ns[0]]) in chips: self.notes.append((p, 'pin')); continue
                up = (p[1], p[2]); over = self.get(p[1] - 1, p[2]); under = self.get(p[1], p[2]); way = self.away(what, p, pin[ns[0]]); clue = self.near(p) if p[0] == 'v' else ''
                if p[0] == 'v' and way > 0 and under == '.': clue = '. The "." there only goes down: use "+"'
                if p[0] == 'v' and way < 0 and over == "'": clue = '. The "\'" there only goes up: use "+"'
                if p[0] == 'v' and p[1] <= 0: clue = '. Add a line above the drawing'
                named = f'{what[1]}: pin {what[2]}' if what[2] else what[1]
                where = f'line {p[1] + 1}, ' + (f'up to column {p[2]} from the left or from column {p[2] + 1} on the right' if p[0] == 'h' else f'column {p[2] + 1}') if p[0] == 'h' else f'column {p[2] + 1}, ' + (f'between lines {p[1]} and {p[1] + 1}' if p[1] > 0 else 'above the first line')
                self.bad(r, c, f'{named} is not connected. Its lead ends at {where}{clue}')
        for q in self.parts:
            if q.get('lying') and q['loose']: self.bad(q['row'], q['col'], f'{q["name"]} is not connected')
        self.problems = sorted(set(self.problems)); groups = {}
        same = {}                                                      # equal supplies and equal labels are one net
        for q in self.parts:
            if q['optional'] and q['same'][0] != 'ant': same.setdefault(q['same'], []).append(q['pins'][0][1])
        for n, w in self.net.items(): same.setdefault(('w', w), []).append(n)
        for ns in same.values():
            for n in ns[1:]: self.up[self.find(n)] = self.find(ns[0])
        count = {}
        for q in self.parts: count[q['name']] = count.get(q['name'], 0) + (not q['optional'])
        for q in self.parts:
            tag = q['name'] if count[q['name']] < 2 else f'{q["name"]} (line {q["row"] + 1}, column {q["col"] + 1})'
            for name, n, _ in q['pins']:
                g = groups.setdefault(self.find(n), dict(names=[], pins=[]))
                if q['optional']: g['names'] += [q['net']] * (q['net'] not in g['names'])
                else: g['pins'].append((tag, name))
        for n, w in self.net.items():
            g = groups.setdefault(self.find(n), dict(names=[], pins=[])); g['names'] += [w] * (w not in g['names'])
        self.nets = [g for g in groups.values() if len(g['pins']) + len(g['names']) > 1]
    @staticmethod
    def away(what, p, q):                                              # does a lead that ends here come from above (1) or below (-1)?
        return 1 if p[1] > q['row'] else -1
    def near(self, p):                                                 # a vertical lead that misses by a column or two
        _, r, c = p; hit = sorted({q[2] for q in self.at if q[0] == 'v' and q[1] == r and q[2] != c and abs(q[2] - c) <= 3 and len(self.at[q]) == 1}, key=lambda x: abs(x - c))
        return f'. The nearest loose end is in column {hit[0] + 1}, not {c + 1}' if hit else ''


def check(text, as_json=False):
    d = Drawing(text)
    if as_json: print(json.dumps(dict(ok=not d.problems, problems=[dict(line=r, column=c, text=s) for r, c, s in d.problems], nets=[dict(names=g['names'], pins=[list(p) for p in g['pins']]) for g in d.nets]), ensure_ascii=False, indent=1)); return bool(d.problems)
    for r, c, s in d.problems: print(f'line {r}, column {c}: {s}')
    print(f'{len(d.problems)} problem{"s" * (len(d.problems) != 1)}' if d.problems else 'No problems.')
    if d.notes: print(f'{len(d.notes)} chip pin{"s" * (len(d.notes) != 1)} left open.')
    if d.nets: print('\nConnections:')
    for g in d.nets: print('  ' + (', '.join(g['names']) + ': ' if g['names'] else '') + ' -- '.join(f'{a}.{b}' if b else a for a, b in g['pins']))
    return bool(d.problems)


def page(text, size=24, dark=False):
    font = base64.b64encode((ASSETS / 'Ohm.woff2').read_bytes()).decode()
    return f'''<!doctype html><meta charset="utf-8"><title>Circuit</title><style>@font-face{{font-family:Ohm;src:url(data:font/woff2;base64,{font})}}
body{{margin:0;background:{"#111" if dark else "#fff"};color:{"#eee" if dark else "#111"}}}pre{{font:{size}px/normal Ohm;margin:0;padding:{size}px;white-space:pre}}</style><pre>{html.escape(text)}</pre>'''


def svg(text, size=24, dark=False, clear=False):
    try: import uharfbuzz as hb; from fontTools.pens.svgPathPen import SVGPathPen; from fontTools.ttLib import TTFont
    except ImportError: sys.exit('SVG needs two packages: pip install uharfbuzz fonttools. Or render to .html, which needs nothing.')
    path = ASSETS / 'Ohm.ttf'; tt = TTFont(path); gs, order = tt.getGlyphSet(), tt.getGlyphOrder(); font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path)))); up = tt['head'].unitsPerEm; hh = tt['hhea']; high = hh.ascent - hh.descent + hh.lineGap; out, seen = [], {}
    lines = text.split('\n')
    for r, l in enumerate(lines):
        if not l: continue
        b = hb.Buffer(); b.add_str(l); b.guess_segment_properties(); hb.shape(font, b, {}); x = 0
        for i, p in zip(b.glyph_infos, b.glyph_positions):
            g = order[i.codepoint]
            if g not in seen: pen = SVGPathPen(gs); gs[g].draw(pen); seen[g] = pen.getCommands()
            if seen[g]: out.append(f'<path transform="translate({x + p.x_offset} {r * high + hh.ascent + hh.lineGap // 2}) scale(1 -1)" d="{seen[g]}"/>')
            x += p.x_advance
    ink = 'currentColor' if clear else '#eee' if dark else '#111'
    w, h, m = max(map(len, lines)) * tt['hmtx']['space'][0], len(lines) * high, up // 2; k = size / up
    back = '' if clear else f'<path fill="{"#111" if dark else "#fff"}" d="M{-m} {-m}h{w + 2 * m}v{h + 2 * m}h{-w - 2 * m}z"/>'.replace("'", '')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-m} {-m} {w + 2 * m} {h + 2 * m}" width="{(w + 2 * m) * k:.0f}" height="{(h + 2 * m) * k:.0f}" fill="{ink}" role="img"><title>Circuit</title>{back}{"".join(out)}</svg>\n'


def png(text, out, size, dark):
    names = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome', 'msedge', 'microsoft-edge']; roots = [os.environ.get(k, '') for k in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA')]
    exe = next((p for p in [*map(shutil.which, names), *[os.path.join(r, q) for r in roots if r for q in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe')], '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Chromium.app/Contents/MacOS/Chromium'] if p and os.path.exists(p)), None)
    if not exe: sys.exit('PNG needs Chrome, Chromium or Edge. Render to .html instead, which needs nothing.')
    lines = text.split('\n'); cell, row = DATA['cell'], DATA['row']; w, h = int(max(map(len, lines)) * size * cell + 2 * size + 2), int(len(lines) * size * row + 2 * size + 2)      # a character in em, a line in em
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as t:
        src, shot = Path(t) / 'c.html', Path(t) / 'c.png'; src.write_text(page(text, size, dark), encoding='utf-8')
        subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2', f'--user-data-dir={Path(t) / "profile"}', '--virtual-time-budget=3000', f'--window-size={max(w, 500)},{h}', f'--screenshot={shot}', src.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        if not shot.exists(): sys.exit('The browser did not write the picture. Render to .html instead.')
        Path(out).write_bytes(shot.read_bytes())


def plainly(s):                                                        # what a name in a chip can hold
    s = re.sub('[\u2010-\u2015\u2212]', '-', re.sub(r'\s', ' ', s)).replace('\u00b1', '+/-').replace('\u03a9', 'ohm').replace('\u2126', 'ohm').replace('\u03bc', '\u00b5')
    return re.sub('[^ -~\u00b0\u00b5]|!', '', unicodedata.normalize('NFD', s))


def chip(name, left, right, number=True):
    """A pin is a name, "-" for a pin without a name, or nothing for a gap. "VCC 8" sets its number."""
    def cut(s):
        out = []
        for q in s.split(','):
            m = re.match(r'(.*?)(?:\s+(\d{1,3}))?$', plainly(q).strip()); out.append([bool(m[1]), '' if m[1] == '-' else re.sub(r'\s+', '_', m[1]), m[2] or ''])
        while len(out) > 1 and not out[-1][0]: out.pop()
        return out
    L, R = cut(left), cut(right); n = max(len(L), len(R)); L += [[False, '', '']] * (n - len(L)); R += [[False, '', '']] * (n - len(R)); own = {p[2].lstrip('0') for p in L + R}; free = (str(i) for i in range(1, 999) if str(i) not in own)
    for p in L + R[::-1]:
        if p[0] and not p[2] and number: p[2] = next(free)
    name = plainly(name).replace('=', '').strip(); name = f' {name} ' if re.search(r"\+|^[.']|[.']$", name) else name
    k = max(len(p[2]) for p in L + R); w = max([9, len(name) + 4] + [len(a[1]) + len(b[1]) + 2 for a, b in zip(L, R)]); w += (w - len(name)) % 2; pad = ' ' * (k + 2); bar = '=' * ((w - len(name)) // 2)
    rows = [('--' + a[2].rjust(k, '-') if a[0] else pad) + '!' + a[1] + ' ' * (w - len(a[1]) - len(b[1])) + b[1] + '!' + (b[2].ljust(k, '-') + '--' if b[0] else '') for a, b in zip(L, R)]
    return '\n'.join([f'{pad}.{bar}{name}{bar}.', *rows, f"{pad}'{'=' * w}'"])


def read(path):
    b = sys.stdin.buffer.read() if path == '-' else Path(path).read_bytes()
    try: t = b.decode('utf-16' if b[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    except UnicodeDecodeError: sys.exit(f'{path} is not UTF-8 text. Save it as UTF-8 and try again.')
    return t.replace('\r\n', '\n').rstrip()


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest='do', required=True)
    q = s.add_parser('check'); q.add_argument('file'); q.add_argument('--json', action='store_true')
    q = s.add_parser('render'); q.add_argument('file'); q.add_argument('out'); q.add_argument('--size', type=int, default=24); q.add_argument('--dark', action='store_true'); q.add_argument('--clear', action='store_true', help='SVG only: no background, in the colour of the text around it')
    q = s.add_parser('chip'); q.add_argument('name'); q.add_argument('left'); q.add_argument('right'); q.add_argument('--no-numbers', action='store_true')
    q = s.add_parser('parts'); q.add_argument('word', nargs='?', default='')
    v = sys.argv[1:]
    if v[:1] == ['chip'] and '--' not in v and '-h' not in v and '--help' not in v: v = ['chip', *[x for x in v[1:] if x == '--no-numbers'], '--', *[x for x in v[1:] if x != '--no-numbers']]      # a pin list may start with -
    o = a.parse_args(v)
    if o.do == 'check': sys.exit(check(read(o.file), o.json))
    if o.do == 'chip': print(chip(o.name, o.left, o.right, not o.no_numbers))
    if o.do == 'parts':
        w = o.word.lower(); found = 0; where = DATA['where']
        for k, p in PARTS.items():
            if w in ' '.join([p['title'].lower(), p['group'].lower(), *p['names']]):
                found += 1; print(', '.join(p['names']) + ': ' + p['title'] + ('. ' + '; '.join(where[x] + ' ' + y for x, y in p['pins'].items()) if p['kind'] != 'one' else ''))
        if not found: sys.exit(f'No part matches "{o.word}".')
    if o.do == 'render':
        if o.size < 1: sys.exit('--size is in pixels, at least 1.')
        t = read(o.file); kind = Path(o.out).suffix.lower()
        if kind == '.png': png(t, o.out, o.size, o.dark)
        elif kind == '.svg': Path(o.out).write_text(svg(t, o.size, o.dark, o.clear), encoding='utf-8')
        elif kind in ('.html', '.htm'): Path(o.out).write_text(page(t, o.size, o.dark), encoding='utf-8')
        else: sys.exit('Write to a file ending in .html, .svg or .png.')
        print('Wrote ' + o.out)


if __name__ == '__main__':
    try: main()
    except OSError as e: sys.exit(f'{e.filename or ""}: {e.strerror or e}'.lstrip(': '))
