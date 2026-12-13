"""Render docs/assets/demo.gif: a click on a pinned button, the fan springs open, fisheye hover, the fan folds away.

Drawn with Pillow in the style of docs/assets/preview.png, animated with Foldy's own spring (foldy.util.spring_step and
the constants in foldy/constants.py), so it moves like the real fan. Run:  py -3 packaging\\make_demo_gif.py"""
import math, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from foldy.constants import C_CLOSE, C_OPEN, K, STAG_CLOSE, STAG_OPEN   # noqa: E402
from foldy.util import spring_step                                    # noqa: E402

W, H, SS, FPS, DUR = 760, 450, 2, 20, 6.4          # output size, supersampling, frame rate, seconds
OUT = os.path.join(ROOT, "docs", "assets", "demo.gif")
FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def font(name, size, fallback="arial.ttf"):
    for n in (name, fallback):
        try:
            return ImageFont.truetype(os.path.join(FONTS, n), size * SS)
        except OSError:
            pass
    return ImageFont.load_default()


F_LABEL, F_BOLD, F_SYM = font("segoeui.ttf", 13), font("segoeuib.ttf", 13), font("seguisym.ttf", 70)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def rr(d, box, r, **kw):
    d.rounded_rectangle([v * SS for v in box], r * SS, **kw)


# ---------------------------------------------------------------- static art
def background():
    small = Image.new("RGB", (76, 41), (12, 15, 28))
    d = ImageDraw.Draw(small)
    d.ellipse([-14, -12, 34, 22], fill=(32, 72, 150))        # blue, top left
    d.ellipse([46, 4, 86, 34], fill=(70, 46, 130))           # purple, right
    d.ellipse([14, 30, 66, 56], fill=(12, 70, 76))           # teal, bottom
    return small.filter(ImageFilter.GaussianBlur(7)).resize((W * SS, H * SS), Image.Resampling.BICUBIC)


def icon(kind):
    """One file icon on a 160 px canvas with a soft shadow."""
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def page(band=None):
        d.polygon([(32, 8), (104, 8), (130, 34), (130, 152), (32, 152)], fill=(240, 242, 247))
        d.polygon([(104, 8), (104, 34), (130, 34)], fill=(196, 202, 214))
        if band:
            d.rectangle([24, 96, 116, 128], fill=band)
            d.text((70, 112), "PDF", font=ImageFont.truetype(os.path.join(FONTS, "segoeuib.ttf"), 24)
                   if os.path.exists(os.path.join(FONTS, "segoeuib.ttf")) else None, fill="white", anchor="mm")
        else:
            for y in (70, 90, 110):
                d.rounded_rectangle([50, y, 112 if y != 110 else 92, y + 8], 4, fill=(136, 144, 162))
    if kind == "pdf":
        page(band=(222, 56, 56))
    elif kind == "doc":
        page()
    elif kind == "zip":
        d.rounded_rectangle([34, 10, 126, 150], 14, fill=(244, 180, 60))
        for k, y in enumerate(range(18, 110, 12)):
            x = 72 if k % 2 else 82
            d.rectangle([x, y, x + 10, y + 6], fill=(150, 96, 20))
        d.rounded_rectangle([68, 108, 92, 138], 6, fill=(150, 96, 20))
    elif kind == "img":
        d.rounded_rectangle([12, 26, 148, 134], 14, fill=(58, 132, 240))
        d.ellipse([34, 40, 58, 64], fill=(255, 214, 90))
        d.polygon([(12, 120), (62, 70), (102, 112), (124, 92), (148, 116), (148, 134), (12, 134)], fill=(28, 70, 170))
    elif kind == "exe":
        d.rounded_rectangle([14, 14, 146, 146], 18, fill=(31, 36, 48))
        for pts in (((70, 52), (46, 80), (70, 108)), ((90, 52), (114, 80), (90, 108))):
            d.line(pts, fill=(64, 196, 255), width=12, joint="curve")
    elif kind == "mp3":
        d.ellipse([14, 14, 146, 146], fill=(132, 72, 220))
        d.text((80, 84), "\u266b", font=F_SYM.font_variant(size=84), fill="white", anchor="mm")
    elif kind == "mp4":
        d.rounded_rectangle([12, 30, 148, 130], 14, fill=(214, 52, 92))
        d.polygon([(66, 56), (66, 104), (106, 80)], fill="white")
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow.putalpha(im.getchannel("A").point(lambda a: a * 0.55).filter(ImageFilter.GaussianBlur(7)))
    out = Image.new("RGBA", (160, 168), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 8))
    out.alpha_composite(im, (0, 0))
    return out


def pill(text, f=F_LABEL, fill=(34, 36, 42, 232), outline=(255, 255, 255, 52), color=(236, 238, 242), padx=14, h=26):
    tw = int(f.getlength(text))
    im = Image.new("RGBA", (tw + 2 * padx * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2 if h < 30 else 10 * SS, fill=fill,
                        outline=outline, width=SS)
    d.text((im.width / 2, im.height / 2), text, font=f, fill=color, anchor="mm")
    return im


def folder_btn(color, letter):
    s = 30 * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2 * SS, 3 * SS, 15 * SS, 10 * SS], 3 * SS, fill=tuple(max(0, c - 40) for c in color))
    d.rounded_rectangle([2 * SS, 6 * SS, 28 * SS, 27 * SS], 4 * SS, fill=color)
    d.text((15 * SS, 17 * SS), letter, font=F_BOLD.font_variant(size=14 * SS), fill="white", anchor="mm")
    return im


def cursor_img():
    pts = [(0, 0), (0, 17), (4, 13), (7, 20), (10, 19), (7, 12), (12, 12)]
    im = Image.new("RGBA", (16 * SS, 24 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(x * SS + SS, y * SS + SS) for x, y in pts], fill="white", outline=(10, 10, 10), width=SS)
    return im


def faded(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


# ---------------------------------------------------------------- scene
FILES = [("Invoice-0924.pdf", "pdf"), ("Holiday-photos.zip", "zip"), ("IMG_2041.jpg", "img"),
         ("Meeting notes.docx", "doc"), ("setup.exe", "exe"), ("Podcast ep. 12.mp3", "mp3"),
         ("Screen recording.mp4", "mp4")]
N, ICON, SP, MAG, SIGMA = len(FILES), 36, 41, 0.45, 40.0
BAR_W, BAR_H = 360, 46
BAR_X, BAR_Y = (W - BAR_W) // 2, H - BAR_H - 10
SLOTS = ["start", None, None, ((66, 150, 240), "D"), ((60, 200, 120), "P"), ((232, 66, 140), "M"), None]
BTN_X = [BAR_X + 26 + 40 * i for i in range(len(SLOTS))]
BX, BY = BTN_X[3], BAR_Y + BAR_H // 2                       # the "D" (Downloads) button the fan opens from
BASE_Y = BAR_Y - 32


def rest(i):
    s = i / (N - 1)
    return BX + 6 + 64 * s ** 1.7, BASE_Y - SP * i


def cursor_at(t):
    keys = [(0.0, W * 0.78, H * 0.52), (0.9, BX + 2, BY + 2), (1.7, BX + 2, BY + 2),
            (2.3, rest(0)[0] + 6, rest(0)[1]), (4.3, rest(N - 1)[0] + 6, rest(N - 1)[1]),
            (4.8, W * 0.82, H * 0.42), (5.2, W * 0.82, H * 0.42), (6.2, W * 0.78, H * 0.52), (DUR, W * 0.78, H * 0.52)]
    for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
        if t <= t1:
            u = smooth((t - t0) / (t1 - t0))
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
    return keys[-1][1:]


CLICK_BTN, CLICK_OUT = 0.95, 4.9


def main():
    bg = background().convert("RGBA")
    icons = [icon(k) for _, k in FILES]
    labels = [pill(n) for n, _ in FILES]
    explorer = pill("Open in Explorer \u2197", F_SYM.font_variant(size=13 * SS), fill=(30, 40, 56, 238), outline=(120, 200, 230, 110), h=28)
    btns = {i: folder_btn(*s) for i, s in enumerate(SLOTS) if isinstance(s, tuple)}
    arrow = cursor_img()
    clock = F_LABEL.font_variant(size=13 * SS)

    springs = [[0.0, 0.0] for _ in range(N)]
    frames, dt = [], 1.0 / FPS
    for f in range(int(DUR * FPS)):
        t = f * dt
        opening = CLICK_BTN <= t < CLICK_OUT
        for i, sp in enumerate(springs):              # open bottom-up, close top-down, like the app
            delay = (CLICK_BTN + i * STAG_OPEN * 3) if opening else (CLICK_OUT + (N - 1 - i) * STAG_CLOSE * 3)
            target = 1.0 if opening and t >= delay else (sp[0] if opening else (0.0 if t >= delay else sp[0]))
            sp[0], sp[1] = spring_step(sp[0], sp[1], target, K, C_OPEN if opening else C_CLOSE, dt)

        im = bg.copy()
        d = ImageDraw.Draw(im, "RGBA")
        # taskbar
        rr(d, [BAR_X, BAR_Y, BAR_X + BAR_W, BAR_Y + BAR_H], 14, fill=(30, 33, 40, 235), outline=(255, 255, 255, 40), width=SS)
        for i, s in enumerate(SLOTS):
            cx = BTN_X[i]
            if s == "start":
                rr(d, [cx - 15, BY - 15, cx + 15, BY + 15], 8, fill=(18, 20, 26, 255))
                for ox in (-5, 2):
                    for oy in (-5, 2):
                        rr(d, [cx + ox - 1, BY + oy - 1, cx + ox + 4, BY + oy + 4], 1, fill=(80, 170, 250))
            elif s is None:
                rr(d, [cx - 15, BY - 15, cx + 15, BY + 15], 7, fill=(70, 74, 84, 200))
            else:
                press = 1 - 0.12 * math.exp(-((t - CLICK_BTN) / 0.06) ** 2) if i == 3 else 1.0
                b = btns[i]
                if press < 0.999:
                    b = b.resize((int(b.width * press), int(b.height * press)), Image.Resampling.LANCZOS)
                im.alpha_composite(b, (int(cx * SS - b.width / 2), int(BY * SS - b.height / 2)))
                wide = 7 + 9 * max(0.0, min(1.0, springs[0][0])) if i == 3 else 3
                rr(d, [cx - wide, BY + 19, cx + wide, BY + 21], 1, fill=(110, 200, 255, 255))
        d.text(((BAR_X + BAR_W - 28) * SS, BY * SS), "9:41", font=clock, fill=(230, 232, 238), anchor="mm")

        # fan: fisheye scales from the cursor's distance to each item's resting place, neighbours pushed apart
        cx, cy = cursor_at(t)
        near = max(0.0, 1 - abs(cx - BX - 30) / 110) * (1 if springs[0][0] > 0.8 else 0)
        sc = [1 + MAG * near * math.exp(-((cy - rest(i)[1]) / SIGMA) ** 2) for i in range(N)]
        ys = [BASE_Y]
        for i in range(1, N):
            ys.append(ys[-1] - SP * (sc[i - 1] + sc[i]) / 2)
        top_p = springs[-1][0]
        if top_p > 0.02:
            ex = faded(explorer, min(1.0, top_p * 1.4))
            ey = ys[-1] - SP * 0.95 * top_p - 14
            im.alpha_composite(ex, (int((rest(N - 1)[0] - 50) * SS - ex.width / 2), int(ey * SS)))
        for i in range(N):
            p = springs[i][0]
            if p < 0.02:
                continue
            rx, _ = rest(i)
            x, y = BX + (rx - BX) * p, BY + (ys[i] - BY) * p
            a, size = min(1.0, p * 1.6), ICON * sc[i] * (0.35 + 0.65 * min(1.0, p))
            ic = icons[i].resize((int(size * SS), int(size * SS * 168 / 160)), Image.Resampling.LANCZOS)
            im.alpha_composite(faded(ic, a), (int((x - size / 2) * SS), int((y - size / 2) * SS)))
            lb = faded(labels[i], a * min(1.0, max(0.0, (p - 0.3) / 0.5)))
            im.alpha_composite(lb, (int((x - size / 2 - 12) * SS - lb.width), int(y * SS - lb.height / 2)))
        im.alpha_composite(arrow, (int(cx * SS), int(cy * SS)))
        frames.append(im.convert("RGB").resize((W, H), Image.Resampling.LANCZOS))

    # one palette for all frames (no flicker); the fan and taskbar are repeated so the big background can't crowd out their colours
    fan_box, bar_box = (140, 0, 480, BAR_Y), (BAR_X, BAR_Y, BAR_X + BAR_W, H)
    tiles = [frames[int(1.6 * FPS)]] + [frames[int(t * FPS)].crop(fan_box) for t in (3.0, 4.0)] * 3 \
        + [frames[int(3.0 * FPS)].crop(bar_box)] * 6
    sheet = Image.new("RGB", (W, sum(t.height for t in tiles)))
    y = 0
    for tile in tiles:
        sheet.paste(tile, (0, y)); y += tile.height
    pal = sheet.quantize(256, method=Image.Quantize.MAXCOVERAGE)
    plain = bg.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    back = plain.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)       # dithered background: no banding, and static
    gif = []
    for fr in frames:                                                           # crisp, undithered fan and taskbar on top
        fg = ImageChops.difference(fr, plain).convert("L").point(lambda v: 255 if v > 6 else 0)
        out = back.copy()
        out.paste(fr.quantize(palette=pal, dither=Image.Dither.NONE), (0, 0), fg)
        gif.append(out)
    gif[0].save(OUT, save_all=True, append_images=gif[1:], duration=int(1000 / FPS), loop=0, optimize=True, disposal=1)
    print(f"{OUT}: {len(gif)} frames, {os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
