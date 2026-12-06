"""v4.9 — 🚦 Đèn giao thông đầu ngày + 💰 radar gia hạn + ✨ tin Zalo theo tính cách (CHỈ HLV thấy).

phan_loai(k) → {"mau": "do"/"vang"/"xanh", "ly_do": [lý do đỏ / vàng], "khen": [điểm khen], "radar": {...} | None, "t": tổng hợp giữ lửa}
Mỗi lý do: {"id", "hlv": câu cho HLV đọc, "khach": câu nhắc khách (ngôi 2, dùng trong tin Zalo)}.
tin_zalo(k, r, pc) → tin nhắn ngắn: gọi tên, khen đúng 1 điểm, chỉnh đúng 1 điểm, giọng theo phong cách khách (Thấu hiểu / bảng hỏi 2 phút).
"""
from __future__ import annotations

from datetime import date, timedelta

from core import buoi as bt, cardio as cd, db, dong_luc as dl, store

THU_TU = {"do": 0, "vang": 1, "xanh": 2}
TEN_MAU = {"do": ("🔴", "Cần nhắn ngay"), "vang": ("🟡", "Cần chỉnh nhẹ"), "xanh": ("🟢", "Đang chạy tốt — khen để giữ lửa")}
RADAR_DO, RADAR_VANG = 14, 21          # báo trước 14 / 21 ngày khi sắp hết gói


def _ld(id_: str, hlv: str, khach: str = "") -> dict:
    return {"id": id_, "hlv": hlv, "khach": khach}


def radar(k: dict, hom: date, H: dict | None = None) -> dict | None:
    """Ước tính số ngày còn lại của gói (theo hạn gói và/hoặc số buổi còn ÷ số buổi mỗi tuần). None = chưa cần báo."""
    from core import goi
    try:
        tq = goi.tong_quan(k, H, hom)
        tt = goi.trang_thai(k, hom, H)
    except Exception:  # noqa: BLE001
        return None
    if tt["ma"] in ("ngung", "bao_luu"):
        return None
    ngay_con = []
    if tq.get("het_han"):
        ngay_con.append((tq["het_han"] - hom).days + 1)
    if tq.get("con") is not None:
        mt = max(len(store.lich_co_dinh(k)), 1) if store.lich_co_dinh(k) else 3
        ngay_con.append(round(max(tq["con"], 0) / mt * 7))
    if not ngay_con:
        return None
    n = min(ngay_con)
    if n > RADAR_VANG and tt["ma"] not in ("het_han", "het_buoi"):
        return None
    mo_ta = []
    if tq.get("con") is not None:
        mo_ta.append(f"còn {max(tq['con'], 0)} buổi")
    if tq.get("het_han"):
        mo_ta.append(f"hạn {tq['het_han']:%d/%m}")
    return {"ngay": max(n, 0), "muc": "do" if n <= RADAR_DO or tt["ma"] in ("het_han", "het_buoi") else "vang",
            "mo_ta": " · ".join(mo_ta) + (f" · ~{max(n, 0)} ngày" if n > 0 else " · đã hết"), "goi": tq}


def _can_14(ma: str, hom: date) -> tuple[float, float] | None:
    """(TB7 ngày hiện tại, TB7 ngày cách đây ~14 ngày) — None nếu chưa đủ dữ liệu."""
    from core import tien_do as td
    C = td.can_ngay(ma)
    if len(C) < 4:
        return None
    C = C[C["ngay"] <= hom]
    if C.empty:
        return None
    moi = C.iloc[-1]
    if (hom - moi["ngay"]).days > 7:
        return None
    cu = C[C["ngay"] <= moi["ngay"] - timedelta(days=14)]
    if cu.empty:
        return None
    return float(moi["tb7"]), float(cu.iloc[-1]["tb7"])


def phan_loai(k: dict, hom: date | None = None, H: dict | None = None) -> dict:
    from core import ga_atlas, giao_an as gs, muc_tieu as mt, wow
    hom = hom or db.now_vn().date()
    ma = k["ma"]
    t = dl.tong_hop(k, hom)
    do, vang, khen = [], [], []
    goi_full, toi_ = store.xung(k)
    goi_ = goi_full.split()[0] if " " in goi_full else goi_full          # "chị Lan" → "chị" (tên chỉ gọi ở câu mở đầu)
    try:
        from core import auth
        tk = auth.account_of(ma)
        online = bool(tk) and not tk.get("xoa") and not tk.get("khoa")
    except Exception:  # noqa: BLE001
        online = True
    bao = "vào app check-in 30 giây" if online else f"nhắn {toi_} cân sáng + ăn ngủ mấy hôm nay thế nào"
    # ---- báo cáo / check-in
    lan_cuoi = max((x["ngay"] for x in t["ngay"] if x["tl"] > 0), default=None)
    bd = store._d(k.get("ngay_bat_dau"))
    vang_mat = (hom - lan_cuoi).days if lan_cuoi else ((hom - bd).days if bd and bd < hom else None)
    if vang_mat is not None and vang_mat >= 3:
        do.append(_ld("vang_mat", f"{vang_mat} ngày chưa báo cáo gì (cân / tập / check-in)" if lan_cuoi else "Chưa báo cáo lần nào",
                      f"mấy hôm nay {goi_} chưa báo cáo — {bao} giúp {toi_} nhé"))
    ck = dl.checkins(ma)
    nl = [(d_, v.get("nang_luong")) for d_, v in sorted(ck.items()) if hom - timedelta(days=4) <= d_ <= hom]
    try:
        thap = [d_ for d_, v in nl if v not in (None, "") and float(v) <= 2]
    except (TypeError, ValueError):
        thap = []
    if len(thap) >= 2:
        do.append(_ld("nang_luong", f"Năng lượng thấp ({len(thap)} lần check-in ≤ 2/5 trong 5 ngày) — hỏi ngủ, ăn, stress",
                      f"{toi_} thấy mấy hôm nay {goi_} hơi mệt — ngủ đủ 7 tiếng và ăn đủ bữa giúp mình nha, cần thì mình giảm tải buổi tới"))
    # ---- cân nặng 14 ngày
    lo = mt.loai(k)
    c14 = _can_14(ma, hom)
    if c14:
        moi, cu = c14
        if lo in ("giam_mo", "recomp") and moi > cu - 0.2:
            do.append(_ld("can_dung", f"Cân TB 7 ngày {'tăng' if moi > cu + 0.2 else 'đứng'} 14 ngày ({cu:.1f} → {moi:.1f} kg) — xem lại ăn / cardio"
                          .replace(".", ","), f"2 tuần nay cân {goi_} đang chững — tuần này mình siết lại bữa tối và đủ bước chân nhé"))
        elif lo == "tang_co" and moi < cu + 0.1:
            vang.append(_ld("can_dung", f"Tăng cơ nhưng cân TB 7 ngày không lên 14 ngày ({cu:.1f} → {moi:.1f} kg) — tăng ~150 kcal"
                            .replace(".", ","), f"cân {goi_} chưa lên — mình thêm 1 bữa phụ mỗi ngày nhé"))
        elif lo in ("giam_mo", "recomp") and cu - moi >= 0.5:
            khen.append(_ld("can_giam", f"Cân TB 7 ngày giảm {cu - moi:.1f} kg trong 14 ngày".replace(".", ","),
                            f"2 tuần qua {goi_} giảm {cu - moi:.1f} kg cân trung bình".replace(".", ",")))
    # ---- giáo án / target cardio
    co_ga = bool(ga_atlas.current(ma)) or bool(gs.plans(ma))
    if not co_ga:
        do.append(_ld("chua_ga", "Chưa có giáo án — khách tự tập sẽ dễ lan man"))
    c = cd.cai_dat(ma)
    if not c.get("_co"):
        vang.append(_ld("chua_cardio", "Chưa đặt target cardio riêng (đang dùng mặc định)"))
    # ---- điểm tuần / cardio tuần
    if t["diem_tuan"] < 70 and hom.weekday() >= 2:
        vang.append(_ld("diem_tuan", f"Điểm giữ lửa tuần {t['diem_tuan']}/100",
                        f"tuần này mới được {t['diem_tuan']} điểm giữ lửa — còn mấy ngày mình gỡ lại nha"))
    try:
        tw = cd.tuan(c, cd.ngay_tap(c, k), cd.logs(ma), hom)
        if hom.weekday() >= 3 and tw["W"] and tw["pct"] < 70 * (hom.weekday() + 1) / 7:
            vang.append(_ld("cardio_tuan", f"Cardio tuần mới {tw['da']}/{tw['W']} phút ({tw['pct']}%)",
                            f"cardio tuần này còn thiếu {tw['con']} phút — mình chia đều mấy ngày còn lại nhé"))
    except Exception:  # noqa: BLE001
        pass
    # ---- gói (v5.0: trạng thái khoá mềm theo 3 trường hạn gói)
    from core import goi as _g
    ps = _g.get_package_status(k, hom)
    if ps["status"] in ("expired", "grace", "paused", "expiring_soon"):
        ten_ = _g.nhan_goi(ps)[0]
        (vang if ps["status"] in ("expiring_soon", "paused") else do).append(
            _ld("khoa_mem", f"Hạn gói: {ten_}" + (" — khách đang bị khoá mềm" if ps["status"] == "expired" else ""),
                f"gói đồng hành sắp hết — nhắn {toi_} để gia hạn, giữ nhịp tiến bộ nhé" if ps["status"] == "expiring_soon" else ""))
    rd = radar(k, hom, H)
    if rd:
        (do if rd["muc"] == "do" else vang).append(_ld("gia_han", f"Sắp hết gói: {rd['mo_ta']} — gửi báo cáo hành trình + đề xuất giai đoạn tiếp"))
    # ---- điểm khen
    try:
        ss = bt.sessions(ma)
        pr = []
        for s in ss:
            if s["ngay"] and s["ngay"] >= hom - timedelta(days=7):
                pr += wow.ky_luc_moi(s["bai"], [x for x in ss if x["ngay"] < s["ngay"]])
        if pr:
            p = max(pr, key=lambda x: x.get("tang") or 0)
            khen.insert(0, _ld("pr", f"Phá kỷ lục {p['bai']} {p['kg']:g} kg × {p['lan']} (7 ngày qua)".replace(".", ","),
                               f"{goi_} vừa phá kỷ lục {p['bai']} {p['kg']:g} kg × {p['lan']}".replace(".", ",")))
    except Exception:  # noqa: BLE001
        pass
    if t["chuoi"] >= 7:
        khen.append(_ld("chuoi", f"Giữ lửa {t['chuoi']} ngày liền", f"{goi_} giữ lửa {t['chuoi']} ngày liền rồi đó"))
    if t["diem_tuan"] >= 90:
        khen.append(_ld("diem_cao", f"Điểm giữ lửa tuần {t['diem_tuan']}/100", f"tuần này {goi_} làm đủ gần hết nhiệm vụ"))
    for h in reversed(t.get("huy_hieu") or []):
        if h["co"] and h["ten"].startswith("−"):
            khen.append(_ld("moc_kg", f"Đã đạt mốc {h['ten']} cân", f"{goi_} đã chạm mốc {h['ten']}"))
            break
    mau = "do" if do else "vang" if vang else "xanh"
    return {"k": k, "mau": mau, "ly_do": do + vang, "khen": khen, "radar": rd, "t": t, "lan_cuoi": lan_cuoi, "online": online}


def tat_ca(DS: list[dict], hom: date | None = None) -> list[dict]:
    hom = hom or db.now_vn().date()
    H = store.hens()
    out = []
    for k in DS:
        try:
            out.append(phan_loai(k, hom, H))
        except Exception as e:  # noqa: BLE001 — 1 khách lỗi dữ liệu không làm hỏng cả bảng
            out.append({"k": k, "mau": "vang", "ly_do": [_ld("loi", f"Không đọc được dữ liệu ({type(e).__name__})")], "khen": [],
                        "radar": None, "t": None, "lan_cuoi": None})
    out.sort(key=lambda r: (THU_TU[r["mau"]], -len(r["ly_do"]), (r["t"] or {}).get("diem_tuan", 0)))
    return out


# ------------------------------------------------------------------ ✨ tin Zalo theo tính cách
MO = {
    "ket_qua": "{G} ơi, {t} cập nhật nhanh tuần này nhé 👇",
    "nhiet_tinh": "{G} ơiii 🎉 {t} vừa xem số liệu của {g} nè!",
    "on_dinh": "{G} ơi, tuần này {g} thấy trong người thế nào? {T} vừa xem qua số liệu của {g} nè 🌿",
    "phan_tich": "{G} ơi, {t} gửi {g} nhận xét tuần dựa trên số liệu nhé 📊",
}
KHEN_TPL = {
    "ket_qua": "✅ Điểm tốt: {x}. Đúng hướng!",
    "nhiet_tinh": "🔥 Quá đỉnh luôn: {x}! {T} khoe với cả team đó nha 😆",
    "on_dinh": "💛 {T} rất vui vì {x} — {g} đang làm tốt hơn {g} nghĩ đó.",
    "phan_tich": "📈 Điểm tích cực: {x} — đây là dấu hiệu chương trình đang hiệu quả.",
}
CHINH_TPL = {
    "ket_qua": "🎯 Việc cần làm: {x}. Làm được là tuần sau thấy số khác liền.",
    "nhiet_tinh": "💪 Thử thách nhỏ tuần này: {x} — xong {t} thưởng 1 buổi tập bài mới vui hơn nha!",
    "on_dinh": "🌱 Tuần này mình chỉ cần thêm 1 việc nhỏ thôi: {x}. Không cần vội, đều là được.",
    "phan_tich": "🔧 Điều chỉnh: {x}. Lý do: đây là biến số ảnh hưởng nhiều nhất tới kết quả lúc này.",
}
KET = {
    "ket_qua": "Giữ nhịp nhé! 💪",
    "nhiet_tinh": "Tuần mới quẩy tiếp nha 🚀",
    "on_dinh": "Có gì mệt hay vướng cứ nhắn {t} nhé, mình điều chỉnh cùng nhau.",
    "phan_tich": "{G} cần {t} giải thích thêm phần nào cứ hỏi nhé.",
}


def tin_zalo(k: dict, r: dict, pc: str | None) -> str:
    """Gọi tên · khen đúng 1 điểm · chỉnh đúng 1 điểm · giọng theo phong cách (mặc định: nhẹ nhàng, ổn định)."""
    pc = pc if pc in MO else "on_dinh"
    g, t = store.xung(k)
    n = g.split()[0] if " " in g else g
    f = {"g": n, "G": g[:1].upper() + g[1:], "t": t, "T": t[:1].upper() + t[1:]}
    dong = [MO[pc].format(**f)]
    kh = next((x for x in r.get("khen") or [] if x.get("khach")), None)
    if kh:
        dong.append(KHEN_TPL[pc].format(x=kh["khach"], **f))
    ch = next((x for x in r.get("ly_do") or [] if x.get("khach")), None)
    if ch:
        dong.append(CHINH_TPL[pc].format(x=ch["khach"], **f))
    elif not kh:
        dong.append(CHINH_TPL[pc].format(x="giữ đủ cân sáng, check-in và bước chân mỗi ngày", **f))
    dong.append(KET[pc].format(**f))
    return "\n".join(dong)
