"""python src/ten/trace.py font "text" step step... : glyphs after the first n passes. A debugging aid."""
import importlib, sys, tempfile, os
from kit import Shaper
M = importlib.import_module(sys.argv[1]); f = M.make(); main = f.main; d = tempfile.mkdtemp()
last = None
for n in map(int, sys.argv[3:]) if len(sys.argv) > 3 else range(1, len(main) + 1):
    f.main = main[:n]; so = sys.stdout; sys.stdout = open(os.devnull, 'w'); f.build(d + '/x'); sys.stdout = so
    g = Shaper(f, d + '/x.ttf').names(sys.argv[2])
    if g != last: print(n, ' '.join(g)[:1500])
    last = g
