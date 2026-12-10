#!/usr/bin/env python3
"""Gói đăng YouTube: thumbnail 1280×720 + tiêu đề, mô tả (có mốc chương), thẻ tag.

    python3 pack.py <dự án>

Đọc production.json → "youtube": {"titles": [...], "thumb_text": ["DÒNG 1", "DÒNG 2"], "thumb_badge": "20K/Ổ",
"thumb_image": "S001", "thumbs": {reveal|question|versus: {...}}, "description": "...", "tags": [...]}
và "sources": [...]; build/timeline.json (từ render.py). Mẫu thumbnail: xem scripts/thumbs.py.
Ghi output/<slug>_thumb.jpg (mẫu đầu) + <slug>_thumb_A/B/C_*.jpg (A/B test) + _thumbs_mobile_preview.jpg + _youtube.md.

    python3 pack.py --avatar avatar.png [<dự án>]   # ảnh đại diện kênh 800×800 từ linh vật
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env
_env.ensure(["PIL", "numpy"], [".venv"])

import argparse, json
from PIL import Image, ImageDraw
import bbkit as K
import thumbs as T


def ts(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project", nargs="?")
    ap.add_argument("--avatar", default=None, help="chỉ vẽ ảnh đại diện kênh 800×800 vào file này rồi dừng")
    ap.add_argument("--avatar-pose", default="happy")
    a = ap.parse_args()
    if a.avatar:
        md = None
        if a.project:
            pr0 = json.load(open(os.path.join(a.project, "production.json"), encoding="utf-8"))
            md = pr0.get("mascot_dir") and os.path.join(os.path.abspath(a.project), pr0["mascot_dir"])
        print("Ảnh đại diện:", T.avatar(os.path.abspath(a.avatar), a.avatar_pose, mascot_dir=md)); return
    if not a.project: sys.exit("Cần <dự án>")
    P = os.path.abspath(a.project)
    pr = json.load(open(os.path.join(P, "production.json"), encoding="utf-8"))
    slug = pr.get("slug", "video")
    os.makedirs(os.path.join(P, "output"), exist_ok=True)
    md = pr.get("mascot_dir") and os.path.join(P, pr["mascot_dir"])
    made = T.make_all(P, pr, os.path.join(P, "output"), md)
    thumb = os.path.join(P, "output", slug + "_thumb.jpg")
    yt = pr.get("youtube", {})
    tlp = os.path.join(P, "build", "timeline.json")
    tl = json.load(open(tlp, encoding="utf-8")) if os.path.exists(tlp) else {"chapters": []}
    short = pr.get("format") == "short"
    chap = "" if short else "\n".join(f"{ts(0 if i == 0 else c['start'])} {c['title']}" for i, c in enumerate(tl["chapters"]))
    src = "\n".join(f"- {s}" for s in pr.get("sources", []))
    tags = yt.get("tags", [])
    md = f"""# Gói đăng YouTube: {pr.get('title', '')}

## Tiêu đề (chọn 1)
""" + "\n".join(f"{i + 1}. {t}" for i, t in enumerate(yt.get("titles") or [pr.get("title", "")])) + f"""

## Mô tả
{yt.get('description', '')}

{chap}

{yt.get('disclaimer') or 'Lưu ý: các con số trong video là ước tính từ khảo sát giá thị trường và nguồn công khai, thực tế thay đổi theo địa điểm, quy mô và thời điểm. Video mang tính tham khảo, không phải lời khuyên đầu tư.'}

Nguồn tham khảo:
{src}

{' '.join((['#Shorts'] if short else []) + ['#' + t.replace(' ', '') for t in tags[:15]])}

## Tags
{', '.join(tags)}

## Thumbnail
""" + ("Short: YouTube lấy ảnh bìa từ một khung hình (chọn khung ở giây đầu), hoặc tải ảnh bìa dọc _thumb_*_cover.jpg nếu app cho phép.\n" if short else "") + f"""Chính: {os.path.basename(thumb)}
""" + ("Các bản ảnh:\n" if short else "Thử A/B (YouTube Studio → Thử nghiệm và so sánh, tải cả 3):\n") + "\n".join(f"- {chr(65 + i)} ({n}): {os.path.basename(p)}" for i, (n, p) in enumerate(made)) + "\n" + (f"\n## Bình luận ghim\n{yt['pinned']}\n" if yt.get("pinned") else "")
    out = os.path.join(P, "output", slug + "_youtube.md")
    open(out, "w", encoding="utf-8").write(md)
    print("Thumbnail:", thumb); print("Mô tả:", out)


if __name__ == "__main__":
    main()
