# production.json

```json
{
  "title": "Tôi Tìm Hiểu Cách Một Xe Bánh Mì Kiếm Tiền",
  "slug": "xe-banh-mi",
  "image_style": "photo",                 // photo | illustration (FLUX)
  "background": "grid",                   // grid (giấy kẻ ô) | white (bảng trắng, hợp với board)
  "mascot_dir": null,                     // thư mục PNG nhân vật riêng (tuỳ chọn)
  "pronounce": {"Grab": "gráp"},          // sửa cách đọc
  "chapters": [{"id": 1, "title": "Xe bánh mì kiếm tiền như thế nào?"}, ...],
  "sources": ["Tên bài – báo – link", ...],
  "youtube": {"titles": [...], "thumb_text": ["XE BÁNH MÌ", "LÃI BAO NHIÊU?"], "thumb_badge": "20K/Ổ",
              "thumb_image": "S001", "thumbs": { ... xem § Thumbnail ... },
              "description": "2–3 câu mở", "tags": ["kinh doanh", ...]},
  "scenes": [ ... ]
}
```

## Trường chung của mỗi cảnh
| trường | ý nghĩa |
|---|---|
| `id` | S001, S002… (tự đánh nếu thiếu; tên ảnh/giọng theo id) |
| `ch` | số chương (mốc chương YouTube lấy cảnh đầu tiên của mỗi `ch`) |
| `type` | kiểu cảnh (bảng dưới). Mặc định `photo` |
| `vo` | lời đọc 1–2 câu. Viết số bình thường (35.000đ, 3,5 triệu, 30%) — phụ đề hiện số, giọng đọc tự đổi ra chữ |
| `vo_tts` | (tuỳ chọn) câu riêng cho giọng đọc nếu cần đọc khác phụ đề |
| `caption` | chữ nổi vàng IN HOA ≤ 60 ký tự (nên ≤ 8 chữ). Không phải cảnh nào cũng có: ~1/2 số cảnh |
| `pose` | tư thế linh vật: idle, point, shrug, think, wow, happy (mặc định theo kiểu cảnh) |
| `sfx` | thêm âm: pop, whoosh, ding, cash, tick (cách nhau dấu phẩy) |
| `min_dur` | thời lượng tối thiểu (giây) |

## Các kiểu cảnh
| type | dùng khi | trường riêng |
|---|---|---|
| `photo` | cho thấy sự vật/khung cảnh thật | `prompt` (tiếng Anh cho FLUX), `image` (tên file khác id), `tag` (nhãn vàng góc ảnh, vd "cháo lòng miền Tây"), `credit`, `icon` + `label` (thẻ dự phòng khi chưa có ảnh) |
| `items` | 2–5 thứ kèm giá ("lòng non 135–220k") | `title`, `items: [{icon, label, value, good?}]` — `icon` là emoji hoặc tên ảnh trong assets/images |
| `stat` | 1 con số lớn | `label`, `value` (số → chạy đếm; chuỗi → hiện nguyên), `unit`, `prefix`, `decimals`, `sub`, `icon` |
| `bars` | so sánh cơ cấu chi phí/doanh thu | `title`, `unit`, `decimals`, `bars: [{label, value, text?, color?}]` (≤ 7) |
| `equation` | phép tính: doanh thu − chi phí = lãi | `title`, `terms: [{label, value, icon, hl}, {op: "−"}, …]` (≤ 3 ô + 2 dấu) |
| `list` | rủi ro, bí quyết, bước | `title`, `items: ["…"]` hoặc `[{text, icon}]` (≤ 6), `bullet` ("num" hoặc emoji) |
| `compare` | 2 lựa chọn đối lập | `title`, `left/right: {icon, title, lines: [...]}` |
| `chapter` | mở mỗi chương (không lời đọc) | `title`, `label` (mặc định "PHẦN n") |
| `talk` | linh vật nói trực tiếp, kết luận, CTA | `bubble` (bóng thoại ≤ 3 dòng) |
| `board` | **khung dựng dần**: một bố cục được bồi thêm từng phần tử theo lời đọc; `"continue": true` giữ lại mọi thứ board trước đã vẽ → 1 khung sống 10–20s qua 2–4 cảnh | `elements: [...]` (≤ 10/cảnh, xem dưới), `continue` |
| `flow` | chuỗi nhân quả / chuỗi giá trị / kịch bản từng bước (A → B → C) | `title`, `nodes: [{icon, label, sub?, hl?, at?}]` (≤ 5) |
| `timeline` | mốc thời gian, "lần 1 – lần 2", giá qua các năm | `title`, `events: [{when, text, icon?, hl?, at?}]` (≤ 5) |

Phần tử của items/list/equation/bars **hiện ra đúng lúc lời đọc nhắc tới nhãn** (khớp chữ đầu của `label` trong `vo`), nên viết `label` trùng với từ trong lời đọc.

### Phần tử của `board`
Mỗi phần tử có vị trí `pos` (tl, t, tr, l, c, r, bl, b, br) hoặc `x`, `y` (0–1 trong vùng nội dung), và `at` = cụm từ trong lời đọc để hiện ra đúng lúc (mặc định lấy `label`/`text`).
| `type` | trường | ghi chú |
|---|---|---|
| `icon` | `icon` (emoji hoặc tên ảnh), `size`, `label` | vật thể / nhân vật minh họa |
| `image` | `image` (id cảnh photo hoặc file), `size` | ảnh nhỏ bo góc |
| `text` | `text`, `size`, `color: red`, `box`, `hl`, `write` | mặc định hiện như **đang viết tay** (bút chạy); `"write": false` để nảy ra |
| `num` | `text` ("120.000Đ"), `label`, `color`, `hl` | con số lớn đỏ, dải vàng |
| `bubble` | `text`, `think: true`, `tail: left|right` | bóng thoại / bóng suy nghĩ |
| `bullets` | `items: [...]` | gạch đầu dòng ♦ |
| `arrow` | `from`, `to` ([x,y] hoặc pos), `color`, `dashed` | mũi tên vẽ dần |
| `cross` | `size` | dấu X đỏ (gạch bỏ một ý) |
Phần tử `"temp": true` không được mang sang board `continue` sau. Mẫu:
```json
{"type": "board", "vo": "Một bát phở giờ đã lên 60.000 đồng.", "elements": [
  {"type": "icon", "icon": "🍜", "pos": "l", "size": 260, "label": "Phở bò tái", "at": "bát phở"},
  {"type": "num", "text": "60.000Đ", "pos": "c", "label": "giá phổ biến"}]},
{"type": "board", "continue": true, "vo": "Nhưng có quán đã lên 120.000 đồng, gấp đôi.", "elements": [
  {"type": "arrow", "from": [0.6, 0.5], "to": [0.75, 0.5], "color": "red", "at": "lên"},
  {"type": "num", "text": "120.000Đ", "x": 0.86, "y": 0.62, "at": "120.000"},
  {"type": "text", "text": "GẤP ĐÔI", "x": 0.6, "y": 0.85, "color": "red"}]}
```

## Nhịp cảnh
- 4–7 giây/cảnh; cảnh > 11s `--check` sẽ cảnh báo → tách.
- Không để cùng kiểu cảnh > 3 lần liền. Tỉ lệ gợi ý: photo 35–45%, items/bars/equation/stat 35%, list/compare 10%, talk 5–10%, chapter 5 cái.
- Mỗi con số quan trọng xuất hiện bằng hình (stat/items/equation), không chỉ bằng lời.
- Hook: 5–7 cảnh nhanh (photo + stat), hoặc 1 chuỗi board `continue` dựng dần câu hỏi trung tâm. Kết: talk có `bubble` câu hỏi cho khán giả.
- **Nhịp dựng dần (học từ explainer bảng trắng):** khung hình không cần đổi hẳn mỗi 5 giây; giữ một bố cục 10–20 giây nhưng **cứ 2–4 giây thêm một thứ mới** (icon, số, mũi tên, chữ viết tay). Dùng chuỗi `board` + `continue` cho đoạn giải thích cơ chế; xen photo/stat để đổi không khí. Mỗi khi chuyển ý lớn mới xoá bảng (board không `continue`).

## Ví dụ
Xem `assets/production.example.json` (đủ mọi kiểu cảnh).

## Thumbnail (`youtube.thumbs`)
Khai báo 2–3 mẫu, thứ tự = A, B, C; mẫu đầu là thumbnail chính. Thiếu `thumbs` → tự dựng 1 mẫu `question` từ `thumb_text` + `thumb_badge`.
```json
"thumbs": {
  "reveal":   {"top": "CHỦ CẦM VỀ", "strike": "27 TRIỆU", "tag": "LÃI THẬT 9,6TR", "image": "S075", "pose": "wow"},
  "question": {"line1": "CẮT TÓC", "badge": "60K", "line2": "CHỦ GIỮ", "line3": "BAO NHIÊU?", "image": "S045", "pose": "think"},
  "versus":   {"left":  {"label": "LÃI CHỦ",   "value": "9,6TR",  "image": "S075"},
               "right": {"label": "LƯƠNG THỢ", "value": "17,6TR", "image": "S035"}, "pose": "shrug"}
}
```
| mẫu | dùng khi | gợi ý |
|---|---|---|
| `reveal` | video có một cú lật số liệu (con số tưởng là vs con số thật) | `strike` = số người ta tưởng, `tag` = số thật; ảnh bên trái |
| `question` | câu hỏi ai cũng từng nghĩ ("___ lãi bao nhiêu?") | `badge` = giá quen thuộc (60K, 20K/Ổ); ảnh thật toàn khung |
| `versus` | so sánh gây tranh luận (làm chủ vs làm thuê, ngõ vs mặt phố) | 2 con số ngắn (≤ 6 ký tự); ảnh hai bên khác nhau |
Quy tắc: ≤ 5 chữ mỗi dòng; số viết gọn (9,6TR, 60K); không hứa điều video không nói; `image` là id cảnh photo (hoặc đường dẫn ảnh); `pose` chọn cảm xúc rõ (wow, think, shrug). Mở `_thumbs_mobile_preview.jpg` kiểm tra ở cỡ điện thoại.
