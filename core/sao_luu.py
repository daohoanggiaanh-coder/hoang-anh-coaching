"""v5.12 (2026-12-24) — SAO LƯU: gọi Apps Script chép file dữ liệu, đọc tình trạng, xuất toàn bộ ra Excel, so hai bản."""
from __future__ import annotations

import io
import json
import re
from datetime import datetime

import requests

from core import config, db

COT = ["thoi_gian", "khoa", "ma_kh", "nguoi", "du_lieu"]
O_TOI_DA = 32000                                        # Excel chỉ chứa 32.767 ký tự / ô, dữ liệu gốc tới 45.000 → tách ô
_CAM = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def tinh_trang() -> dict:
    """{ok, cuoi, loi, so_ban, thu_muc, hen_gio} hoặc {ok: False, ly_do}."""
    if not db._url():
        return {"ok": False, "thu": True, "ly_do": "Đang chạy thử, chưa nối Google Sheets."}
    try:
        r = requests.get(db._url(), timeout=30, params={"token": db._token(), "action": "sao_luu_info"}).json()
    except (requests.RequestException, ValueError) as e:
        return {"ok": False, "ly_do": f"Không kết nối được Apps Script ({e.__class__.__name__})."}
    if not r.get("ok"):
        return {"ok": False, "can_cai": True, "ly_do": "Apps Script chưa có chức năng sao lưu — làm theo hướng dẫn bên dưới."}
    return r


def qua_han(tt: dict, bay_gio: datetime | None = None, gio: int = 36) -> bool:
    """Lần sao lưu gần nhất đã quá `gio` giờ (hoặc chưa từng có)."""
    try:
        luc = datetime.strptime(tt["cuoi"]["luc"], "%Y-%m-%d %H:%M")
    except (KeyError, TypeError, ValueError):
        return True
    return ((bay_gio or db.now_vn()) - luc).total_seconds() > gio * 3600


def sao_luu_ngay() -> tuple[bool, str]:
    if not db._url():
        return False, "Đang chạy thử, chưa nối Google Sheets."
    try:
        r = requests.post(db._url(), timeout=120, json={"token": db._token(), "action": "sao_luu"}).json()
    except (requests.RequestException, ValueError) as e:
        return False, f"Chưa nhận được trả lời từ Google ({e.__class__.__name__}). Tải lại trang để xem đã xong chưa."
    return (True, str(r.get("ten"))) if r.get("ok") else (False, str(r.get("error") or "không rõ lỗi"))


# ------------------------------------------------------------------ Excel
def _an_mat_khau(bang: str, du_lieu: str) -> str:
    if bang != "TaiKhoan":
        return du_lieu
    try:
        d = json.loads(du_lieu)
    except (TypeError, ValueError):
        return "(đã ẩn)"
    return json.dumps({k: ("(đã ẩn)" if k in ("salt", "hash") else v) for k, v in d.items()}, ensure_ascii=False)


def xuat_excel() -> bytes:
    """Mọi bảng, mọi dòng. Bảng nào chưa đọc được thì báo lỗi, không xuất file thiếu."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "THONG_TIN"
    dem = []
    for bang in db.BANG:
        rs = db.rows(bang)
        if bang in db.loi():
            raise RuntimeError(f"Chưa đọc được bảng {bang}")
        sh = wb.create_sheet(bang)
        sh.append(COT)
        for r in rs:
            dl = _an_mat_khau(bang, str(r.get("du_lieu") or ""))
            o = [str(r.get(c) or "") for c in COT[:-1]] + [dl[i:i + O_TOI_DA] for i in range(0, max(len(dl), 1), O_TOI_DA)]
            sh.append([None] * len(o))
            for j, v in enumerate(o, 1):
                c = sh.cell(sh.max_row, j)
                c.value = _CAM.sub("", v)
                c.data_type = "s"                        # luôn là chữ: giữ số 0 đầu SĐT, không chạy công thức lạ
        for c in sh[1]:
            c.font, c.fill = Font(bold=True, color="C8A458"), PatternFill("solid", fgColor="111111")
        sh.freeze_panes = "A2"
        dem.append((bang, len(rs)))
    ws.append(["HOÀNG ANH COACHING · TOÀN BỘ DỮ LIỆU"])
    ws.append([f"Phiên bản {config.VERSION_LABEL} · xuất lúc {db.now_str()}"])
    ws.append(["Có thông tin sức khoẻ của khách — không gửi cho người khác. Mật khẩu đã được ẩn."])
    ws.append([])
    ws.append(["Bảng", "Số dòng"])
    for x in dem:
        ws.append(x)
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 28
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def ten_file() -> str:
    return f"{config.VERSION}_{db.now_vn():%Y-%m-%d}_HAC_Du_lieu.xlsx"


def doc_excel(f) -> dict[str, list[tuple]]:
    """Đọc file xuất từ app hoặc bản sao lưu Drive tải về dạng .xlsx."""
    from openpyxl import load_workbook
    wb = load_workbook(f, read_only=True, data_only=True)
    out = {}
    for bang in db.BANG:
        if bang not in wb.sheetnames:
            continue
        ds = []
        for r in wb[bang].iter_rows(min_row=2, values_only=True):
            r = ["" if x is None else str(x) for x in r]
            if any(r):
                r += [""] * (5 - len(r))
                ds.append((r[0], r[1], r[2], r[3], _an_mat_khau(bang, "".join(r[4:]))))
        out[bang] = ds
    return out


def so_sanh(ban: dict[str, list[tuple]], goc: dict[str, list[tuple]]) -> list[dict]:
    """Bảng chỉ ghi thêm → mọi dòng của bản sao lưu phải có trong bản gốc, bản gốc chỉ được nhiều hơn."""
    from collections import Counter
    kq = []
    for bang in db.BANG:
        a, b = ban.get(bang), goc.get(bang)
        mat = sum((Counter(a or []) - Counter(b or [])).values())
        thieu_bang = a is None and bool(b)
        kq.append({"bang": bang, "ban": len(a or []), "goc": len(b or []), "khong_khop": mat, "thieu_bang": thieu_bang,
                   "dat": not mat and not thieu_bang})
    return kq
