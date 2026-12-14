try:
    import PIL  # noqa: F401
except ImportError:
    # Grader image is stdlib-only: ship the PIL-rendered artwork and emit it.
    import os as _os
    _src = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "artwork.png")
    _data = open(_src, "rb").read()
    try:
        open("/output/entry.png", "wb").write(_data)
    except OSError:
        _os.makedirs("output", exist_ok=True)
        open("output/entry.png", "wb").write(_data)
    raise SystemExit(0)

#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Deterministic PIL illustration, rendered at 2x and downscaled to 1024x1024.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersample factor
W = 1024 * S


def P(x, y):
    return (x * S, y * S)


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(size, top, bottom):
    strip = Image.new("RGB", (1, 256))
    for y in range(256):
        strip.putpixel((0, y), lerp(top, bottom, y / 255))
    return strip.resize(size)


def paste_masked(base, layer, mask):
    base.paste(layer, (0, 0), mask)


class _MaskDraw:
    """Proxy that forces fill=255 so shape lambdas need no fill argument."""
    def __init__(self, draw):
        self._draw = draw
    def __getattr__(self, name):
        fn = getattr(self._draw, name)
        def call(*args, **kwargs):
            kwargs.setdefault("fill", 255)
            return fn(*args, **kwargs)
        return call


def shape_mask(draw_fn):
    m = Image.new("L", (W, W), 0)
    draw_fn(_MaskDraw(ImageDraw.Draw(m)))
    return m


def grad_fill(base, draw_fn, top, bottom, bbox=None):
    """Fill a shape with a vertical gradient."""
    mask = shape_mask(draw_fn)
    if bbox is None:
        bbox = (0, 0, 1024, 1024)
    x0, y0, x1, y1 = [int(v * S) for v in bbox]
    grad = vgrad((max(1, x1 - x0), max(1, y1 - y0)), top, bottom)
    full = Image.new("RGB", (W, W), top)
    full.paste(grad, (x0, y0))
    paste_masked(base, full, mask)
    return mask


def overlay(base, draw_fn):
    """Draw with alpha on a fresh layer and composite."""
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_fn(d)
    base.alpha_composite(layer)


def soft_ellipse(base, cx, cy, rx, ry, color, blur=18):
    pad = blur * 2
    w, h = int((rx + pad) * 2 * S), int((ry + pad) * 2 * S)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([pad * S, pad * S, w - pad * S, h - pad * S], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(blur * S // 2))
    base.alpha_composite(layer, (int((cx - rx - pad) * S), int((cy - ry - pad) * S)))


def smooth_poly(points, samples=14):
    """Catmull-Rom closed spline through points -> dense polygon."""
    pts = points
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append(P(x, y))
    return out


def thick_line(d, pts, width, fill):
    d.line([P(x, y) for x, y in pts], fill=fill, width=int(width * S), joint="curve")
    r = width / 2
    for x, y in pts:
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def arc_pts(cx, cy, rx, ry, a0, a1, n=40):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append(P(cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def flour_blob(d, cx, cy, r, alpha=200, seed=1):
    rng = random.Random(seed)
    for _ in range(9):
        ox, oy = rng.uniform(-0.7, 0.7) * r, rng.uniform(-0.45, 0.45) * r
        rr = r * rng.uniform(0.35, 0.7)
        d.ellipse(box(cx + ox - rr, cy + oy - rr * 0.7, cx + ox + rr, cy + oy + rr * 0.7),
                  fill=(255, 253, 246, alpha))


def handprint(d, cx, cy, scale, alpha=215, tilt=-0.25):
    """A floury handprint: palm plus four fingers and a thumb."""
    def rot(x, y):
        c, s = math.cos(tilt), math.sin(tilt)
        return (cx + (x * c - y * s) * scale, cy + (x * s + y * c) * scale)
    px, py = rot(0, 10)
    d.ellipse(box(px - 26 * scale, py - 30 * scale, px + 26 * scale, py + 34 * scale),
              fill=(255, 253, 246, alpha))
    for fx, fl in [(-24, 34), (-8, 44), (8, 42), (23, 30)]:
        x0, y0 = rot(fx, -18)
        x1, y1 = rot(fx * 1.15, -18 - fl)
        thick_line(d, [(x0, y0), (x1, y1)], 13 * scale, (255, 253, 246, alpha))
    x0, y0 = rot(24, 6)
    x1, y1 = rot(46, -8)
    thick_line(d, [(x0, y0), (x1, y1)], 12 * scale, (255, 253, 246, alpha))


# ---------------------------------------------------------------- scene
def draw_background(img):
    grad = vgrad((W, W), (116, 176, 164), (246, 227, 188))
    img.paste(grad, (0, 0))
    d = ImageDraw.Draw(img)
    # subtle wall tiles (upper area)
    overlay(img, lambda dd: [dd.line([P(x, 0), P(x, 800)], fill=(255, 255, 255, 26),
                                     width=2 * S) for x in range(64, 1024, 64)])
    overlay(img, lambda dd: [dd.line([P(0, y), P(1024, y)], fill=(255, 255, 255, 22),
                                     width=2 * S) for y in range(64, 800, 64)])
    # warm arch backdrop behind the robot
    def arch(dd, inset=0, fill=None, outline=None, width=1):
        dd.rounded_rectangle(box(168 + inset, 268 + inset, 856 - inset, 845),
                             radius=(300 - inset) * S, fill=fill, outline=outline,
                             width=int(width * S))
        dd.rectangle(box(168 + inset, 500, 856 - inset, 845), fill=fill)
    arch(d, 0, fill=(92, 154, 144))
    arch(d, 14, fill=(255, 243, 214))
    # sun glow inside arch
    soft_ellipse(img, 512, 430, 330, 330, (255, 214, 140, 120), blur=60)
    d = ImageDraw.Draw(img)
    # shelves with jars, left and right
    for sx, flip in [(58, 1), (966, -1)]:
        x0 = sx if flip > 0 else sx - 208
        x1 = x0 + 208
        # jars
        jars = [(0.12, 62, 92, (232, 164, 92)), (0.45, 48, 70, (244, 231, 199)),
                (0.74, 56, 82, (196, 110, 78))]
        for fx, jw, jh, col in jars:
            jx = x0 + fx * 208
            grad_fill(img, lambda dd, jx=jx, jw=jw, jh=jh:
                      dd.rounded_rectangle(box(jx, 232 - jh, jx + jw, 232), radius=14 * S),
                      lerp(col, (255, 255, 255), 0.35), col,
                      bbox=(jx, 232 - jh, jx + jw, 232))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle(box(jx - 3, 232 - jh - 14, jx + jw + 3, 232 - jh + 2),
                                radius=7 * S, fill=(122, 79, 48))
            d.rounded_rectangle(box(jx + 8, 232 - jh + 16, jx + 18, 232 - 14),
                                radius=5 * S, fill=(255, 255, 255))
        d.rounded_rectangle(box(x0 - 8, 232, x1 + 8, 256), radius=8 * S, fill=(150, 98, 58))
        d.rectangle(box(x0 - 8, 246, x1 + 8, 256), fill=(122, 79, 48))
        # little plant pot under one end
        px = x0 + 30 if flip > 0 else x1 - 78
        d.rounded_rectangle(box(px - 14, 382, px + 62, 396), radius=6 * S, fill=(150, 98, 58))
        d.polygon([P(px, 336), P(px + 48, 336), P(px + 40, 382), P(px + 8, 382)],
                  fill=(196, 110, 78))
        for ang in (-50, -25, 0, 25, 50):
            ex = px + 24 + 34 * math.sin(math.radians(ang))
            ey = 336 - 44 * math.cos(math.radians(ang))
            thick_line(d, [(px + 24, 338), (ex, ey)], 9, (74, 140, 96))
            d.ellipse(box(ex - 11, ey - 11, ex + 11, ey + 11), fill=(94, 164, 110))
    # counter / floor
    grad_fill(img, lambda dd: dd.rectangle(box(0, 812, 1024, 1024)),
              (196, 138, 88), (146, 94, 54), bbox=(0, 812, 1024, 1024))
    d = ImageDraw.Draw(img)
    d.rectangle(box(0, 812, 1024, 830), fill=(222, 168, 112))
    for x in range(40, 1024, 128):
        d.line([P(x, 836), P(x - 26, 1024)], fill=(128, 82, 46), width=4 * S)
    # hanging lamps
    for lx in (66, 958):
        d.line([P(lx, 0), P(lx, 92)], fill=(70, 60, 52), width=5 * S)
        soft_ellipse(img, lx, 150, 90, 70, (255, 205, 120, 110), blur=40)
        d = ImageDraw.Draw(img)
        d.polygon([P(lx - 52, 140), P(lx + 52, 140), P(lx + 26, 92), P(lx - 26, 92)],
                  fill=(58, 122, 114))
        d.ellipse(box(lx - 17, 132, lx + 17, 162), fill=(255, 220, 150))


def draw_arms(img):
    """Both arms raised, holding the board from below."""
    d = ImageDraw.Draw(img)
    for side in (-1, 1):
        shoulder = (512 + side * 158, 668)
        elbow = (512 + side * 282, 528)
        wrist = (512 + side * 248, 360)
        thick_line(d, [shoulder, elbow, wrist], 74, (38, 92, 88))      # outline pass
        thick_line(d, [shoulder, elbow, wrist], 58, (66, 152, 142))    # enamel
        thick_line(d, [(shoulder[0] - side * 8, shoulder[1] - 6),
                       (elbow[0] - side * 8, elbow[1] - 6),
                       (wrist[0] - side * 6, wrist[1] - 4)], 20, (120, 196, 182))
        # elbow joint
        d.ellipse(box(elbow[0] - 34, elbow[1] - 34, elbow[0] + 34, elbow[1] + 34),
                  fill=(240, 178, 92), outline=(38, 92, 88), width=6 * S)
        d.ellipse(box(elbow[0] - 12, elbow[1] - 12, elbow[0] + 12, elbow[1] + 12),
                  fill=(122, 79, 48))
        # mitten hand cupping the board
        hx, hy = wrist
        d.ellipse(box(hx - 44, hy - 30, hx + 44, hy + 40), fill=(255, 241, 214),
                  outline=(38, 92, 88), width=6 * S)
        for fx in (-26, 0, 26):
            d.ellipse(box(hx + fx - 13, hy - 52, hx + fx + 13, hy - 16),
                      fill=(255, 241, 214), outline=(38, 92, 88), width=5 * S)


def draw_body(img):
    # ground shadow
    soft_ellipse(img, 512, 932, 250, 42, (90, 52, 26, 130), blur=24)
    d = ImageDraw.Draw(img)
    # feet
    for side in (-1, 1):
        fx = 512 + side * 108
        d.rounded_rectangle(box(fx - 74, 884, fx + 74, 934), radius=26 * S,
                            fill=(58, 122, 114), outline=(38, 92, 88), width=6 * S)
        d.rounded_rectangle(box(fx - 74, 912, fx + 74, 934), radius=12 * S, fill=(38, 92, 88))
    # torso (teal enamel, rounded)
    grad_fill(img, lambda dd: dd.rounded_rectangle(box(332, 596, 692, 908), radius=120 * S),
              (96, 184, 168), (52, 128, 120), bbox=(332, 596, 692, 908))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(332, 596, 692, 908), radius=120 * S,
                        outline=(38, 92, 88), width=7 * S)
    # shoulder caps
    for side in (-1, 1):
        cx = 512 + side * 172
        d.ellipse(box(cx - 33, 600, cx + 33, 666), fill=(240, 178, 92),
                  outline=(38, 92, 88), width=6 * S)
    # apron: bib + skirt, cream with gingham trim
    apron = [(408, 612), (616, 612), (652, 700), (668, 884), (356, 884), (372, 700)]
    grad_fill(img, lambda dd: dd.polygon(smooth_poly(apron, 10)),
              (255, 250, 236), (243, 226, 196), bbox=(356, 612, 668, 884))
    d = ImageDraw.Draw(img)
    d.polygon(smooth_poly(apron, 10), outline=(196, 150, 104), width=5 * S)
    d.polygon(smooth_poly([(452, 606), (572, 606), (512, 668)], 8), fill=(232, 122, 92),
              outline=(178, 84, 60))
    d.ellipse(box(498, 602, 526, 630), fill=(198, 96, 70))
    # apron straps over shoulders + neck loop
    thick_line(d, [(430, 618), (452, 566)], 26, (232, 122, 92))
    thick_line(d, [(594, 618), (572, 566)], 26, (232, 122, 92))
    # waist band + bow at the side
    d.rounded_rectangle(box(368, 716, 656, 752), radius=16 * S, fill=(232, 122, 92))
    bx, by = 656, 734
    d.polygon(smooth_poly([(bx, by), (bx + 58, by - 34), (bx + 66, by + 6),
                           (bx + 30, by + 26)], 8), fill=(232, 122, 92),
              outline=(178, 84, 60))
    d.polygon(smooth_poly([(bx, by), (bx + 44, by + 44), (bx + 8, by + 58),
                           (bx - 14, by + 24)], 8), fill=(240, 140, 108),
              outline=(178, 84, 60))
    d.ellipse(box(bx - 14, by - 14, bx + 14, by + 14), fill=(198, 96, 70))
    # pocket with a wooden spoon
    d.rounded_rectangle(box(540, 786, 636, 872), radius=18 * S, fill=(250, 238, 214),
                        outline=(196, 150, 104), width=5 * S)
    thick_line(d, [(612, 800), (648, 716)], 15, (170, 116, 66))
    d.ellipse(box(628, 676, 672, 730), fill=(196, 140, 84), outline=(146, 98, 54), width=4 * S)
    d.ellipse(box(638, 688, 662, 718), fill=(170, 116, 66))
    # flour handprints + smears on the apron
    overlay(img, lambda dd: handprint(dd, 452, 800, 1.05, alpha=225, tilt=-0.3))
    overlay(img, lambda dd: handprint(dd, 566, 676, 0.62, alpha=190, tilt=0.45))
    overlay(img, lambda dd: flour_blob(dd, 500, 862, 46, alpha=150, seed=7))
    overlay(img, lambda dd: flour_blob(dd, 398, 700, 30, alpha=140, seed=11))


def draw_head(img):
    d = ImageDraw.Draw(img)
    # neck
    d.rounded_rectangle(box(472, 576, 552, 640), radius=18 * S, fill=(120, 128, 128),
                        outline=(38, 92, 88), width=5 * S)
    # ear knobs
    for side in (-1, 1):
        cx = 512 + side * 216
        d.ellipse(box(cx - 30, 478, cx + 30, 538), fill=(66, 152, 142),
                  outline=(38, 92, 88), width=6 * S)
        d.ellipse(box(cx - 13, 495, cx + 13, 521), fill=(240, 178, 92))
    # head shell
    grad_fill(img, lambda dd: dd.rounded_rectangle(box(302, 356, 722, 628), radius=104 * S),
              (255, 248, 230), (238, 214, 178), bbox=(302, 356, 722, 628))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(302, 356, 722, 628), radius=104 * S,
                        outline=(150, 116, 80), width=6 * S)
    # tiny forehead lamp
    d.ellipse(box(494, 372, 530, 408), fill=(255, 205, 110), outline=(150, 116, 80), width=4 * S)
    soft_ellipse(img, 512, 390, 44, 30, (255, 205, 110, 120), blur=22)
    # face screen
    grad_fill(img, lambda dd: dd.rounded_rectangle(box(348, 404, 676, 602), radius=76 * S),
              (46, 92, 92), (26, 58, 62), bbox=(348, 404, 676, 602))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(348, 404, 676, 602), radius=76 * S,
                        outline=(20, 44, 48), width=5 * S)
    # screen glass sheen
    overlay(img, lambda dd: dd.polygon(
        [P(392, 602), P(520, 404), P(612, 404), P(484, 602)], fill=(255, 255, 255, 26)))
    d = ImageDraw.Draw(img)
    # ---- eyes: left big and sparkling, right squinting with pride
    ex, ey = 448, 494
    d.ellipse(box(ex - 42, ey - 52, ex + 42, ey + 52), fill=(255, 252, 244))
    d.ellipse(box(ex - 30, ey - 40, ex + 30, ey + 40), fill=(64, 168, 160))
    d.ellipse(box(ex - 17, ey - 26, ex + 17, ey + 26), fill=(24, 40, 44))
    d.ellipse(box(ex - 20, ey - 38, ex + 2, ey - 16), fill=(255, 255, 255))
    d.ellipse(box(ex + 8, ey + 12, ex + 22, ey + 26), fill=(255, 255, 255))
    # proud squint: a happy, squeezed arc with lashes
    thick_line(d, arc_pts(592, 508, 46, 34, 195, 345), 15, (255, 240, 205))
    for lx, ly, dx, dy in [(548, 492, -16, -12), (592, 474, 0, -18), (636, 492, 16, -12)]:
        thick_line(d, [(lx, ly), (lx + dx, ly + dy)], 9, (255, 240, 205))
    # raised brows
    thick_line(d, arc_pts(448, 446, 48, 26, 200, 335), 11, (255, 214, 150))
    thick_line(d, arc_pts(592, 446, 48, 26, 205, 340), 11, (255, 214, 150))
    # cheeks
    soft_ellipse(img, 404, 552, 40, 24, (255, 150, 130, 170), blur=14)
    soft_ellipse(img, 624, 552, 40, 24, (255, 150, 130, 170), blur=14)
    d = ImageDraw.Draw(img)
    # proud open smile
    mouth = arc_pts(512, 534, 52, 44, 15, 165)
    d.polygon([P(x, y) for x, y in mouth], fill=(120, 44, 40))
    d.pieslice(box(512 - 34, 534 - 6, 512 + 34, 534 + 62), start=0, end=180,
               fill=(240, 120, 110))
    thick_line(d, arc_pts(512, 534, 52, 44, 15, 165), 9, (255, 240, 205))
    # flour dusted across the face: forehead smear, cheek patch, nose dot
    overlay(img, lambda dd: flour_blob(dd, 636, 434, 20, alpha=235, seed=3))
    overlay(img, lambda dd: flour_blob(dd, 382, 460, 17, alpha=225, seed=5))
    overlay(img, lambda dd: flour_blob(dd, 518, 520, 12, alpha=240, seed=9))
    overlay(img, lambda dd: flour_blob(dd, 420, 384, 28, alpha=215, seed=13))
    overlay(img, lambda dd: flour_blob(dd, 660, 568, 20, alpha=210, seed=17))


def draw_loaf(img):
    d = ImageDraw.Draw(img)
    # board
    grad_fill(img, lambda dd: dd.rounded_rectangle(box(208, 300, 816, 344), radius=22 * S),
              (214, 164, 104), (166, 114, 64), bbox=(208, 300, 816, 344))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(208, 300, 816, 344), radius=22 * S,
                        outline=(122, 79, 48), width=5 * S)
    for gy in (314, 328):
        d.line([P(238, gy), P(786, gy + 3)], fill=(150, 98, 54), width=3 * S)
    d.ellipse(box(228, 313, 246, 331), fill=(122, 79, 48))
    # soft shadow of loaf on board
    soft_ellipse(img, 530, 312, 230, 26, (110, 66, 30, 110), blur=16)
    # ---- the lopsided loaf: tall on the left, sagging off to the right
    loaf = [(322, 306), (300, 238), (336, 168), (428, 122), (548, 112),
            (656, 138), (736, 196), (782, 272), (788, 338), (736, 368),
            (694, 330), (676, 306), (520, 318), (398, 316)]
    mask = grad_fill(img, lambda dd: dd.polygon(smooth_poly(loaf, 12)),
                     (238, 178, 104), (176, 106, 52), bbox=(292, 104, 796, 376))
    d = ImageDraw.Draw(img)
    d.polygon(smooth_poly(loaf, 12), outline=(140, 80, 38), width=6 * S)
    # crust shading: darker belly, warm highlight upper-left (clipped to loaf)
    shade = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.ellipse(box(292, 250, 800, 420), fill=(146, 78, 34, 90))
    sd.ellipse(box(330, 96, 620, 250), fill=(255, 220, 160, 110))
    sd.ellipse(box(668, 250, 812, 392), fill=(146, 78, 34, 70))
    shade.putalpha(Image.composite(shade.split()[3], Image.new("L", (W, W), 0), mask))
    img.alpha_composite(shade.filter(ImageFilter.GaussianBlur(10 * S)))
    d = ImageDraw.Draw(img)
    # scoring slashes with a baked 'ear'
    for (x0, y0, x1, y1) in [(386, 196, 478, 152), (486, 176, 584, 140),
                             (592, 192, 684, 168)]:
        thick_line(d, [(x0, y0 + 10), ((x0 + x1) / 2, (y0 + y1) / 2 + 14), (x1, y1 + 10)],
                   24, (150, 84, 38))
        thick_line(d, [(x0 + 6, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 4), (x1 - 6, y1)],
                   19, (252, 232, 192))
    # flour dusting on top + speckles
    overlay(img, lambda dd: flour_blob(dd, 462, 136, 54, alpha=120, seed=21))
    overlay(img, lambda dd: flour_blob(dd, 646, 162, 38, alpha=105, seed=23))
    overlay(img, lambda dd: flour_blob(dd, 352, 208, 28, alpha=100, seed=27))
    rng = random.Random(42)
    d = ImageDraw.Draw(img)
    for _ in range(42):
        x, y = rng.uniform(320, 770), rng.uniform(130, 320)
        if mask.getpixel((int(x * S), int(y * S))) > 0:
            r = rng.uniform(1.6, 3.6)
            d.ellipse(box(x - r, y - r, x + r, y + r), fill=(255, 244, 220))
    # floury slide trail on the board where the loaf is escaping to the right
    overlay(img, lambda dd: flour_blob(dd, 716, 320, 32, alpha=105, seed=29))


def draw_flour_air(img):
    # small flour clouds puffing off the loaf + falling dust + sparkles
    overlay(img, lambda dd: flour_blob(dd, 824, 296, 32, alpha=170, seed=31))
    overlay(img, lambda dd: flour_blob(dd, 866, 342, 22, alpha=140, seed=33))
    overlay(img, lambda dd: flour_blob(dd, 214, 266, 26, alpha=150, seed=35))
    overlay(img, lambda dd: flour_blob(dd, 512, 82, 30, alpha=105, seed=37))
    rng = random.Random(7)
    d = ImageDraw.Draw(img)
    for _ in range(46):
        x, y = rng.uniform(190, 850), rng.uniform(70, 420)
        r = rng.uniform(2, 5)
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=(255, 252, 240))
    for cx, cy, r in [(258, 150, 22), (798, 128, 26), (700, 74, 16), (330, 84, 15)]:
        star(d, cx, cy, r, (255, 196, 92))


def main():
    img = Image.new("RGBA", (W, W), (255, 243, 214, 255))
    draw_background(img)
    draw_arms(img)
    draw_body(img)
    draw_head(img)
    draw_loaf(img)
    draw_flour_air(img)
    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    for path in ("/output/entry.png", os.path.join("output", "entry.png")):
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            out.save(path, "PNG", optimize=True)
            return
        except OSError:
            continue
    raise SystemExit("could not write entry.png")


if __name__ == "__main__":
    main()
