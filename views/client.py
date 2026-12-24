# Hoàng Anh Coaching v1.0 (2026-10-31) — cổng khách: chỉ đọc / ghi dữ liệu của đúng khách đang đăng nhập
from __future__ import annotations

from datetime import timedelta

import pandas as pd
import streamlit as st

S = st.session_state

from core import auth, db, giao_an as ga, store, tien_do as td, ui
from views import common as C


def _k() -> dict:
    u = auth.current_user()
    if u and u.get("role") == "coach" and st.session_state.get("_xem_nhu"):     # HLV đang "xem như khách"
        k = store.client(st.session_state["_xem_nhu"])
        if k:
            return k
    k = store.client(u["ma_kh"]) if u and u.get("role") == "client" else None
    if not k:
        st.error("Phiên đăng nhập hết hạn — đăng nhập lại.")
        auth.logout()
        st.stop()
    return k


def _ten(k: dict) -> str:
    goi, _ = store.xung(k)
    return goi if goi != "bạn" else k["ho_ten"].split()[-1]


def trang_chu():
    k = _k()
    q = store.quyen(k)
    ma = k["ma"]
    hom = db.now_vn().date()
    H = store.hens(ma)
    B = store.buoi([k], hom, hom + timedelta(days=13), H)
    sap = [b for b in B if b["trang_thai"] == "hen"]
    L = ga.logs(ma)
    SD, CAN = td.so_do(ma), td.can_ngay(ma)
    DAU, MOI = td.dau_khoa(SD, CAN), td.moi_nhat(SD, CAN)
    con, da = store.con_lai(k, H), store.da_tap(k, H)
    from core import hinh
    ui.hero("HÀNH TRÌNH CỦA BẠN", f"Chào {_ten(k)} 👋", avatar=hinh.the_avatar(hinh.avatar_khach(k), k["ho_ten"], 64), sub=
            (f"Mục tiêu: {ui.E(k['muc_tieu'])}" if k.get("muc_tieu") else "Mỗi buổi tập là một bước gần hơn tới mục tiêu.")
            + (f" · buổi tới: <b>{store.THU[sap[0]['ngay'].weekday()]} {sap[0]['ngay']:%d/%m} lúc {store.gio_s(sap[0]['gio'])}</b>"
               if sap and q["lich"] else ""))
    from views import wow_ui
    if store.co_ban(k):                                 # v4.6: nút to chỉ cho giao diện cơ bản; chi tiết → khỏi trùng menu trái
        wow_ui.di_nhanh()
    wow_ui.sinh_nhat(k, _ten(k))
    wow_ui.chu_ky(k)
    wow_ui.moc_moi(k)
    from views import dong_luc_ui as DL
    from core import dong_luc as dl
    t = dl.tong_hop(k, hom, q)
    if store.co_ban(k):                                 # v2.7: giao diện cơ bản — chỉ việc hôm nay, chữ to
        _hom_nay_co_ban(k, q, t, hom)
        return
    from views import khung_gio_ui                      # v4.7: việc cần làm ngay lúc này (đổi theo giờ trong ngày)
    da_ve = khung_gio_ui.hien(k, q, t, hom)
    DL.the_chinh(k, t)
    if q["giao_an"] and q["ghi_buoi"]:                 # v3.9: buổi tới cần tăng tiến gì (theo các buổi cũ)
        from views import tang_tien_ui
        from core import lich_tap as _lt
        try:
            nx = next((x for x in _lt.sap_toi(k, 14) if x.get("buoi")), None)
        except Exception:  # noqa: BLE001
            nx = None
        tang_tien_ui.the_khach(k, nx["ngay"] if nx else hom, nx["buoi"] if nx else None)
    if q["can"] and "can" not in da_ve and not any(x["id"] == "can" and x["xong"] for x in t["nv"]):
        C.nhap_can(k, k["ho_ten"], td.can_ngay(ma), "home")
    if "checkin" not in da_ve:
        DL.check_in(k, k["ho_ten"], t)
    from views import ho_so_ui
    pt_hs = ho_so_ui.phan_tram(k)
    if pt_hs < 80:
        ui.note(f"🪪 Hồ sơ của bạn mới hoàn thành <b>{pt_hs}%</b> — vào <a href='/tai_khoan' target='_self'><b>Hồ sơ & tài khoản</b></a> "
                "điền ngày sinh, kinh nghiệm tập, giấc ngủ… để HLV chỉnh giáo án và thực đơn sát với bạn hơn.")
    hs = hinh.ho_so_hlv()
    st.markdown(f'<div class="hac-note" style="display:flex;gap:12px;align-items:center">{hinh.the_avatar(hinh.avatar_hlv(hs), hs["ten"], 44)}'
                f'<div><b>HLV {ui.E(hs["ten"])}:</b> {ui.E(t["loi"])}</div></div>', unsafe_allow_html=True)
    DL.tuan_va_lich(t)
    if q["ghi_buoi"]:
        wow_ui.tong_ket_tuan(k)
    DL.huy_hieu(t)
    can_s, ch_s = "—", ""
    if MOI and MOI.get("can_nang"):
        can_s = f"{MOI['can_nang']:g} kg"
        if DAU and DAU.get("can_nang"):
            ch = round(MOI["can_nang"] - DAU["can_nang"], 1)
            ch_s = f"{ch:+g} kg từ đầu khoá" if ch else ""
    pt = td.tien_do_can(DAU.get("can_nang") if DAU else None, MOI.get("can_nang") if MOI else None, k.get("can_muc_tieu"))
    cn = store.con_ngay(k, hom)
    tl = []
    if q["lich"]:
        tl.append((str(da), "buổi đã tập", f"còn {con} buổi trong gói" if con is not None else (f"gói còn {cn} ngày" if cn is not None else "")))
    if q["can"] or q["so_do"]:
        tl += [(can_s, "cân hiện tại", ch_s),
               (f"{pt}%" if pt is not None else "—", "tới mục tiêu cân", f"mục tiêu {k['can_muc_tieu']} kg" if k.get("can_muc_tieu") else "")]
    if q["ghi_buoi"]:
        tl.append((str(ga.chuoi_tuan(L, hom)), "tuần liên tiếp", "có ghi buổi tập"))
    if tl:
        ui.tiles(tl)
    if q["lich"]:                                      # v4.3: lịch tháng — ngày đã tập + tên buổi, mốc, buổi sắp tới, ngày nghỉ → NEAT
        ui.sec("Lịch tập tháng này")
        from views import lich_thang_ui
        lich_thang_ui.lich(k, "kh_home")
    b = st.container()
    if q["so_ta"]:
        with b:
            ui.sec("Kỷ lục gần đây")
            ls = ga.lich_su_bai(ma, L)
            if ls.empty:
                st.caption("Ghi buổi tập ở mục 🏋️ Tập luyện để thấy kỷ lục.")
            else:
                kl = ga.ky_luc(ls).sort_values("ngay", ascending=False).head(5)
                for _, r in kl.iterrows():
                    st.markdown(f'<div class="hac-ex"><div class="n">{ui.E(r["bai"])}</div><div class="m">{r["top_kg"]:g} kg × '
                                f'{int(r["top_lan"])} · 1RM ước tính {r["e1rm"]:g} kg · {r["ngay"]:%d/%m}</div></div>', unsafe_allow_html=True)
    if len(CAN) >= 2 and q["can"]:
        ui.sec("Cân nặng")
        C.bieu_do_can(k, CAN, 260)


def tap():
    k = _k()
    ui.hero("TẬP LUYỆN", "Giáo án & số tạ", "Xem bài HLV soạn, ghi kg × lần từng hiệp, hoặc tự tạo plan khi tập một mình.")
    if store.lich_co_dinh(k):
        from views import lich_ga_ui
        with st.expander("📅 Lịch tập 2 tuần tới (buổi nào ngày nào)"):
            lich_ga_ui.bang(k, 14, "Lịch tập sắp tới")
    C.tap_luyen(k, "khach", k["ho_ten"], store.quyen(k))


def an():
    k = _k()
    ui.hero("DINH DƯỠNG", "Thực đơn của bạn", "Tính riêng theo cơ thể, lịch tập và mục tiêu — ngày tập ăn nhiều hơn ngày nghỉ.")
    q = store.quyen(k)
    if not q["thuc_don"]:
        st.info("Mục thực đơn HLV chưa mở cho bạn.")
        return
    C.dinh_duong(k, "khach", k["ho_ten"], q)


def cardio():
    k = _k()
    q = store.quyen(k)
    ui.hero("CARDIO", "Cardio tuần này", "Làm đủ target mỗi ngày. Hôm nào thiếu, web tự chia đều phần thiếu cho các ngày còn lại.")
    if not (q["cardio"] or q["ghi_cardio"]):
        st.info("Mục cardio HLV chưa mở cho bạn.")
        return
    from views import cardio_ui
    cardio_ui.trang(k, "khach", k["ho_ten"], q)


def _trang(url: str):
    return next((p for p in S.get("_trang_khach") or [] if p.url_path == url), None)


def _hom_nay_co_ban(k: dict, q: dict, t: dict, hom):
    from core import hinh, lich_tap
    from views import dong_luc_ui as DL
    ma = k["ma"]
    ui.sec("Việc hôm nay")
    lt = [x for x in lich_tap.sap_toi(k, 7) if x["ngay"] == hom]
    with st.container(border=True):
        if lt:
            x = lt[0]
            st.markdown(f"### 🏋️ Hôm nay tập lúc **{store.gio_s(x['gio'])}**" + (f"  \nBuổi {x['buoi']} · {ui.E(x['ten'])}" if x.get("buoi") else ""))
        else:
            nx = next((x for x in lich_tap.sap_toi(k, 14) if x["ngay"] > hom), None)
            st.markdown("### 😌 Hôm nay nghỉ tập" + (f"  \nBuổi tới: **{store.THU[nx['ngay'].weekday()]} {nx['ngay']:%d/%m} lúc "
                                                      f"{store.gio_s(nx['gio'])}**" if nx else ""))
        if _trang("tap_luyen") and q["ghi_buoi"]:
            st.page_link(_trang("tap_luyen"), label="Mở bài tập & ghi buổi tập", icon="✍️", use_container_width=True)
    if q["giao_an"] and q["ghi_buoi"]:                 # v3.9: buổi tới cần tăng tiến gì
        from views import tang_tien_ui
        try:
            nx_ = next((x for x in lich_tap.sap_toi(k, 14) if x.get("buoi")), None)
        except Exception:  # noqa: BLE001
            nx_ = None
        tang_tien_ui.the_khach(k, nx_["ngay"] if nx_ else hom, nx_["buoi"] if nx_ else None)
    with st.container(border=True):
        CAN = td.can_ngay(ma)
        da = CAN[CAN["ngay"] == hom] if not CAN.empty else CAN
        if len(da):
            st.markdown(f"### ⚖️ Đã cân sáng nay: **{float(da['kg'].iloc[-1]):g} kg** ✅")
        elif q["can"]:
            st.markdown("### ⚖️ Cân sáng nay")
            C.nhap_can(k, k["ho_ten"], CAN, "home")
    with st.container(border=True):
        st.markdown("### 🍽 Ăn uống hôm nay")
        if _trang("thuc_don"):
            st.page_link(_trang("thuc_don"), label="Xem thực đơn hôm nay", icon="🍽", use_container_width=True)
    if q["lich"]:                                      # v4.3: lịch tháng
        ui.sec("Lịch tập tháng này")
        from views import lich_thang_ui
        lich_thang_ui.lich(k, "kh_cb")
    DL.check_in(k, k["ho_ten"], t)
    hs = hinh.ho_so_hlv()
    st.markdown(f'<div class="hac-note" style="display:flex;gap:12px;align-items:center;font-size:1.05rem">'
                f'{hinh.the_avatar(hinh.avatar_hlv(hs), hs["ten"], 48)}<div><b>HLV {ui.E(hs["ten"])}:</b> {ui.E(t["loi"])}</div></div>',
                unsafe_allow_html=True)
    st.caption("Muốn xem biểu đồ, huy hiệu, chi tiết hơn: chọn Giao diện → Chi tiết trong menu.")


def tong_ket():
    k = _k()
    ui.hero("TỔNG KẾT NGÀY", "Một ngày của bạn", "Tập · cardio · bước chân · cân · check-in · ăn uống — xem lại ngày bất kỳ.")
    from views import tong_ket_ui
    tong_ket_ui.trang(k, "khach")


def lo_trinh():
    k = _k()
    ui.hero("LỘ TRÌNH", "Lộ trình khoá tập của bạn", "Từng giai đoạn: tập tạ · cardio · bước chân · dinh dưỡng · mốc đo.")
    if not store.quyen(k)["lo_trinh"]:
        st.info("Mục lộ trình HLV chưa mở cho bạn.")
        return
    from views import giai_doan_ui
    giai_doan_ui.trang(k, "khach")


def tien_do():
    k = _k()
    ma = k["ma"]
    q = store.quyen(k)
    ui.hero("TIẾN ĐỘ", "Cân · số đo · ảnh", "Cân mỗi sáng · đo vòng mỗi thứ Hai · chụp ảnh mỗi 4 tuần — đủ 3 thứ này HLV mới thấy rõ bạn đang tiến bộ.")
    from views import tien_do_ui
    CAN, SD = td.can_ngay(ma), td.so_do(ma)
    tabs = [x for x, on in (("🧬 Chỉ số", q["so_do"]), ("⚖️ Cân ngày", q["can"]), ("📏 Số đo tuần", q["so_do"]),
                            ("📸 Ảnh 4 tuần", q["so_do"])) if on]
    if not tabs:
        return
    T = dict(zip(tabs, st.tabs(tabs)))
    if "⚖️ Cân ngày" in T:
        with T["⚖️ Cân ngày"]:
            C.nhap_can(k, k["ho_ten"], CAN, "kh")
            C.bieu_do_can(k, CAN)
    if not q["so_do"]:
        return
    with T["🧬 Chỉ số"]:
        from views import chi_so_ui
        chi_so_ui.hien(k, "khach")
    with T["📸 Ảnh 4 tuần"]:
        tien_do_ui.nhap_anh(k, k["ho_ten"])
        _anh_khach(ma)
    with T["📏 Số đo tuần"]:
        tien_do_ui.nhap_so_do(k, k["ho_ten"])
        DAU, MOI = td.dau_khoa(SD, CAN), td.moi_nhat(SD, CAN)
        if DAU and MOI:
            ui.sec("Số đo: đầu khoá → hiện tại")
            ss = td.so_sanh(DAU, MOI)
            if ss:
                st.dataframe(pd.DataFrame([{"Chỉ số": x["ten"], "Đầu khoá": f"{x['dau']:g} {x['dv']}", "Hiện tại": f"{x['moi']:g} {x['dv']}",
                                            "Thay đổi": f"{'✅' if x['tot'] else '⚠️' if x['tot'] is False else '➖'} {x['chenh']:+g} {x['dv']}"}
                                           for x in ss]), hide_index=True, use_container_width=True)
        if len(SD):
            with st.expander(f"Tất cả lần đo ({len(SD)})"):
                bang = SD.copy()
                bang["dot"] = bang["dot"].map(lambda x: td.DOT.get(x, x))
                st.dataframe(bang.rename(columns={"ngay": "Ngày", "dot": "Đợt", "ghi_chu": "Ghi chú",
                                                  **{c: f"{t}{f' ({d})' if d else ''}" for c, t, d, _ in td.CHI_SO}}).dropna(axis=1, how="all"),
                             hide_index=True, use_container_width=True)


def _anh_khach(ma: str):
    ANH = td.anh(ma)
    if not ANH:
        return
    ui.sec("Ảnh trước / hiện tại")
    IMG = db.get_images([v["id"] for v in ANH])
    d0, d1 = td.bo_anh(ANH, True), td.bo_anh(ANH, False)
    for nhan, bo in (("Đầu tiên", d0), ("Mới nhất", d1)):
        st.markdown(f"**{nhan}**")
        cs = st.columns(3)
        for i, g in enumerate(td.GOC):
            v = bo.get(g)
            if v and v["id"] in IMG:
                cs[i].image(IMG[v["id"]], caption=f"{td.GOC[g]} · {pd.Timestamp(v['ngay']):%d/%m/%Y}", use_container_width=True)
        if d0 == d1:
            break


def thanh_qua():
    _k()
    from views import thanh_qua_ui
    thanh_qua_ui.trang_khach()


def tai_khoan():
    k = _k()
    u = auth.current_user()
    from core import hinh
    from views import ho_so_ui
    ui.hero("HỒ SƠ & TÀI KHOẢN", k["ho_ten"], f"Tên đăng nhập: <b>{ui.E(u['username'])}</b>",
            avatar=hinh.the_avatar(hinh.avatar_khach(k), k["ho_ten"], 64))
    ho_so_ui.form(k, k["ho_ten"], "khach")
    from views import khao_sat_ui
    khao_sat_ui.cho_khach(k)
    from views import dong_y_ui
    dong_y_ui.cho_khach(k, k["ho_ten"])
    from core import thong_bao as tb
    if tb.san_sang():
        st.divider()
        st.markdown("**🔔 Nhận nhắc trên điện thoại (Telegram)**")
        if tb.chat_cua(k["ma"]):
            st.success("Đã kết nối — bạn sẽ nhận nhắc lịch tập, cân buổi sáng và giữ chuỗi lửa qua Telegram.")
        else:
            st.caption("Bấm nút dưới → mở Telegram → bấm **Start**. Xong quay lại bấm “Tôi đã bấm Start”.")
            a, b = st.columns(2)
            a.link_button("📲 Mở Telegram để kết nối", tb.link(k["ma"]), use_container_width=True, type="primary")
            if b.button("Tôi đã bấm Start", use_container_width=True):
                tb.cap_nhat_lien_ket()
                st.rerun()
    st.divider()
    with st.form("doi_mk"):
        st.markdown("**Đổi mật khẩu**")
        cu = st.text_input("Mật khẩu hiện tại", type="password")
        m1 = st.text_input("Mật khẩu mới (ít nhất 6 ký tự)", type="password")
        m2 = st.text_input("Nhập lại mật khẩu mới", type="password")
        if st.form_submit_button("Đổi mật khẩu", type="primary"):
            acc = auth.accounts().get(u["username"]) or {}
            if not auth.check_pw(cu, acc.get("salt", ""), acc.get("hash", "")):
                st.error("Mật khẩu hiện tại chưa đúng.")
            elif m1 != m2:
                st.error("Hai lần nhập mật khẩu mới chưa khớp.")
            else:
                ok, loi = auth.save_account(k["ma"], u["username"], m1, k["ho_ten"], cu=acc)
                if ok:
                    auth.set_user(u)                    # cấp vé mới theo mật khẩu mới
                    st.success("Đã đổi mật khẩu.")
                else:
                    st.error(loi)
    if st.button("Đăng xuất"):
        auth.logout()
        st.rerun()
    from views import dong_luc_ui as DL
    st.markdown("**📲 Cài app lên điện thoại**")
    DL.huong_dan_cai()
    DL.xem_lai(k, k["ho_ten"])
