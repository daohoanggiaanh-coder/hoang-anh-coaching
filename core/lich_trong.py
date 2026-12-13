"""v5.7 (2026-12-13) — LỊCH TRỐNG cho khách tiềm năng: link công khai ?trong=<mã> chỉ hiện các khung giờ HLV còn trống
(không lộ tên / số khách). Khách chọn giờ muốn tập + để lại tên, SĐT → HLV thấy ở trang Lịch dạy tuần.
Cài đặt (giờ làm, ngày nghỉ, độ dài buổi…) lưu chung khoá cai_dat|lich_day trong DinhDuong; yêu cầu lưu HangCho "trong|<số>"."""
from __future__ import annotations

import secrets
from datetime import date, datetime, timedelta

from core import db, lich_day as LD

BASE = "https://hoang-anh-coaching.streamlit.app/"
MAC = {"bat": True, "ma": "", "tu": "06:00", "den": "21:00", "nghi": [6], "trua": "", "phut": 60, "tuan": 2, "bao_truoc": 12}


def cai_dat() -> dict:
    v = (db.latest("DinhDuong").get(LD.KEY) or {}).get("trong") or {}
    return {**MAC, **v}


def luu(c: dict, nguoi: str) -> bool:
    cd = LD.cai_dat()
    return LD.luu_cai_dat(cd["ten_hlv"], cd["noi"], nguoi, trong=c)


def tao_ma(nguoi: str) -> str | None:
    c = cai_dat()
    c["ma"] = secrets.token_urlsafe(6).replace("-", "x").replace("_", "y")
    return c["ma"] if luu(c, nguoi) else None


def link(ma: str) -> str:
    return f"{BASE}?trong={ma}"


def _ph(g: str) -> int:
    try:
        h, m = str(g).split(":")[:2]
        return int(h) * 60 + int(m)
    except ValueError:
        return -1


def _g(p: int) -> str:
    return f"{p // 60:02d}:{p % 60:02d}"


def khung(tu: date, den: date, c: dict | None = None, items: list[dict] | None = None) -> dict[date, list[str]]:
    """{ngày: ["06:00", "06:30", …]} các giờ BẮT ĐẦU còn trống đủ 1 buổi (bước 30 phút)."""
    c = c or cai_dat()
    if items is None:
        items = LD.buoi_tuan(tu, den)["items"]
    ban: dict[date, list[int]] = {}
    for x in items:
        if x.get("trang_thai") == "huy":
            continue
        p = _ph(x.get("gio"))
        if p >= 0:
            ban.setdefault(x["ngay"], []).append(p)
    dai = int(c.get("phut") or 60)
    a, b = _ph(c["tu"]), _ph(c["den"])
    trua = [_ph(t) for t in str(c.get("trua") or "").split("-")] if "-" in str(c.get("trua") or "") else []
    gio_moc = db.now_vn().replace(tzinfo=None) + timedelta(hours=float(c.get("bao_truoc") or 0))
    out: dict[date, list[str]] = {}
    d = tu
    while d <= den:
        if d.weekday() not in (c.get("nghi") or []):
            ds = []
            p = a
            while p + dai <= b:
                nhan = all(not (s < p + dai and p < s + dai) for s in ban.get(d, []))     # buổi khác chiếm [s, s+dai)
                if trua and len(trua) == 2 and trua[0] >= 0 and p < trua[1] and trua[0] < p + dai:
                    nhan = False
                if nhan and datetime.combine(d, datetime.min.time()) + timedelta(minutes=p) >= gio_moc:
                    ds.append(_g(p))
                p += 30
            out[d] = ds
        d += timedelta(days=1)
    return out


BUOI = [("Sáng", 0, 11 * 60), ("Trưa", 11 * 60, 14 * 60), ("Chiều", 14 * 60, 17 * 60), ("Tối", 17 * 60, 24 * 60)]


def gui_yeu_cau(ten: str, sdt: str, chon: list[str], ghi_chu: str) -> bool:
    k = "trong|" + secrets.token_hex(4)
    return db.append("HangCho", k, {"ten": ten.strip(), "sdt": sdt.strip(), "chon": chon, "ghi_chu": ghi_chu.strip(),
                                    "gui_luc": db.now_str(), "trang_thai": "moi"}, "khach_trong")


def yeu_cau(ca_cu: bool = False) -> list[tuple[str, dict]]:
    ds = [(k, v) for k, v in db.latest("HangCho").items() if k.startswith("trong|")]
    if not ca_cu:
        ds = [(k, v) for k, v in ds if v.get("trang_thai") == "moi"]
    return sorted(ds, key=lambda kv: str(kv[1].get("gui_luc", "")), reverse=True)


def danh_dau(k: str, v: dict, tt: str, nguoi: str) -> bool:
    return db.append("HangCho", k, {**{a: b for a, b in v.items() if not str(a).startswith("_")}, "trang_thai": tt}, nguoi)


def moc_gio(c: dict | None = None) -> list[str]:
    """Các giờ bắt đầu trong khung làm việc (bước 30 phút)."""
    c = c or cai_dat()
    a, b, dai = _ph(c["tu"]), _ph(c["den"]), int(c.get("phut") or 60)
    return [_g(p) for p in range(a, b - dai + 1, 30)]
