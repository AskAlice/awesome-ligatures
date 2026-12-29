"""python src/ohm/package.py: copy the built font into the skill, then write the three downloads of a release to dist/_release.

  ohm-<version>.zip         the font to install, a style sheet, a guide and the licence
  ohm-font-<version>.tgz    the same as an npm package
  ohm-skill-<version>.zip   the skill for Claude and other agents, with the font and the checker inside
"""
import io, json, re, shutil, sys, tarfile, zipfile
from pathlib import Path
sys.path[:0] = ['src/ohm', 'src/ember', 'src']
import build_ohm as B
from symbols import GROUPS, KIND, NAMES, ONE, PINS, stands

VERSION = '1.1.0'; SKILL = Path('plugins/ohm/skills/ohm'); A = SKILL / 'assets'; OUT = Path('dist/_release'); REPO = 'https://github.com/AskAlice/awesome-ligatures'
WHERE = {'L': 'left', 'R': 'right', 'U': 'up', 'D': 'down', 'L+': 'left on the line above', 'L-': 'left on the line below', 'R+': 'right on the line above', 'R-': 'right on the line below', 'U+': 'up past the line above', 'D+': 'down past the line below'}
CSS = '''/* Ohm draws circuits from text. <pre class="ohm">[vcc 5V]--[r 330]--[led]--[gnd]</pre> */
@font-face{font-family:Ohm;src:url("Ohm.woff2") format("woff2"),url("Ohm.ttf") format("truetype");font-display:block}
.ohm{font-family:Ohm,monospace;line-height:normal;letter-spacing:0;white-space:pre;tab-size:8;font-variant-ligatures:normal;overflow-x:auto;padding:1em .2em} /* the padding keeps labels above the first line whole */
.ohm-iec{font-feature-settings:"ss01"} /* resistors as boxes */
'''


def data():
    parts = {}
    for g, v in GROUPS.items():
        for k, t, _ in v:
            parts[k] = dict(title=t, group=g, names=[k] + [n for n, q in NAMES.items() if q == k and n != k], kind=KIND[k], stands=stands(k), pins=PINS[k])
            if k in ONE: parts[k]['up'] = ONE[k][0]
    return dict(version=VERSION, value=B.VALUE, longest=B.KMAX, widest=B.WIDEST, pin=B.UMAX, inside=B.INSIDE, cell=1200 / 1950, row=2400 / 1950, where=WHERE, parts=parts)


def sync():
    A.mkdir(parents=True, exist_ok=True)
    for f in ('Ohm.ttf', 'Ohm.woff2'): shutil.copy('dist/' + f, A / f)
    shutil.copy('dist/OHM-LICENSE.txt', A / 'OFL.txt'); (A / 'parts.json').write_text(json.dumps(data(), ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    for p in ('plugins/ohm/.claude-plugin/plugin.json', '.claude-plugin/marketplace.json'): assert f'"version": "{VERSION}"' in Path(p).read_text(encoding='utf-8'), p
    from fontTools.ttLib import TTFont
    assert str(TTFont('dist/Ohm.ttf')['name'].getDebugName(5)).startswith(f'Version {VERSION[:3]}'), 'font version'


def pack():
    shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True); guide = Path('src/ohm/README.md').read_bytes().replace(b'\r\n', b'\n'); lic = Path('dist/OHM-LICENSE.txt').read_bytes(); font = {f: Path('dist/' + f).read_bytes() for f in ('Ohm.ttf', 'Ohm.woff2')}
    files = {**font, 'ohm.css': CSS.encode(), 'README.md': guide, 'LICENSE.txt': lic}
    pkg = dict(name='ohm-font', version=VERSION, description='A font that draws circuit diagrams from text such as [r 10k]--[led]--[gnd]', keywords=['font', 'ligatures', 'schematic', 'circuit', 'electronics', 'opentype'], license='OFL-1.1', author='AskAlice', homepage='https://askalice.github.io/awesome-ligatures/#ohm',
               repository=dict(type='git', url='git+' + REPO + '.git', directory='src/ohm'), style='ohm.css', exports={'.': './ohm.css', './package.json': './package.json', './*': './*'}, files=sorted(files), sideEffects=['*.css'])
    def write(name, root, files):
        with zipfile.ZipFile(OUT / name, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for f, b in sorted(files.items()): i = zipfile.ZipInfo(root + f, (2026, 1, 1, 0, 0, 0)); i.external_attr = (0o755 if f.endswith('.py') else 0o644) << 16; i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, b)
    write(f'ohm-{VERSION}.zip', 'ohm/', files)
    write(f'ohm-skill-{VERSION}.zip', 'ohm/', {p.relative_to(SKILL).as_posix(): p.read_bytes() if p.suffix in ('.ttf', '.woff2') else p.read_bytes().replace(b'\r\n', b'\n') for p in SKILL.rglob('*') if p.is_file() and '__pycache__' not in p.parts})
    with tarfile.open(OUT / f'ohm-font-{VERSION}.tgz', 'w:gz') as t:
        for f, b in {'package.json': (json.dumps(pkg, indent=2) + '\n').encode(), **files}.items(): i = tarfile.TarInfo('package/' + f); i.size, i.mode = len(b), 0o644; t.addfile(i, io.BytesIO(b))
    for p in sorted(OUT.iterdir()): print(f'{p}  {p.stat().st_size >> 10} KB')


if __name__ == '__main__': sync(); pack()
