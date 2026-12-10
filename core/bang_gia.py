"""v5.1 — Bảng giá HLV (chỉ HLV thấy). GIÁ lưu trong Google Sheet riêng (DinhDuong · cai_dat|bang_gia), KHÔNG nằm trong code
công khai. Code chỉ có bố cục + chữ chung.

Mỗi gói: {nhom, ten, gia (int đ, 0 = "Liên hệ"), don_vi, phu, quyen_loi: [..], noi_bat: bool}
Nạp nhanh bằng văn bản, mỗi dòng:  Nhóm | Tên gói | Giá | Đơn vị | Dòng phụ | quyền lợi 1; quyền lợi 2 | x (nổi bật)
"""
from __future__ import annotations

import io
from datetime import date

from core import db

KEY = "cai_dat|bang_gia"
CAM_KET = ["Giá đã gồm app Hoàng Anh Coaching: giáo án, thực đơn, cardio, theo dõi tiến độ",
           "Toàn bộ dữ liệu của bạn được lưu trọn — gia hạn là dùng tiếp ngay",
           "Bảo lưu khi ốm / công tác (gói từ 3 tháng hoặc 24 buổi)"]
GOLD, GOLD2, NEN, CARD, VIEN, NGA, MUTE = "#C8A458", "#E8C97A", "#111111", "#1A1815", "#3D331E", "#F5F2EB", "#A8A091"


def doc() -> dict:
    v = db.latest("DinhDuong").get(KEY) or {}
    return {"ds": [g for g in v.get("ds", []) if g.get("ten")], "ghi_chu": v.get("ghi_chu", "")}


def luu(ds: list[dict], ghi_chu: str, nguoi: str) -> bool:
    return db.append("DinhDuong", KEY, {"ds": ds, "ghi_chu": ghi_chu}, nguoi)


def tien(v) -> int:
    s = str(v or "").lower().replace(" ", "").replace(".", "").replace(",", "").replace("đ", "").replace("vnd", "")
    if not s:
        return 0
    try:
        if "tr" in s:
            a, _, b = s.partition("tr")
            return int(a or 0) * 1_000_000 + (int(b.ljust(3, "0")[:3]) * 1000 if b else 0)
        if s.endswith("k"):
            return int(float(s[:-1]) * 1000)
        return int(float(s))
    except ValueError:
        return 0


def vnd(n: int) -> str:
    return f"{n:,.0f}".replace(",", ".") + "đ" if n else "Liên hệ"


def gon(n: int) -> str:
    """6.000.000 → 6tr · 8.100.000 → 8,1tr · 450.000 → 450k."""
    if not n:
        return "Liên hệ"
    if n >= 1_000_000:
        return (f"{n / 1_000_000:.2f}".rstrip("0").rstrip(".").replace(".", ",")) + "tr"
    return f"{n // 1000}k"


def doc_van_ban(txt: str) -> list[dict]:
    ds = []
    for dong in (txt or "").splitlines():
        if not dong.strip() or dong.strip().startswith("#"):
            continue
        p = [x.strip() for x in dong.split("|")] + [""] * 7
        if not p[1]:
            continue
        ds.append({"nhom": p[0] or "Gói", "ten": p[1], "gia": tien(p[2]), "don_vi": p[3], "phu": p[4],
                   "quyen_loi": [x.strip() for x in p[5].split(";") if x.strip()], "noi_bat": p[6].lower() in ("x", "1", "co", "có", "✓")})
    return ds


def ra_van_ban(ds: list[dict]) -> str:
    return "\n".join(" | ".join([g.get("nhom", ""), g["ten"], str(g.get("gia") or 0), g.get("don_vi", ""), g.get("phu", ""),
                                 "; ".join(g.get("quyen_loi") or []), "x" if g.get("noi_bat") else ""]) for g in ds)


def nhom(ds: list[dict]) -> list[tuple[str, list[dict]]]:
    out: list[tuple[str, list[dict]]] = []
    for g in ds:
        for n, l in out:
            if n == g.get("nhom"):
                l.append(g)
                break
        else:
            out.append((g.get("nhom") or "Gói", [g]))
    return out


# ------------------------------------------------------------------ ảnh dọc gửi Zalo (1080 × cao tự co)
def anh(ds: list[dict], phien_ban: str, hom: date, zalo: str = "0566 068 768") -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    from core import config
    W, M = 1080, 56

    def f(w, s):
        return ImageFont.truetype(str(config.FONTS / f"BeVietnamPro-{w}.ttf"), s)

    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    def wrap(s, font, rong):
        chu, dong, out = s.split(), "", []
        for w_ in chu:
            if tmp.textlength((dong + " " + w_).strip(), font=font) > rong:
                out.append(dong)
                dong = w_
            else:
                dong = (dong + " " + w_).strip()
        return out + ([dong] if dong else [])

    # --- đo chiều cao
    F_QL = f("Regular", 26)
    blocks = []
    for ten_nhom, l in nhom(ds):
        cards = []
        for g in l:
            ql = [ln for q in (g.get("quyen_loi") or []) for ln in [("• ", x) if i == 0 else ("  ", x)
                                                                     for i, x in enumerate(wrap(q, F_QL, W - 2 * M - 80))]]
            h = 30 + 44 + 70 + (38 if g.get("phu") else 0) + 14 + 38 * len(ql) + 26 + (36 if g.get("noi_bat") else 0)
            cards.append((g, ql, h))
        blocks.append((ten_nhom, cards))
    F_CK = f("Regular", 25)
    ck = [wrap(s_, F_CK, W - 2 * M - 30) for s_ in CAM_KET]
    H = 420 + sum(70 + sum(h + 20 for *_, h in c) for _, c in blocks) + 60 + sum(38 * len(x) + 10 for x in ck) + 170
    im = Image.new("RGB", (W, H), NEN)
    dr = ImageDraw.Draw(im)

    def txt(x, y, s, font, col, al="l"):
        w = dr.textlength(s, font=font)
        dr.text((x if al == "l" else (x - w if al == "r" else x - w / 2), y), s, font=font, fill=col)

    try:
        logo = Image.open(config.ROOT / "assets" / "app" / "logo-512-bo.png").convert("RGBA").resize((110, 110))
        im.paste(logo, (W // 2 - 55, 56), logo)
    except Exception:  # noqa: BLE001
        pass
    txt(W / 2, 190, "HOÀNG ANH COACHING", f("Bold", 30), GOLD, "c")
    txt(W / 2, 236, "BẢNG GIÁ DỊCH VỤ", f("Bold", 62), NGA, "c")
    txt(W / 2, 318, f"Áp dụng từ {hom:%d/%m/%Y} · {phien_ban}", f("Regular", 24), MUTE, "c")
    dr.line((W / 2 - 60, 368, W / 2 + 60, 368), fill=GOLD, width=3)
    y = 420
    for ten_nhom, cards in blocks:
        txt(M, y, ten_nhom.upper(), f("Bold", 30), GOLD)
        w_ = dr.textlength(ten_nhom.upper(), font=f("Bold", 30))
        dr.line((M + w_ + 20, y + 20, W - M, y + 20), fill=VIEN, width=2)
        y += 70
        for g, ql, h in cards:
            nb = g.get("noi_bat")
            dr.rounded_rectangle((M, y, W - M, y + h), 26, fill="#221D14" if nb else CARD, outline=GOLD if nb else VIEN,
                                 width=3 if nb else 2)
            yy = y + 30
            if nb:
                tag = "ĐƯỢC CHỌN NHIỀU NHẤT"
                tw = dr.textlength(tag, font=f("Bold", 20))
                dr.rounded_rectangle((M + 34, yy - 2, M + 34 + tw + 28, yy + 30), 15, fill=GOLD)
                txt(M + 48, yy + 2, tag, f("Bold", 20), NEN)
                yy += 36
            txt(M + 34, yy, g["ten"], f("Bold", 34), NGA)
            yy += 44
            gia = gon(g.get("gia") or 0) if g.get("gia") else "Liên hệ"
            txt(M + 34, yy, gia, f("Bold", 60), GOLD2)
            if g.get("don_vi") and g.get("gia"):
                txt(M + 44 + dr.textlength(gia, font=f("Bold", 60)), yy + 26, g["don_vi"], f("Regular", 28), MUTE)
            yy += 70
            if g.get("phu"):
                txt(M + 34, yy, g["phu"], f("SemiBold", 26), "#7BD3A0")
                yy += 38
            yy += 14
            for dau, s in ql:
                txt(M + 40, yy, dau + s, F_QL, NGA if dau.strip() else "#D9D2C2")
                yy += 38
            y += h + 20
    y += 20
    txt(M, y, "CAM KẾT", f("Bold", 30), GOLD)
    y += 50
    for dongs in ck:
        dr.ellipse((M, y + 11, M + 12, y + 23), fill=GOLD)
        for s_ in dongs:
            txt(M + 28, y, s_, F_CK, NGA)
            y += 38
        y += 10
    dr.line((M, H - 130, W - M, H - 130), fill=GOLD, width=2)
    txt(M, H - 104, "HLV Hoàng Anh", f("Bold", 34), GOLD)
    txt(M, H - 58, f"Zalo {zalo}", f("Regular", 26), NGA)
    txt(W - M, H - 82, "Kỷ luật hôm nay — thân hình ngày mai", f("Regular", 24), MUTE, "r")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()
