"""v4.9 — 📄 Ảnh "Báo cáo hành trình" khổ điện thoại (1080×1920, đen–vàng): gửi khách trước khi hết gói để chốt gia hạn.

lay_du_lieu(k) gom: cân / % mỡ / vòng eo đầu khoá → hiện tại, số buổi + tổng tạ, sức mạnh tăng, chuỗi giữ lửa, tỉ lệ tuân thủ;
ve(d) vẽ PNG (tách riêng để test)."""
from __future__ import annotations

import io
import math
from datetime import date

GOLD, GOLD2, INK, MUTE, CARD, LINE, GREEN = "#C8A24A", "#F6D77E", "#F3ECDC", "#A8A091", "#1C1914", "#3A3326", "#7BD3A0"

TIEP_THEO = {
    "giam_mo": ["Giữ cân mới ổn định 2 tuần trước khi giảm tiếp", "Tăng tạ các bài chính để giữ cơ, săn chắc hơn",
                "Mục tiêu 12 tuần tới: thêm −3 đến −4 kg / −4 cm eo"],
    "recomp": ["Tăng dần mức tạ các bài chính mỗi tuần", "Giữ đạm cao, ngủ đủ để vừa giảm mỡ vừa lên cơ",
               "Mục tiêu 12 tuần tới: −2 % mỡ, eo gọn thêm 3 cm"],
    "tang_co": ["Chuyển sang giai đoạn tăng sức mạnh (5–8 lần / hiệp)", "Thêm ~150 kcal mỗi ngày, ưu tiên bữa sau tập",
                "Mục tiêu 12 tuần tới: +1,5–2 kg cơ, phá kỷ lục bài chính"],
    "giu": ["Giữ nhịp 3 buổi / tuần, đổi bài mới để không nhàm", "Thêm bài thăng bằng / linh hoạt cho sức khoẻ lâu dài",
            "Mục tiêu 12 tuần tới: sức bền và sức mạnh tốt hơn"],
}


def _so(x) -> float | None:
    try:
        v = float(x)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def _dau_cuoi(df, cot: str) -> tuple[float, float] | None:
    if df is None or df.empty or cot not in df:
        return None
    s = [(r["ngay"], _so(r[cot])) for _, r in df.iterrows() if _so(r[cot]) is not None]
    if len(s) < 2:
        return None
    return s[0][1], s[-1][1]


def _dem_pr(ss: list[dict], wow) -> int:
    n = 0
    for i, s in enumerate(ss):
        try:
            n += len(wow.ky_luc_moi(s["bai"], ss[:i]))
        except Exception:  # noqa: BLE001
            pass
    return n


def lay_du_lieu(k: dict, loi_hlv: str = "", hom: date | None = None) -> dict:
    from core import buoi as bt, config, db, dong_luc as dl, goi, store, tien_do as td, wow
    from core import muc_tieu as mt
    hom = hom or db.now_vn().date()
    ma = k["ma"]
    SD = td.so_do(ma)
    CAN = td.can_ngay(ma)
    can = None
    if len(CAN) >= 2:
        can = (float(CAN["kg"].iloc[0]), float(CAN["tb7"].iloc[-1]))
    else:
        can = _dau_cuoi(SD, "can_nang")
    ss = bt.sessions(ma)
    t = dl.tong_hop(k, hom)
    ngay_tl = [x["tl"] for x in t["ngay"]]
    tq = goi.tong_quan(k, None, hom)
    bd = store._d(k.get("ngay_bat_dau")) or (ss[0]["ngay"] if ss else None) or (CAN["ngay"].iloc[0] if len(CAN) else hom)
    lo = mt.loai(k)
    return {
        "ten": k.get("ho_ten") or "", "ngay": hom, "phien_ban": config.VERSION, "bat_dau": bd,
        "so_tuan": max(1, round((hom - bd).days / 7)) if bd else None,
        "can": can, "pbf": _dau_cuoi(SD, "pbf"), "eo": _dau_cuoi(SD, "v_eo"), "smm": _dau_cuoi(SD, "smm"),
        "buoi": tq.get("tong_da") or len(ss), "tan": sum(bt.tonnage(s["bai"]) for s in ss),
        "suc_manh": wow.tien_bo_suc_manh(ma, 3), "chuoi": t["dai_nhat"], "so_pr": _dem_pr(ss, wow),
        "tuan_thu": round(sum(ngay_tl) / len(ngay_tl) * 100) if ngay_tl else None,
        "tiep": TIEP_THEO.get({"suc_khoe": "giu", "suc_manh": "tang_co"}.get(lo, lo), TIEP_THEO["giu"]),
        "loi_hlv": loi_hlv.strip(), "giam": lo in ("giam_mo", "recomp"),
    }


def ve(d: dict) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    from core import config
    W, H, M = 1080, 1920, 60
    im = Image.new("RGB", (W, H), "#100E0B")
    dr = ImageDraw.Draw(im)
    for r in range(1300, 0, -8):
        a = int(40 * (1 - r / 1300))
        dr.ellipse((W / 2 - r, -r * 0.55, W / 2 + r, r * 0.7), fill=(16 + a, 14 + a, 11 + int(a * .55)))

    def f(w, s):
        return ImageFont.truetype(str(config.FONTS / f"BeVietnamPro-{w}.ttf"), s)

    def txt(x, y, s, font, col, al="l"):
        w = dr.textlength(s, font=font)
        dr.text((x if al == "l" else (x - w if al == "r" else x - w / 2), y), s, font=font, fill=col)

    def cat(s, font, rong):
        while s and dr.textlength(s, font=font) > rong:
            s = s[:-2].rstrip() + "…"
        return s

    def tieu_de(y, s):
        txt(M, y, s, f("Bold", 30), GOLD)
        w = dr.textlength(s, font=f("Bold", 30))
        dr.line((M + w + 20, y + 20, W - M, y + 20), fill=LINE, width=2)

    def so(x, dv=""):
        return (f"{x:g}" if abs(x - round(x)) > 1e-9 else f"{x:.0f}").replace(".", ",") + dv

    try:
        logo = Image.open(config.ROOT / "assets" / "app" / "logo-512-bo.png").convert("RGBA").resize((96, 96))
        im.paste(logo, (M, 58), logo)
    except Exception:  # noqa: BLE001
        pass
    txt(M + 120, 64, "HOÀNG ANH COACHING", f("Bold", 28), GOLD)
    txt(M + 120, 104, "HÀNH TRÌNH CỦA BẠN", f("Bold", 46), GOLD2)
    txt(W - M, 70, f"{d['phien_ban']} · {d['ngay']:%d/%m/%Y}", f("Regular", 24), MUTE, "r")
    txt(M, 196, cat(d["ten"], f("Bold", 58), W - 2 * M), f("Bold", 58), INK)
    sub = (f"Từ {d['bat_dau']:%d/%m/%Y} · {d['so_tuan']} tuần đồng hành" if d.get("bat_dau") else "Hành trình cùng HLV Hoàng Anh")
    txt(M, 278, sub, f("Regular", 30), MUTE)

    # ---- thay đổi cơ thể: tối đa 3 ô (cân, % mỡ / cơ, eo)
    y = 340
    tieu_de(y, "CƠ THỂ THAY ĐỔI")
    y += 58
    o = []
    for key, ten, dv, tot_giam in (("can", "Cân nặng", " kg", d.get("giam", True)), ("pbf", "% mỡ", " %", True),
                                   ("eo", "Vòng eo", " cm", True), ("smm", "Cơ xương", " kg", False)):
        v = d.get(key)
        if v and len(o) < 3:
            o.append((ten, v, dv, tot_giam))
    if not o:
        o = [("Cân nặng", None, " kg", True)]
    bw = (W - 2 * M - 24 * (len(o) - 1)) / len(o)
    for j, (ten, v, dv, tot_giam) in enumerate(o):
        x0 = M + j * (bw + 24)
        dr.rounded_rectangle((x0, y, x0 + bw, y + 230), 26, fill=CARD, outline=LINE, width=2)
        txt(x0 + bw / 2, y + 22, ten.upper(), f("Bold", 24), MUTE, "c")
        if v:
            dau, cuoi = v
            dt = cuoi - dau
            tot = (dt < 0) == tot_giam and abs(dt) > 1e-9
            txt(x0 + bw / 2, y + 62, ("−" if dt < 0 else "+") + so(round(abs(dt), 1), dv), f("Bold", 62 if len(o) < 3 else 54),
                GREEN if tot else INK, "c")
            txt(x0 + bw / 2, y + 160, f"{so(round(dau, 1))}  ›  {so(round(cuoi, 1))}{dv}", f("Regular", 26), MUTE, "c")
        else:
            txt(x0 + bw / 2, y + 80, "Chưa đo", f("SemiBold", 38), MUTE, "c")

    # ---- con số tập luyện
    y += 290
    tieu_de(y, "BẠN ĐÃ LÀM ĐƯỢC")
    y += 58
    tan = d.get("tan") or 0
    # chỉ khoe con số đẹp: chuỗi < 5 ngày / tuân thủ < 60 % không đưa lên ảnh gửi khách
    ung = [(str(d.get("buoi") or 0), "buổi tập"),
           ((so(round(tan / 1000, 1)) if tan >= 1000 else so(round(tan))), "tấn tạ đã nâng" if tan >= 1000 else "kg tạ đã nâng")]
    if d.get("so_pr"):
        ung.append((str(d["so_pr"]), "lần phá kỷ lục"))
    if (d.get("chuoi") or 0) >= 5:
        ung.append((str(d["chuoi"]), "ngày giữ lửa liền"))
    if d.get("tuan_thu") is not None and d["tuan_thu"] >= 60:
        ung.append((f"{d['tuan_thu']}%", "nhiệm vụ hoàn thành"))
    if d.get("so_tuan"):
        ung.append((str(d["so_tuan"]), "tuần đồng hành"))
    o2 = ung[:4]
    bw = (W - 2 * M - 24) / 2
    for j, (v, nhan) in enumerate(o2):
        x0 = M + (j % 2) * (bw + 24)
        y0 = y + (j // 2) * 170
        if len(o2) % 2 and j == len(o2) - 1:
            x0, bw_ = M, W - 2 * M
        else:
            bw_ = bw
        dr.rounded_rectangle((x0, y0, x0 + bw_, y0 + 150), 26, fill=CARD, outline=LINE, width=2)
        txt(x0 + 34, y0 + 18, v, f("Bold", 64), GOLD2 if j == 1 else INK)
        txt(x0 + 34, y0 + 100, nhan, f("Regular", 26), MUTE)
    y += 170 * ((len(o2) + 1) // 2) + 10

    # ---- sức mạnh
    sm = d.get("suc_manh") or []
    if sm:
        tieu_de(y, "SỨC MẠNH TĂNG")
        y += 58
        for x in sm[:3]:
            txt(M, y, cat(x["bai"], f("SemiBold", 30), 620), f("SemiBold", 30), INK)
            txt(W - M, y, f"+{x['pct']}%", f("Bold", 34), GREEN, "r")
            y += 50
        y += 20

    # ---- giai đoạn tiếp theo
    tieu_de(y, "GIAI ĐOẠN TIẾP THEO")
    y += 58
    for j, s in enumerate(d.get("tiep") or []):
        txt(M, y, f"{j + 1}", f("Bold", 30), GOLD)
        txt(M + 40, y, cat(s, f("Regular", 28), W - 2 * M - 40), f("Regular", 28), INK)
        y += 46
    if d.get("loi_hlv"):
        y += 16
        font = f("Regular", 28)
        chu, dong = d["loi_hlv"].split(), ""
        lines = []
        for w_ in chu:
            if dr.textlength((dong + " " + w_).strip(), font=font) > W - 2 * M - 60:
                lines.append(dong)
                dong = w_
            else:
                dong = (dong + " " + w_).strip()
        lines.append(dong)
        lines = lines[:4]
        hh = 40 + 42 * len(lines)
        dr.rounded_rectangle((M, y, W - M, y + hh), 22, fill="#2A2318", outline="#6B5524", width=2)
        for i, s in enumerate(lines):
            txt(M + 30, y + 20 + 42 * i, s, font, INK)
        y += hh

    dr.line((M, H - 96, W - M, H - 96), fill=GOLD, width=2)
    txt(M, H - 72, "HLV Hoàng Anh", f("Bold", 32), GOLD)
    txt(W - M, H - 68, "Kỷ luật hôm nay — thân hình ngày mai", f("Regular", 26), MUTE, "r")
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def anh(k: dict, loi_hlv: str = "") -> bytes:
    return ve(lay_du_lieu(k, loi_hlv))
