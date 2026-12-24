"""So một bản sao lưu với bản gốc (cả hai là .xlsx: tải từ Drive hoặc xuất từ app).
    python tools/kiem_sao_luu.py ban_sao_luu.xlsx ban_goc.xlsx
Chỉ đọc, không ghi gì. Trả mã lỗi 1 nếu có bảng không khớp."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import sao_luu as sl  # noqa: E402

if len(sys.argv) != 3:
    sys.exit(__doc__)
kq = sl.so_sanh(sl.doc_excel(sys.argv[1]), sl.doc_excel(sys.argv[2]))
for r in kq:
    print(f"{'ĐẠT ' if r['dat'] else 'LỖI '} {r['bang']:<10} sao lưu {r['ban']:>6} dòng · gốc {r['goc']:>6} dòng"
          + (f" · {r['khong_khop']} dòng không có trong bản gốc" if r["khong_khop"] else "")
          + (" · bản sao lưu thiếu bảng này" if r["thieu_bang"] else ""))
sys.exit(0 if all(r["dat"] for r in kq) else 1)
