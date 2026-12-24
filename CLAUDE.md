# Hoàng Anh Coaching — ghi chú cho Claude Code

Web quản lý khách của HLV Hoàng Anh (Peach): giáo án, thực đơn, số đo, gói tập, lịch. Đang chạy thật: https://hoang-anh-coaching.streamlit.app
Người dùng: HLV (1 tài khoản trong Secrets), khách (tài khoản HLV cấp), người lạ qua link `?dk=` hồ sơ, `?trong=` lịch trống, `?dy=` đồng ý dữ liệu, `?letan=` lịch lễ tân.

## Chạy
- Chạy thử: `pip install -r requirements.txt && streamlit run app.py` (chưa có Secrets → lưu `data/_local`, HLV `demo / demo`)
- Dữ liệu giả: `python tools/seed_demo.py` (khách `lan / lan12345`)
- Test: `python -m pytest -q tests` (có 1 test chạy Code.gs bằng node, thiếu node thì tự bỏ qua)
- Deploy: push main → Streamlit Cloud tự cập nhật. Sửa `apps_script/Code.gs` thì HLV phải dán tay và triển khai phiên bản mới.

## Bản đồ
- `app.py`: định tuyến link công khai → đăng nhập → menu HLV / khách
- `core/`: xử lý, không vẽ giao diện. `views/`: giao diện Streamlit, `coach.py` cho HLV, `client.py` cho khách
- `core/db.py` lưu trữ · `store.py` khách và lịch hẹn · `auth.py` đăng nhập · `goi.py` gói và khoá mềm · `giao_an.py`, `ga_atlas.py` giáo án · `dinh_duong.py` thực đơn · `tu_van.py`, `bao_cao.py` F1 và PDF · `lich_day.py`, `lich_trong.py` lịch · `dong_y.py` đồng ý dữ liệu · `sao_luu.py` sao lưu · `llm.py` gọi AI
- `data/*.json`, `data/cue_bai.txt`: thư viện bài tập, thực phẩm, cue Việt – Anh
- `scripts/`: chạy bằng GitHub Actions (email 21h30, nhắc Telegram)

## Dữ liệu
Google Sheets qua Apps Script. 10 bảng cùng dạng `thoi_gian · khoa · ma_kh · nguoi · du_lieu(JSON)`, **chỉ ghi thêm**; đọc bằng `db.latest()` = dòng mới nhất của mỗi `khoa`; xoá = ghi `"xoa": 1`.
Bảng: KhachHang, TaiKhoan, LichHen, CanNang, SoDo, Anh, GiaoAn, NhatKy, DinhDuong, HangCho. Thêm bảng mới phải sửa cả `db.BANG` lẫn `SHEETS` trong Code.gs.
- `HangCho` chứa nhiều loại theo tiền tố khoá: `dkl|` `dk|` `trong|` `dyk|` `dyl|`. **Luôn đặt `trang_thai` khác "cho"**, nếu không sẽ lọt vào hàng chờ gửi Zalo.
- `DinhDuong` cũng chứa cài đặt (`cai_dat|…`, `mail|…`) và thành quả (`transform|…`).
- `store.save_client` chỉ lưu trường có trong `store.FIELDS`. Thêm trường khách phải thêm vào đó.
- Mỗi ô tối đa 45.000 ký tự. `db.append` trả False khi khách hết gói (`_khoa_mem`).

## Quy tắc bắt buộc
1. Trả lời và viết giao diện bằng tiếng Việt; tên bài tập giữ tiếng Anh.
2. Đọc code hiện có trước khi viết mới. Có hàm rồi thì dùng lại, không tạo bản thứ hai.
3. Không đổi framework, không đổi nơi lưu dữ liệu nếu chủ repo chưa đồng ý.
4. Không xoá, không đổi tên trường dữ liệu cũ. Trường mới phải có giá trị mặc định để dữ liệu cũ vẫn mở được.
5. Làm trên nhánh riêng, commit nhỏ. Không push lên main nếu chưa được duyệt (main tự deploy).
6. Mỗi tính năng có test. Toàn bộ test cũ phải đạt trước khi báo xong.
7. Chỉ thử bằng dữ liệu giả. Không ghi vào Google Sheet thật khi test.
8. Không đưa bí mật hay dữ liệu khách vào code, log, commit.
9. Mỗi bản giao tăng số phiên bản + ngày. Tên file xuất ra đặt phiên bản và ngày ở ĐẦU tên.
10. Giao diện ưu tiên iPhone: chữ dễ đọc, nút to, không phải kéo ngang.
11. Bảng màu phẳng: nền #111111, viền #3D331E, chữ #F5F2EB, vàng #C8A458. Không bóng 3D, không phát sáng.
12. Không chắc thì hỏi tối đa 3 câu, không tự đoán số liệu.
