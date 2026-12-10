#!/usr/bin/env python3
"""Tạo ảnh minh họa cho các cảnh `photo` bằng FLUX.2 Klein 4B chạy local (mflux, Apple Silicon, miễn phí, Apache 2.0).

    python3 flux_images.py <dự án>                    # mọi cảnh photo có 'prompt' mà chưa có ảnh
    python3 flux_images.py <dự án> --only S012 --force --seed 7
    python3 flux_images.py <dự án> --list             # in các cảnh còn thiếu ảnh

Prompt lấy từ trường `prompt` (tiếng Anh) của cảnh; script tự nối câu phong cách STYLE (ảnh tài liệu chân thực).
Kết quả assets/images_ai/<id>.png. Ảnh do người dùng tự có bản quyền đặt ở assets/images/<id>.jpg|png sẽ được ưu tiên.
Cài model: xem references/images.md.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse, json, time

STYLE = ("Realistic documentary photograph, Vietnam, natural daylight, candid everyday scene, shallow depth of field, "
         "sharp focus, warm true-to-life colors, 35mm lens. No text, no watermark, no logos.")
STYLE_ILLU = ("Clean flat vector illustration, simple shapes, soft pastel colors, white background, friendly explainer style. "
              "No text.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("--only", default=""); ap.add_argument("--force", action="store_true")
    ap.add_argument("--seed", type=int, default=11); ap.add_argument("--steps", type=int, default=4)
    ap.add_argument("--width", type=int, default=1280); ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--style", choices=["photo", "illustration"], default=None, help="mặc định theo production.json image_style")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--small-text-encoder", action="store_true")
    a = ap.parse_args()
    P = os.path.abspath(a.project)
    pr = json.load(open(os.path.join(P, "production.json"), encoding="utf-8"))
    style = STYLE_ILLU if (a.style or pr.get("image_style", "photo")) == "illustration" else STYLE
    OUT = os.path.join(P, "assets", "images_ai"); os.makedirs(OUT, exist_ok=True)
    only = {s.strip() for s in a.only.split(",") if s.strip()}

    def has(sid):
        return any(os.path.exists(os.path.join(P, d, sid + e)) for d in ("assets/images", "assets/images_ai")
                   for e in (".png", ".jpg", ".jpeg", ".webp"))
    todo = []
    for sc in pr["scenes"]:
        if sc.get("type", "photo") != "photo" or not sc.get("prompt"): continue
        sid = os.path.basename(sc.get("image") or sc["id"])
        if only and sc["id"] not in only: continue
        if not a.force and has(sid): continue
        todo.append((sid, sc["prompt"]))
    if a.list or not todo:
        print(f"{len(todo)} cảnh cần ảnh:", " ".join(s for s, _ in todo)); return
    from _env import ensure
    ensure(["mflux"], [".venv-img"])
    from mflux.models.common.config.model_config import ModelConfig
    from mflux.models.flux2.variants import Flux2Klein
    try: cfg = ModelConfig.from_name("flux2-klein-4b")
    except Exception:
        from mflux.models.common.resolution.config_resolution import ConfigResolution
        cfg = ConfigResolution.resolve_restricted("flux2-klein-4b", "flux2-klein-4b", model_path=None, extra_keys=(), base_model=None)
    model = Flux2Klein(model_config=cfg, quantize=4, small_text_encoder=a.small_text_encoder)
    print(f"Vẽ {len(todo)} ảnh…", flush=True)
    for i, (sid, p) in enumerate(todo, 1):
        t = time.time()
        img = model.generate_image(seed=a.seed, prompt=f"{p.rstrip('. ')}. {style}", width=a.width, height=a.height,
                                   guidance=1.0, num_inference_steps=a.steps, scheduler="flow_match_euler_discrete")
        dst = os.path.join(OUT, sid + ".png")
        if os.path.exists(dst): os.remove(dst)
        img.save(path=dst, export_json_metadata=False)
        print(f"  [{i}/{len(todo)}] {sid} ({time.time() - t:.0f}s)", flush=True)
    print("Xong.")


if __name__ == "__main__":
    main()
