"""v4.7: đầu trang Tổng quan đổi theo giờ trong ngày — việc cần làm NGAY LÚC NÀY.
Sáng 5–10h: cân sáng · bữa sáng · giữ lửa | Trưa–chiều 10–17h: bữa trưa / trước tập · nước · bước chân
Tối 17–21h: vào buổi tập · bữa sau tập | Cuối ngày 21h–5h: check-in 30 giây · chốt chuỗi giữ lửa."""
from __future__ import annotations

from datetime import date

import streamlit as st

from core import cardio as cd, db, dinh_duong as dd
from core.ui import E

CSS = """<style>
.kg-card{border-radius:22px;padding:16px 18px 14px;margin:2px 0 12px;border:1px solid rgba(232,199,106,.35);color:#F3ECDC;
  background:radial-gradient(circle at 90% 0%,rgba(232,199,106,.22),transparent 55%),linear-gradient(135deg,#1C1913,#100E0B)}
.kg-card.sang{background:radial-gradient(circle at 90% 0%,rgba(246,190,90,.35),transparent 55%),linear-gradient(135deg,#2A2015,#14110C)}
.kg-card.khuya{background:radial-gradient(circle at 90% 0%,rgba(120,140,220,.25),transparent 55%),linear-gradient(135deg,#151826,#0D0E14)}
.kg-k{font-size:.66rem;letter-spacing:.16em;font-weight:800;color:#E2BE62;text-transform:uppercase}
.kg-h{font-size:1.25rem;font-weight:800;margin:2px 0 10px;line-height:1.25}
.kg-g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.kg-g>:last-child:nth-child(odd){grid-column:1/-1}
@media(max-width:640px){.kg-o{padding:9px 11px}.kg-o .s{font-size:.74rem}.kg-h{font-size:1.1rem}}
.kg-g a{text-decoration:none!important;color:inherit!important}
.kg-o{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.10);border-radius:16px;padding:11px 13px;height:100%}
.kg-o.chinh{background:linear-gradient(135deg,#E2BE62,#B8923C);color:#17140F;border:none}
.kg-o.chinh .s{color:#3A2E14}.kg-o.xong{opacity:.6}
.kg-o .i{font-size:1.3rem}.kg-o .t{font-weight:800;font-size:.95rem;margin-top:2px}.kg-o .s{font-size:.78rem;color:#CFC6B4;margin-top:2px;line-height:1.35}
.kg-bar{height:7px;border-radius:9px;background:rgba(255,255,255,.12);margin-top:7px;overflow:hidden}
.kg-bar span{display:block;height:100%;background:#E2BE62;border-radius:9px}
</style>"""


def khung(gio: int) -> str:
    if 5 <= gio < 10:
        return "sang"
    if 10 <= gio < 17:
        return "trua"
    if 17 <= gio < 21:
        return "toi"
    return "khuya"


def _bua(k: dict, hom: date) -> list[dict]:
    try:
        from views import tong_ket_ui
        ctx = tong_ket_ui._dd_ctx(k)
        if not ctx:
            return []
        h, kq, bo, tap_set = ctx
        doi = st.session_state.get(f"dd_doi_{k['ma']}", {})
        return dd.thuc_don_ngay(h, kq, hom.weekday() in tap_set, hom.weekday(), k["ma"], doi.get(hom.weekday()), bo)
    except Exception:  # noqa: BLE001
        return []


def _gio(b: dict) -> float:
    try:
        h_, m_ = str(b.get("gio") or "0:0").split(":")
        return int(h_) + int(m_) / 60
    except ValueError:
        return 0


def _o(icon: str, ten: str, sub: str, link: str | None = None, chinh: bool = False, xong: bool = False, bar: float | None = None) -> str:
    the = (f'<div class="kg-o{" chinh" if chinh else ""}{" xong" if xong else ""}"><div class="i">{icon}</div>'
           f'<div class="t">{E(ten)}</div><div class="s">{sub}</div>'
           + (f'<div class="kg-bar"><span style="width:{max(0, min(bar, 1)) * 100:.0f}%"></span></div>' if bar is not None else "") + "</div>")
    return f'<a href="/{link}" target="_self">{the}</a>' if link else the


def _mon(b: dict) -> str:
    ten = dd.ten_mon_bua(b)
    ten = ten or b.get("ten") or "Bữa ăn"
    kc = (b.get("thuc") or {}).get("kcal") or b.get("kcal") or 0
    return f"{E(ten)} · {kc:.0f} kcal"


def hien(k: dict, q: dict, t: dict, hom: date) -> set[str]:
    """Vẽ thẻ theo giờ; trả về các phần đã vẽ ở đây ("can", "checkin") để trang không vẽ lại lần nữa."""
    st.markdown(CSS, unsafe_allow_html=True)
    now = db.now_vn()
    kh = khung(now.hour)
    ten = (k.get("ho_ten") or "").split()[-1] if k.get("ho_ten") else "bạn"
    nv = {x["id"]: x for x in t["nv"]}
    tap = nv.get("tap")
    bua = _bua(k, hom) if q.get("thuc_don") else []
    chinh = [x for x in t["nv"] if not x.get("phu")]
    con = [x for x in chinh if not x["xong"]]
    o, ve = [], set()
    if kh == "sang":
        tieu = f"☀️ Chào buổi sáng, {E(ten)}"
        if "can" in nv:
            o.append(_o("⚖️", "Cân buổi sáng", "✓ Đã cân hôm nay" if nv["can"]["xong"] else
                        "Sau khi đi vệ sinh, trước khi ăn uống — nhập ngay bên dưới", None, not nv["can"]["xong"], nv["can"]["xong"]))
        if bua:
            b0 = bua[0]
            o.append(_o("🍳", f"{b0.get('ten', 'Bữa sáng')} · {b0.get('gio', '')}", _mon(b0), "thuc_don"))
        o.append(_o("🔥", f"Giữ lửa: còn {len(con)} việc" if con else "Đã đủ việc hôm nay",
                    " · ".join(E(x["ten"]) for x in con[:3]) or "Tuyệt vời — giữ nhịp nhé!", None, False, not con,
                    1 - len(con) / len(chinh) if chinh else 1))
    elif kh == "trua":
        tieu = f"🌤 Buổi chiều của {E(ten)}"
        nx = [b for b in bua if 10 <= _gio(b) < 17.5]
        # v4.9.2: tô vàng bữa ĐANG tới / vừa tới (trong 45 phút qua) theo giờ hiện tại, không cố định bữa đầu tiên
        gio_ = now.hour + now.minute / 60
        i0 = next((i for i, b in enumerate(nx) if _gio(b) >= gio_ - 0.75), max(len(nx) - 1, 0))
        ds_ = nx[i0:i0 + 2] if i0 < len(nx) else nx[-2:]
        for b in ds_:
            vt = " · trước tập" if b.get("vai") == "truoc" else ""
            o.append(_o("🍱", f"{b.get('ten', 'Bữa')}{vt} · {b.get('gio', '')}", _mon(b), "thuc_don", b is ds_[0]))
        nuoc = round(2.2 * max(0, min(now.hour - 6, 15)) / 15, 1)
        o.append(_o("💧", f"Nước: tới giờ này ~{nuoc:g} L".replace(".", ","), "Đặt chai nước trên bàn — mỗi giờ vài ngụm", None,
                    bar=nuoc / 2.2))
        if q.get("cardio") or q.get("ghi_cardio"):
            c = cd.cai_dat(k["ma"])
            tg = cd.buoc_khach(k, c)
            bc = cd.buoc_logs(k["ma"]).get(hom) or 0
            o.append(_o("👣", f"Bước chân: {bc:,}/{tg:,}".replace(",", "."), ("Đi bộ 10 phút sau bữa trưa ≈ 1.000 bước — bấm để nhập" if now.hour < 15
                         else "Đi bộ 15 phút sau giờ làm / buổi tối ≈ 1.500 bước — bấm để nhập"),
                        "cardio", bar=bc / tg if tg else 0))
    elif kh == "toi":
        tieu = f"🌆 Buổi tối của {E(ten)}"
        if tap:
            o.append(_o("🏋️", "Vào buổi tập hôm nay" if not tap["xong"] else "Buổi tập hôm nay ✓",
                        "Mở giáo án, ghi kg × lần, đồng hồ nghỉ có sẵn" if not tap["xong"] else "Đã ghi buổi — nghỉ ngơi phục hồi",
                        "tap_luyen" if not tap["xong"] else None, not tap["xong"], tap["xong"]))
        sau = [b for b in bua if _gio(b) >= 17] or bua[-1:]
        for b in sau[:1]:
            vt = " · sau tập" if b.get("vai") == "sau" or tap else ""
            o.append(_o("🍲", f"{b.get('ten', 'Bữa tối')}{vt} · {b.get('gio', '')}", _mon(b), "thuc_don", not tap))
        if "cardio" in nv:
            x = nv["cardio"]
            bu_ = f" · gồm {x['bu']} phút bù hôm trước" if x.get("bu", 0) > 0 else ""
            o.append(_o("🏃", f"Cardio {x.get('lam', 0)}/{x.get('tg', 0)} phút", "✓ Đạt target" if x["xong"] else f"Còn kịp tối nay{bu_} — bấm để ghi",
                        "cardio" if not x["xong"] else None, xong=x["xong"], bar=x.get("phan")))
    else:
        tieu = f"🌙 Trước khi ngủ, {E(ten)}"
        ci = nv.get("checkin")
        o.append(_o("📝", "Check-in 30 giây", "✓ Đã gửi — HLV sẽ xem" if ci and ci["xong"] else "Ăn · nước · ngủ · năng lượng — ngay bên dưới",
                    None, not (ci and ci["xong"]), bool(ci and ci["xong"])))
        if t["lua_hom"]:
            sub = f"Chuỗi {t['chuoi']} ngày an toàn 🔥" + (" — làm nốt để lấy 100 %" if con else "")
        else:
            n_ = max(0, -(-len(chinh) * 2 // 3) - (len(chinh) - len(con)))
            sub = (f"Làm thêm {n_} việc trước 0h để giữ chuỗi {t['chuoi']} ngày" if t.get("chuoi")
                   else f"Làm thêm {n_} việc trước 0h để bắt đầu chuỗi giữ lửa")
        o.append(_o("🔥", "Chốt chuỗi giữ lửa", sub, None, False, t["lua_hom"] and not con,
                    1 - len(con) / len(chinh) if chinh else 1))
        o.append(_o("😴", "Ngủ trước 23h" if now.hour < 23 and now.hour >= 17 else "Tắt màn hình, đi ngủ",
                    "Ngủ đủ 7 giờ giúp đỡ thèm ăn và cơ phục hồi tốt hơn"))
    nhan = {"sang": "VIỆC BUỔI SÁNG", "trua": "VIỆC BUỔI TRƯA – CHIỀU", "toi": "VIỆC BUỔI TỐI", "khuya": "CHỐT NGÀY"}[kh]
    st.markdown(f'<div class="kg-card {kh}"><div class="kg-k">{now:%H:%M} · {nhan}</div><div class="kg-h">{tieu}</div>'
                f'<div class="kg-g">{"".join(o)}</div></div>', unsafe_allow_html=True)
    from views import common as C
    if kh == "sang" and "can" in nv and not nv["can"]["xong"] and q.get("can"):
        from core import tien_do as td
        C.nhap_can(k, k["ho_ten"], td.can_ngay(k["ma"]), "kg_sang")
        ve.add("can")
    if kh == "khuya" and not (nv.get("checkin") or {}).get("xong"):
        from views import dong_luc_ui as DL
        DL.check_in(k, k["ho_ten"], t)
        ve.add("checkin")
    return ve
