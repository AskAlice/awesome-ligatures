"""python tests/test_ten.py name... : build each font and check it against an independent answer."""
import importlib, json, os, sys, time
sys.path[:0] = ['src/ten', 'src']
from kit import Shaper
for n in sys.argv[1:]:
    t = time.time(); M = importlib.import_module(n); f = M.make().build(); b = time.time()
    msg = M.verify(f, Shaper(f)); print(f'  {f.family} OK: {msg}  (build {b - t:.0f}s, test {time.time() - b:.0f}s)', flush=True)
    json.dump({'checked': msg, 'demo': M.DEMO}, open(f'dist/{f.family}.json', 'w', encoding='utf-8'), ensure_ascii=False)
