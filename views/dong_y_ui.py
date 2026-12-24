"""v5.12 (2026-12-24) — giao diện đồng ý dữ liệu: khách tự chọn (cổng khách / link riêng) + trang HLV theo dõi."""
from __future__ import annotations

import streamlit as st

from core import config, db, dong_y as dy, hinh, pwa, store, ui
from core.ui import E

NHAN = {True: "✅ Đồng ý", False: "🚫 Không / đã rút", None: "⏳ Chưa trả lời"}


def _ngay(s: str) -> str:
    s = str(s or "")
    return f"{s[8:10]}/{s[5:7]}/{s[:4]} {s[11:16]}" if len(s) >= 16 else s


def _bao_hlv(k: dict, doi: dict[str, bool]) -> None:
    """Khách vừa đổi lựa chọn → email HLV (chạy nền, lỗi mail không ảnh hưởng khách)."""
    from core import mail
    dong = "".join(f"<li>{E(dy.MUC[m][0])}: <b>{E(NHAN[v])}</b></li>" for m, v in doi.items())
    them = ""
    if doi.get("quang_ba") is False:
        them += "<p>Ảnh thành quả gắn với khách này đã tự ẩn trong app. Nếu đã đăng ở Facebook, Instagram, TikTok thì anh gỡ tay.</p>"
    if doi.get("anh") is False:
        them += "<p>App đã ngừng nhận ảnh cơ thể mới của khách. Ảnh cũ chưa bị xoá, anh hỏi khách có muốn xoá không.</p>"
    if doi.get("suc_khoe") is False:
        them += "<p>Dữ liệu sức khoẻ chưa bị xoá. Anh liên hệ khách để thống nhất cách xử lý.</p>"
    mail.gui_nen(f"Khách {k.get('ho_ten', '')} vừa đổi lựa chọn dữ liệu", f"<p><b>{E(k.get('ho_ten', ''))}</b>:</p><ul>{dong}</ul>{them}")


def chon(k: dict, cach: str, nguoi: str, khoa: str) -> bool:
    """3 ô chọn + nút lưu. Chỉ ghi mục có thay đổi. Trả True nếu vừa lưu xong."""
    tt = dy.trang_thai(k["ma"])
    moi = {}
    for m, (ten, nd) in dy.MUC.items():
        with st.container(border=True):
            moi[m] = st.checkbox(f"**{ten}**", value=tt[m] is True, key=f"dy_{khoa}_{m}")
            st.caption(nd)
    doi = {m: v for m, v in moi.items() if v != tt[m]}
    lan_dau = any(v is None for v in tt.values())
    if st.button("Lưu lựa chọn", type="primary", use_container_width=True, key=f"dy_{khoa}_luu", disabled=not doi):
        if all([dy.ghi(k["ma"], m, v, cach, nguoi) for m, v in doi.items()]):
            rut = {m: v for m, v in doi.items() if not v and (tt[m] is True or m == "suc_khoe")}
            if rut:
                _bao_hlv(k, rut)
            return True
        st.error("Chưa lưu được — kiểm tra mạng rồi bấm lại giúp HLV nhé.")
    if lan_dau:
        st.caption("Bỏ trống mục nào nghĩa là không đồng ý mục đó. Có thể đổi lại bất cứ lúc nào.")
    return False


def cho_khach(k: dict, nguoi: str) -> None:
    """Trong trang Hồ sơ của cổng khách."""
    st.divider()
    ui.sec("🔒 Dữ liệu của tôi")
    from core import auth
    if (auth.current_user() or {}).get("role") != "client":       # HLV đang "xem như khách": không được bấm thay khách
        for m, v in dy.trang_thai(k["ma"]).items():
            st.markdown(f"- {dy.MUC[m][0]}: {NHAN[v]}")
        st.caption("Chế độ xem như khách: chỉ khách mới đổi được ở đây. Ghi hộ khách ở trang 🔒 Đồng ý dữ liệu.")
        return
    if chon(k, "Cổng khách", nguoi, f"k{k['ma']}"):
        st.toast("Đã lưu lựa chọn")
        st.rerun()
    ls = dy.lich_su(k["ma"])
    if ls:
        with st.expander("Các lần đã chọn"):
            for v in ls[:20]:
                st.markdown(f"- {_ngay(v.get('luc'))} · {dy.MUC.get(v.get('muc'), ('?',))[0]}: {NHAN[bool(v.get('gia_tri'))]}")


def trang_link(token: str) -> None:
    """Link riêng ?dy=<token> — không cần tài khoản, không thấy gì khác của app."""
    from views import dang_ky_ui as dkui
    st.markdown(dkui.CSS, unsafe_allow_html=True)
    k = dy.khach_cua_link(token)
    logo = f'<img src="data:image/png;base64,{pwa.logo_b64()}" style="width:70px;height:70px;border-radius:16px">'
    if db.loi():
        st.error("Mạng đang chập chờn, bạn tải lại trang sau ít phút giúp HLV nhé.")
        return
    if not k:
        st.markdown(f'<div class="dk-xong">{logo}<h2>Link không còn hiệu lực</h2><p>Bạn nhắn HLV Hoàng Anh để nhận link mới nhé.</p></div>',
                    unsafe_allow_html=True)
        return
    goi, _ = store.xung(k)
    if st.session_state.get("dy_xong") == token:
        st.markdown(f'<div class="dk-xong">{logo}<h2>Đã lưu, cảm ơn {E(goi)}</h2><p>Muốn đổi lại lúc nào thì mở lại chính link này.</p></div>',
                    unsafe_allow_html=True)
        if st.button("Xem lại lựa chọn"):
            st.session_state.pop("dy_xong")
            st.rerun()
        return
    st.markdown(f'<div class="dk-hero">{logo}<div class="t">HOÀNG ANH COACHING</div><h1>Dữ liệu của {E(goi)}</h1>'
                "<p>Chọn những gì bạn đồng ý để HLV lưu và dùng. Mục nào không thích thì bỏ trống, việc tập vẫn như bình thường.</p></div>",
                unsafe_allow_html=True)
    if chon(k, "Link xác nhận", "khach_link", f"l{k['ma']}"):
        st.session_state["dy_xong"] = token
        st.rerun()
    st.markdown(f"<div style='text-align:center;font-size:.74rem;opacity:.6;margin-top:14px'>HOÀNG ANH COACHING · {config.VERSION_LABEL}</div>",
                unsafe_allow_html=True)


def tu_choi_anh(ma: str) -> bool:
    """True nếu khách KHÔNG đồng ý chụp ảnh → nơi gọi ẩn ô tải ảnh. Khách chưa trả lời thì vẫn dùng bình thường."""
    if ma not in dy.da_tu_choi("anh"):
        return False
    st.warning("Khách không đồng ý lưu ảnh cơ thể, nên app không nhận ảnh mới. Khách đổi lại được ở mục Hồ sơ hoặc link xác nhận.")
    return True


# ================================================================== HLV
def trang() -> None:
    from views.coach import _user
    u = _user()
    ui.hero("ĐỒNG Ý DỮ LIỆU", "Khách đã đồng ý những gì",
            "Mỗi lần đồng ý hoặc rút lại đều lưu ngày giờ và đúng câu khách đã đọc. Khách chưa trả lời vẫn dùng app bình thường.")
    DS = store.clients(ca_ngung=False)
    if not DS:
        st.info("Chưa có khách.")
        return
    TT = {k["ma"]: dy.trang_thai(k["ma"]) for k in DS}
    chua = dy.chua_xac_nhan(DS)
    ui.tiles([(str(len(DS) - len(chua)), "Đã trả lời", f"trên {len(DS)} khách đang tập"), (str(len(chua)), "Chưa trả lời", "gửi link bên dưới"),
              (str(sum(1 for t in TT.values() if t["quang_ba"])), "Cho dùng ảnh giới thiệu", "")])
    rut = dy.da_tu_choi("quang_ba")
    if rut and any(not t.get("ma_kh") for t in hinh.transforms()):
        ten = ", ".join(k["ho_ten"] for k in store.clients() if k["ma"] in rut)
        st.warning(f"**{ten}** không đồng ý dùng ảnh giới thiệu, nhưng có ca thành quả chưa gắn với khách nào nên app không tự ẩn được. "
                   "Vào 🏆 Hồ sơ HLV & thành quả → sửa từng ca → chọn khách.")
    import pandas as pd
    st.dataframe(pd.DataFrame([{"Khách": k["ho_ten"], "Sức khoẻ": NHAN[TT[k["ma"]]["suc_khoe"]], "Ảnh theo dõi": NHAN[TT[k["ma"]]["anh"]],
                                "Giới thiệu": NHAN[TT[k["ma"]]["quang_ba"]]} for k in chua + [x for x in DS if x not in chua]]),
                 hide_index=True, use_container_width=True)
    by = {k["ma"]: k for k in chua + [x for x in DS if x not in chua]}
    ma = st.selectbox("Chọn khách", list(by), format_func=lambda m: f"{by[m]['ho_ten']} · {'chưa trả lời' if TT[m]['suc_khoe'] is None else 'đã trả lời'}")
    k = by[ma]
    a, b = st.columns(2)
    with a:
        ui.sec("Gửi link cho khách tự chọn")
        if st.button("✨ Soạn tin Zalo", type="primary", use_container_width=True, key=f"dy_tin_{ma}"):
            st.session_state["dy_link"] = (ma, dy.tao_link(ma, u["name"]))
        lk = st.session_state.get("dy_link")
        if lk and lk[0] == ma:
            if lk[1]:
                st.code(dy.tin_zalo(k, lk[1]), language=None, wrap_lines=True)
            else:
                st.error("Chưa tạo được link — thử lại.")
    with b:
        ui.sec("Ghi hộ khi khách trả lời ngoài app")
        with st.form(f"dy_ho_{ma}"):
            m = st.selectbox("Mục", list(dy.MUC), format_func=lambda x: dy.MUC[x][0])
            v = st.radio("Khách trả lời", [True, False], format_func=lambda x: "Đồng ý" if x else "Không / rút lại", horizontal=True, index=None)
            c = st.selectbox("Bằng cách nào", dy.CACH_HLV)
            if st.form_submit_button("Ghi lại", use_container_width=True):
                if v is None:
                    st.error("Chọn khách trả lời thế nào.")
                elif dy.ghi(ma, m, v, c, u["name"]):
                    st.toast("Đã ghi")
                    st.rerun()
                else:
                    st.error("Chưa lưu được — thử lại.")
        st.caption("Giữ lại tin nhắn hoặc giấy ký để đối chiếu khi cần.")
    ls = dy.lich_su(ma)
    with st.expander(f"Lịch sử của {k['ho_ten']} ({len(ls)})"):
        for x in ls:
            st.markdown(f"- **{_ngay(x.get('luc'))}** · {dy.MUC.get(x.get('muc'), ('?',))[0]}: {NHAN[bool(x.get('gia_tri'))]} · "
                        f"{x.get('cach', '')} · ghi bởi {x.get('_nguoi', '')} · nội dung {x.get('phien_ban', '')}")
