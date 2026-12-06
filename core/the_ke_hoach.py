"""v4.8 — Ảnh "Kế hoạch cá nhân" khổ điện thoại (1080×1920, đen–vàng) để HLV gửi Zalo cho khách chưa dùng web.

lay_du_lieu(k) gom số liệu sẵn có trong app (thực đơn, cardio, lịch, TPBS, mục tiêu) → dict;
ve(d) vẽ ảnh PNG từ dict đó (tách riêng để test không cần dữ liệu thật)."""
from __future__ import annotations

import io
from datetime import date

THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
GOLD, GOLD2, INK, MUTE, CARD, LINE = "#C8A24A", "#F6D77E", "#F3ECDC", "#A8A091", "#1C1914", "#3A3326"
GREEN = "#7BD3A0"

NGUYEN_TAC = {
    "giam_mo": ["Đủ đạm mỗi bữa — no lâu, giữ cơ khi giảm mỡ",
                "Cân buổi sáng sau vệ sinh; xem xu hướng tuần, đừng lo từng ngày",
                "Ngủ 7–8 tiếng — ngủ thiếu dễ thèm ăn, khó giảm mỡ"],
    "recomp": ["Đủ đạm mỗi bữa — điều kiện để vừa giảm mỡ vừa lên cơ",
               "Mỗi buổi cố tăng 1 lần hoặc chút tạ so với buổi trước",
               "Ngủ 7–8 tiếng — cơ phục hồi và phát triển khi ngủ"],
    "tang_co": ["Ăn đủ calo cả ngày nghỉ — thiếu ăn thì không lên cơ",
                "Mỗi buổi cố tăng 1 lần hoặc chút tạ so với buổi trước",
                "Ngủ 7–8 tiếng — cơ phục hồi và phát triển khi ngủ"],
    "giu": ["Giữ đều lịch tập — đều đặn quan trọng hơn cường độ",
            "Đủ đạm, nhiều rau; ăn ngoài vẫn chọn được món phù hợp",
            "Ngủ 7–8 tiếng, uống đủ nước mỗi ngày"],
}


def _so(x: float | int) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _gon_lieu(s: str) -> str:
    s = str(s or "").split(" — ")[0].split("; ")[0].strip()
    return s


def lay_du_lieu(k: dict, hom: date | None = None) -> dict | None:
    """None khi khách chưa có chiều cao / cân nặng (chưa tính được thực đơn)."""
    from core import cardio as cd
    from core import db, store
    from core import dinh_duong as dd
    from core import lich_tap
    from core import config
    from views import common as C
    hom = hom or db.now_vn().date()
    hs = C.ho_so_dd(k)
    if not hs.get("cao") or not hs.get("kg"):
        return None
    h = dd.HoSo.tu_dict(hs)
    kq = dd.tinh(h)
    c = cd.cai_dat(k["ma"])
    tap = cd.ngay_tap(c, k, hs) if c.get("_co") else dd.ngay_tap_tuan(h)
    tg = cd.target_goc(c, tap)
    gio = {int(x["thu"]): str(x.get("gio") or "") for x in store.lich_co_dinh(k)}
    buoi = [x.split(" · ")[0] for x in lich_tap.chu_ky(k)]
    tuan, i = [], 0
    for t in range(7):
        g = tg[t]
        if g["loai"] == "tap":
            nhan = f"Buổi {buoi[i % len(buoi)]}" if buoi else "Tập tạ"
            i += 1
            tuan.append({"thu": THU[t], "loai": "tap", "nhan": nhan, "phu": gio.get(t, ""), "cardio": g["phut"]})
        elif g["loai"] == "nghi":
            tuan.append({"thu": THU[t], "loai": "nghi", "nhan": "Cardio", "phu": f"{g['phut']} phút", "cardio": g["phut"]})
        else:
            tuan.append({"thu": THU[t], "loai": "off", "nhan": "Nghỉ", "phu": "hồi phục", "cardio": 0})

    def _cd(loai: str) -> str:
        x = c[loai]
        may = cd.MAY.get(x.get("may"), "")
        chi = f" · dốc {x['doc']:g} · {x['toc_do']:g} km/h".replace(".", ",") if x.get("may") in cd.CO_DOC else ""
        return f"{x['phut']} phút{chi}", may
    can_dich = None
    for kk in ("muc_tieu_can", "can_muc_tieu"):
        try:
            can_dich = float(k.get(kk)) if k.get(kk) not in (None, "") else can_dich
        except (TypeError, ValueError):
            pass
    tuan_dich = dd.tuan_toi_dich(h, kq, can_dich) if can_dich else None
    bs = []
    try:
        bs = [{"ten": x["ten"], "lieu": _gon_lieu(x.get("lieu", ""))} for x in dd.bo_sung(h, hs.get("bo_sung"), hs)][:4]
    except Exception:  # noqa: BLE001
        pass
    buoc = cd.buoc_muc_tieu(c, h.muc_tieu)
    return {
        "ten": k.get("ho_ten") or "", "ngay": hom, "phien_ban": config.VERSION,
        "muc_tieu": dd.MUC_TIEU.get(h.muc_tieu, ""), "muc_tieu_loai": h.muc_tieu,
        "muc_tieu_text": str(k.get("muc_tieu") or "").strip(),
        "can": float(h.kg), "can_dich": can_dich, "tuan": tuan_dich, "pbf": h.pbf or None,
        "tap": {**kq["tap"], "nuoc": kq["nuoc_tap"], "cardio": _cd("tap"), "buoc": buoc},
        "nghi": {**kq["nghi"], "nuoc": kq["nuoc_nghi"], "cardio": _cd("nghi"), "buoc": buoc},
        "lich": tuan, "bo_sung": bs,
        "nguyen_tac": NGUYEN_TAC.get(h.muc_tieu, NGUYEN_TAC["giu"]),
    }


def ve(d: dict) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    from core import config
    W, H = 1080, 1920
    M = 60
    CH = 572
    im = Image.new("RGB", (W, H), "#100E0B")
    dr = ImageDraw.Draw(im)
    for r in range(1300, 0, -8):
        a = int(40 * (1 - r / 1300))
        dr.ellipse((W / 2 - r, -r * 0.55, W / 2 + r, r * 0.7), fill=(16 + a, 14 + a, 11 + int(a * .55)))

    def f(w, s):
        return ImageFont.truetype(str(config.FONTS / f"BeVietnamPro-{w}.ttf"), s)

    def txt(x, y, s, font, col, al="l"):
        w = dr.textlength(s, font=font)
        xx = x if al == "l" else (x - w if al == "r" else x - w / 2)
        dr.text((xx, y), s, font=font, fill=col)

    def cat(s, font, rong):
        while s and dr.textlength(s, font=font) > rong:
            s = s[:-2].rstrip() + "…" if not s.endswith("…") else s[:-2].rstrip() + "…"
        return s

    def hop(x0, y0, x1, y1, fill=CARD, vien=LINE, r=26, w=2):
        dr.rounded_rectangle((x0, y0, x1, y1), r, fill=fill, outline=vien, width=w)

    def tieu_de(y, s):
        txt(M, y, s, f("Bold", 30), GOLD)
        w = dr.textlength(s, font=f("Bold", 30))
        dr.line((M + w + 20, y + 20, W - M, y + 20), fill=LINE, width=2)

    # ---- đầu trang
    try:
        logo = Image.open(config.ROOT / "assets" / "app" / "icon-512.png").convert("RGBA").resize((96, 96))
        im.paste(logo, (M, 58), logo)
    except Exception:  # noqa: BLE001
        pass
    txt(M + 120, 64, "HOÀNG ANH COACHING", f("Bold", 28), GOLD)
    txt(M + 120, 104, "KẾ HOẠCH CÁ NHÂN", f("Bold", 46), GOLD2)
    txt(W - M, 70, f"{d['phien_ban']} · {d['ngay']:%d/%m/%Y}", f("Regular", 24), MUTE, "r")
    txt(M, 196, cat(d["ten"], f("Bold", 58), W - 2 * M), f("Bold", 58), INK)
    mt = d["muc_tieu"] + (f" · {d['muc_tieu_text']}" if d.get("muc_tieu_text") and d["muc_tieu_text"].lower() != d["muc_tieu"].lower() else "")
    txt(M, 278, cat(mt, f("Regular", 30), W - 2 * M), f("Regular", 30), MUTE)

    # ---- mục tiêu: hiện tại → đích → thời gian
    y = 326
    bw = (W - 2 * M - 2 * 24) / 3
    o = [(f"{d['can']:g}".replace(".", ","), "kg hiện tại", INK),
         ((f"{d['can_dich']:g}".replace(".", ",") if d.get("can_dich") else "—"), "kg mục tiêu", GOLD2),
         ((f"~{d['tuan']:.0f}" if d.get("tuan") else "—"), "tuần dự kiến", GREEN)]
    for j, (so, nhan, col) in enumerate(o):
        x0 = M + j * (bw + 24)
        hop(x0, y, x0 + bw, y + 136)
        txt(x0 + bw / 2, y + 16, so, f("Bold", 58), col, "c")
        txt(x0 + bw / 2, y + 90, nhan, f("Regular", 26), MUTE, "c")
    for j in range(2):
        xa = M + (j + 1) * (bw + 24) - 12
        txt(xa, y + 44, "›", f("Bold", 44), GOLD, "c")

    # ---- ngày tập / ngày nghỉ
    y = 490
    tieu_de(y, "MỖI NGÀY CỦA BẠN")
    y += 56
    cw = (W - 2 * M - 24) / 2
    for j, (key, ten, nen, vien) in enumerate((("tap", "NGÀY TẬP", "#2A2318", "#6B5524"), ("nghi", "NGÀY NGHỈ", CARD, LINE))):
        v = d[key]
        x0 = M + j * (cw + 24)
        hop(x0, y, x0 + cw, y + CH, nen, vien)
        cx = x0 + 34
        txt(cx, y + 28, ten, f("Bold", 28), GOLD)
        txt(cx, y + 70, _so(v["kcal"]), f("Bold", 76), INK)
        txt(cx + dr.textlength(_so(v["kcal"]), font=f("Bold", 76)) + 12, y + 112, "kcal", f("Regular", 28), MUTE)
        yy = y + 180
        for nhan, g, col in (("Đạm", v["p"], "#E8B86A"), ("Tinh bột", v["c"], "#9CC3E6"), ("Chất béo", v["f"], "#D9A3C7")):
            dr.ellipse((cx, yy + 12, cx + 14, yy + 26), fill=col)
            txt(cx + 28, yy, nhan, f("Regular", 30), MUTE)
            txt(x0 + cw - 34, yy, f"{g} g", f("SemiBold", 30), INK, "r")
            yy += 46
        dr.line((cx, yy + 10, x0 + cw - 34, yy + 10), fill=LINE, width=2)
        yy += 30
        cd_txt, may = v["cardio"]
        txt(cx, yy, "Cardio", f("Regular", 26), MUTE)
        txt(cx, yy + 34, cat(cd_txt, f("SemiBold", 30), cw - 68), f("SemiBold", 30), INK)
        txt(cx, yy + 74, cat(may, f("Regular", 24), cw - 68), f("Regular", 24), MUTE)
        yy += 116
        txt(cx, yy, "Bước chân", f("Regular", 26), MUTE)
        txt(x0 + cw - 34, yy, _so(v["buoc"]), f("SemiBold", 30), INK, "r")
        txt(cx, yy + 46, "Nước", f("Regular", 26), MUTE)
        txt(x0 + cw - 34, yy + 46, f"{v['nuoc']:g} L".replace(".", ","), f("SemiBold", 30), INK, "r")

    # ---- lịch tuần
    y += CH + 28
    tieu_de(y, "LỊCH TUẦN")
    y += 60
    pw = (W - 2 * M - 6 * 12) / 7
    for j, n in enumerate(d["lich"]):
        x0 = M + j * (pw + 12)
        tap = n["loai"] == "tap"
        hop(x0, y, x0 + pw, y + 156, "#C8A24A" if tap else CARD, "#C8A24A" if tap else LINE, 20)
        c1, c2 = ("#1A1408", "#3B2E10") if tap else (INK if n["loai"] == "nghi" else MUTE, MUTE)
        txt(x0 + pw / 2, y + 14, n["thu"], f("Bold", 30), c1, "c")
        nh = n["nhan"].replace("Buổi ", "")
        txt(x0 + pw / 2, y + 62, cat(nh, f("Bold", 28 if tap else 24), pw - 10), f("Bold", 28 if tap else 24), c1, "c")
        txt(x0 + pw / 2, y + 108, cat(n["phu"], f("Regular", 22), pw - 8), f("Regular", 22), c2, "c")
    txt(M, y + 168, "Ô vàng = buổi tập tạ với HLV (kèm cardio ngắn sau tạ)", f("Regular", 24), MUTE)

    # ---- bổ sung + nguyên tắc
    y += 220
    if d.get("bo_sung"):
        tieu_de(y, "THỰC PHẨM BỔ SUNG")
        y += 58
        for b in d["bo_sung"][:3]:
            txt(M, y, "•", f("Bold", 30), GOLD)
            ten = b["ten"].split(" (")[0]
            txt(M + 30, y, ten, f("SemiBold", 28), INK)
            w = dr.textlength(ten, font=f("SemiBold", 28))
            txt(M + 30 + w + 14, y + 2, cat(b["lieu"], f("Regular", 25), W - 2 * M - 44 - w), f("Regular", 25), MUTE)
            y += 44
        y += 14
    tieu_de(y, "3 NGUYÊN TẮC")
    y += 58
    for j, s in enumerate(d["nguyen_tac"][:3]):
        txt(M, y, f"{j + 1}", f("Bold", 30), GOLD)
        txt(M + 40, y, cat(s, f("Regular", 28), W - 2 * M - 40), f("Regular", 28), INK)
        y += 44

    # ---- chân trang
    dr.line((M, H - 96, W - M, H - 96), fill=GOLD, width=2)
    txt(M, H - 72, "HLV Hoàng Anh", f("Bold", 32), GOLD)
    txt(W - M, H - 68, "Kỷ luật hôm nay — thân hình ngày mai", f("Regular", 26), MUTE, "r")
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def anh(k: dict) -> bytes | None:
    d = lay_du_lieu(k)
    return ve(d) if d else None
