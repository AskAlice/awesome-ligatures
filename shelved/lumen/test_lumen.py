"""Pixel check: Chrome's rendering of Lumen's buffers against a separate numpy normal/lighting model."""
import math, subprocess, sys, os, json, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, 'src')
from common import skeletons
FONT = sys.argv[1] if len(sys.argv) > 1 else 'dist/Lumen.ttf'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
PX, R = 400, 62
SK = skeletons()


def normals(c):
    """Nearest point on the skeleton, sampled densely; the normal leans away from it."""
    w, strokes = SK[c]
    k = PX / 1000
    X, Y = np.meshgrid((np.arange(int((w + 2 * (46 + R)) * k)) + .5) / k - 46 - R, .82 * 1000 - (np.arange(int(PX * 1.1)) + .5) / k)
    best = np.full(X.shape, 1e9); nx = np.zeros(X.shape); ny = np.zeros(X.shape); second = best.copy()
    P = []
    for s in strokes:
        for p in s:
            if p[0] == 'L': t = np.linspace(0, 1, 500); P += list(zip(p[1] + t * (p[3] - p[1]), p[2] + t * (p[4] - p[2])))
            else: a = np.radians(np.linspace(p[4], p[5], 500)); P += list(zip(p[1] + p[3] * np.cos(a), p[2] + p[3] * np.sin(a)))
    from scipy.spatial import cKDTree
    d, i = cKDTree(np.array(P)).query(np.c_[X.ravel(), Y.ravel()])
    P = np.array(P)[i]
    nx, ny = ((X.ravel() - P[:, 0]) / R).reshape(X.shape), ((Y.ravel() - P[:, 1]) / R).reshape(X.shape)
    d = d.reshape(X.shape)
    # ignore the antialiased rim and the one or two pixels on creases, where the normal jumps
    jump = np.hypot(*np.gradient(nx)) + np.hypot(*np.gradient(ny))
    ok = (d < R - 5) & (jump < .06)
    return nx, ny, np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1)), ok


def shot(job):
    c, az, el, view = job
    tmp = tempfile.mkdtemp(); h, png = os.path.join(tmp, 'p.html'), os.path.join(tmp, 'p.png')
    open(h, 'w').write(f"<style>@font-face{{font-family:L;src:url('file:///{os.path.abspath(FONT).replace(os.sep, '/')}')}}body{{margin:0;background:#000;color:#fff;font:{PX}px/1.1 L;"
                       f"font-feature-settings:'{view}';font-variation-settings:'AZIM' {az},'ELEV' {el}}}</style>{c}")
    subprocess.run([CHROME, '--headless=new', '--hide-scrollbars', '--allow-file-access-from-files', '--force-color-profile=srgb', f'--user-data-dir={tmp}\\u', '--virtual-time-budget=3000',
                    '--window-size=600,500', f'--screenshot={png}', 'file:///' + h.replace('\\', '/')], capture_output=True, timeout=50)
    nx, ny, nz, ok = normals(c)
    im = np.asarray(Image.open(png).convert('RGB')).astype(float)[:nx.shape[0], :nx.shape[1], 0] / 255
    a, e = math.radians(az), math.radians(el)
    L = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    if view == 'ss02': want = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    else:
        H = L + [0, 0, 1]; H /= np.linalg.norm(H)
        want = np.clip(1 - (1 - (nx * H[0] + ny * H[1] + nz * H[2])) / .16, 0, 1) ** 2
    err = np.abs(im - want)[ok]
    return dict(glyph=c, az=az, el=el, view={'ss02': 'diffuse', 'ss03': 'specular'}[view], mean=round(float(err.mean()), 4), p99=round(float(np.percentile(err, 99)), 4))


if __name__ == '__main__':
    jobs = [(c, az, el, v) for c, az, el in (('O', 125, 40), ('S', 0, 15), ('S', -140, 60), ('K', 60, 30), ('R', -60, 25), ('A', 170, 77)) for v in ('ss02', 'ss03')]
    with ThreadPoolExecutor(6) as ex: R_ = list(ex.map(shot, jobs))
    for r in R_: print(r)
    json.dump(R_, open('dist/lumen-report.json', 'w'), indent=1)
    assert max(r['mean'] for r in R_ if r['view'] == 'diffuse') < .02
