#!/usr/bin/env python3
"""Tạo giọng đọc cho từng cảnh bằng OmniVoice (local, miễn phí).

    python3 make_voice.py <dự án>                       # mọi cảnh có 'vo' chưa có giọng (hoặc lời đã đổi)
    python3 make_voice.py <dự án> --only S004,S010 --force
    python3 make_voice.py <dự án> --speed 1.05
    python3 make_voice.py --sample                      # chỉ tạo/nghe thử giọng mẫu của kênh

Giọng kênh: assets/voices/explainer_vi.wav (+ .txt). Lần đầu chưa có thì tự THIẾT KẾ bằng mô tả
(--design, mặc định "male, young adult, moderate pitch") — giọng do model tạo, không phải giọng người thật.
--ref <wav> --ref-text "...": dùng giọng mẫu khác — CHỈ giọng của chính người dùng hoặc người đã đồng ý.
Số, tiền, %, đơn vị được đổi sang chữ (vi_text.normalize) trước khi đọc; production.json "pronounce" để sửa tên riêng.
Kết quả: build/voice/<id>.wav (+ .txt = đúng câu đã đọc).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env
_env.ensure(["omnivoice", "soundfile"], [".venv-tts"])

import argparse, hashlib, json, re, time
from vi_text import normalize

SKILL = _env.SKILL
REF = os.path.join(SKILL, "assets", "voices", "explainer_vi.wav")
SAMPLE = ("Xin chào, hôm nay mình sẽ cùng các bạn tìm hiểu xem một mô hình kinh doanh nhỏ thực sự kiếm tiền như thế nào, "
          "từ giá vốn, doanh thu cho tới lợi nhuận mỗi tháng.")


def load_model():
    import torch
    from omnivoice.models.omnivoice import OmniVoice
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    return OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float16)


def make_ref(model, design, speed):
    import soundfile as sf
    os.makedirs(os.path.dirname(REF), exist_ok=True)
    audio = model.generate(text=SAMPLE, language="vi", speed=speed, num_step=32, instruct=design)[0]
    sf.write(REF, audio, model.sampling_rate)
    open(REF[:-4] + ".txt", "w", encoding="utf-8").write(SAMPLE)
    print(f"Đã tạo giọng mẫu kênh: {REF} ({design})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?"); ap.add_argument("--only", default=""); ap.add_argument("--force", action="store_true")
    ap.add_argument("--speed", type=float, default=1.0); ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--ref", default=None); ap.add_argument("--ref-text", default=None)
    ap.add_argument("--design", default="male, young adult, moderate pitch")
    ap.add_argument("--sample", action="store_true", help="tạo lại giọng mẫu kênh từ --design rồi dừng")
    a = ap.parse_args()
    if a.sample:
        m = load_model(); make_ref(m, a.design, a.speed); return
    if not a.project: sys.exit("Cần <dự án>")
    P = os.path.abspath(a.project)
    pr = json.load(open(os.path.join(P, "production.json"), encoding="utf-8"))
    pron = pr.get("pronounce", {})
    OUT = os.path.join(P, "build", "voice"); os.makedirs(OUT, exist_ok=True)
    only = {s.strip() for s in a.only.split(",") if s.strip()}
    todo = []
    for i, sc in enumerate(pr["scenes"]):
        sid = sc.get("id") or f"S{i + 1:03d}"
        if not sc.get("vo") or (only and sid not in only): continue
        txt = sc.get("vo_tts") or sc["vo"]
        for k, v in pron.items():
            txt = re.sub(rf"(?<![\wÀ-ỹ]){re.escape(k)}(?![\wÀ-ỹ])", v, txt)
        txt = normalize(txt)
        wav, tp = os.path.join(OUT, sid + ".wav"), os.path.join(OUT, sid + ".txt")
        if not a.force and os.path.exists(wav) and os.path.exists(tp) and open(tp, encoding="utf-8").read() == txt:
            continue
        todo.append((sid, txt, wav, tp))
    if not todo: return print("Mọi cảnh đã có giọng.")
    import soundfile as sf
    model = load_model()
    if a.ref:
        ref, rt = a.ref, a.ref_text or open(os.path.splitext(a.ref)[0] + ".txt", encoding="utf-8").read().strip()
    else:
        if not os.path.exists(REF): make_ref(model, a.design, a.speed)
        ref, rt = REF, open(REF[:-4] + ".txt", encoding="utf-8").read().strip()
    total = 0.0
    for k, (sid, txt, wav, tp) in enumerate(todo, 1):
        t = time.time()
        audio = model.generate(text=txt, language="vi", speed=a.speed, num_step=a.steps, ref_audio=ref, ref_text=rt)[0]
        sf.write(wav, audio, model.sampling_rate)
        open(tp, "w", encoding="utf-8").write(txt)
        d = len(audio) / model.sampling_rate; total += d
        print(f"  [{k}/{len(todo)}] {sid}: {d:.1f}s ({time.time() - t:.0f}s xử lý)", flush=True)
    print(f"Xong {len(todo)} cảnh, {total / 60:.1f} phút giọng → {OUT}")


if __name__ == "__main__":
    main()
