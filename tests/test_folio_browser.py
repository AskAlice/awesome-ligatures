"""Optional Chromium integration test. Run after both builders.

Requires Playwright + Chromium and Pillow. Pass a local catalogue URL to
exercise a dev server instead of index.html. With --channel chrome or
--channel msedge the installed browser exercises its native GPU renderer.
"""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT/'dist'
FONTS = ('Ridgeline', 'Roseglass', 'Ariadne', 'Clockwork', 'Delta')
CATALOGUE = FONTS + ('Ember Code', 'Ohm', 'Ninefold', 'Valence', 'Codon', 'Plait', 'Refrain', 'Fifths', 'Dragon')


def load(page, url):
    page.goto(url)
    page.evaluate('document.fonts.ready')
    page.wait_for_function("""names => names.every(
        f => [...document.fonts].some(face => face.family === f && face.status === 'loaded'))""",arg=list(FONTS))
    assert page.locator('.folio article').count() == len(FONTS)


def downloads(page, families):
    for family in families:
        card = page.locator('article, section').filter(has=page.get_by_role('heading', name=family, exact=True))
        links = card.locator('p + .font-downloads a[download]')
        stems = ('EmberCode-Regular', 'EmberCode-Bold') if family == 'Ember Code' else (family,)
        expected = [stem+ext for stem in stems for ext in ('.ttf', '.woff2')]
        assert links.count() == len(expected), family
        for link, name in zip(links.all(), expected):
            assert family in link.get_attribute('aria-label')
            with page.expect_download() as download:
                link.click()
            assert download.value.suggested_filename == name
            assert download.value.path().read_bytes() == (DIST/name).read_bytes(), name


def ridge_pixels(image, alpine=True):
    """A successfully shaped run can still have a sky painted over the peaks."""
    rgb = image.convert('RGB')
    w, h = rgb.size
    px = rgb.load()
    # Below the lowest pass but above the treeline, every column must
    # contain rock. Sky and water alone used to pass the PNG colour count.
    for x in range(2, w-2):
        assert min(px[x, y][1] for y in range(round(.58*h), round(.64*h))) < 145, (w, h, x)
    if alpine:
        # Default profile. Check the sun and canoe in their expected
        # places, independently of antialiasing or the chosen palette.
        x = round(w * 7.5 * 264 / 3702)
        assert min(px[x, round(.331*h)]) > 175, ('sun', w, h)
        boat = rgb.crop((round(x-.015*w), round(.86*h), round(x+.015*w), round(.92*h)))
        assert boat.convert('L').getextrema()[0] < 95, ('canoe', w, h)


def ridge_preview(page):
    art = page.locator('#ridgeline .type')
    ridge_pixels(Image.open(BytesIO(art.screenshot())))
    field = page.locator('#i-ridgeline')
    original = field.input_value()
    w, h = page.locator('#ridgeline .sheet').evaluate('el=>[el.clientWidth, el.clientHeight]')
    for text in ('09', '90'*24, '9'*48):
        field.fill(text)
        expected = min(w, h*((len(text)-1)*264+6)/1000)
        assert abs(art.bounding_box()['width']-expected) < .6, (w, h, text)
        ridge_pixels(Image.open(BytesIO(art.screenshot())), alpine=False)
    field.fill(original)


def controls(page):
    for name in FONTS:
        card = page.locator('#'+name.lower())
        box, art = card.locator('.entry input,.entry textarea'), card.locator('.type')
        text = box.input_value()
        assert art.inner_text() == text
        box.fill('[one two]')
        assert not art.is_visible() and card.locator('.message').is_visible()
        assert card.locator('[data-action=png]').is_disabled()
        box.press('Escape')
        assert box.input_value() == text and art.is_visible()
        card.locator('[data-action=next]').click()
        assert box.input_value() != text and art.inner_text() == box.input_value()
        box.fill(text[1:-1])
        assert art.inner_text() == text
        box.blur()
        assert box.input_value() == text
        for index in (1, 2, 0):
            card.locator(f'[data-palette="{index}"]').click()
            assert art.evaluate('el=>getComputedStyle(el).fontPalette') == '--'+name.lower()+str(index)
        for toggle in card.locator('[data-feature]').all():
            toggle.click()
            assert toggle.get_attribute('aria-pressed') == 'true'
            toggle.click()
            assert toggle.get_attribute('aria-pressed') == 'false'

    page.locator('#i-roseglass').fill('Alder')
    assert page.locator('#roseglass .type').text_content() == '[Alder]'
    ridge = page.locator('#ridgeline .type')
    page.locator('#i-ridgeline').fill('12345')
    ridge.scroll_into_view_if_needed()
    rect = ridge.bounding_box()
    page.mouse.move(rect['x']+.2*rect['width'], rect['y']+.55*rect['height'])
    page.mouse.down()
    page.mouse.move(rect['x']+.96*rect['width'], rect['y']+.12*rect['height'])
    page.mouse.up()
    assert page.locator('#i-ridgeline').input_value() == '[10369]'

    maze = page.locator('#ariadne .type')
    source = page.locator('#i-ariadne')
    source.fill('S..\n.#.\n..E')
    source.blur()
    assert source.input_value() == '[S../.#./..E]'
    maze.scroll_into_view_if_needed()
    for flat in (False, True):
        if flat:
            page.locator('#ariadne [data-feature=ss01]').click()
        page.evaluate('()=>new Promise(requestAnimationFrame)')
        rect = maze.bounding_box()
        x, y = rect['x']+rect['width']/2, rect['y']+rect['height']/2
        # Hit the top face of the raised central block, then the floor.
        page.mouse.click(x, y-(0 if flat else .026*rect['height']))
        assert source.input_value() == '[S../.../..E]', source.input_value()
        page.mouse.click(x, y)
        assert source.input_value() == '[S../.#./..E]'
    # An invalid rectangle must not leave the previous export active.
    source.fill('[S./##./.E]')
    assert not maze.is_visible()
    source.press('Escape')

    first, second = page.locator('#delta [data-feature]').all()
    first.click()
    second.click()
    assert first.get_attribute('aria-pressed') == 'false'
    second.click()
    page.locator('#delta [data-example="0"]').click()
    east = page.locator('#i-delta').input_value()
    page.locator('#delta [data-example="1"]').click()
    west = page.locator('#i-delta').input_value()
    assert len(east) == len(west) and sum(x!=y for x,y in zip(east,west)) == 1
    # One map edit turns the east example into the west example, and
    # holding Shift reverses the increment at exactly the same location.
    delta = page.locator('#delta .type')
    delta.scroll_into_view_if_needed()
    r = delta.bounding_box()
    x,y = r['x']+.59*r['width'],r['y']+.68*r['height']
    page.keyboard.down('Shift')
    page.mouse.click(x,y)
    page.keyboard.up('Shift')
    assert page.locator('#i-delta').input_value()==east
    page.mouse.click(x,y)
    assert page.locator('#i-delta').input_value()==west
    page.locator('#i-delta').fill('93\n11')
    page.locator('#i-delta').blur()
    assert page.locator('#i-delta').input_value()=='[93/11]'
    page.locator('#i-clockwork').fill('[11>35]')
    drive = page.locator('[data-action=drive]')
    assert drive.is_disabled()
    page.locator('#i-clockwork').fill('[12>36>18]')
    drive.click()
    page.wait_for_function("document.querySelector('#turn').valueAsNumber > .25")
    drive.click()
    assert drive.get_attribute('aria-pressed')=='false'
    assert 'TURN' in page.locator('#clockwork .type').evaluate('el=>getComputedStyle(el).fontVariationSettings')


def png_export(page, family, profile=None):
    card = page.locator('#'+family.lower())
    with page.expect_download() as download:
        card.locator('[data-action=png]').click()
    assert download.value.suggested_filename.startswith(family)
    png = Image.open(BytesIO(download.value.path().read_bytes()))
    if profile:
        units = 264*(len(profile)-1)+6
        scale = 2400/max(units, 1000)
        assert png.size == (round(units*scale), round(1000*scale))
    else:
        assert max(png.size) == 2400 and min(png.size) > 500
    x, y, right, bottom = png.getbbox()
    assert right-x >= .94*png.width and bottom-y >= .94*png.height
    if family == 'Ridgeline':
        ridge_pixels(png, alpine=profile is None)
    return png


def exported(page, family, preset):
    card = page.locator('#'+family.lower())
    card.locator(f'[data-palette="{preset}"]').click()
    colors = png_export(page, family).getcolors(500000)
    assert colors and len(colors) > 150
    return {v[:3] for n, v in colors if n > 70 and v[-1] == 255}


def package_test(page, folder):
    # Exercise the exact contents of the downloadable ZIP without a server.
    archive = DIST/'Bracket-Fonts.zip'
    with ZipFile(archive) as z:
        assets = {name+ext for name in FONTS for ext in ('.ttf', '.woff2')} | {'folio.css'}
        assert set(z.namelist()) == assets | {'README.md', 'Specimen.html'}
        assert z.testzip() is None
        for filename in assets:
            assert z.read(filename) == (DIST/filename).read_bytes()
        z.extractall(folder)
    load(page, (folder/'Specimen.html').as_uri())
    downloads(page, FONTS)
    # A differently coloured export must contain its selected palette,
    # not just a picture of the first one. No page-side drawing of glyphs.
    for family, pair in zip(FONTS, [('f2a284', '5bb0cd'), ('10112b', '290f25'), ('236565', 'ece7d6'),
                                    ('081e2a','2b182d'), ('77bec6','214974')]):
        for i, colour in enumerate(pair):
            if i:
                page.locator('#'+family.lower()+' [data-feature=ss01]').click()
            assert tuple(bytes.fromhex(colour)) in exported(page, family, i), (family, i)
        page.locator('#'+family.lower()+' [data-feature=ss01]').click()
    # Three teeth are a quarter turn of the input gear. Check the actual
    # ruby index in the exported art, including the selected variation.
    page.locator('#clockwork [data-palette="0"]').click()
    for travel,(x,y) in [(0,(144,386)),(3,(210,452))]:
        page.locator('#turn').fill(str(travel))
        png = png_export(page,'Clockwork')
        u,v = round(x*png.width/1152),round(y*png.height/1000)
        assert (247,104,67) in {p[:3] for p in png.crop((u-10,v-10,u+10,v+10)).getdata()}, travel
    controls(page)
    for profile in ('09', '90'*24):
        page.locator('#i-ridgeline').fill(profile)
        png_export(page, 'Ridgeline', profile)

    # Minimal use of the web package without the gallery or JavaScript.
    html = '<!doctype html><link rel="stylesheet" href="folio.css"><div style="font-size:200px">'
    for family, text in zip(FONTS, ['[6432017]', '[Irises]', '[S#E/.../###]', '[12>36>18]', '[11/00]']):
        html += f'<span class="{family.lower()}">{text}</span>'
    (folder/'basic.html').write_text(html+'</div>', encoding='utf-8')
    page.goto((folder/'basic.html').as_uri())
    page.evaluate('document.fonts.ready')
    ridge, *others = page.locator('span').all()
    for span, advance in zip(others, [200, 200, 230.4, 200]):
        assert abs(span.bounding_box()['width']-advance) < 1
    # At 200 px, Chromium on Windows can round each COLRv1 advance
    # separately (6 x 52.8 + 1.2). At 500 px they are all integral.
    width = ridge.bounding_box()['width']
    assert min(abs(width-318), abs(width-(6*53+1))) < .25, width
    ridge.evaluate("el=>el.style.fontSize='500px'")
    assert abs(ridge.bounding_box()['width']-795) < .25


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('url', nargs='?', default=(ROOT/'index.html').as_uri())
    parser.add_argument('--channel', choices=['chromium', 'chrome', 'msedge'])
    options = parser.parse_args()
    with sync_playwright() as pw, TemporaryDirectory() as temp:
        browser = pw.chromium.launch(channel=options.channel)
        page = browser.new_page(viewport={'width': 1120, 'height': 1250}, reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.set_default_timeout(10000)
        load(page, options.url)
        page.wait_for_selector('#ohm textarea.ohm')
        assert 'fonts' in page.locator('h1').inner_text().lower()
        assert page.locator('#nav a').all_text_contents() == list(CATALOGUE)
        for width in (1280, 901, 801, 701, 390, 320):
            page.set_viewport_size({'width': width, 'height': 1100})
            page.evaluate('()=>new Promise(requestAnimationFrame)')
            assert page.locator('.folio').evaluate('el=>el.scrollWidth<=el.clientWidth+1'), width
            assert page.locator('nav, .font-downloads').evaluate_all(
                'els=>els.every(el=>el.scrollWidth<=el.clientWidth+1)'), width
            for art in page.locator('.folio .type').all():
                assert art.evaluate('el=>el.offsetWidth>0 && el.offsetHeight>0')
            ridge_preview(page)
        print('Ridgeline pixels OK in', options.channel or 'headless Chromium', browser.version, flush=True)
        page.set_viewport_size({'width': 1120, 'height': 1250})
        downloads(page, CATALOGUE)
        controls(page)
        with page.expect_download() as zipfile:
            page.locator('.folio .download a').click()
        assert zipfile.value.path().read_bytes() == (DIST/'Bracket-Fonts.zip').read_bytes()
        print('Catalogue, controls, direct edits, responsive sizing and downloads OK', flush=True)
        package_test(page, Path(temp))
        assert not errors, errors
        print('Offline ZIP, 14 PNGs, alternate palettes, tooth travel and bare CSS examples OK')
        browser.close()


if __name__ == '__main__':
    main()
