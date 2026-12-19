"""Szettkép összeállítása 1000x1000 fehér vászonra átlátszó gyártói PNG-kből.
Használat: compose_kit.py OUT --tool T.png [--container C.png] [--battery B.png --nbat 2] [--charger CH.png]
"""
import argparse
from PIL import Image, ImageFilter, ImageDraw, ImageChops

S = 1000

def load(p):
    im = Image.open(p).convert('RGBA')
    a = im.split()[3].point(lambda v: 0 if v < 40 else v)
    # fehér (nem átlátszó) háttér eltávolítása: a széltől elérhető közel-fehér/átlátszó terület = háttér
    r, g, b, _ = im.split()
    light = ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: 255 if v > 238 else 0)
    bgc = ImageChops.lighter(light, a.point(lambda v: 255 if v == 0 else 0))
    w, h = im.size
    step = max(1, w // 60)
    for x in list(range(0, w, step)) + [w - 1]:
        for y in (0, h - 1):
            if bgc.getpixel((x, y)) == 255: ImageDraw.floodfill(bgc, (x, y), 128)
    for y in list(range(0, h, step)) + [h - 1]:
        for x in (0, w - 1):
            if bgc.getpixel((x, y)) == 255: ImageDraw.floodfill(bgc, (x, y), 128)
    bgmask = bgc.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(3))
    a = ImageChops.subtract(a, bgmask)
    im.putalpha(a)
    return im.crop(a.getbbox())

def fit(im, w, h):
    r = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)

def paste(canvas, im, x, y, shadow=True):
    if shadow:
        a = im.split()[3].point(lambda v: int(v * 0.25))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a)
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        canvas.alpha_composite(sh, (int(x + 8), int(y + 12)))
    canvas.alpha_composite(im, (int(x), int(y)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--tool', required=True)
    ap.add_argument('--container'); ap.add_argument('--battery'); ap.add_argument('--nbat', type=int, default=0)
    ap.add_argument('--charger')
    a = ap.parse_args()
    cv = Image.new('RGBA', (S, S), (255, 255, 255, 255))
    tool = load(a.tool)
    vertical = tool.height > tool.width * 1.3
    small = []
    if a.charger: small.append(load(a.charger))
    if a.battery: small += [load(a.battery)] * a.nbat
    # konténer hátul, középen felül
    if a.container:
        c = fit(load(a.container), 660, 560)
        paste(cv, c, S - 60 - c.width, 60)
        cbottom = 60 + c.height
    else:
        cbottom = 0
    # gép elöl, a konténer alsó részére lógva
    if vertical:
        t = fit(tool, 340, 820)
        paste(cv, t, 90, S - 60 - t.height)
    else:
        t = fit(tool, 780, 440)
        y = S - 60 - t.height - (150 if small else 40)
        if cbottom: y = min(y, cbottom - int(t.height * 0.45))
        paste(cv, t, 50, y)
    # töltő és akkuk legelöl, alul jobbra
    if small:
        slot = min(200, 520 // len(small))
        x = S - 50
        maxh = max(fit(im, slot, 210).height for im in small)
        base = S - 50
        if cbottom and vertical: base = min(base, cbottom + 40 + maxh)
        for im in reversed(small):
            f = fit(im, slot, 210)
            x -= f.width - 15
            yb = base - f.height
            paste(cv, f, x, yb)
            x -= 30
    # tartalom középre igazítása
    bb = cv.convert('RGB').point(lambda v: 255 - v).getbbox()
    out = Image.new('RGB', (S, S), 'white')
    crop = cv.crop(bb).convert('RGB')
    crop = fit(crop.convert('RGBA'), 920, 920).convert('RGB')
    out.paste(crop, ((S - crop.width) // 2, (S - crop.height) // 2))
    out.save(a.out, quality=90)

main()
