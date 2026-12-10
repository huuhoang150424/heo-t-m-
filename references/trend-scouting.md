# Tìm chủ đề hot (Bước 0)

Dùng khi người dùng chưa có chủ đề ("tìm chủ đề hot", "đang có gì hot", "làm video về trend tuần này", `/business-breakdown-video hot`), hoặc muốn video bắt sóng tin tức.

## 1. Quét nguồn (song song)
**a. RSS báo + Google Trends.** Chạy:

```bash
python3 SKILL_DIR/scripts/trends.py <thư mục làm việc>/_trends --days 3
```

Script ghi `trends_<ngày>.md` và `trends_<ngày>.json`. Bảng gồm các cụm tin mà nhiều báo cùng đưa, xu hướng tìm kiếm Google tại VN và tin có tín hiệu "chuyện tiền". Script đã tự loại tai nạn, án mạng, chính trị và thể thao. Có thể thêm nguồn bằng `--feeds file.txt`, mỗi dòng theo dạng `Tên|url-rss`.

**b. Mạng xã hội (Threads, Facebook, TikTok, VOZ).** Các nền tảng này không có RSS công khai, nên tra bằng WebSearch, ít nhất 4 truy vấn trong cùng một lượt:
- `site:threads.com "đang hot" OR "trend" <tháng/năm>`
- `site:threads.com giá OR "bao nhiêu tiền" OR "lãi" <từ khoá nổi bật từ bước a>`
- `trend giới trẻ tháng <tháng/năm>`, `"gây sốt" OR "xếp hàng" OR "cháy hàng" <tháng/năm>`
- `"đổ xô" mở quán OR kinh doanh <năm>`, `"vì sao" giá <mặt hàng nổi> tăng`
- `site:voz.vn <từ khoá>` (thảo luận chi phí, lương, giá nhà)

Kết quả WebSearch thường lẫn bài cũ: chỉ giữ bài có ngày trong 7–14 ngày gần nhất. Nguồn tổng hợp viral theo tuần đáng tin hơn tìm thẳng Threads:
- `advertisingvietnam.com` (chuyên mục #NowTrending).
- `cafef.vn/trend.html`.
- Mục "trend", "giới trẻ" của Tiền Phong, VTC.

Khi đã có một tên món, sản phẩm hay quán cụ thể, tìm thẳng tên đó kèm "giá" hoặc "xếp hàng" sẽ ra kết quả tốt hơn từ khoá chung.

Nếu người dùng đã đăng nhập Threads trong trình duyệt tích hợp, có thể mở trang tìm kiếm Threads để **đọc**. Tuyệt đối không đăng, thích hay bình luận gì.

**Chỉ ghi nhận các thứ sau:** chủ đề, mức độ bàn tán (nhiều bài hay người cùng nói) và câu hỏi người xem đang thắc mắc. Ví dụ: "bán cái này lãi thật không?", "vì sao đắt thế?". Không chép bài đăng, không lấy ảnh, không nêu tên hay tài khoản người dùng thường.

## 2. Chấm 5 tiêu chí (mỗi tiêu chí 0–2, lấy chủ đề ≥ 7/10)
| Tiêu chí | 2 điểm khi |
|---|---|
| **Độ nóng** | ≥ 3 báo cùng đưa tin, hoặc đang có trong Google Trends, hoặc nhiều luồng bàn trên Threads trong 7 ngày |
| **Góc tiền** | Bóc được bằng con số: giá, lãi, chi phí, lương, hoàn vốn, ai hưởng lợi |
| **Có số liệu** | Tìm được ≥ 3 nguồn có số (báo, số liệu công khai, bảng giá) để chạy `model.py` |
| **Đời thường** | Người xem phổ thông chạm tới: đồ ăn, nhà, xe, việc làm, mua sắm, trend giới trẻ |
| **Còn sống** | Còn được quan tâm ít nhất 1–2 tuần nữa, không phải tin xong trong 1 ngày |

**Loại ngay** các chủ đề sau:
- Tai nạn, án mạng, bê bối cá nhân, chính trị, tôn giáo.
- Tin chưa được kiểm chứng.
- Chủ đề chỉ gắn với một người thường bị "bóc phốt".
- Dự đoán giá tài sản: vàng, chứng khoán, tiền ảo. Với các chủ đề này chỉ được **giải thích cơ chế** (vì sao tăng, ai được lợi), không đưa khuyến nghị mua bán.

## 3. Đề xuất cho người dùng
Đưa ra 3–5 chủ đề, mỗi chủ đề gồm:
- Tên hiện tượng.
- Vì sao đang hot: số báo, có trong Google Trends hay không, kèm 1–2 link báo.
- Điểm theo 5 tiêu chí.
- **Câu hỏi trung tâm**, ví dụ "Vì sao ___ đang sốt?", "Bán ___ lãi thật không?", "Ai kiếm tiền từ ___?".
- Khung kịch bản đề xuất (xem `script-writing.md`: "Giải thích hiện tượng" hoặc các khung cũ).
- 1 tiêu đề nháp.

Hỏi người dùng chọn chủ đề. Ở chế độ auto thì tự lấy chủ đề điểm cao nhất. Sau đó sang Bước 1 như thường.

## 4. Quy tắc riêng cho chủ đề nóng
- **Nghiên cứu bắt buộc ≥ 2 nguồn báo độc lập** cho mọi sự kiện, ghi rõ ngày đăng. Thông tin chỉ có trên mạng xã hội thì nói rõ: "trên mạng xã hội nhiều người chia sẻ rằng…". Không được trình bày thành sự thật.
- **Mốc thời gian:**
  - Video phải có câu "tính đến ngày …".
  - Phần mô tả phải ghi ngày dữ liệu.
  - Giá và số liệu biến động nhanh thì đưa ra khoảng, không đưa một con số cố định.
- **Tốc độ:** chủ đề nóng nên lên sóng trong 3–5 ngày. Dùng chế độ auto hoặc rút còn khoảng 6–8 phút (3 chương) khi người dùng muốn nhanh.
- **Thương hiệu và quán có thật đang hot:**
  - Được nêu tên khi đó là thông tin công khai trên báo.
  - Phần tính lãi lỗ phải là **mô hình ước tính của một quán tương tự**, không khẳng định "quán X lãi Y".
  - Không dùng logo hay ảnh của họ. Chỉ dùng ảnh AI minh họa chung.
- **Tiêu đề:** có thể bám từ khoá đang được tìm (lấy từ Google Trends), nhưng không giật tít sai sự thật.
