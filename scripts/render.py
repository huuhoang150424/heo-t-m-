#!/usr/bin/env python3
"""Dựng video phân tích kinh doanh từ production.json.

    python3 render.py <dự án> --check              # kiểm tra production.json, ước tính thời lượng
    python3 render.py <dự án> --still              # 1 khung hình/cảnh + build/contact_sheet.jpg để duyệt
    python3 render.py <dự án> [--jobs 4] [--only S001,S002] [--force] [--music off|<file>] [--no-subs]

Mỗi cảnh: nền giấy kẻ ô + linh vật (nhép miệng theo giọng, chớp mắt, nhún) + khung nội dung theo `type`
+ chữ nổi vàng (`caption`) + phụ đề trắng (từ `vo`). Thời lượng cảnh = độ dài giọng thật (build/voice/<id>.wav).
Kết quả: output/<slug>.mp4, output/<slug>.srt, build/timeline.json (mốc chương cho pack.py).

Định dạng: production.json "format": "long" (mặc định, 16:9 1920×1080) | "short" (YouTube Shorts dọc 1080×1920).
Short: mỗi cảnh vẫn dựng như bản 16:9 rồi đặt vào giữa khung dọc; phía trên là tiêu đề cố định ("short": {"title":
["DÒNG 1", "DÒNG 2"]}), phía dưới là chữ nổi + phụ đề cỡ lớn, trên cùng có thanh tiến trình. Chừa đáy ~420px cho nút YouTube.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env
_env.ensure(["PIL", "numpy"], [".venv"])

import argparse, hashlib, json, math, re, subprocess, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image
import bbkit as K

LEAD, TAIL, CH_LEAD = 0.2, 0.35, 0.6
SW, SH = 1080, 1920                      # khung Short
CROP = (380, 40, 1900, 870)              # phần nội dung của cảnh 16:9 (bỏ cột linh vật) được phóng vào khung dọc
STAGE_Y = 440
STAGE_H = round(SW * (CROP[3] - CROP[1]) / (CROP[2] - CROP[0]))   # ≈ 590
SHORT_TEXT_Y = STAGE_Y + STAGE_H + 30    # chữ nổi + phụ đề bắt đầu từ đây (bên phải linh vật)
SHORT_TEXT_CX, SHORT_TEXT_W = 660, 780
FLAT = (252, 252, 250)
SYL_PER_SEC = 4.1


def syl(t):
    return len(re.findall(r"[^\s\.\,\!\?\:\;\"“”…\-–—\(\)]+", t or ""))


def load_prod(P):
    pr = json.load(open(os.path.join(P, "production.json"), encoding="utf-8"))
    for i, sc in enumerate(pr["scenes"]):
        sc.setdefault("id", f"S{i + 1:03d}")
    return pr


def voice_path(P, sid):
    for d in ("build/voice", "assets/voice"):
        for e in (".wav",):
            p = os.path.join(P, d, sid + e)
            if os.path.exists(p): return p
    return None


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


def read_audio(p, sr=K.SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def timeline(P, pr):
    """→ list cảnh kèm lead, vdur (giọng), nframes, start (giây)."""
    out, t = [], 0.0
    scenes = pr["scenes"]
    for i, sc in enumerate(scenes):
        vp = voice_path(P, sc["id"])
        vdur = wav_dur(vp) if vp else (syl(sc.get("vo")) / SYL_PER_SEC if sc.get("vo") else 0)
        lead = CH_LEAD if sc.get("type") == "chapter" else LEAD
        dur = lead + vdur + TAIL
        if sc.get("type") == "chapter": dur = max(dur, 2.6)
        dur = max(dur, float(sc.get("min_dur", 1.6)))
        if i == len(scenes) - 1: dur += 1.5
        n = int(round(dur * K.FPS))
        out.append(dict(sc=sc, lead=lead, vdur=vdur, voice=vp, nframes=n, start=t))
        t += n / K.FPS
    # board "continue": mang các phần tử đã vẽ của board liền trước sang (vẽ tĩnh), để khung hình bồi đắp dần
    prev = []
    for x in out:
        sc = x["sc"]
        if sc.get("type") == "board":
            if sc.get("continue"):
                x["sc"] = sc = dict(sc, _prev=list(prev))
            else:
                prev = []
            prev = prev + [e for e in sc.get("elements", []) if not e.get("temp")]
        else:
            prev = []
    return out, t


def check(P, pr):
    errs, req = [], {"photo": [], "items": ["items"], "stat": ["value"], "bars": ["bars"], "equation": ["terms"],
                     "list": ["items"], "compare": ["left", "right"], "chapter": ["title"], "talk": [], "board": ["elements"], "flow": ["nodes"], "timeline": ["events"]}
    ids = set()
    for sc in pr["scenes"]:
        tp = sc.get("type", "photo")
        if sc["id"] in ids: errs.append(f"{sc['id']}: trùng id")
        ids.add(sc["id"])
        if tp not in req: errs.append(f"{sc['id']}: type '{tp}' không hỗ trợ ({', '.join(req)})"); continue
        for k in req[tp]:
            if k not in sc: errs.append(f"{sc['id']}: type {tp} thiếu '{k}'")
        if tp != "chapter" and not sc.get("vo"): errs.append(f"{sc['id']}: thiếu lời đọc 'vo'")
        if sc.get("caption") and len(sc["caption"]) > 60: errs.append(f"{sc['id']}: caption dài {len(sc['caption'])} ký tự (≤ 60)")
        if sc.get("pose") and sc["pose"] not in K.POSES: errs.append(f"{sc['id']}: pose '{sc['pose']}' (chọn {K.POSES})")
    tl, total = timeline(P, pr)
    long_ = [f"{x['sc']['id']} {x['nframes'] / K.FPS:.1f}s" for x in tl if x["nframes"] / K.FPS > 11]
    nv = sum(1 for x in tl if x["voice"])
    types = {}
    for sc in pr["scenes"]: types[sc.get("type", "photo")] = types.get(sc.get("type", "photo"), 0) + 1
    missing_img = [sc["id"] for sc in pr["scenes"] if sc.get("type", "photo") == "photo"
                   and K.build_photo(sc, P)["kind"] != "photo"]
    print(f"{len(tl)} cảnh · {total / 60:.1f} phút ({'giọng thật' if nv == len(tl) else f'ước tính, {nv}/{len(tl)} có giọng'})")
    print("kiểu cảnh:", ", ".join(f"{k} {v}" for k, v in sorted(types.items(), key=lambda x: -x[1])))
    if missing_img: print(f"cảnh photo chưa có ảnh ({len(missing_img)}, sẽ hiện thẻ emoji): {' '.join(missing_img[:30])}")
    if long_: print("cảnh > 11s (nên tách):", ", ".join(long_))
    for e in errs: print("  LỖI", e)
    return not errs


# ------------------------------------------------------------------ ghép khung hình
def blend(dst, im, x, y, alpha=1.0):
    """dán ảnh RGBA (PIL) lên mảng RGB uint8 tại (x, y)."""
    a = np.asarray(im)
    h, w = a.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    s = a[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255.0 * alpha
    d = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (d * (1 - al) + s[..., :3] * al).astype(np.uint8)


def ease_back(k):
    k = min(1.0, max(0.0, k)); c = 1.70158
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


def pop(im, k):
    """phóng từ 0.6 → 1 (nảy nhẹ). Trả (ảnh, dx, dy) để giữ tâm."""
    s = 0.6 + 0.4 * ease_back(k)
    if abs(s - 1) < 0.004: return im, 0, 0
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
    return im.resize((w, h), Image.BILINEAR), (im.width - w) / 2, (im.height - h) / 2


def crop_layer(im):
    bb = im.getbbox()
    if not bb: return None
    return im.crop(bb), bb[0], bb[1]


class Scene:
    def __init__(self, x, P, opts):
        self.sc, self.P, self.o = x["sc"], P, opts
        self.short = bool(opts.get("short"))
        self.gstart, self.total = x["start"], max(opts.get("total", 1.0), 0.1)
        sc = self.sc
        self.tp = sc.get("type", "photo")
        self.n, self.lead, self.vdur = x["nframes"], x["lead"], x["vdur"]
        self.dur = self.n / K.FPS
        self.info = K.BUILD[self.tp](sc, P)
        labels = [p[2] for p in self.info.get("parts", [])] if self.info.get("kind") == "parts" else \
                 [r[0]["label"] for r in self.info.get("rows", [])]
        self.times = K.appear_times(sc.get("vo", ""), labels, max(self.vdur, 1.0), self.lead) if labels else []
        if self.tp == "chapter": self.times = [0.15]
        self.settle = (max(self.times) + 0.45) if self.times else 0.45
        if self.tp in ("stat",): self.settle = self.lead + 1.6
        if self.tp == "bars": self.settle = max(self.times or [0]) + 0.7
        if self.info.get("kind") == "parts" and any(len(p) > 3 and p[3] == "wipe" for p in self.info["parts"]):
            self.settle = max(self.times or [0]) + 0.8
        self.pen = K.emoji_img("✏️", 90) if self.info.get("kind") == "parts" else None
        self.cache = None
        # linh vật
        self.pose = sc.get("pose") or K.DEFAULT_POSE.get(self.tp, "idle")
        big = self.tp == "talk"
        self.mscale = 0.62 if big else 0.42
        self.mpos = (170 if big else 26, K.H - int(K.MC_H * self.mscale) + (40 if big else 22))
        self.mdir = opts.get("mascot_dir")
        # khẩu hình: biên độ giọng theo từng khung
        self.env = np.zeros(self.n)
        if x["voice"]:
            a = read_audio(x["voice"], 16000)
            hop = 16000 // K.FPS
            rms = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(a) else 0
                            for i in range(int(len(a) / hop) + 1)])
            if rms.max() > 0: rms /= np.percentile(rms[rms > 0], 90) + 1e-9
            off = int(round(self.lead * K.FPS))
            for i in range(self.n):
                j = i - off
                if 0 <= j < len(rms): self.env[i] = rms[j]
        # chữ
        big_m = self.tp == "talk"
        self.text_cx = 1290 if big_m else (K.CONTENT[0] + K.CONTENT[2]) / 2
        tw = 1080 if big_m else 1380
        if self.short:
            self.cap = K.caption_layer(sc["caption"], maxw=SHORT_TEXT_W, size=72) if sc.get("caption") else None
        else:
            self.cap = K.caption_layer(sc["caption"], maxw=tw) if sc.get("caption") else None
        self.subs = []
        if sc.get("vo") and not opts.get("no_subs") and self.tp != "chapter":
            sents = K.split_sentences(sc["vo"])
            tot = sum(len(s) for s in sents) or 1
            t = self.lead
            for s in sents:
                d = max(self.vdur, 0.5) * len(s) / tot
                lay = K.subtitle_layer(s, maxw=SHORT_TEXT_W, size=54, lines=3) if self.short else K.subtitle_layer(s, maxw=tw + 100)
                self.subs.append((t, t + d, lay, s)); t += d
        # ảnh: bóng đổ tĩnh + vị trí
        if self.info["kind"] in ("photo", "card"):
            if self.info["kind"] == "photo":
                bw, bh = self.info["box"]; fw, fh = bw + 32, bh + 32
            else:
                fw, fh = self.info["base"].size
            ang = self.info["angle"]
            sh = Image.new("RGBA", (fw + 80, fh + 80), (0, 0, 0, 0))
            sh.alpha_composite(Image.new("RGBA", (fw, fh), (0, 0, 0, 80)), (50, 56))
            from PIL import ImageFilter
            self.shadow = sh.filter(ImageFilter.GaussianBlur(16)).rotate(ang, expand=True, resample=Image.BICUBIC)
            x0, y0, x1, y1 = K.CONTENT
            self.cx, self.cy = (x0 + x1) / 2 + 20, (y0 + y1) / 2 - 10

    # nội dung tại thời điểm t → list (ảnh, x, y)
    def content(self, t):
        kind = self.info["kind"]
        if kind in ("photo", "card"):
            im = K.photo_frame(self.info, t, self.dur) if kind == "photo" else self.info["base"]
            im = im.rotate(self.info["angle"], expand=True, resample=Image.BICUBIC)
            k = min(1.0, t / 0.35)
            out = [(self.shadow, self.cx - self.shadow.width / 2, self.cy - self.shadow.height / 2 + 6, k)]
            pim, dx, dy = pop(im, k)
            out.append((pim, self.cx - im.width / 2 + dx, self.cy - im.height / 2 + dy, min(1, k * 2)))
            return out
        if self.cache is not None and t >= self.settle:
            return self.cache
        if kind == "parts":
            out = []
            c = crop_layer(self.info["base"])
            if c: out.append((c[0], c[1], c[2], 1.0))
            for part, ta in zip(self.info["parts"], self.times):
                im, (x, y) = part[0], part[1]
                anim = part[3] if len(part) > 3 else "pop"
                if t < ta: continue
                if anim == "wipe":
                    k = min(1.0, (t - ta) / 0.7)
                    w = max(1, int(im.width * k))
                    out.append((im.crop((0, 0, w, im.height)), x, y, 1.0))
                    if k < 1 and self.pen is not None:
                        out.append((self.pen, x + w - 18, y + im.height * 0.55 - self.pen.height + 30, 1.0))
                    continue
                pim, dx, dy = pop(im, (t - ta) / 0.32)
                out.append((pim, x + dx, y + dy, min(1, (t - ta) / 0.12)))
        elif kind == "stat":
            c = crop_layer(K.stat_frame(self.sc, t, self.dur, self.lead))
            k = min(1.0, t / 0.3)
            out = []
            if c:
                pim, dx, dy = pop(c[0], k)
                out.append((pim, c[1] + dx, c[2] + dy, 1.0))
        elif kind == "bars":
            c = crop_layer(K.bars_frame(self.info, self.sc, t, self.dur, self.lead, self.times))
            out = [(c[0], c[1], c[2], 1.0)] if c else []
        else:
            out = []
        if t >= self.settle:
            # gộp thành một lớp để các khung sau nhanh
            lay = Image.new("RGBA", (K.W, K.H), (0, 0, 0, 0))
            for im, x, y, a in out:
                if a >= 0.999: lay.alpha_composite(im, (int(x), int(y)))
            c = crop_layer(lay)
            self.cache = [(c[0], c[1], c[2], 1.0)] if c else []
            return self.cache
        return out

    def frame(self, i, bg):
        t = i / K.FPS
        f = bg.copy()
        for im, x, y, a in self.content(t):
            blend(f, im, x, y, a)
        # linh vật
        talking = self.env[i] > 0.35 and (i // 2) % 2 == 0 if i < len(self.env) else False
        blink = (t + (K.seed_of(self.sc["id"]) % 17) / 10) % 3.4 < 0.12
        m = K.mascot(self.pose, self.mscale, eyes_open=not blink, mouth_open=talking, custom_dir=self.mdir)
        bob = 7 * math.sin(2 * math.pi * t / 1.7)
        if self.short:
            return self.short_frame(f, t, m, bob)
        blend(f, m, self.mpos[0], self.mpos[1] + bob)
        # chữ nổi + phụ đề
        cx = self.text_cx
        sub = next((s for s in self.subs if s[0] <= t < s[1] + 0.15), None)
        ybot = K.H - 36
        if sub:
            blend(f, sub[2], cx - sub[2].width / 2, ybot - sub[2].height)
            ybot -= sub[2].height - 6
        if self.cap is not None and t >= self.lead * 0.5:
            k = min(1.0, (t - self.lead * 0.5) / 0.25)
            pim, dx, dy = pop(self.cap, k)
            blend(f, pim, cx - self.cap.width / 2 + dx, ybot - self.cap.height + dy)
        return f

    def short_frame(self, stage, t, m, bob):
        """khung dọc 1080×1920: thanh tiến trình, tiêu đề cố định, phần nội dung cảnh phóng to,
        linh vật dưới-trái, chữ nổi + phụ đề bên phải linh vật. Đáy ~400px để trống cho nút YouTube."""
        v = short_bg().copy()
        st = Image.fromarray(stage[CROP[1]:CROP[3], CROP[0]:CROP[2]]).resize((SW, STAGE_H), Image.LANCZOS)
        v[STAGE_Y:STAGE_Y + STAGE_H] = np.asarray(st)
        title = short_title(self.o.get("short_title") or ())
        if title is not None:
            blend(v, title, (SW - title.width) / 2, max(60, STAGE_Y - 20 - title.height))
        k = min(1.0, (self.gstart + t) / self.total)
        v[0:14, :int(SW * k)] = K.RED
        mh = 400 if self.tp == "talk" else 330
        if m.height != mh:
            m = m.resize((int(m.width * mh / m.height), mh), Image.LANCZOS)
        blend(v, m, 10, STAGE_Y + STAGE_H - 70 + bob)
        y, cx = SHORT_TEXT_Y, SHORT_TEXT_CX
        if self.cap is not None and t >= self.lead * 0.5:
            kk = min(1.0, (t - self.lead * 0.5) / 0.25)
            pim, dx, dy = pop(self.cap, kk)
            blend(v, pim, cx - self.cap.width / 2 + dx, y + dy)
            y += self.cap.height + 6
        sub = next((s for s in self.subs if s[0] <= t < s[1] + 0.15), None)
        if sub:
            blend(v, sub[2], cx - sub[2].width / 2, y)
        return v

    def still_time(self):
        return max(self.settle + 0.1, self.dur * 0.6)


_BG = {}


def bg(style="grid"):
    if style not in _BG:
        _BG[style] = np.full((K.H, K.W, 3), FLAT, np.uint8) if style == "flat" else np.asarray(K.paper_bg(style=style)).copy()
    return _BG[style]


def short_bg():
    if "short" not in _BG: _BG["short"] = np.full((SH, SW, 3), FLAT, np.uint8)
    return _BG["short"]


_TITLE = {}


def short_title(lines):
    """tiêu đề cố định phía trên của Short: dòng đầu chữ đen, các dòng sau nền highlight vàng."""
    lines = tuple(lines)
    if not lines: return None
    if lines not in _TITLE:
        ims = [K.text_block(l.upper(), "black", 96, 1000, K.INK, 2, hl=K.YELLOW if i else None) for i, l in enumerate(lines)]
        out = Image.new("RGBA", (max(i.width for i in ims), sum(i.height for i in ims)), (0, 0, 0, 0))
        y = 0
        for i in ims:
            out.alpha_composite(i, ((out.width - i.width) // 2, y)); y += i.height
        _TITLE[lines] = out
    return _TITLE[lines]


def scene_key(x, P, opts):
    s = json.dumps([x["sc"], x["nframes"], x["lead"], opts.get("no_subs"), opts.get("mascot_dir"), opts.get("background", "grid"), 3,
                    [opts.get("short_title"), x["start"], opts.get("total")] if opts.get("short") else None], ensure_ascii=False,
                   sort_keys=True)
    if x["voice"]: s += str(os.path.getmtime(x["voice"]))
    if x["sc"].get("type", "photo") == "photo":
        info = K.build_photo(x["sc"], P)
        s += info["kind"]
        for d in ("assets/images", "assets/images_ai"):
            for e in (".png", ".jpg", ".jpeg", ".webp"):
                f = os.path.join(P, d, os.path.basename(x["sc"].get("image") or x["sc"]["id"]) + e)
                if os.path.exists(f): s += str(os.path.getmtime(f))
    return hashlib.md5(s.encode()).hexdigest()


def render_clip(args):
    x, P, opts = args
    sid = x["sc"]["id"]
    out = os.path.join(P, "build", "clips", sid + ".mp4")
    key = scene_key(x, P, opts)
    kp = out + ".key"
    if not opts.get("force") and os.path.exists(out) and os.path.exists(kp) and open(kp).read() == key:
        return sid, "bỏ qua"
    s = Scene(x, P, opts)
    fw, fh = (SW, SH) if opts.get("short") else (K.W, K.H)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{fw}x{fh}", "-r", str(K.FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(K.FPS), out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    b = bg(opts.get("background", "grid"))
    for i in range(s.n):
        p.stdin.write(s.frame(i, b).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise RuntimeError(f"ffmpeg lỗi ở {sid}")
    open(kp, "w").write(key)
    return sid, f"{s.n / K.FPS:.1f}s"


def stills(P, tl, opts):
    os.makedirs(os.path.join(P, "build", "stills"), exist_ok=True)
    thumbs = []
    for x in tl:
        s = Scene(x, P, opts)
        s.n = max(s.n, int(s.still_time() * K.FPS) + 1)
        f = s.frame(int(s.still_time() * K.FPS), bg(opts.get("background", "grid")))
        im = Image.fromarray(f)
        im.save(os.path.join(P, "build", "stills", x["sc"]["id"] + ".jpg"), quality=88)
        thumbs.append((x["sc"]["id"], im.resize((270, 480) if opts.get("short") else (480, 270), Image.LANCZOS)))
    if opts.get("short"):
        from PIL import ImageDraw
        cols = 8
        rows = math.ceil(len(thumbs) / cols)
        sheet = Image.new("RGB", (cols * 280 + 10, rows * 520 + 10), (30, 30, 34))
        d = ImageDraw.Draw(sheet)
        for i, (sid, im) in enumerate(thumbs):
            x, y = 10 + (i % cols) * 280, 10 + (i // cols) * 520
            sheet.paste(im, (x, y)); d.text((x, y + 484), sid, fill=(230, 230, 230), font=K.font("bold", 24))
        p = os.path.join(P, "build", "contact_sheet.jpg")
        sheet.save(p, quality=85)
        return print("Contact sheet:", p)
    cols = 5
    rows = math.ceil(len(thumbs) / cols)
    from PIL import ImageDraw
    sheet = Image.new("RGB", (cols * 490 + 10, rows * 310 + 10), (30, 30, 34))
    d = ImageDraw.Draw(sheet)
    for i, (sid, im) in enumerate(thumbs):
        x, y = 10 + (i % cols) * 490, 10 + (i // cols) * 310
        sheet.paste(im, (x, y)); d.text((x, y + 274), sid, fill=(230, 230, 230), font=K.font("bold", 24))
    p = os.path.join(P, "build", "contact_sheet.jpg")
    sheet.save(p, quality=85)
    print("Contact sheet:", p)


def mix_audio(P, pr, tl, total, opts):
    n = int(math.ceil(total * K.SR)) + K.SR
    voice = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)
    cache = {k: K.sfx(k).astype(np.float32) for k in ("pop", "whoosh", "ding", "cash", "tick")}

    def add(buf, sig, t, g=1.0):
        s = int(t * K.SR)
        e = min(n, s + len(sig))
        if s < n: buf[s:e] += sig[:e - s] * g

    for x in tl:
        sc, st = x["sc"], x["start"]
        if x["voice"]:
            a = read_audio(x["voice"])
            r = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)) if np.any(np.abs(a) > 0.01) else 1
            add(voice, a * (0.12 / max(r, 1e-4)), st + x["lead"])
        if opts.get("sfx") == "off": continue
        tp = sc.get("type", "photo")
        if tp == "chapter":
            add(fx, cache["whoosh"], st, 0.9); add(fx, cache["ding"], st + 0.3, 0.5)
        elif tp == "stat":
            add(fx, cache["cash"], st + x["lead"] + 1.0, 0.7)
        elif tp in ("photo",):
            add(fx, cache["whoosh"], st, 0.25)
        for s in (sc.get("sfx") or "").split(","):
            s = s.strip()
            if s in cache: add(fx, cache[s], st + x["lead"], 0.8)
        if tp in ("items", "list", "equation", "compare", "bars", "board", "flow", "timeline"):
            labels = []
            s = Scene.__new__(Scene)  # chỉ cần thời điểm hiện
            info = K.BUILD[tp](sc, P)
            labels = [p[2] for p in info.get("parts", [])] if info.get("kind") == "parts" else [r[0]["label"] for r in info.get("rows", [])]
            for ta in K.appear_times(sc.get("vo", ""), labels, max(x["vdur"], 1.0), x["lead"]):
                add(fx, cache["pop"] if tp != "bars" else cache["tick"], st + ta, 0.45)
    out = voice + fx * 0.5
    m = opts.get("music", "auto")
    if m != "off":
        if m not in ("auto", None) and os.path.exists(m):
            bed = read_audio(m)
            bed = np.tile(bed, int(math.ceil(n / max(1, len(bed)))) + 1)[:n]
            bed /= np.abs(bed).max() + 1e-9
        else:
            bed = K.music_bed(n / K.SR).astype(np.float32)[:n]
        win = int(0.25 * K.SR)
        env = np.convolve(np.abs(voice), np.ones(win) / win, "same")
        duck = 1 - 0.6 * np.clip(env / 0.04, 0, 1)
        out += bed * float(opts.get("music_vol", 0.09)) * duck
    out = np.clip(out, -1, 1)
    p = os.path.join(P, "build", "mix.wav")
    import wave as wv
    with wv.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(K.SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    return p


def srt_time(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}"


def write_meta(P, pr, tl, total, opts):
    lines, k = [], 1
    for x in tl:
        sc = x["sc"]
        if not sc.get("vo") or sc.get("type") == "chapter": continue
        sents = K.split_sentences(sc["vo"])
        tot = sum(len(s) for s in sents) or 1
        t = x["start"] + x["lead"]
        for s in sents:
            d = max(x["vdur"], 0.5) * len(s) / tot
            lines.append(f"{k}\n{srt_time(t)} --> {srt_time(t + d)}\n{s}\n"); k += 1; t += d
    slug = pr.get("slug", "video")
    open(os.path.join(P, "output", slug + ".srt"), "w", encoding="utf-8").write("\n".join(lines))
    chapters, seen = [], set()
    names = {str(c["id"]): c["title"] for c in pr.get("chapters", [])}
    for x in tl:
        ch = str(x["sc"].get("ch", ""))
        if ch and ch not in seen:
            seen.add(ch)
            chapters.append({"ch": ch, "title": names.get(ch) or x["sc"].get("title", ""), "start": round(x["start"], 2)})
    json.dump({"total": total, "chapters": chapters,
               "scenes": [{"id": x["sc"]["id"], "start": round(x["start"], 2), "dur": x["nframes"] / K.FPS} for x in tl]},
              open(os.path.join(P, "build", "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("--check", action="store_true"); ap.add_argument("--still", action="store_true")
    ap.add_argument("--only", default=""); ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=max(1, min(6, (os.cpu_count() or 4) - 2)))
    ap.add_argument("--music", default="auto", help="auto (nhạc lo-fi tự tổng hợp) | off | <file nhạc có bản quyền dùng được>")
    ap.add_argument("--music-vol", type=float, default=None, help="mặc định 0.09 (dài), 0.05 (short, để giọng rõ)")
    ap.add_argument("--sfx", default="on"); ap.add_argument("--no-subs", action="store_true")
    ap.add_argument("--mascot-dir", default=None, help="thư mục PNG nhân vật riêng: idle.png, point.png, … (+ _blink, _talk)")
    a = ap.parse_args()
    P = os.path.abspath(a.project)
    pr = load_prod(P)
    for d in ("build/clips", "output"): os.makedirs(os.path.join(P, d), exist_ok=True)
    md = a.mascot_dir or pr.get("mascot_dir")
    if md and not os.path.isabs(md): md = os.path.join(P, md)
    short = pr.get("format") == "short"
    mv = a.music_vol if a.music_vol is not None else (0.05 if pr.get("format") == "short" else 0.09)
    opts = dict(force=a.force, no_subs=a.no_subs, mascot_dir=md, music=a.music, music_vol=mv, sfx=a.sfx,
                background="flat" if short else pr.get("background", "grid"), short=short,
                short_title=list((pr.get("short") or {}).get("title") or []))
    ok = check(P, pr)
    if a.check: return sys.exit(0 if ok else 1)
    if not ok: sys.exit("Sửa lỗi production.json trước.")
    tl, total = timeline(P, pr)
    opts["total"] = round(total, 2)
    only = {s.strip() for s in a.only.split(",") if s.strip()}
    if a.still:
        return stills(P, [x for x in tl if not only or x["sc"]["id"] in only], opts)
    todo = [(x, P, opts) for x in tl if not only or x["sc"]["id"] in only]
    print(f"Render {len(todo)} cảnh, {a.jobs} tiến trình…", flush=True)
    with Pool(a.jobs) as pool:
        for i, (sid, msg) in enumerate(pool.imap_unordered(render_clip, todo), 1):
            print(f"  [{i}/{len(todo)}] {sid} {msg}", flush=True)
    if only: return print("Đã render các cảnh chọn (chưa ghép).")
    print("Trộn âm thanh…", flush=True)
    mix = mix_audio(P, pr, tl, total, opts)
    lst = os.path.join(P, "build", "concat.txt")
    open(lst, "w").write("".join(f"file 'clips/{x['sc']['id']}.mp4'\n" for x in tl))
    vid = os.path.join(P, "build", "video_noaudio.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    slug = pr.get("slug", "video")
    out = os.path.join(P, "output", slug + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "highpass=f=70,equalizer=f=3200:t=q:w=1.2:g=3,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000", "-c:a", "aac", "-b:a", "192k",
                    "-ac", "2", "-movflags", "+faststart", "-shortest", out], check=True)
    write_meta(P, pr, tl, total, opts)
    print(f"Xong: {out} ({total / 60:.1f} phút{', Short dọc 1080×1920' if short else ''})")
    if short and total > 180: print("  CẢNH BÁO: Short dài hơn 3 phút, YouTube sẽ không xếp vào Shorts.")


if __name__ == "__main__":
    main()
