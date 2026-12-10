"""Thumbnail YouTube kiểu "dễ bấm" (3 mẫu để A/B test) + ảnh đại diện kênh từ linh vật.

Cấu hình trong production.json → youtube.thumbs (thiếu mẫu nào thì mẫu đó tự suy từ thumb_text/thumb_badge):
  "reveal":   {"top": "CHỦ CẦM VỀ", "strike": "27 TRIỆU", "tag": "LÃI THẬT 9,6TR", "image": "S075", "pose": "wow"}
  "question": {"line1": "CẮT TÓC", "badge": "60K", "line2": "CHỦ GIỮ", "line3": "BAO NHIÊU?", "image": "S045", "pose": "think"}
  "versus":   {"left": {"label": "LÃI CHỦ", "value": "9,6TR", "image": "S075"},
               "right": {"label": "LƯƠNG THỢ", "value": "17,6TR", "image": "S035"}, "pose": "shrug"}
  "stairs":   {"line1": "PHỞ VẪN TĂNG", "line2": "ĐỀU ĐỀU", "steps": ["80K", "90K", "100K", "120K"], "image": "...", "pose": "wow"}
  "price":    {"label": "BÁT PHỞ", "old": "80K", "new": "120K", "stamp": "KHÔNG GIẢM GIÁ", "image": "...", "pose": "wow"}
  "cover":    {"line1": "VÌ SAO", "badge": "59K", "line2": "VẪN LỜI?", "image": "...", "pose": "wow"}   # ảnh bìa DỌC 1080×1920 cho Short
Nguyên tắc: ≤ 5 chữ mỗi dòng, 1 con số gây bất ngờ, linh vật có cảm xúc, tương phản mạnh; số phải khớp video.
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter
import bbkit as K

W, H = K.W, K.H
YEL, RED, BLK, WHT = (255, 214, 0, 255), (226, 30, 30), (0, 0, 0), (255, 255, 255)


# ------------------------------------------------------------------ tiện ích
def img_path(project, ref):
    if not ref: return None
    for p in (ref, os.path.join(project, ref)):
        if os.path.isfile(p): return p
    for d in ("assets/images", "assets/images_ai"):
        for e in (".png", ".jpg", ".jpeg", ".webp"):
            p = os.path.join(project, d, os.path.basename(ref) + e)
            if os.path.isfile(p): return p
    return None


def photo(project, ref, w, h, icon="💰"):
    p = img_path(project, ref)
    if p:
        return K.cover(Image.open(p).convert("RGB"), w, h).convert("RGBA")
    im = K.paper_bg().convert("RGBA").resize((w, h)) if w * h else Image.new("RGBA", (w, h))
    em = K.emoji_img(icon, int(min(w, h) * 0.5))
    im.alpha_composite(em, ((w - em.width) // 2, (h - em.height) // 2))
    return im


def sticker(im, px=14):
    """viền trắng dày + bóng cho linh vật (kiểu sticker)."""
    pad = px + 4
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(im, (pad, pad))
    a = big.split()[3].filter(ImageFilter.MaxFilter(px * 2 + 1))
    st = Image.new("RGBA", big.size, (255, 255, 255, 255)); st.putalpha(a)
    sh = Image.new("RGBA", big.size, (0, 0, 0, 255)); sh.putalpha(a.point(lambda v: int(v * 0.45)))
    out = Image.new("RGBA", (big.width + 30, big.height + 30), (0, 0, 0, 0))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (18, 22))
    out.alpha_composite(st, (0, 0)); out.alpha_composite(big, (0, 0))
    return out


def mascot(pose, height, mascot_dir=None, mouth=True):
    if mascot_dir:
        m = K.mascot(pose, 1.0, mouth_open=mouth, custom_dir=mascot_dir)
    else:
        m = K.draw_mascot(pose, mouth_open=mouth)
    return sticker(m.resize((int(m.width * height / m.height), height), Image.LANCZOS))


def text(d, xy, txt, size, fill, maxw, stroke=16, anchor="la", minsize=70):
    """chữ IN HOA đậm viền đen, tự thu nhỏ cho vừa maxw."""
    txt = txt.upper()
    while size > minsize and K.text_size(txt, K.font("black", size), stroke)[0] > maxw:
        size -= 6
    f = K.font("black", size)
    d.text(xy, txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=BLK, anchor=anchor)
    return K.text_size(txt, f, stroke)


def label_box(txt, size, fill, fg, maxw, angle=0):
    txt = txt.upper()
    while size > 60 and K.text_size(txt, K.font("black", size))[0] > maxw - 80: size -= 6
    f = K.font("black", size)
    tw, th, _ = K.text_size(txt, f)
    b = Image.new("RGBA", (tw + 90, int(size * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.rounded_rectangle((6, 6, b.width - 6, b.height - 6), radius=int(size * 0.25), fill=fill, outline=BLK, width=12)
    d.text((b.width / 2, b.height / 2), txt, font=f, fill=fg, anchor="mm")
    return b.rotate(angle, expand=True, resample=Image.BICUBIC) if angle else b


def rays(cx, cy, c1=YEL, c2=(255, 196, 0, 255), n=24):
    im = Image.new("RGBA", (W, H), c1)
    d = ImageDraw.Draw(im)
    for i in range(0, n, 2):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.polygon([(cx, cy), (cx + 3000 * math.cos(a0), cy + 3000 * math.sin(a0)),
                   (cx + 3000 * math.cos(a1), cy + 3000 * math.sin(a1))], fill=c2)
    return im


def first_photo(pr):
    return next((s.get("image") or s["id"] for s in pr["scenes"] if s.get("type", "photo") == "photo"), None)


# ------------------------------------------------------------------ 3 mẫu
def reveal(P, pr, c, md=None):
    """Con số "cầm về" bị gạch đỏ → nhãn đỏ con số thật. Hợp khi video có 1 cú lật số liệu."""
    im = rays(1500, 700)
    im.alpha_composite(photo(P, c.get("image") or first_photo(pr), 900, H), (0, 0))
    g = Image.new("RGBA", (300, H), (0, 0, 0, 0))
    for x in range(300): ImageDraw.Draw(g).line((x, 0, x, H), fill=YEL[:3] + (int(255 * x / 300),))
    im.alpha_composite(g, (620, 0))
    d = ImageDraw.Draw(im)
    text(d, (80, 60), c.get("top", ""), 110, WHT, 1000)
    if c.get("strike"):
        w, h, bb = text(d, (80, 190), c["strike"], 210, WHT, 1100)
        d.line((70, 190 + bb[1] + h * 0.55, 80 + w - 10, 190 + bb[1] + h * 0.48), fill=RED, width=26)
    if c.get("tag"):
        im.alpha_composite(label_box(c["tag"], 150, RED, WHT, 1050, -4), (40, 560))
    m = mascot(c.get("pose", "wow"), 907, md)
    im.alpha_composite(m, (W - m.width + 40, H - m.height + 150))
    return im


def question(P, pr, c, md=None):
    """Ảnh thật làm nền, chữ câu hỏi + nhãn giá vàng. Hợp với câu hỏi ai cũng từng nghĩ."""
    im = photo(P, c.get("image") or first_photo(pr), W, H)
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(dark)
    for x in range(W): dd.line((x, 0, x, H), fill=(10, 10, 20, int(215 * max(0, 1 - x / 1300))))
    im.alpha_composite(dark)
    d = ImageDraw.Draw(im)
    y = 70
    if c.get("line1"):
        text(d, (70, y), c["line1"], 190, WHT, 1150); y += 210
    if c.get("badge"):
        b = label_box(c["badge"], 230, YEL, (20, 20, 20), 1000, 5); im.alpha_composite(b, (60, y)); y += b.height + 10
    y = max(y, 640)
    if c.get("line2"):
        text(d, (70, y), c["line2"], 150, WHT, 1150); y += 160
    if c.get("line3"):
        text(d, (70, y), c["line3"], 170, YEL, 1150)
    m = mascot(c.get("pose", "think"), 800, md, mouth=False)
    im.alpha_composite(m, (W - m.width + 20, H - m.height + 120))
    return im


def versus(P, pr, c, md=None):
    """Hai nửa ảnh đối lập, 2 con số + VS. Hợp với so sánh gây tranh luận."""
    im = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    L, R = c.get("left", {}), c.get("right", {})
    im.alpha_composite(photo(P, L.get("image") or first_photo(pr), W // 2, H), (0, 0))
    im.alpha_composite(photo(P, R.get("image") or first_photo(pr), W // 2, H), (W // 2, 0))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
    do.rectangle((0, 0, W // 2, H), fill=(180, 20, 20, 90)); do.rectangle((W // 2, 0, W, H), fill=(10, 120, 60, 90))
    im.alpha_composite(ov)
    d = ImageDraw.Draw(im)
    d.rectangle((W // 2 - 8, 0, W // 2 + 8, H), fill=WHT)
    for side, s in ((0, L), (1, R)):
        cx = W // 4 + side * W // 2
        text(d, (cx, 90), s.get("label", ""), 150, WHT, W // 2 - 120, anchor="ma")
        text(d, (cx, 330), s.get("value", ""), 220, YEL[:3], W // 2 - 200, anchor="ma")
    vs = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); dv = ImageDraw.Draw(vs)
    dv.ellipse((6, 6, 254, 254), fill=YEL, outline=BLK, width=12)
    dv.text((130, 132), "VS", font=K.font("black", 130), fill=BLK, anchor="mm")
    im.alpha_composite(vs, (W // 2 - 130, 330))
    m = mascot(c.get("pose", "shrug"), 747, md)
    im.alpha_composite(m, (W // 2 - m.width // 2, H - m.height + 300))
    return im


def _left_dark(im, reach=1250, alpha=225):
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(dark)
    for x in range(W): dd.line((x, 0, x, H), fill=(8, 8, 14, int(alpha * max(0, 1 - x / reach))))
    im.alpha_composite(dark)


def stairs(P, pr, c, md=None):
    """Bậc thang giá tăng dần (80K → 90K → 100K → 120K) + mũi tên đỏ đi lên. Hợp với "giá vẫn tăng đều đều"."""
    im = photo(P, c.get("image") or first_photo(pr), W, H)
    _left_dark(im, 1500, 235)
    d = ImageDraw.Draw(im)
    text(d, (70, 50), c.get("line1", ""), 175, WHT, 1250)
    if c.get("line2"): text(d, (70, 240), c["line2"], 190, YEL[:3], 1250)
    steps = c.get("steps", [])[:5]
    n = max(1, len(steps)); x0, base_y, sw = 60, H - 40, 300
    pts = []
    for i, v in enumerate(steps):
        hgt = 170 + i * 95
        last = i == n - 1
        bx, by = x0 + i * (sw + 18), base_y - hgt
        d.rounded_rectangle((bx, by, bx + sw, base_y), radius=22, fill=(RED if last else (255, 255, 255)), outline=BLK, width=10)
        size = 120 if last else 96
        f = K.font("black", size)
        while K.text_size(v, f)[0] > sw - 30: size -= 6; f = K.font("black", size)
        d.text((bx + sw / 2, by + 24), v.upper(), font=f, fill=(WHT if last else BLK), anchor="ma",
               stroke_width=6 if last else 0, stroke_fill=BLK)
        pts.append((bx + sw / 2, by - 30))
    if len(pts) > 1:   # mũi tên đỏ đi lên qua các bậc
        a = [(x, y - 40) for x, y in pts]
        d.line(a, fill=BLK, width=40, joint="curve"); d.line(a, fill=RED, width=26, joint="curve")
        (xa, ya), (xb, yb) = a[-2], a[-1]
        ang = math.atan2(yb - ya, xb - xa); L = 90
        tip = (xb + 40 * math.cos(ang), yb + 40 * math.sin(ang))
        head = [tip, (tip[0] - L * math.cos(ang - 0.5), tip[1] - L * math.sin(ang - 0.5)),
                (tip[0] - L * math.cos(ang + 0.5), tip[1] - L * math.sin(ang + 0.5))]
        d.polygon(head, fill=RED, outline=BLK, width=8)
    m = mascot(c.get("pose", "wow"), 760, md)
    im.alpha_composite(m, (W - m.width + 30, H - m.height + 110))
    return im


def price(P, pr, c, md=None):
    """Giá cũ bị gạch → giá mới khổng lồ trên nhãn vàng + con dấu đỏ ("KHÔNG GIẢM GIÁ")."""
    im = photo(P, c.get("image") or first_photo(pr), W, H)
    _left_dark(im, 1300, 230)
    d = ImageDraw.Draw(im)
    y = 50
    if c.get("label"):
        text(d, (70, y), c["label"], 150, WHT, 1100); y += 175
    if c.get("old"):
        w, h, bb = text(d, (80, y), c["old"], 170, (230, 230, 230), 900)
        d.line((70, y + bb[1] + h * 0.58, 90 + w, y + bb[1] + h * 0.42), fill=RED, width=28)
        y += 200
    if c.get("new"):
        b = label_box(c["new"], 330, YEL, (15, 15, 15), 1150, 4); im.alpha_composite(b, (40, y - 10)); y += b.height
    if c.get("stamp"):
        st = label_box(c["stamp"], 120, RED, WHT, 1150, -6); im.alpha_composite(st, (50, min(H - st.height - 20, y + 10)))
    m = mascot(c.get("pose", "wow"), 760, md)
    im.alpha_composite(m, (W - m.width + 30, H - m.height + 110))
    return im


def cover(P, pr, c, md=None):
    """Ảnh bìa dọc 1080×1920 cho YouTube Shorts: ảnh nền + chữ lớn phía trên + nhãn vàng + linh vật. Chừa đáy cho nút."""
    w, h = 1080, 1920
    im = photo(P, c.get("image") or first_photo(pr), w, h)
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
    for y in range(h):
        a = 0.82 * max(0, 1 - y / 1100) + 0.55 * max(0, (y - 1350) / 570)
        do.line((0, y, w, y), fill=(10, 10, 20, int(255 * min(1, a))))
    im.alpha_composite(ov)
    d = ImageDraw.Draw(im)
    y = 170
    if c.get("line1"):
        tw, th, _ = text(d, (w / 2, y), c["line1"], 150, WHT, w - 100, anchor="ma"); y += th + 40
    if c.get("badge"):
        b = label_box(c["badge"], 200, YEL, (20, 20, 20), w - 80, -3); im.alpha_composite(b, ((w - b.width) // 2, y)); y += b.height + 20
    if c.get("line2"):
        tw, th, _ = text(d, (w / 2, y), c["line2"], 130, YEL[:3], w - 100, anchor="ma"); y += th + 20
    m = mascot(c.get("pose", "wow"), 720, md)
    im.alpha_composite(m, (w - m.width + 60, h - m.height - 260))
    return im


TEMPLATES = {"reveal": reveal, "question": question, "versus": versus, "stairs": stairs, "price": price, "cover": cover}


def defaults(pr):
    """Suy cấu hình mẫu "question" từ thumb_text/thumb_badge khi chưa khai báo youtube.thumbs."""
    yt = pr.get("youtube", {})
    tt = yt.get("thumb_text") or [pr.get("title", "")]
    return {"question": {"line1": tt[0], "badge": yt.get("thumb_badge"), "line3": tt[-1] if len(tt) > 1 else "",
                         "image": yt.get("thumb_image")}}


def make_all(P, pr, out_dir, mascot_dir=None):
    """→ list (tên mẫu, đường dẫn). Mẫu đầu tiên cũng lưu thành <slug>_thumb.jpg (thumbnail chính)."""
    cfg = pr.get("youtube", {}).get("thumbs") or defaults(pr)
    slug = pr.get("slug", "video")
    res = []
    for i, (name, c) in enumerate(cfg.items()):
        if name not in TEMPLATES: continue
        im = TEMPLATES[name](P, pr, c, mascot_dir).convert("RGB")
        im = im if name == "cover" else im.resize((1280, 720), Image.LANCZOS)
        p = os.path.join(out_dir, f"{slug}_thumb_{chr(65 + i)}_{name}.jpg")
        im.save(p, quality=94); res.append((name, p))
        if i == 0: im.save(os.path.join(out_dir, f"{slug}_thumb.jpg"), quality=94)
    # xem thử cỡ điện thoại
    if res:
        sheet = Image.new("RGB", (len(res) * 380 + 20, 230), (15, 15, 15))
        for i, (n, p) in enumerate(res):
            t = Image.open(p)
            t = t.resize((360, 203), Image.LANCZOS) if n != "cover" else t.resize((114, 203), Image.LANCZOS)
            sheet.paste(t, (10 + i * 380, 14))
        sheet.save(os.path.join(out_dir, f"{slug}_thumbs_mobile_preview.jpg"))
    return res


def avatar(out_path, pose="happy", bg=YEL, mascot_dir=None):
    """Ảnh đại diện kênh 800×800 (YouTube tự cắt tròn) + bản tròn xem thử."""
    S = 800
    im = Image.new("RGBA", (S, S), bg)
    d = ImageDraw.Draw(im)
    for r in range(S // 2, 0, -60):
        d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), outline=(255, 196, 0, 255), width=18)
    if mascot_dir:
        m = K.mascot(pose, 1.0, mouth_open=True, custom_dir=mascot_dir)
        m = m.crop((0, 0, m.width, int(m.height * 0.7)))
    else:
        m = K.draw_mascot(pose, mouth_open=True).crop((60, 40, 800, 780))   # đầu + vai
    s = 700 / max(m.size)
    m = m.resize((int(m.width * s), int(m.height * s)), Image.LANCZOS)
    im.alpha_composite(m, ((S - m.width) // 2, S - m.height + 10))
    im.convert("RGB").save(out_path)
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
    c = im.copy(); c.putalpha(mask)
    c.save(os.path.splitext(out_path)[0] + "_tron_xem_thu.png")
    return out_path
