"""Thư viện vẽ cho video phân tích kinh doanh: nền giấy kẻ ô, linh vật, các kiểu khung nội dung, phụ đề, âm thanh.

Mọi hình 1920×1080. Ảnh trả về dạng PIL RGBA; render.py ghép theo từng khung hình.
"""
import hashlib, math, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 25
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- màu & font
INK = (38, 34, 48)
PAPER = (248, 248, 244)
GRID = (226, 230, 236)
GRID2 = (210, 216, 224)
YELLOW = (255, 226, 0)
RED = (226, 54, 54)
GREEN = (28, 160, 92)
BLUE = (40, 104, 200)
NAVY = (35, 57, 91)
PALETTE = [(255, 196, 0), (64, 156, 255), (255, 107, 107), (46, 196, 140), (164, 120, 255), (255, 150, 60)]
PASTEL = [(255, 240, 196), (214, 234, 255), (255, 222, 222), (210, 244, 228), (232, 222, 255), (255, 228, 204)]

HN = "/System/Library/Fonts/HelveticaNeue.ttc"
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"
_FIDX = {"regular": 0, "bold": 1, "cond": 4, "black": 9, "medium": 10}
_fcache = {}


def font(kind, size):
    """kind: regular | medium | bold | cond (condensed bold) | black (condensed black). Đủ dấu tiếng Việt."""
    k = (kind, size)
    if k not in _fcache:
        try:
            _fcache[k] = ImageFont.truetype(HN, size, index=_FIDX[kind])
        except OSError:  # máy không phải macOS: dùng font có tiếng Việt khác
            for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Unicode.ttf"):
                if os.path.exists(p):
                    _fcache[k] = ImageFont.truetype(p, size); break
    return _fcache[k]


def seed_of(s):
    return int(hashlib.md5(str(s).encode()).hexdigest()[:8], 16)


# ---------------------------------------------------------------- tiện ích vẽ chữ
def text_size(txt, f, stroke=0):
    b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), txt, font=f, stroke_width=stroke)
    return b[2] - b[0], b[3] - b[1], b


def wrap(txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and text_size(t, f)[0] > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines


def fit_font(txt, kind, size, maxw, maxlines=2, minsize=28):
    while size > minsize:
        f = font(kind, size)
        ls = wrap(txt, f, maxw)
        if len(ls) <= maxlines and all(text_size(l, f)[0] <= maxw for l in ls):
            return f, ls
        size -= 4
    f = font(kind, minsize)
    return f, wrap(txt, f, maxw)[:maxlines]


def draw_lines(d, lines, f, cx, y, fill, stroke=0, stroke_fill=INK, spacing=1.12, anchor="center"):
    asc = f.getmetrics()[0]
    lh = int(f.size * spacing)
    for i, l in enumerate(lines):
        w = text_size(l, f, stroke)[0]
        x = cx - w / 2 if anchor == "center" else cx
        d.text((x, y + i * lh), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return y + len(lines) * lh


def emoji_img(ch, size):
    """Emoji màu (Apple Color Emoji chỉ vẽ ở cỡ 160) → phóng về size."""
    f = ImageFont.truetype(EMOJI, 160)
    if "\u200d" in ch:   # emoji ghép (🧑‍💼) PIL không ghép được → lấy hình đầu
        ch = ch.split("\u200d")[0]
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    bb = im.getbbox()
    if not bb: return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    im = im.crop(bb)
    s = size / max(im.size)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def icon_img(spec, size, project=None):
    """spec: emoji ('🍲') hoặc đường dẫn ảnh (tương đối thư mục dự án) → ảnh vuông bo tròn."""
    if spec and project and not re.match(r"^\W{1,3}$", spec):
        p = spec if os.path.isabs(spec) else os.path.join(project, spec)
        for cand in (p, p + ".png", p + ".jpg", os.path.join(project, "assets", "images", spec + ".png"),
                     os.path.join(project, "assets", "images", spec + ".jpg")):
            if os.path.isfile(cand):
                im = cover(Image.open(cand).convert("RGB"), size, size).convert("RGBA")
                m = Image.new("L", (size, size), 0)
                ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 5, fill=255)
                im.putalpha(m)
                return im
    return emoji_img(spec or "💰", size)


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def shadowed(layer, blur=18, offset=(10, 14), alpha=0.28, pad=40):
    """Đổ bóng mềm cho một lớp RGBA."""
    w, h = layer.size
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    a = layer.split()[3].point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 255)); sh.putalpha(a)
    out.alpha_composite(sh, (pad + offset[0], pad + offset[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(layer, (pad, pad))
    return out


def card(w, h, fill=(255, 255, 255), radius=28, outline=INK, ow=5):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((ow // 2, ow // 2, w - 1 - ow // 2, h - 1 - ow // 2), radius=radius,
                                         fill=fill, outline=outline, width=ow)
    return im


# ---------------------------------------------------------------- nền giấy kẻ ô
def paper_bg(variant=0, style="grid"):
    """style: grid (giấy kẻ ô) | white (bảng trắng, kiểu whiteboard explainer)."""
    if style == "white":
        im = Image.new("RGB", (W, H), (252, 252, 250))
        v = np.array(im).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.8)) ** 2)
        v *= (1 - 0.05 * np.clip(r - 0.4, 0, 1))[..., None]
        return Image.fromarray(v.clip(0, 255).astype(np.uint8))
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    step = 48
    for x in range(0, W, step):
        d.line((x, 0, x, H), fill=GRID2 if x % (step * 5) == 0 else GRID, width=2 if x % (step * 5) == 0 else 1)
    for y in range(0, H, step):
        d.line((0, y, W, y), fill=GRID2 if y % (step * 5) == 0 else GRID, width=2 if y % (step * 5) == 0 else 1)
    # viền tối nhẹ
    v = np.array(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
    v *= (1 - 0.10 * np.clip(r - 0.35, 0, 1))[..., None]
    return Image.fromarray(v.clip(0, 255).astype(np.uint8))


# ---------------------------------------------------------------- linh vật (nhân vật gốc: Heo Đất mặc vest)
PINK, PINK_D, PINK_DD = (248, 172, 186), (232, 136, 158), (196, 96, 122)
SUIT, SHIRT, TIE = (35, 57, 91), (255, 255, 255), (214, 48, 58)
OL = (43, 34, 48)
MC_W, MC_H = 840, 1120          # kích thước vẽ gốc (2x)
POSES = ("idle", "point", "shrug", "think", "wow", "happy")


def _arm(d, pts, hand, thumb=False, finger=None):
    d.line(pts, fill=OL, width=78, joint="curve")
    for p in pts: d.ellipse((p[0] - 39, p[1] - 39, p[0] + 39, p[1] + 39), fill=OL)
    d.line(pts, fill=SUIT, width=62, joint="curve")
    for p in pts: d.ellipse((p[0] - 31, p[1] - 31, p[0] + 31, p[1] + 31), fill=SUIT)
    x, y = hand
    if finger:   # ngón trỏ chỉ
        fx, fy = finger
        d.line((x, y, fx, fy), fill=OL, width=44); d.line((x, y, fx, fy), fill=PINK, width=30)
        d.ellipse((fx - 22, fy - 22, fx + 22, fy + 22), fill=PINK, outline=OL, width=7)
        d.ellipse((fx - 15, fy - 15, fx + 15, fy + 15), fill=PINK)
    if thumb:    # giơ đồng xu vàng
        d.ellipse((x - 70, y - 175, x + 70, y - 35), fill=(255, 200, 40), outline=OL, width=8)
        d.ellipse((x - 48, y - 153, x + 48, y - 57), outline=(220, 150, 20), width=8)
        fc = font("black", 80); d.text((x - text_size("đ", fc)[0] / 2 - 2, y - 160), "đ", font=fc, fill=(200, 130, 10))
    d.ellipse((x - 42, y - 42, x + 42, y + 42), fill=PINK, outline=OL, width=8)


def draw_mascot(pose="idle", eyes_open=True, mouth_open=False):
    im = Image.new("RGBA", (MC_W, MC_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    LS, RS = (285, 610), (555, 610)
    arms = {
        "idle":  ([LS, (232, 770), (262, 900)], (262, 900), [RS, (608, 770), (578, 900)], (578, 900)),
        "point": ([LS, (232, 770), (262, 900)], (262, 900), [RS, (680, 540), (770, 430)], (770, 430)),
        "shrug": ([LS, (170, 660), (120, 545)], (120, 545), [RS, (670, 660), (720, 545)], (720, 545)),
        "think": ([LS, (232, 770), (262, 900)], (262, 900), [RS, (640, 770), (500, 560)], (500, 560)),
        "wow":   ([LS, (170, 470), (150, 320)], (150, 320), [RS, (670, 470), (690, 320)], (690, 320)),
        "happy": ([LS, (232, 770), (262, 900)], (262, 900), [RS, (690, 650), (700, 500)], (700, 500)),
    }[pose if pose in POSES else "idle"]
    # chân + giày
    for x0 in (300, 460):
        d.rounded_rectangle((x0, 950, x0 + 82, 1060), radius=20, fill=SUIT, outline=OL, width=8)
        d.ellipse((x0 - 18, 1035, x0 + 110, 1100), fill=OL)
    # thân vest
    body = [(268, 575), (572, 575), (628, 990), (212, 990)]
    d.polygon(body, fill=SUIT, outline=OL, width=8)
    d.polygon([(372, 575), (468, 575), (420, 720)], fill=SHIRT, outline=OL, width=6)
    d.polygon([(404, 592), (436, 592), (447, 700), (420, 735), (393, 700)], fill=TIE, outline=OL, width=5)
    d.line((372, 575, 420, 720), fill=OL, width=6); d.line((468, 575, 420, 720), fill=OL, width=6)
    for yb in (790, 870): d.ellipse((410, yb, 430, yb + 20), fill=(220, 200, 120), outline=OL, width=3)
    # tay sau thân nếu buông, trước thân nếu giơ
    _arm(d, arms[0], arms[1])
    _arm(d, arms[2], arms[3], thumb=(pose == "happy"), finger=(812, 380) if pose == "point" else None)
    # đầu
    cx, cy = 420, 330
    for ex in (-1, 1):   # tai
        d.polygon([(cx + ex * 205, cy - 120), (cx + ex * 225, cy - 262), (cx + ex * 95, cy - 200)], fill=PINK_D, outline=OL, width=8)
    d.ellipse((cx - 240, cy - 215, cx + 240, cy + 225), fill=PINK, outline=OL, width=9)
    d.rounded_rectangle((cx - 58, cy - 200, cx + 58, cy - 178), radius=10, fill=PINK_DD, outline=OL, width=5)  # khe heo đất
    for ex in (-1, 1):   # má hồng
        d.ellipse((cx + ex * 160 - 42, cy + 70, cx + ex * 160 + 42, cy + 112), fill=(255, 140, 160))
    # mắt
    for ex in (-1, 1):
        x, y = cx + ex * 88, cy - 30
        if pose == "think": y -= 8
        if eyes_open:
            r = 34 if pose == "wow" else 27
            d.ellipse((x - r, y - r, x + r, y + r), fill=OL)
            d.ellipse((x - r + 10, y - r + 8, x - r + 24, y - r + 22), fill=(255, 255, 255))
        else:
            d.arc((x - 28, y - 18, x + 28, y + 22), 20, 160, fill=OL, width=9)
        # lông mày
        lift = {"shrug": -28, "wow": -34, "think": -16}.get(pose, 0)
        tilt = 10 if pose == "think" and ex < 0 else 0
        d.line((x - 32, y - 58 + lift + tilt, x + 32, y - 62 + lift - tilt), fill=OL, width=10)
    # mõm
    d.ellipse((cx - 82, cy + 32, cx + 82, cy + 132), fill=PINK_D, outline=OL, width=8)
    for ex in (-1, 1):
        d.ellipse((cx + ex * 32 - 13, cy + 66, cx + ex * 32 + 13, cy + 100), fill=PINK_DD)
    # miệng
    my = cy + 168
    if pose == "wow":
        r = 34 if mouth_open else 24
        d.ellipse((cx - r, my - r + 6, cx + r, my + r + 6), fill=(120, 30, 46), outline=OL, width=7)
    elif mouth_open:
        d.chord((cx - 52, my - 26, cx + 52, my + 46), 0, 180, fill=(120, 30, 46), outline=OL, width=7)
        d.ellipse((cx - 22, my + 14, cx + 22, my + 40), fill=(240, 110, 120))
    elif pose == "shrug":
        d.line((cx - 34, my + 8, cx + 34, my + 2), fill=OL, width=9)
    else:
        d.arc((cx - 46, my - 30, cx + 46, my + 22), 20, 160, fill=OL, width=9)
    return im


_mcache = {}


def mascot(pose, scale, eyes_open=True, mouth_open=False, custom_dir=None):
    """Lấy hình linh vật đã thu nhỏ (có cache). custom_dir/<pose>.png nếu người dùng có nhân vật riêng."""
    k = (pose, round(scale, 3), eyes_open, mouth_open, custom_dir)
    if k in _mcache: return _mcache[k]
    im = None
    if custom_dir:
        for name in (f"{pose}{'' if eyes_open else '_blink'}{'_talk' if mouth_open else ''}", pose, "idle"):
            p = os.path.join(custom_dir, name + ".png")
            if os.path.exists(p):
                im = Image.open(p).convert("RGBA")
                im = im.resize((int(MC_W * scale), int(im.height * MC_W * scale / im.width)), Image.LANCZOS)
                break
    if im is None:
        im = draw_mascot(pose, eyes_open, mouth_open).resize((int(MC_W * scale), int(MC_H * scale)), Image.LANCZOS)
    _mcache[k] = im
    return im


# ---------------------------------------------------------------- phụ đề
def caption_layer(txt, maxw=1380, size=76):
    """Chữ nổi chính: IN HOA vàng viền đen dày (kiểu phụ đề nhấn mạnh)."""
    txt = txt.upper()
    f, lines = fit_font(txt, "black", size, maxw, maxlines=2, minsize=44)
    lh = int(f.size * 1.08)
    w = max(text_size(l, f, 8)[0] for l in lines) + 40
    im = Image.new("RGBA", (w, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_lines(d, lines, f, w / 2, 14, YELLOW, stroke=8, stroke_fill=(0, 0, 0), spacing=1.08)
    return im


def subtitle_layer(txt, maxw=1500, size=42, lines=2):
    f, lines = fit_font(txt, "medium", size, maxw, maxlines=lines, minsize=30)
    lh = int(f.size * 1.2)
    w = max(text_size(l, f, 5)[0] for l in lines) + 30
    im = Image.new("RGBA", (w, lh * len(lines) + 24), (0, 0, 0, 0))
    draw_lines(ImageDraw.Draw(im), lines, f, w / 2, 8, (255, 255, 255), stroke=5, stroke_fill=(0, 0, 0), spacing=1.2)
    return im


def split_sentences(t):
    parts = re.split(r'(?<=[\.\!\?…])\s+|(?<=[,;:])\s+(?=\S{1,}\s\S+\s\S+\s\S+\s\S+)', t.strip())
    out, buf = [], ""
    for p in parts:   # gộp mẩu quá ngắn, tách câu quá dài
        buf = (buf + " " + p).strip()
        if len(buf) >= 28:
            out.append(buf); buf = ""
    if buf:
        if out and len(buf) < 18: out[-1] += " " + buf
        else: out.append(buf)
    final = []
    for s in out:
        while len(s) > 95:
            cut = s.rfind(" ", 0, 80)
            if cut < 30: break
            final.append(s[:cut]); s = s[cut + 1:]
        final.append(s)
    return final


# ---------------------------------------------------------------- khung nội dung theo kiểu cảnh
# Mỗi hàm trả dict: {"base": RGBA, "parts": [(RGBA, (x, y), t_appear)], "kb": ảnh Ken Burns?}
# toạ độ tính trong vùng nội dung CONTENT = (x0, y0, x1, y1)
CONTENT = (400, 70, 1880, 830)


def find_time(vo, label, dur, lead):
    """thời điểm nhắc tới label trong lời đọc (tỉ lệ ký tự) → giây."""
    if not vo or not label: return None
    i = vo.lower().find(str(label).lower().split()[0][:12])
    if i < 0: return None
    return lead + dur * i / max(1, len(vo))


def appear_times(vo, labels, dur, lead, span=0.75):
    n = len(labels)
    ts, last = [], lead - 0.3
    for i, lb in enumerate(labels):
        t = find_time(vo, lb, dur, lead)
        even = lead + dur * span * i / max(1, n)
        t = even if t is None else t - 0.15
        t = max(t, last + 0.3, 0.05)
        t = min(t, lead + dur * 0.85 - (n - 1 - i) * 0.3)
        ts.append(max(t, 0.05)); last = t
    return ts


def build_photo(sc, project):
    x0, y0, x1, y1 = CONTENT
    bw, bh = 1240, 698
    img = None
    src = sc.get("image") or sc["id"]
    for p in (src, os.path.join(project, src)):
        if os.path.isfile(p): img = p; break
    if not img:
        for d in ("assets/images", "assets/images_ai"):
            for e in (".png", ".jpg", ".jpeg", ".webp"):
                p = os.path.join(project, d, os.path.basename(src) + e)
                if os.path.isfile(p): img = p; break
            if img: break
    if img:
        ph = Image.open(img).convert("RGB")
        kb = cover(ph, int(bw * 1.1), int(bh * 1.1))   # dư để Ken Burns
        return {"kind": "photo", "kb": kb, "box": (bw, bh), "tag": sc.get("tag"),
                "angle": ((seed_of(sc["id"]) % 30) - 15) / 10.0, "credit": sc.get("credit")}
    # không có ảnh → thẻ minh họa emoji
    c = card(bw, bh, fill=PASTEL[seed_of(sc["id"]) % len(PASTEL)], radius=36)
    em = emoji_img(sc.get("icon") or "🖼️", 330)
    c.alpha_composite(em, ((bw - em.width) // 2, 90))
    lab = sc.get("label") or sc.get("caption") or ""
    if lab:
        f, ls = fit_font(lab, "bold", 70, bw - 140, 2)
        draw_lines(ImageDraw.Draw(c), ls, f, bw / 2, 470, INK)
    return {"kind": "card", "base": c, "angle": ((seed_of(sc["id"]) % 20) - 10) / 10.0}


def photo_frame(info, t, dur):
    """Ảnh đóng khung trắng, Ken Burns chậm, nghiêng nhẹ, đổ bóng."""
    bw, bh = info["box"]
    kb = info["kb"]
    seed = seed_of(info.get("tag") or bw)
    z = 1.0 + 0.08 * (t / max(dur, 0.1))
    cw, ch = kb.width / (1.1 * z) * 1.0, kb.height / (1.1 * z)
    dx = (kb.width - cw) * (0.5 + 0.35 * math.sin(seed % 7 + t * 0.05))
    dy = (kb.height - ch) * 0.5
    ph = kb.resize((bw, bh), Image.BILINEAR, box=(dx, dy, dx + cw, dy + ch))
    b = 16
    fr = Image.new("RGBA", (bw + 2 * b, bh + 2 * b), (255, 255, 255, 255))
    fr.paste(ph, (b, b))
    ImageDraw.Draw(fr).rectangle((0, 0, fr.width - 1, fr.height - 1), outline=(200, 200, 200), width=2)
    if info.get("tag"):
        f = font("bold", 44)
        tw = text_size(info["tag"], f)[0]
        tg = Image.new("RGBA", (tw + 60, 84), (0, 0, 0, 0))
        dd = ImageDraw.Draw(tg)
        dd.rounded_rectangle((0, 0, tg.width - 1, 83), radius=18, fill=YELLOW, outline=INK, width=4)
        dd.text((30, 14), info["tag"], font=f, fill=INK)
        fr.alpha_composite(tg.rotate(3, expand=True, resample=Image.BICUBIC), (36, fr.height - 120))
    if info.get("credit"):
        f = font("regular", 22)
        ImageDraw.Draw(fr).text((fr.width - 26 - text_size(info["credit"], f)[0], fr.height - 40), info["credit"],
                                font=f, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    return fr


def build_items(sc, project):
    items = sc["items"][:5]
    n = len(items)
    x0, y0, x1, y1 = CONTENT
    cw = min(380, (x1 - x0 - 40 * (n - 1)) // n)
    isz = int(cw * 0.62)
    parts = []
    title = sc.get("title")
    top = y0 + (120 if title else 170)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if title:
        f, ls = fit_font(title, "black", 84, x1 - x0, 1)
        draw_lines(ImageDraw.Draw(base), ls, f, (x0 + x1) / 2, y0 + 10, INK)
    total = n * cw + (n - 1) * 40
    sx = (x0 + x1 - total) / 2
    for i, it in enumerate(items):
        im = Image.new("RGBA", (cw, 560), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ic = icon_img(it.get("icon"), isz, project)
        im.alpha_composite(ic, ((cw - ic.width) // 2, 10 + (isz - ic.height) // 2))
        f, ls = fit_font(it.get("label", ""), "bold", 58, cw - 10, 2, 32)
        yy = draw_lines(d, ls, f, cw / 2, isz + 34, INK)
        if it.get("value"):
            f2, ls2 = fit_font(str(it["value"]), "black", 66, cw - 10, 2, 34)
            draw_lines(d, ls2, f2, cw / 2, yy + 6, RED if not it.get("good") else GREEN)
        parts.append((im, (int(sx + i * (cw + 40)), top), it.get("label", "")))
    return {"kind": "parts", "base": base, "parts": parts}


def fmt_num(v, dec=0):
    s = f"{v:,.{dec}f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return s


def build_stat(sc, project):
    return {"kind": "stat"}


def stat_frame(sc, t, dur, lead):
    x0, y0, x1, y1 = CONTENT
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = (x0 + x1) / 2
    if sc.get("icon"):
        em = emoji_img(sc["icon"], 190)
        im.alpha_composite(em, (int(cx - em.width / 2), y0 + 10))
    ytop = y0 + (230 if sc.get("icon") else 120)
    if sc.get("label"):
        f, ls = fit_font(sc["label"], "bold", 64, x1 - x0, 2)
        ytop = draw_lines(d, ls, f, cx, ytop, INK) + 10
    v = sc.get("value", "")
    k = min(1.0, max(0.0, (t - lead) / 1.1))
    k = 1 - (1 - k) ** 3
    if isinstance(v, (int, float)):
        dec = int(sc.get("decimals", 0))
        txt = (sc.get("prefix", "") + fmt_num(v * k, dec) + sc.get("unit", ""))
    else:
        txt = str(v)
    f = font("black", int(sc.get("size", 210)))
    while text_size(txt, f)[0] > x1 - x0 - 40 and f.size > 90: f = font("black", f.size - 10)
    tw, th, bb = text_size(txt, f)
    hx = cx - tw / 2
    # vệt bút dạ quang vàng phía sau số
    hl = min(1.0, max(0.0, (t - lead - 0.2) / 0.6))
    d.rounded_rectangle((hx - 24, ytop + th * 0.42, hx - 24 + (tw + 48) * hl, ytop + th * 1.18), radius=14, fill=YELLOW)
    d.text((hx, ytop - bb[1] + 10), txt, font=f, fill=sc.get("color") and tuple(sc["color"]) or INK)
    if sc.get("sub"):
        f2, ls2 = fit_font(sc["sub"], "medium", 52, x1 - x0, 2)
        draw_lines(d, ls2, f2, cx, ytop + th + 70, (90, 90, 100))
    return im


def build_bars(sc, project):
    bars = sc["bars"][:7]
    x0, y0, x1, y1 = CONTENT
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    top = y0
    if sc.get("title"):
        f, ls = fit_font(sc["title"], "black", 80, x1 - x0, 1)
        top = draw_lines(d, ls, f, (x0 + x1) / 2, y0, INK) + 20
    n = len(bars)
    rh = min(110, (y1 - top - 20) // n)
    lw = 380
    mx = max(abs(float(b["value"])) for b in bars) or 1
    rows = []
    for i, b in enumerate(bars):
        y = top + i * rh
        f, ls = fit_font(b["label"], "bold", min(50, rh - 40), lw - 20, 1, 26)
        d.text((x0 + lw - 20 - text_size(ls[0], f)[0], y + (rh - f.size) / 2 - 6), ls[0], font=f, fill=INK)
        rows.append((b, y, rh, PALETTE[i % len(PALETTE)] if not b.get("color") else tuple(b["color"])))
    return {"kind": "bars", "base": base, "rows": rows, "lw": lw, "mx": mx}


def bars_frame(info, sc, t, dur, lead, times):
    x0, y0, x1, y1 = CONTENT
    im = info["base"].copy()
    d = ImageDraw.Draw(im)
    maxw = x1 - x0 - info["lw"] - 260
    for (b, y, rh, col), ta in zip(info["rows"], times):
        k = min(1.0, max(0.0, (t - ta) / 0.6)); k = 1 - (1 - k) ** 3
        if k <= 0: continue
        bw = max(8, int(maxw * abs(float(b["value"])) / info["mx"] * k))
        bx = x0 + info["lw"]
        d.rounded_rectangle((bx, y + 14, bx + bw, y + rh - 14), radius=12, fill=col, outline=INK, width=4)
        lab = b.get("text") or (fmt_num(float(b["value"]) * k, int(sc.get("decimals", 0))) + sc.get("unit", ""))
        f = font("black", min(58, rh - 30))
        d.text((bx + bw + 18, y + (rh - f.size) / 2 - 8), lab, font=f, fill=INK)
    return im


def build_equation(sc, project):
    terms = sc["terms"]
    x0, y0, x1, y1 = CONTENT
    boxes = [t for t in terms if "op" not in t]
    ops = [t for t in terms if "op" in t]
    nb, no = len(boxes), len(ops)
    opw = 110
    bw = min(400, (x1 - x0 - no * opw) // max(1, nb))
    parts, x = [], (x0 + x1 - (nb * bw + no * opw)) / 2
    yc = (y0 + y1) / 2 - 20 if not sc.get("title") else (y0 + y1) / 2 + 30
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if sc.get("title"):
        f, ls = fit_font(sc["title"], "black", 84, x1 - x0, 1)
        draw_lines(ImageDraw.Draw(base), ls, f, (x0 + x1) / 2, y0 + 20, INK)
    for t in terms:
        if "op" in t:
            im = Image.new("RGBA", (opw, 160), (0, 0, 0, 0))
            f = font("black", 120)
            ImageDraw.Draw(im).text((opw / 2 - text_size(t["op"], f)[0] / 2, 0), t["op"], font=f, fill=INK)
            parts.append((im, (int(x), int(yc - 90)), t.get("op"))); x += opw
        else:
            hl = t.get("hl")
            c = card(bw - 16, 380, fill=(210, 244, 228) if hl else (255, 255, 255), radius=30)
            d = ImageDraw.Draw(c)
            if t.get("icon"):
                em = emoji_img(t["icon"], 92); c.alpha_composite(em, ((c.width - em.width) // 2, 24))
            f, ls = fit_font(t.get("label", ""), "bold", 46, bw - 50, 2, 28)
            yy = draw_lines(d, ls, f, c.width / 2, 130 if t.get("icon") else 50, INK)
            f2, ls2 = fit_font(str(t.get("value", "")), "black", 88, bw - 50, 1, 34)
            draw_lines(d, ls2, f2, c.width / 2, max(yy + 14, 240), GREEN if hl else RED)
            parts.append((c, (int(x + 8), int(yc - 190)), t.get("label", ""))); x += bw
    return {"kind": "parts", "base": base, "parts": parts}


def build_list(sc, project):
    items = sc["items"][:6]
    x0, y0, x1, y1 = CONTENT
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    top = y0 + 10
    if sc.get("title"):
        f, ls = fit_font(sc["title"], "black", 84, x1 - x0, 1)
        top = draw_lines(ImageDraw.Draw(base), ls, f, (x0 + x1) / 2, y0, INK) + 26
    rh = min(150, (y1 - top) // len(items))
    parts = []
    bullet = sc.get("bullet", "num")
    for i, it in enumerate(items):
        txt = it if isinstance(it, str) else it.get("text", "")
        ic = None if isinstance(it, str) else it.get("icon")
        im = Image.new("RGBA", (x1 - x0 - 80, rh - 14), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=22, fill=(255, 255, 255), outline=INK, width=4)
        s = im.height - 24
        if ic or bullet != "num":
            em = emoji_img(ic or bullet, s - 6); im.alpha_composite(em, (20, 12 + (s - em.height) // 2))
        else:
            d.ellipse((16, 12, 16 + s, 12 + s), fill=PALETTE[i % len(PALETTE)], outline=INK, width=4)
            f = font("black", int(s * 0.7)); n = str(i + 1)
            d.text((16 + s / 2 - text_size(n, f)[0] / 2, 12 + s * 0.08), n, font=f, fill=INK)
        f, ls = fit_font(txt, "bold", min(62, s - 10), im.width - s - 70, 1, 28)
        d.text((s + 44, (im.height - f.size) / 2 - 6), ls[0], font=f, fill=INK)
        parts.append((im, (x0 + 40, top + i * rh), txt))
    return {"kind": "parts", "base": base, "parts": parts}


def build_compare(sc, project):
    x0, y0, x1, y1 = CONTENT
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    top = y0
    if sc.get("title"):
        f, ls = fit_font(sc["title"], "black", 80, x1 - x0, 1)
        top = draw_lines(ImageDraw.Draw(base), ls, f, (x0 + x1) / 2, y0, INK) + 20
    cw, ch = (x1 - x0 - 160) // 2, y1 - top - 10
    parts = []
    for side, (key, col) in enumerate((("left", PASTEL[2]), ("right", PASTEL[3]))):
        s = sc[key]
        c = card(cw, ch, fill=col, radius=32)
        d = ImageDraw.Draw(c)
        f, ls = fit_font(s.get("title", ""), "black", 84, cw - 60, 1)
        lines = [fit_font(ln, "bold", 64, cw - 70, 2, 30) for ln in s.get("lines", [])[:5]]
        hgt = (180 if s.get("icon") else 0) + int(f.size * 1.12) + 24 + sum(len(l2) * int(f2.size * 1.12) + 18 for f2, l2 in lines)
        yy = max(24, (ch - hgt) // 2)
        if s.get("icon"):
            em = emoji_img(s["icon"], 160); c.alpha_composite(em, ((cw - em.width) // 2, yy)); yy += 180
        yy = draw_lines(d, ls, f, cw / 2, yy, INK) + 24
        for f2, ls2 in lines:
            yy = draw_lines(d, ls2, f2, cw / 2, yy, (55, 55, 68)) + 18
        parts.append((c, (x0 + side * (cw + 160), top), s.get("title", "")))
    vs = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    dv = ImageDraw.Draw(vs); dv.ellipse((4, 4, 146, 146), fill=YELLOW, outline=INK, width=6)
    f = font("black", 70); dv.text((75 - text_size("VS", f)[0] / 2, 28), "VS", font=f, fill=INK)
    parts.insert(1, (vs, (x0 + cw + 5, top + ch // 2 - 75), "vs"))
    return {"kind": "parts", "base": base, "parts": parts}


def build_chapter(sc, project):
    x0, y0, x1, y1 = CONTENT
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = (x0 + x1) / 2
    lab = sc.get("label") or f"PHẦN {sc.get('ch', '')}"
    f = font("black", 64)
    tw = text_size(lab, f)[0]
    d.rounded_rectangle((cx - tw / 2 - 40, 250, cx + tw / 2 + 40, 350), radius=20, fill=INK)
    d.text((cx - tw / 2, 262), lab, font=f, fill=YELLOW)
    f2, ls = fit_font(sc.get("title", ""), "black", 120, x1 - x0 - 60, 2, 60)
    ytxt = 400
    lh = int(f2.size * 1.1)
    for i, l in enumerate(ls):
        w = text_size(l, f2)[0]
        d.rectangle((cx - w / 2 - 20, ytxt + i * lh + lh * 0.45, cx + w / 2 + 20, ytxt + i * lh + lh * 0.98), fill=YELLOW)
    draw_lines(d, ls, f2, cx, ytxt, INK, spacing=1.1)
    return {"kind": "parts", "base": Image.new("RGBA", (W, H), (0, 0, 0, 0)), "parts": [(im, (0, 0), "")]}


def build_talk(sc, project):
    x0, y0, x1, y1 = CONTENT
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    parts = []
    if sc.get("bubble"):
        f, ls = fit_font(sc["bubble"], "bold", 72, 860, 3, 40)
        lh = int(f.size * 1.15)
        bw, bh = 960, lh * len(ls) + 110
        b = Image.new("RGBA", (bw + 10, bh + 90), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        d.rounded_rectangle((5, 5, bw, bh), radius=50, fill=(255, 255, 255), outline=INK, width=6)
        d.polygon([(110, bh - 3), (60, bh + 80), (210, bh - 3)], fill=(255, 255, 255))
        d.line([(110, bh), (60, bh + 80), (210, bh)], fill=INK, width=6)
        draw_lines(d, ls, f, bw / 2, 52, INK, spacing=1.15)
        parts.append((b, (860, 150), ""))
    return {"kind": "parts", "base": base, "parts": parts}

# ---------------------------------------------------------------- kiểu cảnh "dựng dần" (học từ explainer bảng trắng)
def arrow_img(x0, y0, x1, y1, width=10, color=INK, head=34, dashed=False):
    """mũi tên từ (x0,y0) tới (x1,y1) trong khung riêng → (ảnh, (gốc x, gốc y))."""
    pad = head + width
    bx, by = min(x0, x1) - pad, min(y0, y1) - pad
    im = Image.new("RGBA", (int(abs(x1 - x0) + 2 * pad), int(abs(y1 - y0) + 2 * pad)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    a, b, c, e = x0 - bx, y0 - by, x1 - bx, y1 - by
    ang = math.atan2(e - b, c - a)
    ex, ey = c - head * 0.8 * math.cos(ang), e - head * 0.8 * math.sin(ang)
    if dashed:
        n = max(2, int(math.hypot(ex - a, ey - b) / 34))
        for i in range(0, n, 2):
            d.line([(a + (ex - a) * i / n, b + (ey - b) * i / n), (a + (ex - a) * (i + 1) / n, b + (ey - b) * (i + 1) / n)],
                   fill=color, width=width)
    else:
        d.line([(a, b), (ex, ey)], fill=color, width=width)
    l, r = ang + 2.6, ang - 2.6
    d.polygon([(c, e), (c + head * math.cos(l), e + head * math.sin(l)), (c + head * math.cos(r), e + head * math.sin(r))], fill=color)
    return im, (int(bx), int(by))


def text_block(txt, kind="black", size=72, maxw=900, color=INK, lines=2, box=None, hl=None):
    """chữ tự do (tuỳ chọn khung/nền highlight). hl: màu dải highlight sau chữ."""
    f, ls = fit_font(txt, kind, size, maxw, lines, 28)
    lh = int(f.size * 1.14)
    tw = max(text_size(l, f)[0] for l in ls)
    padx, pady = (30, 18) if (box or hl) else (6, 4)
    im = Image.new("RGBA", (tw + 2 * padx, lh * len(ls) + 2 * pady + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if hl: d.rounded_rectangle((4, pady + lh * 0.35, im.width - 4, im.height - 6), radius=14, fill=hl)
    if box: d.rounded_rectangle((3, 3, im.width - 4, im.height - 4), radius=24, fill=box, outline=INK, width=5)
    draw_lines(d, ls, f, im.width / 2, pady, color)
    return im


def bubble_img(txt, maxw=760, think=False, tail="left"):
    """bóng thoại / bóng suy nghĩ (think=True: chấm tròn thay đuôi)."""
    f, ls = fit_font(txt, "bold", 60, maxw - 80, 3, 34)
    lh = int(f.size * 1.15)
    bw = max(text_size(l, f)[0] for l in ls) + 100; bh = lh * len(ls) + 80
    im = Image.new("RGBA", (bw + 20, bh + 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, bw, bh), radius=min(60, bh // 2), fill=(255, 255, 255), outline=INK, width=6)
    tx = 90 if tail == "left" else bw - 140
    if think:
        for k, (dx, dy, r) in enumerate(((0, 24, 20), (-30, 58, 13), (-52, 80, 8))):
            d.ellipse((tx + dx - r, bh + dy - r, tx + dx + r, bh + dy + r), fill=(255, 255, 255), outline=INK, width=5)
    else:
        d.polygon([(tx, bh - 3), (tx - 40, bh + 78), (tx + 90, bh - 3)], fill=(255, 255, 255))
        d.line([(tx, bh), (tx - 40, bh + 78), (tx + 90, bh)], fill=INK, width=6)
    draw_lines(d, ls, f, bw / 2 + 3, 40, INK, spacing=1.15)
    return im


POS = {"tl": (0.18, 0.2), "t": (0.5, 0.18), "tr": (0.82, 0.2), "l": (0.18, 0.52), "c": (0.5, 0.5), "r": (0.82, 0.52),
       "bl": (0.18, 0.82), "b": (0.5, 0.82), "br": (0.82, 0.82)}


def _board_el(el, project):
    """1 phần tử của board → ảnh RGBA (tâm đặt tại x,y)."""
    k = el.get("type") or ("text" if el.get("text") else "icon")
    sz = int(el.get("size", 0))
    if k == "icon":
        im = icon_img(el.get("icon", "💰"), sz or 240, project)
        if el.get("label"):
            lab = text_block(el["label"], "bold", 54, max(320, im.width + 160), lines=2)
            out = Image.new("RGBA", (max(im.width, lab.width), im.height + lab.height + 8), (0, 0, 0, 0))
            out.alpha_composite(im, ((out.width - im.width) // 2, 0)); out.alpha_composite(lab, ((out.width - lab.width) // 2, im.height + 8))
            im = out
        return im
    if k == "image":
        p = icon_img(el.get("image", ""), sz or 420, project)
        return shadowed(card(p.width + 24, p.height + 24, radius=26, ow=4).copy() if False else p, blur=10, offset=(6, 8), alpha=0.22, pad=24)
    if k == "text":
        col = RED if el.get("color") == "red" else INK
        return text_block(el["text"], el.get("font", "black"), sz or 84, int(el.get("maxw", 900)), col, int(el.get("lines", 2)),
                          box=(255, 255, 255) if el.get("box") else None, hl=YELLOW if el.get("hl") else None)
    if k == "num":   # con số nổi bật, có thể kèm nhãn nhỏ
        big = text_block(el["text"], "black", sz or 150, int(el.get("maxw", 800)), RED if el.get("color", "red") == "red" else INK, 1,
                         hl=YELLOW if el.get("hl", True) else None)
        if not el.get("label"): return big
        lab = text_block(el["label"], "bold", 50, max(big.width, 420), (70, 70, 84), 2)
        out = Image.new("RGBA", (max(big.width, lab.width), big.height + lab.height), (0, 0, 0, 0))
        out.alpha_composite(lab, ((out.width - lab.width) // 2, 0)); out.alpha_composite(big, ((out.width - big.width) // 2, lab.height))
        return out
    if k == "bubble":
        return bubble_img(el["text"], int(el.get("maxw", 760)), think=el.get("think", False), tail=el.get("tail", "left"))
    if k == "bullets":
        f = font("bold", sz or 60); lh = int(f.size * 1.3)
        items = el.get("items", [])[:5]
        ind = int(f.size * 0.9)
        w = max(text_size(t, f)[0] for t in items) + ind + 20
        im = Image.new("RGBA", (w, lh * len(items) + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i, t in enumerate(items):
            cy = i * lh + f.size * 0.62; r = f.size * 0.24; cx = r + 4
            d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=RED)   # ♦ tự vẽ (font không có)
            d.text((ind, i * lh), t, font=f, fill=INK)
        return im
    if k == "cross":   # dấu X đỏ lên thứ gì đó
        s2 = sz or 200; im = Image.new("RGBA", (s2, s2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.line((14, 14, s2 - 14, s2 - 14), fill=RED, width=s2 // 9); d.line((s2 - 14, 14, 14, s2 - 14), fill=RED, width=s2 // 9)
        return im
    return emoji_img(el.get("icon", "❓"), sz or 200)


def _xy(el):
    x0, y0, x1, y1 = CONTENT
    fx, fy = POS.get(el.get("pos", ""), (el.get("x", 0.5), el.get("y", 0.5)))
    return x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy


def build_board(sc, project):
    """Bảng dựng dần: các phần tử (icon, ảnh, chữ, số, bóng thoại, gạch đầu dòng, mũi tên, dấu X) lần lượt hiện ra
    đúng lúc lời đọc nhắc tới `at` (hoặc label/text). Cảnh có "continue": true giữ nguyên những gì board trước đã vẽ
    (render.py gắn vào `_prev`) → một khung hình được bồi đắp qua nhiều cảnh 10–20s, không cắt cảnh liên tục."""
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    parts = []

    def place(el, static):
        if el.get("type") == "arrow":
            x0, y0, x1, y1 = CONTENT
            f = el.get("from", [0.3, 0.5]); t = el.get("to", [0.7, 0.5])
            a, b = (POS[f] if isinstance(f, str) else f), (POS[t] if isinstance(t, str) else t)
            im, (bx, by) = arrow_img(x0 + (x1 - x0) * a[0], y0 + (y1 - y0) * a[1], x0 + (x1 - x0) * b[0], y0 + (y1 - y0) * b[1],
                                     color=RED if el.get("color") == "red" else INK, dashed=el.get("dashed", False))
            pos = (bx, by)
        else:
            im = _board_el(el, project)
            if el.get("rotate"): im = im.rotate(el["rotate"], expand=True, resample=Image.BICUBIC)
            cx, cy = _xy(el)
            pos = (int(min(max(cx - im.width / 2, 20), W - 30 - im.width)), int(min(max(cy - im.height / 2, 20), 840 - im.height)))
        if static:
            base.alpha_composite(im, (max(0, min(W - im.width, pos[0])), max(0, min(H - im.height, pos[1])))) if im.width <= W else None
        else:
            lab = el.get("at") or el.get("label") or el.get("text") or ""
            anim = "wipe" if (el.get("write") or (el.get("type") == "text" and el.get("write", True))) else "pop"
            if el.get("type") == "arrow": anim = "wipe"
            parts.append((im, pos, lab, anim))

    for el in sc.get("_prev", []): place(el, True)
    for el in sc.get("elements", [])[:10]: place(el, False)
    return {"kind": "parts", "base": base, "parts": parts}


def build_flow(sc, project):
    """Chuỗi nhân quả / chuỗi giá trị / kịch bản từng bước: [icon+nhãn] → [icon+nhãn] → … (≤ 5 nút).
    `nodes: [{icon, label, sub?, at?}]`, `title`. Nút cuối có thể `"hl": true` (viền đỏ)."""
    x0, y0, x1, y1 = CONTENT
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    top = y0 + 10
    if sc.get("title"):
        f, ls = fit_font(sc["title"], "black", 80, x1 - x0, 1)
        top = draw_lines(ImageDraw.Draw(base), ls, f, (x0 + x1) / 2, y0, INK) + 30
    nodes = sc.get("nodes", [])[:5]
    n = max(1, len(nodes)); gap = 90
    cw = int((x1 - x0 - gap * (n - 1)) / n); ch = min(470, y1 - top - 20)
    cy = top + (y1 - top - ch) / 2
    parts = []
    for i, nd in enumerate(nodes):
        c = card(cw, ch, fill=PASTEL[i % len(PASTEL)], radius=28, outline=RED if nd.get("hl") else INK, ow=7 if nd.get("hl") else 5)
        d = ImageDraw.Draw(c)
        isz = min(170, cw - 60)
        em = icon_img(nd.get("icon", "❓"), isz, project); c.alpha_composite(em, ((cw - em.width) // 2, 30))
        f, ls = fit_font(nd.get("label", ""), "black", 56, cw - 34, 2, 28)
        yy = draw_lines(d, ls, f, cw / 2, 50 + isz, INK) + 8
        if nd.get("sub"):
            f2, l2 = fit_font(nd["sub"], "bold", 44, cw - 34, 2, 24); draw_lines(d, l2, f2, cw / 2, yy, RED if nd.get("hl") else (70, 70, 84))
        x = x0 + i * (cw + gap)
        parts.append((c, (int(x), int(cy)), nd.get("at") or nd.get("label", ""), "pop"))
        if i < n - 1:
            ar, (bx, by) = arrow_img(x + cw + 10, cy + ch / 2, x + cw + gap - 10, cy + ch / 2, width=9, head=28)
            parts.append((ar, (bx, by), nodes[i + 1].get("at") or nodes[i + 1].get("label", ""), "wipe"))
    # mũi tên hiện cùng nút sau nó: đổi thứ tự để thời điểm tăng dần
    return {"kind": "parts", "base": base, "parts": parts}


def build_timeline(sc, project):
    """Dòng thời gian / "lần 1 – lần 2": trục ngang, mỗi mốc gồm nhãn thời gian (trên) + icon + mô tả (dưới).
    `events: [{when, text, icon?, at?, hl?}]` (≤ 5), `title`."""
    x0, y0, x1, y1 = CONTENT
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    top = y0 + 10
    if sc.get("title"):
        f, ls = fit_font(sc["title"], "black", 80, x1 - x0, 1)
        top = draw_lines(d, ls, f, (x0 + x1) / 2, y0, INK) + 20
    ev = sc.get("events", [])[:5]
    n = max(1, len(ev))
    ly = top + (y1 - top) * 0.42
    d.line((x0 + 20, ly, x1 - 20, ly), fill=INK, width=8)
    d.polygon([(x1 - 20, ly - 20), (x1 + 14, ly), (x1 - 20, ly + 20)], fill=INK)
    seg = (x1 - x0 - 80) / n
    parts = []
    for i, e in enumerate(ev):
        cx = x0 + 40 + seg * (i + 0.5)
        w = int(seg - 30)
        col = RED if e.get("hl") else PALETTE[i % len(PALETTE)]
        when = text_block(e.get("when", ""), "black", 80, w, RED if e.get("hl") else INK, 1)
        dot = Image.new("RGBA", (60, 60), (0, 0, 0, 0)); ImageDraw.Draw(dot).ellipse((4, 4, 56, 56), fill=col, outline=INK, width=6)
        body = Image.new("RGBA", (w, int(y1 - ly - 50)), (0, 0, 0, 0)); bd = ImageDraw.Draw(body)
        yy = 0
        if e.get("icon"):
            em = icon_img(e["icon"], 160, project); body.alpha_composite(em, ((w - em.width) // 2, 0)); yy = 175
        f, ls = fit_font(e.get("text", ""), "bold", 64, w - 10, 3, 28)
        draw_lines(bd, ls, f, w / 2, yy, INK)
        grp = Image.new("RGBA", (w, int(y1 - top)), (0, 0, 0, 0))
        grp.alpha_composite(when, ((w - when.width) // 2, max(0, int(ly - top - 40 - when.height))))
        grp.alpha_composite(dot, ((w - 60) // 2, int(ly - top - 30)))
        grp.alpha_composite(body, (0, int(ly - top + 50)))
        parts.append((grp, (int(cx - w / 2), int(top)), e.get("at") or e.get("when", ""), "pop"))
    return {"kind": "parts", "base": base, "parts": parts}


BUILD = {"photo": build_photo, "items": build_items, "stat": build_stat, "bars": build_bars,
         "equation": build_equation, "list": build_list, "compare": build_compare, "chapter": build_chapter,
         "talk": build_talk, "board": build_board, "flow": build_flow, "timeline": build_timeline}
DEFAULT_POSE = {"photo": "point", "items": "point", "stat": "wow", "bars": "think", "equation": "point",
                "list": "think", "compare": "shrug", "chapter": "point", "talk": "happy", "board": "point", "flow": "point",
                "timeline": "think"}


# ---------------------------------------------------------------- âm thanh tổng hợp (không cần tải gì)
SR = 48000


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))


def sfx(name):
    if name == "pop":
        n = int(0.12 * SR); t = np.arange(n) / SR
        f = 900 * np.exp(-t * 18) + 380
        return 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.035)
    if name == "whoosh":
        n = int(0.55 * SR); rng = np.random.default_rng(3)
        x = rng.standard_normal(n)
        k = np.hanning(n)
        y = np.convolve(x, np.ones(18) / 18, "same") * k
        return 0.35 * y / np.abs(y).max()
    if name == "ding":
        n = int(1.2 * SR); t = np.arange(n) / SR
        y = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1568, 1), (3136, .35), (4704, .15)))
        return 0.28 * y * _env(n, 0.002, 0.35)
    if name == "cash":
        a = sfx("ding"); n = int(0.05 * SR)
        c = np.random.default_rng(5).standard_normal(n) * _env(n, 0.001, 0.01) * 0.4
        a[:n] += c
        return a
    if name == "tick":
        n = int(0.04 * SR); return 0.3 * np.random.default_rng(7).standard_normal(n) * _env(n, 0.0005, 0.006)
    return np.zeros(1)


def music_bed(seconds, bpm=88, key=0):
    """Nhạc nền lo-fi nhẹ tự tổng hợp (piano điện + kick + hi-hat), vòng hợp âm I–vi–IV–V. Mono."""
    beat = 60 / bpm
    bar = 4 * beat
    loop_n = int(4 * bar * SR)
    y = np.zeros(loop_n)
    base = 261.63 * 2 ** (key / 12)
    chords = [(0, 4, 7, 11), (-3, 0, 4, 7), (-7, -3, 0, 4), (-5, -1, 2, 5)]
    for ci, ch in enumerate(chords):
        for b in range(4):
            st = int((ci * bar + b * beat) * SR)
            n = int(beat * 1.9 * SR)
            t = np.arange(n) / SR
            note = sum(np.sin(2 * np.pi * base * 2 ** (s / 12) * t) + 0.3 * np.sin(4 * np.pi * base * 2 ** (s / 12) * t)
                       for s in ch) / len(ch)
            seg = 0.16 * note * _env(n, 0.01, 0.55 if b % 2 == 0 else 0.3)
            e = min(loop_n, st + n); y[st:e] += seg[:e - st]
            # bass
            n2 = int(beat * SR); t2 = np.arange(n2) / SR
            bs = 0.22 * np.sin(2 * np.pi * base / 2 * 2 ** (ch[0] / 12) * t2) * _env(n2, 0.01, 0.4)
            e2 = min(loop_n, st + n2); y[st:e2] += bs[:e2 - st]
    for k in range(int(16)):
        st = int(k * beat * SR)
        if k % 2 == 0:   # kick
            n = int(0.25 * SR); t = np.arange(n) / SR
            kk = 0.5 * np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * _env(n, 0.001, 0.12)
            e = min(loop_n, st + n); y[st:e] += kk[:e - st]
        for off in (0.5,):   # hi-hat lệch phách
            s2 = st + int(off * beat * SR)
            n = int(0.05 * SR)
            hh = 0.08 * np.random.default_rng(k).standard_normal(n) * _env(n, 0.0005, 0.015)
            e = min(loop_n, s2 + n); y[s2:e] += hh[:e - s2]
    y = np.convolve(y, np.ones(6) / 6, "same")   # làm mềm
    reps = int(math.ceil(seconds * SR / loop_n)) + 1
    out = np.tile(y, reps)[:int(seconds * SR)]
    fade = int(2 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    out[:int(1 * SR)] *= np.linspace(0, 1, int(1 * SR))
    return out / (np.abs(out).max() + 1e-9)
