"""v5.9 (2026-12-13) — LỊCH TRỐNG cho khách tiềm năng: link công khai ?trong=<mã> thiết kế dạng thẻ dòng thời gian theo từng ngày
(bỏ bảng ma trận 90 ô khó nhìn): hiện chính xác giờ từng buổi đã kín kèm ảnh đại diện tròn lớn của học viên đang dạy (ẩn tên/SĐT),
xen kẽ khối vàng ✅ TRỐNG theo khoảng giờ rõ ràng, xem đâu bấm chọn giờ ngay đó.
Cài đặt (giờ làm, ngày nghỉ, độ dài buổi, bật/tắt ảnh…) lưu chung khoá cai_dat|lich_day trong DinhDuong; yêu cầu lưu HangCho "trong|<số>"."""
from __future__ import annotations

import secrets
from datetime import date, datetime, timedelta

from core import db, lich_day as LD

BASE = "https://hoang-anh-coaching.streamlit.app/"
MAC = {"bat": True, "ma": "", "tu": "06:00", "den": "21:00", "nghi": [6], "trua": "", "phut": 60, "tuan": 2, "bao_truoc": 12,
       "hien_anh": False}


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


def _gio_gon(p: int) -> str:
    h, m = p // 60, p % 60
    return f"{h}h" if m == 0 else f"{h}h{m:02d}"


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


def con_gio_sap_toi(ds: list[str], d: date) -> bool:
    """Ngày d còn giờ trống chưa trôi qua (dù đã sát quá hạn đặt trước)."""
    nay = db.now_vn().replace(tzinfo=None)
    return any(datetime.combine(d, datetime.min.time()) + timedelta(minutes=_ph(g)) > nay for g in ds)


def ban_theo_ngay(items: list[dict], c: dict | None = None) -> dict[date, list[dict]]:
    """{ngày: [{tu, den, anh, nhan}]} các buổi đã có lịch (đã ẩn hoàn toàn tên / mã khách — chỉ giữ giờ & ảnh đại diện).
    Cùng giờ có nhiều học viên (buổi nhóm) → gộp thành 1 khung có danh sách ảnh `anhs`."""
    c = c or cai_dat()
    dai = int(c.get("phut") or 60)
    by_day: dict[date, dict[int, dict]] = {}
    for x in items:
        if x.get("trang_thai") == "huy":
            continue
        p = _ph(x.get("gio"))
        if p < 0:
            continue
        anh = str(x.get("anh") or "").strip()
        slot = by_day.setdefault(x["ngay"], {}).get(p)
        if not slot:
            slot = {"tu": p, "den": p + dai, "nhan": f"{_gio_gon(p)} – {_gio_gon(p + dai)}",
                    "anh": anh, "anhs": [anh] if anh else [], "so": 1}
            by_day[x["ngay"]][p] = slot
        else:
            slot["so"] += 1
            if anh and anh not in slot["anhs"]:
                slot["anhs"].append(anh)
            if not slot["anh"] and anh:
                slot["anh"] = anh
    return {d: [m[p] for p in sorted(m)] for d, m in by_day.items()}


def anh_khach_tuan(items: list[dict], toi_da: int = 12) -> dict:
    """Tóm tắt social-proof cho trang lịch trống (không lộ tên khách): danh sách ảnh đại diện duy nhất + số buổi + số khách."""
    anhs: list[str] = []
    seen_anh: set[str] = set()
    khach_keys: set[str] = set()
    so_buoi = 0
    for x in items:
        if x.get("trang_thai") == "huy":
            continue
        so_buoi += 1
        k_id = str(x.get("ma") or LD.key(x.get("ten") or x.get("ho_ten") or ""))
        if k_id:
            khach_keys.add(k_id)
        uri = str(x.get("anh") or "").strip()
        if uri and uri not in seen_anh:
            seen_anh.add(uri)
            anhs.append(uri)
    return {"anhs": anhs[:toi_da], "tong_anh": len(anhs), "so_khach": len(khach_keys), "so_buoi": so_buoi}


def khoang_trong(ds: list[str], dai: int = 60) -> list[str]:
    """Gom danh sách giờ bắt đầu liên tiếp thành khoảng dễ đọc: ['06:00','06:30','07:00','14:00'] → ['6h–8h', '14h–15h']."""
    ps = sorted({_ph(g) for g in ds if _ph(g) >= 0})
    if not ps:
        return []
    out: list[str] = []
    s = prev = ps[0]
    for p in ps[1:]:
        if p <= prev + 30:
            prev = p
        else:
            out.append(f"{_gio_gon(s)}–{_gio_gon(prev + dai)}")
            s = prev = p
    out.append(f"{_gio_gon(s)}–{_gio_gon(prev + dai)}")
    return out


def dong_thoi_gian(ds_trong: list[str], ban: list[dict], dai: int = 60) -> list[dict]:
    """Dòng thời gian trong 1 ngày theo thứ tự từ sáng đến tối: xen kẽ buổi đã kín (kèm ảnh) và khối giờ còn trống."""
    out: list[dict] = []
    for b in ban:
        out.append({"loai": "ban", "tu": b["tu"], "den": b["den"], "nhan": b["nhan"],
                    "anh": b.get("anh", ""), "anhs": b.get("anhs") or ([b["anh"]] if b.get("anh") else []),
                    "so": b.get("so", 1)})
    ps = sorted({_ph(g) for g in ds_trong if _ph(g) >= 0})
    if ps:
        s = prev = ps[0]
        nhom = [_g(ps[0])]
        for p in ps[1:]:
            if p <= prev + 30:
                prev = p
                nhom.append(_g(p))
            else:
                out.append({"loai": "trong", "tu": s, "den": prev + dai,
                            "nhan": f"{_gio_gon(s)} – {_gio_gon(prev + dai)}", "gio": nhom})
                s = prev = p
                nhom = [_g(p)]
        out.append({"loai": "trong", "tu": s, "den": prev + dai,
                    "nhan": f"{_gio_gon(s)} – {_gio_gon(prev + dai)}", "gio": nhom})
    out.sort(key=lambda x: (x["tu"], 0 if x["loai"] == "ban" else 1))
    return out


BUOI = [("Sáng", 0, 11 * 60), ("Trưa", 11 * 60, 14 * 60), ("Chiều", 14 * 60, 17 * 60), ("Tối", 17 * 60, 24 * 60)]


def gui_yeu_cau(ten: str, sdt: str, chon: list[str], ghi_chu: str) -> bool:
    so = "".join(ch for ch in sdt if ch.isdigit())
    moc = (db.now_vn().replace(tzinfo=None) - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    gan = [v for _, v in yeu_cau(ca_cu=True) if str(v.get("gui_luc", "")) >= moc]
    cung = [v for v in gan if "".join(ch for ch in str(v.get("sdt", "")) if ch.isdigit()) == so]
    if len(cung) >= 3 or len(gan) >= 20:                 # tối đa 3 lần / số, 20 yêu cầu / giờ
        return False
    k = "trong|" + secrets.token_hex(4)
    return db.append("HangCho", k, {"ten": ten.strip()[:60], "sdt": sdt.strip()[:20], "chon": chon[:30], "ghi_chu": ghi_chu.strip()[:500],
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


def moc_gio_tron(c: dict | None = None) -> list[int]:
    """Các mốc giờ tròn (bước 60 phút) (giữ tương thích)."""
    c = c or cai_dat()
    a, b, dai = _ph(c["tu"]), _ph(c["den"]), int(c.get("phut") or 60)
    dau = (a // 60) * 60
    return list(range(dau, b - dai + 1, 60))
