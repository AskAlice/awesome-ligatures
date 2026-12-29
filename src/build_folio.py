"""Build the bracket fonts. Run from the repository root."""
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parent / 'folio'))
import ariadne
import clockwork
import delta
import parallax
import ridgeline
import roseglass
from specimen import DIST, HERE, standalone, typesheet

FONTS = ridgeline, roseglass, ariadne, parallax, clockwork, delta


def package():
    """Same assets in the downloadable kit and in the gallery."""
    (DIST/'folio.css').write_bytes((typesheet(FONTS)+'\n').encode())
    files = {f.NAME+ext: (DIST/(f.NAME+ext)).read_bytes()
             for f in FONTS for ext in ('.ttf', '.woff2')}
    files['folio.css'] = (DIST/'folio.css').read_bytes()
    files['Specimen.html'] = standalone(FONTS).encode()
    files['README.md'] = (HERE/'README.md').read_text(encoding='utf-8').encode()
    path = DIST/'Bracket-Fonts.zip'
    with ZipFile(path, 'w') as archive:
        for name, data in files.items():
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f'{path.name}: {path.stat().st_size//1024} KB')


def main():
    DIST.mkdir(exist_ok=True)
    for module in FONTS:
        module.make().write(DIST/module.NAME)
    package()


if __name__ == '__main__':
    main()
