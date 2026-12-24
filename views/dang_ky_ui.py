"""v5.3 — Phiếu "Hồ sơ trước khi lên giáo án" (khách, không đăng nhập) + trang 📝 Hồ sơ đăng ký (HLV)."""
from __future__ import annotations

from datetime import date

import streamlit as st

from core import config, dang_ky as dk, db, dong_y, pwa, ui
from core.ui import E

G, NEN, VIEN, NGA = "#C8A458", "#111111", "#3D331E", "#F5F2EB"

CSS = f"""<style>
[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl],[data-testid=stExpandSidebarButton],header [data-testid=stLogo]{{display:none!important}}
.block-container{{max-width:760px!important}}
.dk-hero{{background:{NEN};border:1px solid {VIEN};border-radius:28px;padding:34px 26px 28px;text-align:center;color:{NGA};margin:0 0 18px}}
.dk-hero img{{width:78px;height:78px;border-radius:18px}}
.dk-hero .t{{font-size:.72rem;letter-spacing:.26em;font-weight:800;color:{G};margin:14px 0 6px}}
.dk-hero h1{{font-size:1.75rem;font-weight:900;line-height:1.25;margin:0 0 10px;color:{NGA}!important}}
.dk-hero p{{color:#BDB6A6;font-size:.92rem;margin:0 auto;max-width:520px;line-height:1.55}}
.dk-cam{{display:flex;justify-content:center;gap:18px;flex-wrap:wrap;margin-top:18px;font-size:.8rem;color:{NGA}}}
.dk-cam span{{border:1px solid {VIEN};border-radius:99px;padding:5px 12px}}
.dk-sec{{display:flex;align-items:center;gap:12px;margin:6px 0 4px}}
.dk-sec b{{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50%;background:{G};color:{NEN};
  font-weight:900;font-size:.9rem;flex:none}}
.dk-sec span{{font-weight:800;font-size:1.05rem}}.dk-sec small{{display:block;font-weight:500;font-size:.78rem;opacity:.65}}
.dk-xong{{background:{NEN};border:1px solid {G};border-radius:28px;padding:40px 26px;text-align:center;color:{NGA};margin-top:10px}}
.dk-xong h2{{color:{NGA}!important;font-weight:900;margin:12px 0 8px}}.dk-xong p{{color:#BDB6A6;line-height:1.6;margin:0 0 6px}}
.dk-xong a{{display:inline-block;margin-top:16px;background:{G};color:{NEN}!important;border-radius:99px;padding:12px 26px;font-weight:900;
  text-decoration:none!important}}
.dk-buoc{{text-align:left;max-width:440px;margin:18px auto 0;font-size:.9rem}}.dk-buoc div{{margin:7px 0}}.dk-buoc b{{color:{G}}}
</style>"""


def _sec(so: int, ten: str, phu: str) -> None:
    st.markdown(f'<div class="dk-sec"><b>{so}</b><span>{E(ten)}<small>{E(phu)}</small></span></div>', unsafe_allow_html=True)


def _hero(lk: dict) -> None:
    ten = (lk.get("goi") + " " + lk.get("ten")).strip() if lk.get("ten") else ""
    chao = f"Chào {E(ten)}," if ten else "Chào bạn,"
    st.markdown(f'<div class="dk-hero"><img src="data:image/png;base64,{pwa.logo_b64()}"><div class="t">HOÀNG ANH COACHING</div>'
                f'<h1>Hồ sơ trước khi<br>lên giáo án riêng</h1><p>{chao} khoảng <b>5–7 phút</b> để HLV Hoàng Anh hiểu cơ thể, mục tiêu, lịch sống '
                'và thói quen ăn uống của bạn — từ đó thiết kế giáo án, thực đơn và lộ trình <b>chỉ dành riêng cho bạn</b>.</p>'
                '<div class="dk-cam"><span>🔒 Bảo mật — chỉ HLV xem</span><span>⏱ 5–7 phút</span><span>📩 Giáo án gửi trong 24–48h</span></div></div>',
                unsafe_allow_html=True)


def _xong(ten: str) -> None:
    st.markdown(f'<div class="dk-xong"><img src="data:image/png;base64,{pwa.logo_b64()}" style="width:70px;height:70px;border-radius:16px">'
                f'<h2>Cảm ơn {E(ten or "bạn")}!</h2><p>HLV Hoàng Anh đã nhận đầy đủ hồ sơ của bạn.</p>'
                '<div class="dk-buoc"><div><b>①</b> HLV đọc kỹ hồ sơ, đánh giá mục tiêu và tình trạng cơ thể</div>'
                '<div><b>②</b> Thiết kế giáo án, thực đơn và lộ trình riêng trong <b>24–48 giờ</b></div>'
                '<div><b>③</b> Gửi tài khoản app + hướng dẫn qua Zalo để bạn bắt đầu</div></div>'
                '<a href="https://zalo.me/0566068768" target="_blank">💬 Nhắn HLV Hoàng Anh qua Zalo</a></div>', unsafe_allow_html=True)


# ================================================================== KHÁCH (không đăng nhập)
def phieu(ma: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    lk = dk.doc_link(ma)
    if not lk:
        st.markdown(f'<div class="dk-xong"><img src="data:image/png;base64,{pwa.logo_b64()}" style="width:70px;height:70px;border-radius:16px">'
                    '<h2>Link không còn hiệu lực</h2><p>Bạn nhắn HLV Hoàng Anh để nhận link mới nhé.</p>'
                    '<a href="https://zalo.me/0566068768" target="_blank">💬 Nhắn HLV qua Zalo</a></div>', unsafe_allow_html=True)
        return
    S = st.session_state
    if S.get(f"dk_xong_{ma}") or (lk.get("loai") == "rieng" and dk.da_gui(ma) and not S.get(f"dk_sua_{ma}")):
        _xong((lk.get("goi", "") + " " + lk.get("ten", "")).strip() if lk.get("ten") else
              (S.get(f"dk_xong_{ma}") or (dk.da_gui(ma) or {}).get("ho_ten", "")))
        if lk.get("loai") == "rieng" and not S.get(f"dk_xong_{ma}") and st.button("✏️ Sửa lại hồ sơ"):
            S[f"dk_sua_{ma}"] = True
            st.rerun()
        return
    cu = (dk.da_gui(ma) or {}) if lk.get("loai") == "rieng" else {}
    _hero(lk)
    nam = date.today().year
    with st.form(f"dk_{ma}", border=False):
        with st.container(border=True):
            _sec(1, "Thông tin cơ bản", "Để tính năng lượng, mức tạ và nhịp tim phù hợp")
            a, b = st.columns(2)
            ho_ten = a.text_input("Họ và tên *", cu.get("ho_ten") or lk.get("ten", ""))
            sdt = b.text_input("Số điện thoại / Zalo *", cu.get("sdt", ""))
            a, b, c = st.columns(3)
            nam_sinh = a.number_input("Năm sinh *", 1940, nam - 10, int(cu.get("nam_sinh") or 1995), step=1)
            gt = b.selectbox("Giới tính *", ["Nữ", "Nam"], index=1 if cu.get("gioi_tinh") == "Nam" else 0)
            email = c.text_input("Email (nếu có)", cu.get("email", ""))
            a, b, c = st.columns(3)
            cao = a.number_input("Chiều cao (cm) *", 120.0, 220.0, float(cu.get("chieu_cao") or 160), step=0.5)
            can = b.number_input("Cân nặng (kg) *", 30.0, 200.0, float(cu.get("can_nang") or 55), step=0.1)
            eo = c.number_input("Vòng eo (cm, nếu biết)", 0.0, 200.0, float(cu.get("vong_eo") or 0), step=0.5)
            a, b = st.columns(2)
            nghe = a.text_input("Nghề nghiệp", cu.get("nghe_nghiep", ""), placeholder="VD nhân viên văn phòng, kinh doanh")
            from views.ho_so_ui import CONG_VIEC, GIAC_NGU, KHUNG_GIO, KINH_NGHIEM, MON_DA_TAP
            cv = b.selectbox("Công việc hằng ngày", CONG_VIEC, index=CONG_VIEC.index(cu["cong_viec"]) if cu.get("cong_viec") in CONG_VIEC else 0)
            kv = st.text_input("Khu vực sống", cu.get("khu_vuc", ""), placeholder="VD Biên Hoà, Đồng Nai")

        with st.container(border=True):
            _sec(2, "Mục tiêu của bạn", "Điều bạn thật sự muốn thay đổi")
            mt = st.selectbox("Mục tiêu chính *", dk.MUC_TIEU, index=dk.MUC_TIEU.index(cu["muc_tieu"]) if cu.get("muc_tieu") in dk.MUC_TIEU else 0)
            vung = st.multiselect("Vùng muốn cải thiện nhất", dk.VUNG, default=[x for x in cu.get("vung", []) if x in dk.VUNG],
                                  placeholder="Chọn một hoặc nhiều")
            a, b = st.columns(2)
            can_dich = a.number_input("Cân nặng mong muốn (kg, 0 = chưa rõ)", 0.0, 200.0, float(cu.get("can_dich") or 0), step=0.5)
            moc = b.text_input("Mốc thời gian / sự kiện (nếu có)", cu.get("moc", ""), placeholder="VD đám cưới 03/2027, du lịch hè")
            ly_do = st.text_area("Vì sao bạn quyết định bắt đầu ngay lúc này?", cu.get("ly_do", ""), height=80,
                                 placeholder="Động lực thật sự sẽ giúp HLV đồng hành đúng cách khi bạn mệt hoặc bận")
            qt = st.slider("Mức quyết tâm của bạn hiện tại", 1, 10, int(cu.get("quyet_tam") or 8))

        with st.container(border=True):
            _sec(3, "Kinh nghiệm & lịch tập", "Để giáo án vừa sức và khớp với lịch sống")
            a, b = st.columns(2)
            kn = a.selectbox("Kinh nghiệm tập luyện *", KINH_NGHIEM, index=KINH_NGHIEM.index(cu["kinh_nghiem"]) if cu.get("kinh_nghiem") in KINH_NGHIEM else 0)
            mdt = b.multiselect("Môn đã / đang tập", MON_DA_TAP, default=[x for x in cu.get("mon_da_tap", []) if x in MON_DA_TAP],
                                placeholder="Chọn một hoặc nhiều")
            a, b = st.columns(2)
            so_buoi = a.select_slider("Số buổi tập / tuần *", [2, 3, 4, 5, 6], value=int(cu.get("so_buoi") or 3))
            tl = b.selectbox("Thời lượng mỗi buổi", dk.THOI_LUONG, index=dk.THOI_LUONG.index(cu["thoi_luong"]) if cu.get("thoi_luong") in dk.THOI_LUONG else 1)
            ngay = st.pills("Ngày có thể tập", dk.NGAY, selection_mode="multi", default=[x for x in cu.get("ngay", []) if x in dk.NGAY])
            kg = st.multiselect("Khung giờ tập", KHUNG_GIO, default=[x for x in cu.get("khung_gio", []) if x in KHUNG_GIO],
                                placeholder="Chọn một hoặc nhiều")
            noi = st.radio("Nơi tập *", dk.NOI_TAP, index=dk.NOI_TAP.index(cu["noi_tap"]) if cu.get("noi_tap") in dk.NOI_TAP else 0)
            bai = st.text_input("Bài bạn thích / ngại (nếu có)", cu.get("bai_thich", ""), placeholder="VD thích tập mông, ngại chạy bộ")

        with st.container(border=True):
            _sec(4, "Sức khoẻ & an toàn", "Rất quan trọng để tránh chấn thương — chỉ HLV xem")
            dau = st.multiselect("Vùng đang đau / từng chấn thương", dk.DAU, default=[x for x in cu.get("dau", []) if x in dk.DAU] or ["Không có"])
            dau_mt = st.text_input("Mô tả thêm (nếu có)", cu.get("dau_mo_ta", ""), placeholder="VD đau lưng dưới khi ngồi lâu, từng lật cổ chân phải")
            a, b = st.columns(2)
            benh = a.multiselect("Bệnh lý đang có", dk.BENH, default=[x for x in cu.get("benh", []) if x in dk.BENH] or ["Không có"])
            thuoc = b.text_input("Thuốc đang dùng thường xuyên", cu.get("thuoc", ""), placeholder="Không có thì bỏ trống")
            a, b = st.columns(2)
            db_ = a.selectbox("Trường hợp đặc biệt", dk.DAC_BIET, index=dk.DAC_BIET.index(cu["dac_biet"]) if cu.get("dac_biet") in dk.DAC_BIET else 0)
            bs = b.radio("Bác sĩ có dặn hạn chế vận động?", ["Không", "Có"], horizontal=True, index=1 if cu.get("bs_han_che") == "Có" else 0)

        with st.container(border=True):
            _sec(5, "Ăn uống & sinh hoạt", "Để thực đơn dễ theo — không ép bạn ăn kiêng khổ sở")
            a, b = st.columns(2)
            so_bua = a.selectbox("Số bữa / ngày", dk.SO_BUA, index=dk.SO_BUA.index(cu["so_bua"]) if cu.get("so_bua") in dk.SO_BUA else 1)
            an_ng = b.selectbox("Ăn ngoài", dk.AN_NGOAI, index=dk.AN_NGOAI.index(cu["an_ngoai"]) if cu.get("an_ngoai") in dk.AN_NGOAI else 1)
            a, b = st.columns(2)
            cd = a.selectbox("Chế độ ăn", dk.CHE_DO, index=dk.CHE_DO.index(cu["che_do"]) if cu.get("che_do") in dk.CHE_DO else 0)
            ruou = b.selectbox("Rượu bia", dk.RUOU, index=dk.RUOU.index(cu["ruou"]) if cu.get("ruou") in dk.RUOU else 0)
            khong_an = st.text_input("Món không ăn được / dị ứng", cu.get("khong_an", ""), placeholder="VD hải sản, sữa bò, rau mùi")
            a, b = st.columns(2)
            nuoc = a.selectbox("Nước uống / ngày", dk.NUOC, index=dk.NUOC.index(cu["nuoc"]) if cu.get("nuoc") in dk.NUOC else 1)
            tpbs = b.text_input("Thực phẩm bổ sung đang dùng", cu.get("tpbs", ""), placeholder="VD whey, vitamin tổng hợp")
            a, b, c = st.columns(3)
            gn = a.selectbox("Giấc ngủ", GIAC_NGU, index=GIAC_NGU.index(cu["giac_ngu"]) if cu.get("giac_ngu") in GIAC_NGU else 2)
            stress = b.selectbox("Mức stress", dk.STRESS, index=dk.STRESS.index(cu["stress"]) if cu.get("stress") in dk.STRESS else 1)
            buoc = c.selectbox("Bước chân / ngày", dk.BUOC, index=dk.BUOC.index(cu["buoc"]) if cu.get("buoc") in dk.BUOC else 4)

        with st.container(border=True):
            _sec(6, "Cách bạn muốn được đồng hành", "Để HLV nhắc nhở đúng kiểu, không làm bạn áp lực")
            pcs = list(dk.PHONG_CACH)
            pc = st.radio("Bạn hợp với HLV kiểu nào nhất?", pcs, index=pcs.index(cu["phong_cach"]) if cu.get("phong_cach") in pcs else 0)
            bc = st.multiselect("Trước đây điều gì hay khiến bạn bỏ dở?", dk.BO_CUOC, default=[x for x in cu.get("bo_cuoc", []) if x in dk.BO_CUOC],
                                placeholder="Chọn một hoặc nhiều")
            ll = st.radio("Liên lạc chủ yếu qua", dk.LIEN_LAC, horizontal=True, index=dk.LIEN_LAC.index(cu["lien_lac"]) if cu.get("lien_lac") in dk.LIEN_LAC else 0)
            them = st.text_area("Điều bạn muốn HLV biết thêm", cu.get("ghi_them", ""), height=80,
                                placeholder="VD hay đi công tác cuối tháng, tối thứ 4 bận đón con…")
        with st.container(border=True):                  # v5.12: 3 mục riêng, không chọn sẵn (kể cả khi sửa lại hồ sơ)
            _sec(7, "Dữ liệu của bạn", "Chỉ mục đầu là cần thiết để lên giáo án")
            chon = {}
            for m, (t_, nd) in dong_y.MUC.items():
                chon[m] = st.checkbox(f"**{t_}**" + (" *" if m == "suc_khoe" else " (không bắt buộc)"), value=False)
                st.caption(nd)
        dy = chon["suc_khoe"]
        gui = st.form_submit_button("Gửi hồ sơ cho HLV  →", type="primary", use_container_width=True)
    if gui:
        thieu = [t for t, ok in (("Họ và tên", ho_ten.strip()), ("Số điện thoại / Zalo", len(sdt.strip()) >= 9), ("Đồng ý lưu hồ sơ sức khoẻ (mục 7)", dy)) if not ok]
        if thieu:
            st.error("Còn thiếu: " + " · ".join(thieu))
            return
        data = {"ho_ten": ho_ten.strip(), "sdt": sdt.strip(), "nam_sinh": int(nam_sinh), "gioi_tinh": gt, "email": email.strip(),
                "chieu_cao": cao, "can_nang": can, "vong_eo": eo or "", "nghe_nghiep": nghe.strip(), "cong_viec": cv, "khu_vuc": kv.strip(),
                "muc_tieu": mt, "vung": vung, "can_dich": can_dich or "", "moc": moc.strip(), "ly_do": ly_do.strip(), "quyet_tam": qt,
                "kinh_nghiem": kn, "mon_da_tap": mdt, "so_buoi": so_buoi, "thoi_luong": tl, "ngay": ngay or [], "khung_gio": kg,
                "noi_tap": noi, "bai_thich": bai.strip(), "dau": dau, "dau_mo_ta": dau_mt.strip(), "benh": benh, "thuoc": thuoc.strip(),
                "dac_biet": db_, "bs_han_che": bs, "so_bua": so_bua, "an_ngoai": an_ng, "che_do": cd, "ruou": ruou, "khong_an": khong_an.strip(),
                "nuoc": nuoc, "tpbs": tpbs.strip(), "giac_ngu": gn, "stress": stress, "buoc": buoc, "phong_cach": pc, "bo_cuoc": bc,
                "lien_lac": ll, "ghi_them": them.strip(), "_goi": lk.get("goi", ""),
                "dong_y": dong_y.goi_phieu(chon)}
        if dk.gui(ma, lk, data):
            S[f"dk_xong_{ma}"] = ho_ten.strip()
            S.pop(f"dk_sua_{ma}", None)
            st.rerun()
        st.error("Chưa gửi được — kiểm tra mạng rồi bấm gửi lại giúp HLV nhé.")
    st.markdown(f"<div style='text-align:center;font-size:.74rem;opacity:.6;margin-top:14px'>HOÀNG ANH COACHING · {config.VERSION_LABEL}</div>",
                unsafe_allow_html=True)


# ================================================================== HLV
def trang() -> None:
    from views.coach import _user
    u = _user()
    ui.hero("HỒ SƠ ĐĂNG KÝ", "Link hồ sơ trước khi lên giáo án",
            "Gửi link cho khách điền (không cần tài khoản, không thấy giáo án hay app). Hồ sơ về đây → bấm 1 nút là có khách mới, điền sẵn hết.")
    S = st.session_state
    ui.sec("🔗 Tạo link gửi khách")
    a, b, c = st.columns([1, 2, 1.2], vertical_alignment="bottom")
    goi = a.selectbox("Xưng hô", ["chị", "anh", "em", "bạn"])
    ten = b.text_input("Tên khách (để trống = link chung)", placeholder="VD Lan")
    if c.button("✨ Tạo link", type="primary", use_container_width=True):
        ma = dk.tao_link(ten, goi if ten.strip() else "", u["name"])
        if ma:
            S["dk_moi"] = ma
        else:
            st.error("Chưa tạo được — thử lại.")
    if S.get("dk_moi"):
        lk = dk.doc_link(S["dk_moi"]) or {}
        url = dk.link(S["dk_moi"])
        xg = (lk.get("goi") + " " + lk.get("ten")).strip() if lk.get("ten") else "bạn"
        st.success("Đã tạo link — bấm biểu tượng sao chép góc phải để gửi Zalo:")
        st.code(url, language=None)
        st.code(f"Chào {xg} 👋 Em là HLV Hoàng Anh. Để em thiết kế giáo án, thực đơn và lộ trình riêng cho {xg.split()[0] if xg != 'bạn' else 'bạn'}, "
                f"{xg.split()[0] if xg != 'bạn' else 'bạn'} dành 5–7 phút điền hồ sơ giúp em theo link này nhé:\n{url}\n"
                "Thông tin được bảo mật, chỉ em xem. Em sẽ gửi giáo án trong 24–48 giờ sau khi nhận hồ sơ 💪", language=None, wrap_lines=True)

    ds = dk.ho_so_moi(ca_cu=st.toggle("Xem cả hồ sơ đã xử lý", key="dk_cu"))
    ui.sec(f"📥 Hồ sơ khách gửi ({len(ds)})")
    if not ds:
        st.caption("Chưa có hồ sơ mới.")
    for key, v in ds:
        tt = {"moi": "🆕 Mới", "da_tao": "✅ Đã tạo khách", "luu_tru": "🗄 Lưu trữ"}.get(v.get("trang_thai"), "")
        with st.expander(f"{tt} · {v.get('ho_ten')} · {v.get('muc_tieu', '')} · gửi {str(v.get('gui_luc', ''))[:16]}"):
            for nhom, dong in dk.tom_tat(v):
                h = "".join(f"<tr><td style='color:#8b8577;padding:3px 10px 3px 0;white-space:nowrap;vertical-align:top'>{E(a_)}</td>"
                            f"<td style='padding:3px 0'>{E(str(b_))}</td></tr>" for a_, b_ in dong if str(b_ or "").strip() not in ("", "/10"))
                if h:
                    st.markdown(f"**{nhom}**<table style='font-size:.88rem;margin:2px 0 10px'>{h}</table>", unsafe_allow_html=True)
            x1, x2, x3 = st.columns(3)
            if v.get("trang_thai") == "moi":
                if x1.button("➕ Tạo khách từ hồ sơ", key=f"dkt_{key}", type="primary", use_container_width=True):
                    ma_kh = dk.tao_khach(v, u["name"])
                    if ma_kh and dk.danh_dau(key, v, "da_tao", u["name"], ma_kh):
                        st.toast(f"Đã tạo khách {v.get('ho_ten')} ({ma_kh}) — vào 👤 Khách & tài khoản để xếp gói, tài khoản.")
                        st.rerun()
                    st.error("Chưa tạo được — thử lại.")
                if x2.button("🗄 Lưu trữ", key=f"dkl_{key}", use_container_width=True):
                    dk.danh_dau(key, v, "luu_tru", u["name"])
                    st.rerun()
            elif v.get("ma_kh_tao"):
                x1.caption(f"Mã khách: {v['ma_kh_tao']}")
    with st.expander(f"🔗 Các link đã tạo ({len(dk.links())})"):
        for ma, lk in dk.links()[:40]:
            nhan = (lk.get("goi", "") + " " + lk.get("ten", "")).strip() or "Link chung"
            st.markdown(f"**{E(nhan)}** · {str(lk.get('tao', ''))[:16]}" + (" · ✅ đã gửi hồ sơ" if dk.da_gui(ma) else ""))
            st.code(dk.link(ma), language=None)
