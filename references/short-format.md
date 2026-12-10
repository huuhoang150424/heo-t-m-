# Định dạng YouTube Short (dọc 9:16, 1–2 phút)

Bật bằng `"format": "short"` trong production.json. Mọi kiểu cảnh giữ nguyên schema của bản dài; render.py dựng cảnh 16:9 rồi đặt vào khung dọc 1080×1920:

```
 0   ─ thanh tiến trình đỏ (tự chạy theo thời lượng)
110  ─ TIÊU ĐỀ CỐ ĐỊNH  ("short": {"title": ["DÒNG ĐEN", "DÒNG NỀN VÀNG"]}), ≤ 2 dòng, mỗi dòng ≤ ~16 ký tự
600  ┌──────────── cảnh 16:9 (1080×608) ────────────┐
1208 └───────────────────────────────────────────────┘
1248 ─ CHỮ NỔI vàng (caption) + PHỤ ĐỀ trắng cỡ lớn
~1500─ (chừa đáy ~420px cho nút like/bình luận và tên kênh của YouTube)
```

## Khi người dùng nói "làm short" / "video ngắn" / "đăng Shorts"
- Thời lượng mục tiêu **60–100 giây** (tối đa 2 phút; > 3 phút YouTube không xếp vào Shorts). ≈ 250–420 âm tiết lời đọc, **14–22 cảnh** 3–6 giây, không cần cảnh `chapter`.
- Một ý duy nhất: 1 câu hỏi → 2–3 con số → 1 cú lật → 1 kết luận. Không liệt kê mục lục, không chương.
- **Hook trong 2 giây đầu**: cảnh 1 là kết luận gây sốc hoặc mâu thuẫn ("Thợ hàn kiếm nhiều hơn kỹ sư"), không chào hỏi, không "hôm nay mình sẽ…".
- Mỗi 3–5 giây một thay đổi hình (phần tử mới, ảnh mới, số mới). Câu ngắn ≤ 15 chữ.
- Cảnh 16:9 bị thu nhỏ nên: chữ trong cảnh to (num size ≥ 160, icon ≥ 200), ≤ 3 phần tử mỗi board, tránh bảng nhiều dòng.
- Kết bằng **vòng lặp**: câu cuối nối lại câu đầu hoặc câu hỏi cho người xem bình luận, không "cảm ơn đã xem".
- Vẫn áp dụng mọi nguyên tắc: không bịa số, ước tính phải nói "ước tính/theo các trang…", có nguồn trong mô tả.

## Ảnh bìa và gói đăng
- `youtube.thumbs` thêm mẫu `"cover"` (ảnh dọc 1080×1920): `{"line1": "...", "badge": "...", "line2": "...", "image": "...", "pose": "wow"}`. Thêm 1 mẫu 16:9 (question/versus) nếu muốn dùng làm thumbnail khi Short hiện ở tab tìm kiếm.
- pack.py với format short: không mốc chương, tự thêm `#Shorts` đầu hashtag. `youtube.disclaimer` thay câu lưu ý mặc định (chủ đề không phải tài chính), `youtube.pinned` = bình luận ghim (câu hỏi kéo comment).
- Tiêu đề Short ≤ 60 ký tự, có từ khoá + dấu hỏi/mâu thuẫn; mô tả 2–3 dòng + nguồn + 3–5 hashtag.
- Ảnh bìa: trên app YouTube chọn khung hình bìa lúc đăng (chọn khung có tiêu đề + số lớn); bản cover.jpg dùng cho TikTok/Reels/Facebook.

## Mẫu production.json tối thiểu
```json
{"slug": "...", "title": "...", "format": "short",
 "short": {"title": ["THỢ HÀN", "HƠN KỸ SƯ?"]},
 "scenes": [ ... như bản dài, không cần chapter ... ],
 "youtube": {"titles": [...], "thumbs": {"cover": {...}, "question": {...}}, "description": "...", "tags": [...]}}
```
