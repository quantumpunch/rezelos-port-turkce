"""Turkish copies of the few pictures with Japanese written into them (list: analysis/translations/tr/resim-yazilari.md).

    .venv/Scripts/python.exe -I -B -X utf8 viewer/tools/translate_images.py [note] [logo]
    .venv/Scripts/python.exe -I -B -X utf8 viewer/tools/translation.py build          (lists the copies in common.json)

Reads the game's pictures in viewer/public and writes the copies to viewer/public/data/tr/images/<the same path>; the
originals stay as they are. Both folders hold the game's art and are not tracked: this script is what makes the copies again.
The letters are drawn here, stroke by stroke, so no font is needed.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PUBLIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public')
OUT = os.path.join(PUBLIC, 'data', 'tr', 'images')


def load(path):
    return np.array(Image.open(os.path.join(PUBLIC, path)).convert('RGB'))


def save(path, rgb):
    to = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(to), exist_ok=True)
    Image.fromarray(rgb).save(to, **({'quality': 95, 'subsampling': 0} if to.endswith('.jpg') else {}))
    print(path)


def mix(under, over, alpha):
    a = np.asarray(alpha, np.float32)[..., None]
    return np.clip(under * (1 - a) + np.asarray(over, np.float32) * a, 0, 255)


# ---- Subaru's note: 「ナツキ・スバル 参上!!」, a pen on paper ----
# Pen strokes of a letter: x to the right and y up from the baseline, a small letter 1 high; 'c' strokes are curves through
# their points, 'l' strokes are straight. The last number is the way to the next letter.
PEN = {
    'N': (['l', (0, 0), (.12, 1.7)], ['l', (.12, 1.7), (.7, .02)], ['l', (.7, .04), (.84, 1.76)], 1.12),
    'S': (['c', (.82, 1.5), (.52, 1.72), (.16, 1.42), (.4, .98), (.74, .55), (.48, .03), (0, .2)], 1.0),
    'a': (['c', (.62, .86), (.36, 1.0), (.06, .58), (.1, .1), (.34, .06), (.62, .72)], ['c', (.66, .98), (.6, .3), (.78, 0)], .95),
    'b': (['l', (.08, 1.7), (.02, .02)], ['c', (.05, .55), (.36, .98), (.64, .6), (.42, .05), (.02, .08)], .86),
    'd': (['c', (.6, .84), (.32, .98), (.04, .5), (.24, .02), (.57, .4)], ['l', (.72, 1.7), (.58, 0)], .92),
    'h': (['l', (.1, 1.7), (.02, 0)], ['c', (.04, .5), (.34, .98), (.56, .72), (.58, 0)], .86),
    'i': (['l', (.08, .98), (.02, 0)], ['l', (.13, 1.42), (.11, 1.3)], .4),
    'ı': (['l', (.08, .98), (.02, 0)], .4),
    'k': (['l', (.1, 1.7), (.01, 0)], ['l', (.62, 1.0), (.05, .46)], ['l', (.2, .58), (.66, 0)], .84),
    'l': (['l', (.1, 1.7), (.02, 0)], .4),
    'n': (['l', (.07, .98), (.01, 0)], ['c', (.03, .5), (.33, .98), (.55, .72), (.56, 0)], .84),
    'r': (['l', (.07, .98), (.01, 0)], ['c', (.03, .5), (.24, .9), (.52, .94)], .66),
    's': (['c', (.58, .86), (.32, 1.0), (.1, .78), (.34, .52), (.56, .26), (.36, .01), (0, .12)], .76),
    't': (['c', (.3, 1.5), (.18, .3), (.32, .01), (.58, .14)], ['l', (0, .98), (.6, 1.04)], .76),
    'u': (['c', (.04, 1.0), (.04, .28), (.28, .02), (.58, .5)], ['c', (.64, 1.0), (.58, .3), (.76, 0)], .92),
    'z': (['l', (.02, .96), (.62, 1.0)], ['l', (.62, 1.0), (0, .03)], ['l', (0, .03), (.66, .05)], .84),
    ' ': (.62,),
}


def curve(points, straight):
    p = np.array(points, np.float32)
    if straight:
        return np.linspace(p[0], p[1], 24)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])            # Catmull-Rom through every point
    t = np.linspace(0, 1, 16)[:, None]
    return np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
                      for a, b, c, d in zip(p, p[1:], p[2:], p[3:])])


def write_line(ink, text, start, size, slope, slant, over, rng):
    """`text` from the picture's point `start`, small letters `size` high, along a line falling by `slope`."""
    draw, x = ImageDraw.Draw(ink), 0
    for ch in text:
        *strokes, step = PEN[ch]
        lift, grow = rng.normal(0, .035), rng.normal(1, .035)
        for kind, *points in strokes:
            q = curve([(px + rng.normal(0, .012), py + rng.normal(0, .012)) for px, py in points], kind == 'l') * grow
            u, v = q[:, 0] + q[:, 1] * slant + x, q[:, 1] + lift
            px, py = start[0] + size * u, start[1] + size * (u * slope - v)
            press = rng.uniform(1.3, 2.0)                              # half the pen's width, thinner where it is lifted
            along = np.concatenate([[0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))])
            for d in np.arange(0, along[-1], .3):
                r = over * press * (1.05 - .4 * d / along[-1])
                a, b = over * np.interp(d, along, px), over * np.interp(d, along, py)
                draw.ellipse([a - r, b - r, a + r, b + r], fill=255)
        x += step


def note():
    page = load('pic/adv_pic_105002.png')
    h, w = page.shape[:2]
    # the strokes to take out: darker than the paper around them, inside the text's outline (the 「!!」 and the pen stay)
    area = np.zeros((h, w), np.uint8)
    cv2.fillPoly(area, [np.array([(70, 300), (450, 350), (660, 440), (948, 482), (940, 560), (860, 610), (680, 690), (664, 790),
                                  (490, 800), (330, 740), (330, 620), (70, 460)])], 255)
    clean, over = without_strokes(page, area, 41, 7), 4
    ink, rng = Image.new('L', (w * over, h * over)), np.random.default_rng(7)
    write_line(ink, 'Natsuki Subaru', (84, 440), 71, .2, .22, over, rng)
    write_line(ink, 'huzurlarınızda', (112, 638), 57, .2, .22, over, rng)
    ink = np.asarray(ink.resize((w, h), Image.BOX).filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
    save('pic/adv_pic_105002.png', mix(clean, PEN_COLOUR, ink * .88).round().astype(np.uint8))
    # the scene list's pictures are cut out of the same frame
    for scene, fit in SCENES.items():
        small, fit = load(f'ui/story/sc/{scene}.jpg'), np.float32(fit)
        size, scale = (small.shape[1], small.shape[0]), fit[0, 0]
        thin = np.clip(cv2.GaussianBlur(ink, (0, 0), .4 / scale) * 1.7, 0, 1) if scale < .5 else ink
        clean = without_strokes(small, cv2.warpAffine(area, fit, size, flags=cv2.INTER_NEAREST), 11 if scale < .5 else 31, 3 if scale < .5 else 5)
        save(f'ui/story/sc/{scene}.jpg', mix(clean, PEN_COLOUR, .88 * cv2.warpAffine(thin, fit, size)).round().astype(np.uint8))


def without_strokes(page, area, around, wide):
    """The page with what is darker than the paper around it filled in, inside `area`."""
    grey, paper = (cv2.cvtColor(x, cv2.COLOR_RGB2GRAY).astype(np.float32) for x in (page, cv2.medianBlur(page, around)))
    dark = ((paper - grey > 6) & (area > 0)).astype(np.uint8) * 255
    return cv2.inpaint(page, cv2.dilate(dark, np.ones((wide, wide), np.uint8)), 5, cv2.INPAINT_TELEA).astype(np.float32)


PEN_COLOUR = (72, 72, 58)
SCENES = {                               # where the page lies in each picture (matched with SIFT)
    20220040: [[.2207, .0002, 149.34], [-.0002, .2207, -18.53]],
    20249040: [[.7363, -.0002, -392.48], [.0002, .7363, -522.91]],
}

# ---- the title of the game in the game: 「勇者エミリア」, a pixel-art logo over a sword ----
# Block letters 100 high: outlines, then the hole; the first number is the width.
BLOCK = {
    'K': (48, [(0, 0), (16, 0), (16, 38), (30, 0), (47, 0), (30, 48), (48, 100), (31, 100), (16, 60), (16, 100), (0, 100)]),
    'A': (46, [(0, 100), (0, 12), (8, 0), (38, 0), (46, 12), (46, 100), (31, 100), (31, 72), (15, 72), (15, 100)],
          [(15, 20), (31, 20), (31, 52), (15, 52)]),
    'H': (46, [(0, 0), (15, 0), (15, 40), (31, 40), (31, 0), (46, 0), (46, 100), (31, 100), (31, 60), (15, 60), (15, 100), (0, 100)]),
    'R': (47, [(0, 0), (38, 0), (46, 10), (46, 46), (38, 56), (47, 100), (31, 100), (23, 62), (15, 62), (15, 100), (0, 100)],
          [(15, 19), (31, 19), (31, 44), (15, 44)]),
    'M': (62, [(0, 0), (16, 0), (31, 42), (46, 0), (62, 0), (62, 100), (47, 100), (47, 46), (36, 78), (26, 78), (15, 46), (15, 100), (0, 100)]),
    'N': (48, [(0, 0), (15, 0), (33, 50), (33, 0), (48, 0), (48, 100), (33, 100), (15, 50), (15, 100), (0, 100)]),
    'E': (40, [(0, 0), (40, 0), (40, 20), (16, 20), (16, 40), (36, 40), (36, 59), (16, 59), (16, 80), (40, 80), (40, 100), (0, 100)]),
    'İ': (17, [(0, 0), (17, 0), (17, 17), (0, 17)], None, [(0, 36), (17, 36), (17, 100), (0, 100)]),
    'L': (39, [(0, 0), (16, 0), (16, 80), (39, 80), (39, 100), (0, 100)]),
}
DOT = 2.32                               # a pixel of the logo's art in pixels of the picture


def logo():
    page = load('gallery/memory/59900290.jpg')
    x0, y0, x1, y1 = 0, 470, 800, 780
    art = page[y0:y1, x0:x1].copy()
    h, w = art.shape[:2]
    at = np.array([x0, y0], np.float32)
    region = lambda points: cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(np.float32(points) - at)], 255) > 0

    # 1. the picture without the old letters and their board: the frame and the margin continued, the scene filled in
    old = region([(66, 588), (108, 574), (214, 576), (240, 582), (312, 591), (328, 605), (384, 607), (460, 607), (545, 600), (590, 596),
                  (604, 583), (632, 579), (744, 569), (777, 584), (777, 608), (756, 677), (700, 706), (692, 724), (676, 730), (552, 708),
                  (300, 708), (205, 718), (126, 730), (106, 714), (94, 686), (76, 632)])
    frame = 678 - y0                                                  # the frame's lower edge starts here
    bare = art.copy()
    bare[:frame] = cv2.inpaint(art[:frame], old[:frame].astype(np.uint8) * 255, 4, cv2.INPAINT_TELEA)
    under = old[frame:] & (np.arange(w) > 90)                          # the edge and the margin, as they run on further right
    bare[frame:][under] = np.broadcast_to(page[678:y1, 960:961], (h - frame, w, 3))[under]
    tile = art[708 - y0:738 - y0, 394:441]                             # the blade below the letters, repeated behind them
    for y in range(607, 708):
        bare[y - y0, 394:441] = tile[(y - 708) % len(tile)]

    # 2. the letters, drawn small and enlarged dot by dot like the original
    sw, sh = int(np.ceil(w / DOT)), int(np.ceil(h / DOT))
    text, gap, space = 'KAHRAMAN EMİLİA', 7, 25
    total = sum(space - gap if c == ' ' else BLOCK[c][0] + gap for c in text) - gap
    over = 8

    def place(points, x, grow=0., drop=0.):
        """From the line of letters to the picture: a board that leans out and widens to both sides."""
        u, v = (np.float32(points) + [x, 0]).T / [[total], [100]]
        side = (2 * u - 1) ** 2
        top, low = 612 - side * (22 + 14 * u), 694 + 7 * side
        px = (106 + 638 * u) * (1 - v) + (150 + 530 * u) * v
        py = top * (1 - v) + low * v
        px, py = 422 + (px - 422) * (1 + grow), py + drop
        return np.stack([px - x0, py - y0], 1) / DOT

    def draw(**shift):
        im = Image.new('L', (sw * over, sh * over))
        d, x = ImageDraw.Draw(im), 0
        fill = lambda pts, v: d.polygon([tuple(p) for p in place(pts, x, **shift) * over], fill=v)
        for c in text:
            if c == ' ':
                x += space - gap
                continue
            width, outline, *rest = BLOCK[c]
            fill(outline, 255)
            for i, part in enumerate(rest):
                if part:
                    fill(part, 0 if i == 0 else 255)
            x += width + gap
        return np.asarray(im.resize((sw, sh), Image.BOX)) > 127

    grow = lambda m, n: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))) > 0
    moved = lambda m, dx, dy: cv2.warpAffine(m.astype(np.uint8), np.float32([[1, 0, dx], [0, 1, dy]]), (sw, sh)) > 0
    face = draw()
    # the crevices between and inside the letters are dark, so the gold line runs around the words and not around every stroke
    navy = grow(cv2.morphologyEx(face.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0, 1)
    n, part, size, _ = cv2.connectedComponentsWithStats((~navy).astype(np.uint8), connectivity=4)
    navy |= np.isin(part, [i for i in range(1, n) if size[i, 4] < 60])
    gold = grow(navy, 2)
    out = np.zeros((sh, sw, 3), np.float32)
    wood, steps = np.zeros((sh, sw), bool), 14
    for i in range(steps, 0, -1):                                      # the board's thickness, from its back to its front
        layer = grow(draw(grow=.066 * i / steps, drop=16 * i / steps), 3)
        layer = cv2.morphologyEx(layer.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
        edge = layer & ~moved(layer, 0, -1)                            # the sides that face down are darker
        out[layer] = (116, 52, 2)
        out[edge | (layer & (i % 5 == 0) & (np.arange(sw)[None, :] * 7 % 11 < 4))] = (62, 22, 0)
        wood |= layer
    grain = np.random.default_rng(3).random((sh, sw)) < .05
    out[wood & grain] = (84, 34, 0)
    out[grow(gold, 1) & wood] = (42, 14, 0)
    solid = wood | gold
    rim = grow(solid, 1) & ~solid
    out[rim] = (24, 6, 2)
    out[gold] = (255, 221, 30)
    out[navy] = (4, 6, 74)
    out[face] = (16, 56, 226)
    out[face & ~moved(face, 1, 0)] = out[face & ~moved(face, 0, 1)] = (62, 136, 255)
    out[face & (~moved(face, -1, 0) | ~moved(face, 0, -1))] = (6, 20, 176)
    solid |= rim

    # 3. laid over the bare picture, with the old one's soft glow, and the star on top again
    fit = np.float32([[DOT, 0, (DOT - 1) / 2], [0, DOT, (DOT - 1) / 2]])
    fine = lambda a, how: cv2.warpAffine(np.asarray(a, np.float32), fit, (w, h), flags=how)
    cover = cv2.GaussianBlur(fine(solid, cv2.INTER_NEAREST), (0, 0), .45)
    halo = np.clip(cv2.GaussianBlur(cv2.dilate(fine(solid, cv2.INTER_NEAREST), np.ones((5, 5))), (0, 0), 2.2), 0, 1)
    paint = cv2.GaussianBlur(fine(np.where(solid[..., None], out, (24, 6, 2)), cv2.INTER_NEAREST), (0, 0), .45)
    done = mix(mix(bare, (214, 190, 96), halo * .62), paint, cover)
    star = region([(94, 495), (104, 495), (110, 575), (118, 583), (110, 598), (105, 676), (93, 676), (89, 596), (9, 592), (9, 580), (88, 575)])
    whole = art.copy()
    whole[:, 100:190] = art[:, 98:8:-1]                                # its right arm ran into the old letters: the left one, mirrored
    star |= region([(100, 574), (110, 575), (189, 580), (189, 592), (110, 597), (100, 598)])
    star = cv2.GaussianBlur(star.astype(np.float32), (0, 0), .6)
    page[y0:y1, x0:x1] = mix(done, whole, star).round().astype(np.uint8)
    save('gallery/memory/59900290.jpg', page)


if __name__ == '__main__':
    for job in sys.argv[1:] or ['note', 'logo']:
        {'note': note, 'logo': logo}[job]()
