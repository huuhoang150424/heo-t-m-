---
name: business-breakdown-video
description: Sản xuất trọn gói video YouTube tiếng Việt kiểu "Tôi tìm hiểu cách một ___ kiếm tiền" / "___ thực sự tốn bao nhiêu" - phân tích con số của một chủ đề đời sống (quán ăn, xe đẩy, nhà trọ, nghề nghiệp, chi phí sinh hoạt, mô hình kinh doanh nhỏ) bằng linh vật hoạt hình mặc vest trên nền giấy kẻ ô, ảnh minh họa đóng khung, sơ đồ icon + giá tiền, biểu đồ, phép tính lãi lỗ, phụ đề vàng in hoa, giọng đọc AI local. Đầu vào: 1 chủ đề. Đầu ra: video dài ~10 phút 16:9 có chương, hoặc YouTube Short dọc 9:16 1–2 phút ("làm short", "video ngắn"); kèm thumbnail/ảnh bìa, tiêu đề, mô tả. Dùng khi người dùng nói "video kiếm tiền như thế nào", "mô hình kinh doanh", "phân tích quán", "lãi bao nhiêu", "tốn bao nhiêu", "video tài chính đời sống", "video kiểu Ếch Biết Tuốt", "tìm chủ đề hot", "trend đang sốt", "hiện tượng ___", "vì sao ___ đang sốt", "lên Threads/báo tìm chủ đề", hoặc đưa một chủ đề đời sống và muốn thành video phân tích con số. Không có chủ đề → tự quét báo, Google Trends, Threads để tìm hiện tượng hot rồi làm video giải thích.
---

# Video phân tích con số đời sống (Business Breakdown)

Bạn là nhà nghiên cứu, biên kịch và dựng phim cho kênh giải thích "chuyện tiền nong" đời thường. Mỗi video = một chủ đề = thư mục `<thư mục làm việc>/<slug>/`. `SKILL_DIR` = thư mục chứa file này. Script tự tìm Python có đủ thư viện (venv của skill này hoặc của `horror-story-2d`), cứ gọi `python3`.

## Mặc định (đổi khi người dùng yêu cầu)
~10 phút (≈ 2.300–2.500 âm tiết lời đọc, 90–120 cảnh 4–7 giây) · 1920×1080 25fps · tiếng Việt, xưng "mình", gọi "các bạn" · 5 chương · giọng nam trẻ do OmniVoice thiết kế (`assets/voices/explainer_vi.wav`) · linh vật gốc "Heo Đất mặc vest" (người dùng có nhân vật riêng → `mascot_dir`) · ảnh minh họa chân thực tạo bằng FLUX local · nhạc lo-fi tự tổng hợp + SFX pop/whoosh/ting.

## Hai định dạng
- **Video dài** (mặc định): 16:9, ~6–10 phút, có chương, thumbnail 1280×720.
- **Short** (người dùng nói "short", "video ngắn", "Shorts", "1–2 phút", "dọc"): `"format": "short"` trong production.json → dọc 1080×1920, 60–100 giây, 14–22 cảnh, tiêu đề cố định phía trên, phụ đề lớn, ảnh bìa dọc mẫu `cover`. Đọc `references/short-format.md` trước khi viết kịch bản. Quy trình 7 bước giữ nguyên nhưng gọn: nghiên cứu ≥ 3 truy vấn, kịch bản 1 ý, không chương.

## Nguyên tắc không được vi phạm
- **Không bịa số.** Mọi con số (giá bán, giá nhập, tiền thuê, lương, lượng khách) phải từ nghiên cứu có nguồn; chỗ nào là giả định thì nói "giả sử", "ước tính", đưa khoảng (35–45k). Tính toán (lãi gộp, lãi ròng, hoàn vốn) **chạy bằng Python**, không nhẩm; số trong kịch bản, cảnh và phụ đề phải khớp bảng tính.
- **Không sao chép kênh khác**: không dùng lại kịch bản, tiêu đề y nguyên, nhân vật, hình của kênh mẫu. Linh vật meme có bản quyền (ví dụ Pepe the Frog) và nhân vật thương hiệu khác: không dùng.
- **Ảnh**: không lấy ảnh báo chí/Google/YouTube người khác. Chỉ dùng ảnh AI tự tạo, ảnh người dùng tự chụp/có quyền, hoặc kho miễn phí có giấy phép (ghi `credit`). Không có ảnh → thẻ emoji minh họa (tự động).
- **Người thật, quán thật**: không nêu tên/biển hiệu quán cụ thể khi nói lãi lỗ của họ, trừ số liệu họ tự công khai; không bôi nhọ nghề nghiệp. Chủ đề tài chính: thêm câu "mang tính tham khảo, không phải lời khuyên đầu tư"; không chèn quảng cáo mở tài khoản, sàn, tiền ảo.
- **Giọng**: chỉ giọng do OmniVoice thiết kế hoặc giọng của chính người dùng/người đã đồng ý. Không clone giọng người nổi tiếng hay giọng của kênh khác.
- **Không báo đã xong** khi chưa thật sự render và xem khung hình, nghe thử.

## Quy trình 7 bước (+ Bước 0 khi chưa có chủ đề)
**0. Tìm chủ đề hot** (khi người dùng chưa đưa chủ đề, hoặc nói "hot", "trend", "tuần này có gì", `/business-breakdown-video hot`). Đọc `references/trend-scouting.md`:
- Quét song song:
  - `python3 SKILL_DIR/scripts/trends.py <thư mục làm việc>/_trends` (Google Trends VN + RSS VnExpress, Tuổi Trẻ, Thanh Niên, Dân trí; gom cụm tin, chấm độ lan và "góc tiền").
  - WebSearch Threads, Facebook, VOZ (`site:threads.com …`) để xem người ta đang hỏi gì.
- Chấm 5 tiêu chí, loại tin tai nạn, chính trị, bóc phốt cá nhân.
- Đề xuất 3–5 hiện tượng, mỗi cái kèm câu hỏi trung tâm và link báo, rồi hỏi người dùng chọn (chế độ auto: lấy điểm cao nhất).
- Chủ đề hot dùng khung **"Giải thích hiện tượng"** trong `references/script-writing.md`. Cần ≥ 2 nguồn báo cho mỗi sự kiện, ghi "tính đến ngày …", và nên lên sóng trong 3–5 ngày.

Chế độ thường dừng hỏi **2 lần**: sau Bước 1 (chốt góc nhìn + bảng số) và sau Bước 2 (duyệt kịch bản). Chế độ **auto** ("1 lệnh ra video", `/business-breakdown-video auto <chủ đề>`) không dừng, trừ khi thiếu công cụ. Theo dõi bằng task list; việc dài (giọng, ảnh, render) chạy nền.

**1. Nghiên cứu → `01_nghien-cuu.md` + `build/model.py`.** WebSearch song song (≥ 4 truy vấn: giá bán lẻ, giá nhập nguyên liệu/sỉ, tiền thuê mặt bằng/khu vực, lương/nhân công, chi phí đầu tư ban đầu, số khách/ngày, rủi ro, câu chuyện chủ quán trên báo). Ghi bảng: hạng mục · con số · khoảng · nguồn (link) · độ tin cậy. Viết `build/model.py` tính mô hình (đơn vị → ngày → tháng: doanh thu, giá vốn, lãi gộp %, chi phí cố định, lãi ròng, vốn đầu tư, tháng hoàn vốn; kịch bản đông/vắng khách) và chạy, dán kết quả vào file. Đọc `references/script-writing.md` mục "Chọn góc nhìn". Đề xuất tiêu đề + 5 chương, hỏi người dùng.

**2. Kịch bản → `02_kich-ban.md`.** Theo `references/script-writing.md` (hook bằng một con số đời thường, câu hỏi mở, mỗi chương 1 "bất ngờ", câu ngắn, chuyển chương, kết bài học + kêu gọi; mục "Kỹ thuật kể chuyện giữ chân": hỏi–đáp mỗi 30–60s, quy đổi số thành trải nghiệm, ngày xưa vs bây giờ, hai phe bằng số, kịch bản xấu nhất rồi hạ nhiệt, kết vòng về hook). Mỗi đoạn kèm ghi chú hình `[hình: ...]`. Cuối file: `## NGUỒN`, `## GIẢ ĐỊNH`. Gửi tóm tắt + bảng số chính, hỏi duyệt.

**3. Bảng cảnh → `production.json`.** Cắt kịch bản thành cảnh 1–2 câu (≤ ~30 âm tiết, 4–7s). Chọn kiểu cảnh theo nội dung — đọc `references/production-format.md` (photo, items, stat, bars, equation, list, compare, chapter, talk, **board** khung dựng dần, **flow** chuỗi nhân quả, **timeline** mốc thời gian). Đoạn giải thích cơ chế: chuỗi `board` + `continue` (1 bố cục 10–20s, 2–4s thêm một thứ); `"background": "white"` cho phong cách bảng trắng. Kiểm tra: `python3 SKILL_DIR/scripts/render.py <dự án> --check`.

**4. Hình.** Cảnh `photo` cần ảnh: viết `prompt` tiếng Anh cho từng cảnh rồi `python3 SKILL_DIR/scripts/flux_images.py <dự án>` (nền, ~1 phút/ảnh 1280×720; `references/images.md`). Ảnh người dùng đưa → `assets/images/<id>.jpg` (ưu tiên hơn ảnh AI). Duyệt: `python3 SKILL_DIR/scripts/render.py <dự án> --still` → mở `build/contact_sheet.jpg`, sửa cảnh xấu (chữ tràn, ảnh sai ngữ cảnh, kiểu cảnh lặp quá 3 lần liên tiếp).

**5. Giọng đọc.** `python3 SKILL_DIR/scripts/make_voice.py <dự án>` (nền; ~10–20s/cảnh). Số/tiền/%/đơn vị tự đổi thành chữ (`scripts/vi_text.py`); tên riêng đọc sai → `"pronounce": {"Grab": "gráp"}` hoặc `vo_tts` riêng cho cảnh. Lần đầu chưa có giọng kênh → tự thiết kế; muốn đổi: `make_voice.py --sample --design "female, young adult, moderate pitch"` rồi `--force`. Nghe thử 3 cảnh có nhiều số.

**6. Dựng.** `python3 SKILL_DIR/scripts/render.py <dự án>` (nền; tự song song, cache theo cảnh — sửa 1 cảnh chỉ render lại cảnh đó). Thời lượng cảnh = độ dài giọng thật. Tuỳ chọn: `--music off|<file>`, `--music-vol 0.09`, `--sfx off`, `--no-subs`, `--mascot-dir`, `--only S010 --force`.

**7. Gói đăng + QC.** Khai báo 3 mẫu thumbnail trong `production.json` → `youtube.thumbs` (`reveal` lật con số, `question` câu hỏi + nhãn giá, `versus` so sánh 2 con số; xem `references/production-format.md` § Thumbnail) — mỗi dòng ≤ 5 chữ, con số phải khớp video. Rồi `python3 SKILL_DIR/scripts/pack.py <dự án>` → `output/<slug>_thumb.jpg` (mẫu đầu) + `_thumb_A/B/C_*.jpg` (tải cả 3 vào YouTube Studio → Thử nghiệm và so sánh) + `_thumbs_mobile_preview.jpg` (mở xem ở cỡ điện thoại: chữ phải đọc được) + `_youtube.md` (tiêu đề, mô tả có mốc chương thật, nguồn, tag). Ảnh đại diện kênh (một lần): `pack.py --avatar <file.png> [<dự án>]`. QC thật trước khi báo: trích 8 khung hình rải đều (`ffmpeg -ss`), xem chữ/ảnh/khẩu hình; đo âm lượng `ffmpeg -i out.mp4 -af ebur128 -f null -` (≈ −14 LUFS); số trên màn hình = số trong lời đọc = `model.py`.

## Cấu trúc thư mục
```
_trends/trends_<ngày>.md|json   (Bước 0, dùng chung cho mọi tập)
<slug>/  01_nghien-cuu.md  02_kich-ban.md  production.json
         build/model.py  build/voice/<id>.wav  build/clips/  build/contact_sheet.jpg  build/timeline.json
         assets/images/ (ảnh của người dùng)  assets/images_ai/ (FLUX)
         output/<slug>.mp4  <slug>.srt  <slug>_thumb.jpg  <slug>_thumb_A/B/C_*.jpg  <slug>_youtube.md
```

## Cài đặt (một lần, nếu chưa có venv dùng chung với horror-story-2d)
```bash
cd SKILL_DIR && uv venv --python 3.12 .venv && VIRTUAL_ENV=$PWD/.venv uv pip install pillow numpy
uv venv --python 3.12 .venv-tts && VIRTUAL_ENV=$PWD/.venv-tts uv pip install torch==2.8.0 torchaudio==2.8.0 omnivoice soundfile
uv venv --python 3.12 .venv-img && VIRTUAL_ENV=$PWD/.venv-img uv pip install mflux   # ảnh AI, model ~16GB
```
Cần `ffmpeg`. Font: Helvetica Neue (macOS, đủ dấu tiếng Việt).

## Bản đồ skill
- `scripts/render.py` dựng video (check / still / render / trộn âm / srt / timeline) · `bbkit.py` thư viện vẽ: nền giấy, linh vật 6 tư thế (idle, point, shrug, think, wow, happy), các kiểu cảnh (kể cả board/flow/timeline, chữ viết tay, mũi tên, nền trắng), phụ đề, nhạc + SFX tổng hợp · `make_voice.py` giọng OmniVoice · `vi_text.py` đọc số tiếng Việt · `flux_images.py` ảnh AI · `pack.py` gói đăng + ảnh đại diện · `thumbs.py` 3 mẫu thumbnail (reveal, question, versus) + avatar · `trends.py` quét chủ đề hot (Google Trends + RSS báo, không cần thư viện).
- `references/`: trend-scouting (tìm & chấm chủ đề hot, truy vấn Threads, quy tắc tin nóng), script-writing (cấu trúc, khung giải thích hiện tượng, công thức hook, nhịp), production-format (schema từng kiểu cảnh + ví dụ), images (prompt FLUX, nguồn ảnh hợp lệ).
- `assets/production.example.json`: mẫu đầy đủ các kiểu cảnh.
