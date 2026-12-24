**v5.12 · 2026-12-24 — Khôi phục dữ liệu Hoàng Anh Coaching**

Dữ liệu chỉ ghi thêm, không ghi đè. Vì vậy sửa nhầm hay xoá nhầm trong app thường không cần khôi phục: dòng cũ vẫn nằm trong Google Sheet.

**Khi file dữ liệu bị xoá hoặc hỏng**

1. Ngừng nhập liệu trong app.
2. Nếu file gốc vừa bị xoá: vào Thùng rác Google Drive, bấm Khôi phục. Xong, không cần làm tiếp.
3. Nếu file gốc hỏng: mở thư mục **HAC Sao lưu**, chọn bản gần nhất còn tốt, bấm **Tạo bản sao**. Không dùng thẳng bản sao lưu.
4. Mở file gốc và bản sao cạnh nhau. Trong file gốc, đổi tên bảng bị hỏng, ví dụ `NhatKy` thành `NhatKy_hong`. Đừng xoá.
5. Ở bản sao, bấm chuột phải vào bảng đó → **Sao chép vào → Bảng tính hiện có** → chọn file gốc. Đổi tên bảng vừa chép cho đúng tên cũ, ví dụ `NhatKy`.
6. Mở lại app, kiểm tra 2–3 khách. Địa chỉ web và mã bí mật giữ nguyên vì vẫn là file gốc.

**Kiểm tra một bản sao lưu**

Tải bản sao lưu và file gốc về dạng `.xlsx`, rồi chạy `python tools/kiem_sao_luu.py ban_sao_luu.xlsx ban_goc.xlsx`. Mọi bảng phải ghi ĐẠT.

Ảnh khách nằm ở thư mục Drive riêng và **không** nằm trong bản sao lưu này.
