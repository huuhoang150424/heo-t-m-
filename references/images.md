# Ảnh minh họa

## Nguồn hợp lệ (theo thứ tự ưu tiên)
1. Ảnh người dùng tự chụp / có quyền → `assets/images/<id>.jpg|png`.
2. Ảnh AI tạo local bằng FLUX.2 Klein 4B (Apache 2.0, dùng thương mại được) → `assets/images_ai/<id>.png`.
3. Kho ảnh miễn phí có giấy phép rõ ràng (Pexels, Unsplash, Pixabay): tải tay, ghi `credit` trong cảnh.
Không dùng ảnh báo chí, ảnh Google, khung hình video của kênh khác, ảnh có logo/biển hiệu quán thật.
Không có ảnh → render tự hiện thẻ emoji (`icon` + `label`), vẫn xem được.

## Cài FLUX (một lần, ~16GB)
Dùng chung với skill horror-story-2d nếu đã cài (`.venv-img`). Nếu chưa:
```bash
cd SKILL_DIR && uv venv --python 3.12 .venv-img && VIRTUAL_ENV=$PWD/.venv-img uv pip install mflux
HF_HUB_DISABLE_XET=1 .venv-img/bin/hf download black-forest-labs/FLUX.2-klein-4B
```
Máy 16GB: ~1 phút/ảnh 1280×720. 40 ảnh ≈ 40–60 phút, chạy nền. Lỗi GPU timeout → `--small-text-encoder`.

## Viết `prompt` (tiếng Anh)
- Chủ thể trước, bối cảnh sau, cụ thể kiểu Việt Nam: "A steaming bowl of Vietnamese rice porridge with pork offal slices, fried dough sticks and herbs on a small plastic table at a street stall in Hanoi".
- Ghi đúng đồ vật bản địa: "small blue plastic stools", "aluminum pot on a charcoal stove", "motorbikes parked on the sidewalk", "tube house shopfront".
- Người: "a middle-aged Vietnamese woman street vendor", tránh mặt cận cảnh nhận dạng được người thật cụ thể.
- Không cần câu phong cách (script tự nối). `image_style: "illustration"` cho chủ đề trừu tượng (tài chính cá nhân, lãi kép).
- FLUX vẽ chữ kém: không yêu cầu chữ/biển hiệu.
- Ảnh hỏng (tay méo, vật lạ): `flux_images.py <dự án> --only S012 --force --seed 7`.
