"""Use the same type samples in the main page and in the portable download."""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE.parents[1]/'dist'

ARROW = ('<svg aria-hidden="true" viewBox="0 0 20 20">'
         '<path d="M10 2v11m-4-4 4 4 4-4M3 13v4h14v-4"/></svg>')
HELP = {
    'Ridgeline': 'Drag across the mountains or type 2–48 digits. The sun and the canoe follow the lowest pair.',
    'Roseglass': 'Type 1–12 letters. Each one sets the colour and cut of a pane. Read clockwise from the top.',
    'Ariadne': 'Tap a tile to reroute the shortest path from S to E. A dot is open, # blocks and / starts a row.',
    'Parallax': 'Type two words of equal length (1–8 letters). The same blocks cast both shadows.',
    'Clockwork': 'Join 2–6 tooth counts (12–48) with >. OUT shows the speed relative to the first gear.',
    'Delta': 'Each digit sets a height. Tap the map to raise the ground. Runoff shows how many cells drain through each point.',
}
SWATCHES = {
    'Ridgeline': ['554981 f28b76 ffe2a1', '0c183c 365ba2 7ce4e3', '15545b 7fafa0 ffe8a4'],
    'Roseglass': ['213978 e23a4f f6b844', '681b3b db254d ffe6b5', '09536a 26ab9d fbf4cf'],
    'Ariadne': ['133342 318479 fadd9a', '2349a2 d7e5f6 ec4e32', '291842 9366ba 79f9fa'],
    'Parallax': ['1b2550 ffd784 ef6345', '0d1a40 86dcfa 65e1da', '381445 ff9dea d5b2ff'],
    'Clockwork': ['102e37 eab254 8fc9c0', '432838 e57171 f7b36e', '162454 65c9f3 9eaaff'],
    'Delta': ['77bec6 56896c f6d992', '214974 7a9db9 fef9d7', '327c90 cb5d43 f7bc6e'],
}
TOGGLES = {'Ridgeline': ['Heights'], 'Roseglass': ['Letters'], 'Ariadne': ['Overhead', 'Hide route'],
           'Parallax': ['Left wall', 'Right wall'], 'Clockwork': ['Pitch circles'], 'Delta': ['Heights', 'Runoff']}
EXTRA = {
    'Clockwork': '''<div class="travel">
      <button type="button" class="toggle" data-action="drive" aria-pressed="false">Play</button>
      <label for="turn">Turn</label>
      <input id="turn" type="range" min="0" value="0" max="10" step="0.01" aria-label="Turn the gears">
      <output for="turn" aria-live="off">0 teeth</output>
    </div>''',
    'Delta': '''<div class="outlets" role="group" aria-label="Compare two maps that differ by one digit">
      <span>One digit changes the river</span>
      <button type="button" class="toggle" data-example="0" aria-pressed="true">East</button>
      <button type="button" class="toggle" data-example="1" aria-pressed="false">West</button>
    </div>''',
}


def font_downloads(family, base='dist/'):
    """Direct links work on Pages, in a local checkout and in the extracted kit."""
    weights = ('Regular', 'Bold') if family == 'Ember Code' else ('',)
    links = []
    for weight in weights:
        stem = f'EmberCode-{weight}' if weight else family
        name = html.escape(f'{family} {weight}'.strip())
        if weight:
            links.append(f'<span>{weight}</span>')
        for ext, use in (('ttf', 'desktop'), ('woff2', 'web')):
            filename = f'{stem}.{ext}'
            if not (DIST/filename).is_file():
                raise FileNotFoundError(DIST/filename)
            label = f'Download {ext.upper()} for {name} ({use})'
            text = 'Download TTF' if ext == 'ttf' else 'WOFF2'
            links.append(f'<a href="{base}{filename}" download="{filename}" '
                         f'aria-label="{label}" title="{label}">{ARROW}{text}</a>')
    return (f'<div class="font-downloads" role="group" aria-label="{html.escape(family)} downloads">'
            + ''.join(links) + '</div>')


def typesheet(fonts, embed=False):
    css = []
    for font in fonts:
        family = font.NAME
        face = family + '.woff2'
        if embed:
            face = 'data:font/woff2;base64,' + base64.b64encode((DIST/face).read_bytes()).decode('ascii')
        css.append(f'@font-face{{font-family:{family};src:url("{face}") format("woff2")}}')
        key = family.lower()
        for i in range(3):
            css.append(f'@font-palette-values --{key}{i}{{font-family:{family};base-palette:{i}}}')
        if not embed:
            css.append(f'.{key}{{font:normal 1em/1 {family};white-space:pre;letter-spacing:0;'
                       'font-variant-ligatures:common-ligatures}')
    return '\n'.join(css)


def panel(font, no, mode):
    family = font.NAME
    swatches = []
    colours = getattr(font, 'PALETTES', None) or font.SWATCHES
    for i, (label, inks) in enumerate(zip(colours, SWATCHES[family])):
        a, b, c = inks.split()
        swatches.append(f'<button type="button" data-palette="{i}" aria-label="{label}" title="{label}" '
                        f'aria-pressed="{str(i == 0).lower()}"><i style="--a:#{a};--b:#{b};--c:#{c}"></i></button>')
    toggles = ''.join(f'<button type="button" data-feature="ss0{i+1}" class="toggle" '
                      f'aria-pressed="false">{title}</button>' for i, title in enumerate(TOGGLES[family]))
    tools = downloads = ''
    if mode != 'inline':
        downloads = font_downloads(family, 'dist/' if mode == 'index' else '')
        tools = (f'<div class="tools"><button type="button" data-action="png" '
                 f'aria-label="Save {family} image" title="Save 2400 px image">{ARROW}Save PNG</button></div>')
    sample = html.escape(font.SAMPLES[0][1])
    attrs = (f'id="i-{family.lower()}" aria-label="{family} input. {html.escape(font.PROMPT)}" '
             f'aria-describedby="help-{family.lower()}" spellcheck="false" autocomplete="off" autocapitalize="none"')
    field = (f'<textarea rows="2" {attrs}>{sample}</textarea>' if family in ('Ariadne','Delta') else
             f'<input type="text" value="{sample}" {attrs}>')
    data = {'ID': family.lower(), 'NO': f'{no:02}', 'FAMILY': family, 'TOOLS': tools, 'DOWNLOADS': downloads, 'FIELD': field,
            'SAMPLE': sample, 'DESC': html.escape(font.DESCRIPTION), 'HELP': html.escape(HELP[family]),
            'SWATCHES': ''.join(swatches), 'OPTIONS': toggles, 'EXTRA': EXTRA.get(family, '')}
    page = (HERE/'specimen.html').read_text(encoding='utf-8')
    for key, value in data.items():
        page = page.replace('@@'+key+'@@', value)
    return '\n'.join(line.rstrip() for line in page.split('\n'))


def fragment(fonts, mode):
    examples = {f.NAME: [text for _, text in f.SAMPLES] for f in fonts}
    css = typesheet(fonts, True)+'\n'+(HERE/'specimen.css').read_text(encoding='utf-8')
    body = ''.join(panel(f, i+1, mode) for i, f in enumerate(fonts))
    if mode == 'index':
        body += ('<div class="download"><a href="dist/Bracket-Fonts.zip" download>'+ARROW+
                 f'Download all {len(fonts)} bracket fonts</a><span>ZIP · TTF · WOFF2 · CSS · Offline specimen</span></div>')
    js = (HERE/'specimen.js').read_text(encoding='utf-8').replace('@@EXAMPLES@@', json.dumps(examples))
    return css, '<div class="folio">'+body+'</div>\n<script>\n'+js+'</script>'


def standalone(fonts, inline=False):
    css, markup = fragment(fonts, 'inline' if inline else 'portable')
    if not inline:
        css += """
:root{color-scheme:light dark;--ink:light-dark(#262620,#f8f2e4);--soft:light-dark(#626158,#b9b9ac);
      --rule:light-dark(#ccc8bf,#454747);--background:light-dark(#faf8f3,#14181c)}
body{margin:0 auto;max-width:1080px;padding:18px;color:var(--ink);background:var(--background)}
"""
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Bracket fonts · Offline specimen</title>\n<style>\n'+css+
            '\n</style></head><body><main>'+markup+'</main></body></html>\n')
    assert '@@' not in page
    return page
