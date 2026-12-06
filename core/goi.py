# Hoàng Anh Coaching v2.2 (2026-11-05) — GÓI KHÁCH: giá, thanh toán / công nợ, ngày bắt đầu – kết thúc, bảo lưu, khoá truy cập.
"""Lưu ngay trong hồ sơ khách (bảng KhachHang), không thêm trang tính:
  ngay_ket_thuc  — HLV tự đặt (để trống = tính từ gói: bắt đầu + số tuần / tháng)
  thanh_toan     — [{ngay, so_tien, ghi_chu}]
  bao_luu        — [{tu, den, ly_do}] — mỗi ngày bảo lưu cộng thêm 1 ngày vào hạn gói; trong thời gian bảo lưu không xếp lịch,
                   khách không vào web
  cho_vao        — True: HLV cho khách vào web dù gói đã hết (VD đang gia hạn, chờ chuyển khoản)
Luật khoá: Ngưng tập · đang bảo lưu · quá ngày kết thúc · gói buổi đã dùng hết buổi → khách không đăng nhập được."""
from __future__ import annotations

import json
import re
from datetime import date, timedelta

from core import db, store


def _ds(v) -> list[dict]:
    try:
        v = json.loads(v) if isinstance(v, str) and v.strip() else (v or [])
        return [x for x in v if isinstance(x, dict)]
    except (TypeError, ValueError):
        return []


def tien(v) -> int:
    """'6.000.000', '6tr', '2tr5', 6000000 → số đồng."""
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v or "").lower().replace(" ", "").replace("đ", "").replace("vnd", "")
    m = re.fullmatch(r"(\d+)(?:tr|triệu)(\d*)", s)
    if m:
        dv = m.group(2)
        return int(m.group(1)) * 1_000_000 + (int(dv) * 10 ** (6 - len(dv)) if dv else 0)
    m = re.fullmatch(r"(\d+)(?:k|nghìn|ngàn)", s)
    if m:
        return int(m.group(1)) * 1000
    so = re.sub(r"[^\d]", "", s)
    return int(so) if so else 0


def vnd(x: float) -> str:
    return f"{x:,.0f} đ".replace(",", ".")


def thanh_toan(k: dict) -> list[dict]:
    return sorted(_ds(k.get("thanh_toan")), key=lambda x: str(x.get("ngay")))


def bao_luu(k: dict) -> list[dict]:
    out = []
    for x in _ds(k.get("bao_luu")):
        tu, den = store._d(x.get("tu")), store._d(x.get("den"))
        if tu and den and den >= tu:
            out.append({**x, "tu": tu, "den": den, "ngay": (den - tu).days + 1})
    return sorted(out, key=lambda x: x["tu"])


def cong_no(k: dict) -> dict:
    gia = tien(k.get("gia"))
    da = sum(tien(x.get("so_tien")) for x in thanh_toan(k))
    return {"gia": gia, "da_tra": da, "con_no": max(gia - da, 0), "du": max(da - gia, 0)}


def ngay_bat_dau(k: dict) -> date | None:
    return store._d(k.get("ngay_bat_dau"))


def ngay_ket_thuc(k: dict) -> date | None:
    """Ngày cuối được tập: HLV tự đặt, hoặc tính từ gói tuần / tháng (+ số ngày bảo lưu)."""
    tay = store._d(k.get("ngay_ket_thuc"))
    if tay:
        return tay
    h = store.han_goi(k)
    if not h:
        return None
    return h - timedelta(days=1) + timedelta(days=sum(x["ngay"] for x in bao_luu(k)))


def dang_bao_luu(k: dict, hom: date) -> dict | None:
    return next((x for x in bao_luu(k) if x["tu"] <= hom <= x["den"]), None)


def trang_thai(k: dict, hom: date | None = None, H: dict | None = None) -> dict:
    """{ma, ten, mau, vao (khách vào web được không), ly_do}."""
    hom = hom or db.now_vn().date()
    bl = dang_bao_luu(k, hom)
    kt = ngay_ket_thuc(k)
    con = store.con_lai(k, H)
    tt = k.get("trang_thai") or "Đang tập"
    if tt == "Ngưng tập":
        out = ("ngung", "Ngưng tập", "#8b8577", False, "Khoá tập đã kết thúc.")
    elif bl:
        out = ("bao_luu", f"Bảo lưu đến {bl['den']:%d/%m}", "#6B4BA3", False,
               f"Gói đang bảo lưu từ {bl['tu']:%d/%m/%Y} đến {bl['den']:%d/%m/%Y}.")
    elif kt and hom > kt:
        out = ("het_han", f"Hết hạn {kt:%d/%m}", "#B4442F", False, f"Gói đã hết hạn ngày {kt:%d/%m/%Y}.")
    elif con is not None and con <= 0:
        out = ("het_buoi", "Hết buổi", "#B4442F", False, "Gói đã dùng hết số buổi.")
    elif kt and (kt - hom).days <= 7:
        out = ("sap_het", f"Còn {(kt - hom).days + 1} ngày", "#E08A3C", True, "")
    elif con is not None and con <= 2:
        out = ("sap_het", f"Còn {con} buổi", "#E08A3C", True, "")
    elif ngay_bat_dau(k) and hom < ngay_bat_dau(k):
        out = ("chua_bd", f"Bắt đầu {ngay_bat_dau(k):%d/%m}", "#4B6A88", True, "")
    else:
        out = ("dang", "Đang tập", "#2E7D4F", True, "")
    ma, ten, mau, vao, ly_do = out
    if not vao and k.get("cho_vao") and ma != "ngung":
        vao, ten = True, ten + " · HLV mở tạm"
    if ma in ("bao_luu", "het_han", "het_buoi"):          # v5.0: KHÔNG khoá đăng nhập nữa — khoá mềm theo get_package_status
        vao = True
    return {"ma": ma, "ten": ten, "mau": mau, "vao": vao, "ly_do": ly_do}


def ngay_bao_luu(k: dict, d: date) -> bool:
    return any(x["tu"] <= d <= x["den"] for x in bao_luu(k))


def luu(k: dict, thay: dict, nguoi: str) -> bool:
    return store.save_client({**k, **thay}, nguoi)


# ------------------------------------------------------------------ v3.5: buổi đã mua / đã tập / còn lại + gia hạn + nhập từ ModunSoft
def lich_su(k: dict) -> list[dict]:
    """Các gói đã mua TRƯỚC gói hiện tại: [{ten, buoi, ngay, gia, da}] (da = số buổi đã dùng của gói đó)."""
    return sorted(_ds(k.get("goi_ls")), key=lambda x: str(x.get("ngay")))


def _i(v) -> int:
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return 0


def buoi_web(k: dict, H: dict | None = None) -> int:
    """Buổi ✅ Đã tập ghi trên web kể từ ngày bắt đầu gói hiện tại (không gồm 'đã tập trước')."""
    return store.da_tap(k, H) - _i(k.get("da_tap_truoc"))


def tong_quan(k: dict, H: dict | None = None, hom: date | None = None) -> dict:
    """Gói hiện tại: tong / da / con · cả quá trình: so_goi, tong_mua, tong_da · buoi_cuoi, buoi_toi (ngày)."""
    hom = hom or db.now_vn().date()
    H = store.hens() if H is None else H
    lo = store.loai_goi(k)
    tong = _i(k.get("goi_buoi")) if lo == "buoi" else 0
    da = store.da_tap(k, H)
    ls = lich_su(k)
    ngay = sorted((store._d(h.get("ngay")), h.get("trang_thai")) for h in H.values() if h.get("ma") == k["ma"] and store._d(h.get("ngay")))
    cuoi = max((d for d, t in ngay if t == "xong"), default=None)
    toi = store.buoi([k], hom, hom + timedelta(days=21), H)
    toi = next((b["ngay"] for b in toi if b["trang_thai"] == "hen" and b["ngay"] >= hom), None)
    return {"loai": lo, "ten": str(k.get("goi_ten") or "").strip() or (f"Gói {tong} buổi" if tong else "Chưa ghi gói"),
            "tong": tong, "da": da, "con": (tong - da) if tong else None, "vuot": max(da - tong, 0) if tong else 0,
            "so_goi": len(ls) + (1 if tong or lo != "buoi" else 0), "tong_mua": sum(_i(x.get("buoi")) for x in ls) + tong,
            "tong_da": sum(_i(x.get("da") if x.get("da") not in (None, "") else x.get("buoi")) for x in ls) + da,
            "bat_dau": ngay_bat_dau(k), "het_han": ngay_ket_thuc(k), "buoi_cuoi": cuoi, "buoi_toi": toi}


def dat_da_tap(k: dict, da_goi_nay: int, H: dict | None = None) -> dict:
    """Trả hồ sơ mới sao cho 'đã tập gói này' = da_goi_nay; các buổi ✅ sau này vẫn tự cộng tiếp."""
    return {**k, "da_tap_truoc": int(da_goi_nay) - buoi_web(k, H)}


def gia_han(k: dict, ten: str, so_buoi: int, ngay: date, gia: str = "", cong_don: bool = False,
            H: dict | None = None) -> dict:
    """Mua gói mới: gói đang dùng chuyển vào lịch sử; cong_don=True → buổi còn của gói cũ cộng vào gói mới."""
    t = tong_quan(k, H)
    ls = lich_su(k)
    if t["tong"] or k.get("goi_ten"):
        ls.append({"ten": t["ten"], "buoi": t["tong"], "ngay": str(k.get("ngay_bat_dau") or ""), "gia": k.get("gia", ""),
                   "da": t["da"] if not cong_don else t["da"] + max(t["con"] or 0, 0),
                   "thanh_toan": thanh_toan(k)})
    them = max(t["con"] or 0, 0) if cong_don else 0
    return {**k, "goi_ls": json.dumps(ls, ensure_ascii=False), "goi_ten": ten, "goi_loai": "buoi", "goi_buoi": int(so_buoi) + them,
            "goi_so": "", "ngay_bat_dau": ngay.isoformat(), "gia": gia, "da_tap_truoc": 0, "ngay_ket_thuc": "",
            "thanh_toan": "[]", "trang_thai": "Đang tập"}


def ap_dung_nhap(k: dict, r: dict, H: dict | None = None) -> dict:
    """Áp 1 dòng nhập ngoài (ModunSoft + sổ PT): {goi_ten, goi_buoi, ngay_bat_dau, da_goi_nay, gia, goi_ls}."""
    ten = r.get("goi_ten") or k.get("goi_ten", "")
    if "toàn diện" in str(k.get("goi_ten") or "").lower() and "toàn diện" not in ten.lower():
        ten = f"Toàn diện · {ten}"                      # giữ nhãn Toàn diện (dùng cho chia sẻ lộ trình)
    moi = {**k, "goi_loai": "buoi", "goi_ten": ten, "goi_buoi": _i(r.get("goi_buoi")),
           "ngay_bat_dau": r.get("ngay_bat_dau") or k.get("ngay_bat_dau", ""), "goi_so": ""}
    if r.get("gia") not in (None, ""):
        moi["gia"] = r["gia"]
    if r.get("goi_ls") is not None:
        moi["goi_ls"] = json.dumps(r["goi_ls"], ensure_ascii=False)
    return dat_da_tap(moi, _i(r.get("da_goi_nay")), H)


# ------------------------------------------------------------------ v5.0: hạn gói + KHOÁ MỀM (không khoá đăng nhập)
ZALO_HLV = "https://zalo.me/0566068768"
TRANG_THAI_GOI = ("auto", "active", "paused", "locked")
SAP_HET_NGAY, SAP_HET_BUOI, AN_HAN = 10, 2, 3          # ≤ 10 ngày / ≤ 2 buổi = sắp hết · quá hạn 1–3 ngày = ân hạn


def _ngay(v) -> date | None:
    """'2026-12-31' | '31/12/2026' | '31-12-2026' → date; trống / sai → None."""
    s = str(v or "").strip()
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            from datetime import datetime
            return datetime.strptime(s[:10], f).date()
        except ValueError:
            continue
    return None


def _so(v) -> int | None:
    s = str(v if v is not None else "").strip()
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def get_package_status(client: dict, hom: date | None = None) -> dict:
    """Trạng thái gói cho KHOÁ MỀM, đọc 3 trường: ngay_het_han · so_buoi_con_lai · trang_thai_goi (auto|active|paused|locked).
    Khách cũ chưa có dữ liệu → active (không khoá nhầm). Trả {status, ngay_con, buoi_con, het, ly_do}:
      active · expiring_soon (≤ 10 ngày hoặc ≤ 2 buổi) · grace (quá hạn 1–3 ngày) · expired (quá hạn > 3 ngày / hết buổi / locked) · paused."""
    hom = hom or db.now_vn().date()
    k = client or {}
    tt = str(k.get("trang_thai_goi") or "auto").strip().lower()
    het, buoi = _ngay(k.get("ngay_het_han")), _so(k.get("so_buoi_con_lai"))
    ngay_con = (het - hom).days if het else None
    out = {"ngay_con": ngay_con, "buoi_con": buoi, "het": het, "ly_do": ""}
    if tt == "locked":
        return {**out, "status": "expired", "ly_do": "HLV đã tạm khoá gói."}
    if tt == "paused" or dang_bao_luu(k, hom):
        bl = dang_bao_luu(k, hom)
        den = f" đến {bl['den']:%d/%m/%Y}" if bl else ""
        return {**out, "status": "paused", "ly_do": f"Gói đang bảo lưu{den}."}
    if tt == "active" or (het is None and buoi is None):
        return {**out, "status": "active"}
    if buoi is not None and buoi <= 0:
        return {**out, "status": "expired", "ly_do": "Gói đã dùng hết số buổi."}
    if het and ngay_con < -AN_HAN:
        return {**out, "status": "expired", "ly_do": f"Gói đã hết hạn ngày {het:%d/%m/%Y}."}
    if het and ngay_con < 0:
        return {**out, "status": "grace", "ly_do": f"Gói hết hạn ngày {het:%d/%m/%Y} — còn {AN_HAN + ngay_con + 1} ngày ân hạn."}
    if (het and ngay_con <= SAP_HET_NGAY) or (buoi is not None and buoi <= SAP_HET_BUOI):
        return {**out, "status": "expiring_soon"}
    return {**out, "status": "active"}


def bi_khoa_mem(k: dict, hom: date | None = None) -> bool:
    return get_package_status(k, hom)["status"] in ("expired", "paused")


def nhan_goi(ps: dict) -> tuple[str, str]:
    """Badge cho HLV: (chữ, màu)."""
    s = ps["status"]
    if s == "expired":
        if ps.get("buoi_con") is not None and ps["buoi_con"] <= 0:
            return "Hết buổi", "#B4442F"
        return ("Đã hết hạn" if "hết hạn" in ps.get("ly_do", "") else "Đã khoá"), "#B4442F"
    if s == "paused":
        return "Bảo lưu", "#6B4BA3"
    if s == "grace":
        return f"Quá hạn {-ps['ngay_con']} ngày", "#C0562F"
    if s == "expiring_soon":
        bits = ([f"còn {ps['ngay_con'] + 1} ngày"] if ps.get("ngay_con") is not None else []) + \
               ([f"{ps['buoi_con']} buổi"] if ps.get("buoi_con") is not None else [])
        return "Sắp hết · " + " · ".join(bits), "#E08A3C"
    if ps.get("ngay_con") is not None and ps["ngay_con"] >= 0:
        return f"Còn {ps['ngay_con'] + 1} ngày", "#2E7D4F"
    if ps.get("buoi_con") is not None:
        return f"Còn {ps['buoi_con']} buổi", "#2E7D4F"
    return "Đang hoạt động", "#2E7D4F"


def gia_han_nhanh(k: dict, kieu: str, nguoi: str, hom: date | None = None) -> bool:
    """HLV bấm 1 nút: +30 / +90 ngày · +12 buổi · mo (về tự động) · khoa · bao_luu."""
    hom = hom or db.now_vn().date()
    thay: dict = {}
    if kieu in ("+30", "+90"):
        goc = max(_ngay(k.get("ngay_het_han")) or hom, hom)
        thay = {"ngay_het_han": (goc + timedelta(days=int(kieu[1:]))).isoformat(), "trang_thai_goi": "auto"}
    elif kieu == "+12b":
        thay = {"so_buoi_con_lai": max(_so(k.get("so_buoi_con_lai")) or 0, 0) + 12, "trang_thai_goi": "auto"}
    elif kieu == "mo":
        thay = {"trang_thai_goi": "auto"}
    elif kieu == "khoa":
        thay = {"trang_thai_goi": "locked"}
    elif kieu == "bao_luu":
        thay = {"trang_thai_goi": "paused"}
    elif kieu == "mo_han":
        thay = {"trang_thai_goi": "active"}
    return bool(thay) and luu(k, thay, nguoi)
