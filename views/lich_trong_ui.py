"""v5.7 (2026-12-13) — 🌐 LỊCH TRỐNG: trang công khai ?trong=<mã> cho khách tiềm năng chọn giờ tập (không đăng nhập,
không thấy tên khách khác) + phần cài đặt / yêu cầu cho HLV ở trang Lịch dạy tuần."""
from __future__ import annotations

import html
from datetime import timedelta

import streamlit as st

from core import db, lich_day as LD, lich_trong as LT, pwa, store

E = html.escape
G, NEN, VIEN, NGA = "#C8A458", "#111111", "#3D331E", "#F5F2EB"
ZALO = "https://zalo.me/0566068768"
THU_DAI = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]

CSS = f"""<style>
[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl],[data-testid=stExpandSidebarButton],header [data-testid=stLogo]{{display:none!important}}
.block-container{{max-width:760px!important}}
.lt-hero{{background:{NEN};border:1px solid {VIEN};border-radius:28px;padding:30px 22px 24px;text-align:center;color:{NGA};margin:0 0 14px}}
.lt-hero img{{width:72px;height:72px;border-radius:18px}}
.lt-hero .k{{font-size:.7rem;letter-spacing:.26em;font-weight:800;color:{G};margin:12px 0 6px}}
.lt-hero h1{{font-size:1.6rem;font-weight:900;line-height:1.25;margin:0 0 8px;color:{NGA}!important}}
.lt-hero p{{color:#BDB6A6;font-size:.9rem;margin:0 auto;max-width:500px;line-height:1.55}}
.lt-cam{{display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin-top:14px;font-size:.76rem;color:{NGA}}}
.lt-cam span{{border:1px solid {VIEN};border-radius:99px;padding:4px 11px}}
.lt-ngay{{display:flex;justify-content:space-between;align-items:baseline;margin:14px 0 2px;padding-top:10px;border-top:1px solid #E5DCCA}}
.lt-ngay b{{font-size:1rem;font-weight:900}}.lt-ngay small{{color:#8A8478;font-size:.78rem}}
.lt-kin{{font-size:.82rem;color:#A8A091;font-style:italic;margin:2px 0 6px}}
.lt-xong{{background:{NEN};border:1px solid {G};border-radius:28px;padding:36px 24px;text-align:center;color:{NGA};margin-top:10px}}
.lt-xong img{{width:70px;height:70px;border-radius:16px}}
.lt-xong h2{{color:{NGA}!important;font-weight:900;margin:12px 0 8px}}.lt-xong p{{color:#BDB6A6;line-height:1.6;margin:0 0 6px}}
.lt-xong a{{display:inline-block;margin-top:16px;background:{G};color:{NEN}!important;border-radius:99px;padding:12px 26px;font-weight:900;
  text-decoration:none!important}}
.lt-grid{{display:grid;gap:3px;margin:8px 0 6px;font-variant-numeric:tabular-nums}}
.lt-grid .h{{font-size:.68rem;font-weight:800;text-align:center;color:#1C1B19;line-height:1.15;padding-bottom:3px}}
.lt-grid .h small{{display:block;font-weight:500;color:#8A8478;font-size:.6rem}}
.lt-grid .g{{font-size:.62rem;color:#8A8478;text-align:right;padding-right:3px;line-height:22px}}
.lt-grid .c{{height:22px;border-radius:5px;font-size:.58rem;display:flex;align-items:center;justify-content:center;font-weight:700}}
.lt-grid .c.tr{{background:#FFF8E6;border:1.5px solid {G};color:#8A6A22}}
.lt-grid .c.ban{{background:#2B2A27;color:#8A8478}}
.lt-grid .c.qua{{background:#EFECE4;color:#C9C2B4}}
.lt-grid .c.nghi{{background:repeating-linear-gradient(45deg,#F3F1EC,#F3F1EC 4px,#E9E5DC 4px,#E9E5DC 8px)}}
.lt-lg{{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.74rem;color:#6B665C;margin:4px 0 10px}}
.lt-lg span{{display:inline-flex;align-items:center;gap:5px}}.lt-lg b{{width:14px;height:12px;border-radius:3px;display:inline-block}}
.lt-chu{{font-size:.78rem;color:#6B665C;margin:4px 0 8px}}
</style>"""


def _gio(g: str) -> str:
    return store.gio_s(g)


# ================================================================== KHÁCH (không đăng nhập)
def trang_khach(ma: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    c = LT.cai_dat()
    logo = f'<img src="data:image/png;base64,{pwa.logo_b64()}">'
    if not c.get("bat") or not c.get("ma") or ma != c["ma"]:
        st.markdown(f'<div class="lt-xong">{logo}<h2>Link đã hết hiệu lực</h2><p>Bạn nhắn HLV Hoàng Anh để nhận lịch trống mới nhất nhé.</p>'
                    f'<a href="{ZALO}" target="_blank">💬 Nhắn HLV qua Zalo</a></div>', unsafe_allow_html=True)
        return
    if st.session_state.get("_lt_xong"):
        ten, chon = st.session_state["_lt_xong"]
        st.markdown(f'<div class="lt-xong">{logo}<h2>Cảm ơn {E(ten)}!</h2><p>HLV Hoàng Anh đã nhận giờ bạn chọn:</p>'
                    f'<p style="color:{G};font-weight:800">{"<br>".join(E(x) for x in chon)}</p>'
                    '<p>HLV sẽ nhắn Zalo xác nhận giờ tập trong ngày. Giờ chỉ được giữ chỗ khi HLV xác nhận.</p>'
                    f'<a href="{ZALO}" target="_blank">💬 Nhắn HLV Hoàng Anh qua Zalo</a></div>', unsafe_allow_html=True)
        return
    st.markdown(f'<div class="lt-hero">{logo}<div class="k">HOÀNG ANH COACHING</div><h1>Chọn giờ tập<br>cùng HLV Hoàng Anh</h1>'
                '<p>Dưới đây là các khung giờ <b>còn trống</b> trong lịch dạy. Bấm chọn những giờ bạn có thể tập '
                '(chọn nhiều giờ để dễ xếp lịch cố định hằng tuần), để lại tên và số điện thoại — HLV nhắn xác nhận ngay trong ngày.</p>'
                f'<div class="lt-cam"><span>🏋️ Buổi {int(c.get("phut") or 60)} phút · 1 kèm 1</span><span>✅ Xác nhận qua Zalo</span>'
                '<span>🔄 Lịch cập nhật liên tục</span></div></div>', unsafe_allow_html=True)
    hom = db.now_vn().date()
    t0 = LD.tuan_dau(hom)
    so_tuan = max(1, min(4, int(c.get("tuan") or 2)))
    with st.spinner("Đang tải lịch trống…"):
        K = LT.khung(hom, t0 + timedelta(days=7 * so_tuan - 1), c)
    if not any(d < t0 + timedelta(days=7) for d in K):          # tuần này hết ngày làm việc → mở từ tuần sau, vẫn đủ số tuần
        K.update(LT.khung(t0 + timedelta(days=7 * so_tuan), t0 + timedelta(days=7 * so_tuan + 6), c))
    nhan = ["Tuần này", "Tuần sau"] + [f"Tuần {i + 1}" for i in range(2, so_tuan + 1)]
    tuan = [i for i in range(so_tuan + 1) if any(t0 + timedelta(days=7 * i) <= d < t0 + timedelta(days=7 * i + 7) for d in K)]
    tabs = st.tabs([f"{nhan[i]} · {t0 + timedelta(days=7 * i):%d/%m}" for i in tuan])
    chon: list[str] = []
    moc = LT.moc_gio(c)
    K0 = LT.khung(min(K), max(K), {**c, "bao_truoc": -100000}) if K else {}     # trống thật (kể cả giờ đã qua / quá gấp)
    for i, tab in zip(tuan, tabs):
        with tab:
            _luoi(t0 + timedelta(days=7 * i), K, K0, moc, c, hom)
            st.markdown("**Chọn giờ bạn muốn tập** (bấm vào giờ, chọn được nhiều giờ):")
            co = False
            for j in range(7):
                d = t0 + timedelta(days=7 * i + j)
                if d < hom or d not in K:
                    continue
                co = True
                ds = K[d]
                st.markdown(f'<div class="lt-ngay"><b>{THU_DAI[d.weekday()]}</b><small>{d:%d/%m/%Y} · '
                            f'{len(ds)} giờ trống</small></div>', unsafe_allow_html=True)
                if not ds:
                    st.markdown('<div class="lt-kin">Đã kín lịch</div>', unsafe_allow_html=True)
                    continue
                for ten_b, a, b in LT.BUOI:
                    g_ = [g for g in ds if a <= LT._ph(g) < b]
                    if not g_:
                        continue
                    sel = st.pills(ten_b, g_, selection_mode="multi", format_func=_gio, key=f"lt_{d}_{ten_b}")
                    chon += [f"{THU_DAI[d.weekday()]} {d:%d/%m} · {_gio(g)}" for g in (sel or [])]
            if not co:
                st.caption("Tuần này đã qua hết ngày làm việc — xem tuần sau nhé.")
    st.markdown("---")
    st.markdown(f"**Bạn đã chọn {len(chon)} giờ**" + (": " + " · ".join(chon) if chon else " — bấm vào giờ ở trên để chọn."))
    with st.form("lt_form"):
        ten = st.text_input("Tên của bạn *", placeholder="VD: Chị Lan")
        sdt = st.text_input("Số điện thoại / Zalo *", placeholder="09xx xxx xxx")
        gc = st.text_area("Ghi chú (không bắt buộc)", placeholder="VD: muốn tập 3 buổi/tuần, mục tiêu giảm mỡ…", height=80)
        ok = st.form_submit_button("📩 Gửi giờ mong muốn cho HLV", type="primary", use_container_width=True)
    if ok:
        so = "".join(ch for ch in sdt if ch.isdigit())
        if not ten.strip() or len(so) < 9:
            st.error("Bạn điền giúp tên và số điện thoại (ít nhất 9 số) nhé.")
        elif not chon:
            st.error("Bạn chọn ít nhất 1 giờ ở trên nhé.")
        elif LT.gui_yeu_cau(ten, sdt, chon, gc):
            st.session_state["_lt_xong"] = (ten.strip(), chon)
            st.rerun()
        else:
            st.error("Chưa gửi được, bạn thử lại hoặc nhắn Zalo HLV giúp mình nhé.")
    st.markdown(f'<div class="lt-chu">Hoặc nhắn trực tiếp: <a href="{ZALO}" target="_blank">Zalo HLV Hoàng Anh</a></div>',
                unsafe_allow_html=True)


def _luoi(w0, K: dict, K0: dict, moc: list[str], c: dict, hom) -> None:
    """Lịch tuần dạng bảng: cột = ngày, hàng = giờ bắt đầu; vàng = trống, đen = đã có lịch (không hiện tên)."""
    ngay = [w0 + timedelta(days=j) for j in range(7) if j not in (c.get("nghi") or [])]
    if not ngay:
        return
    o = [f'<div class="lt-grid" style="grid-template-columns:38px repeat({len(ngay)},minmax(0,1fr))"><div></div>']
    o += [f'<div class="h">{LD.THU[d.weekday()]}<small>{d:%d/%m}</small></div>' for d in ngay]
    for g in moc:
        o.append(f'<div class="g">{E(_gio(g))}</div>')
        for d in ngay:
            if d < hom or d not in K:
                o.append('<div class="c qua"></div>')
            elif g in K[d]:
                o.append('<div class="c tr">Trống</div>')
            elif g in K0.get(d, []):
                o.append('<div class="c qua"></div>')
            else:
                o.append('<div class="c ban">Có lịch</div>')
    o.append("</div>")
    st.markdown("".join(o), unsafe_allow_html=True)
    st.markdown('<div class="lt-lg"><span><b style="background:#FFF8E6;border:1.5px solid #C8A458"></b>Còn trống — chọn được</span>'
                '<span><b style="background:#2B2A27"></b>Đã có lịch tập</span><span><b style="background:#EFECE4"></b>Đã qua / quá gấp</span>'
                f'</div>', unsafe_allow_html=True)


# ================================================================== HLV (trong trang Lịch dạy tuần)
def thong_bao_hlv(nguoi: str) -> None:
    yc = LT.yeu_cau()
    if not yc:
        return
    with st.container(border=True):
        st.markdown(f"#### 🔔 {len(yc)} khách tiềm năng chọn giờ tập")
        for k, v in yc[:10]:
            a, b = st.columns([4, 1], vertical_alignment="center")
            so = "".join(ch for ch in str(v.get("sdt", "")) if ch.isdigit())
            a.markdown(f"**{E(v.get('ten', ''))}** · [{E(v.get('sdt', ''))}](https://zalo.me/{so}) · "
                       f"<span style='font-size:.78rem;color:#8A8478'>{E(str(v.get('gui_luc', ''))[:16])}</span>  \n"
                       + " · ".join(E(x) for x in v.get("chon") or [])
                       + (f"  \n_{E(v.get('ghi_chu'))}_" if v.get("ghi_chu") else ""), unsafe_allow_html=True)
            if b.button("Đã liên hệ", key=f"ltx_{k}", use_container_width=True):
                LT.danh_dau(k, v, "da_lien_he", nguoi)
                st.rerun()


def cai_dat_hlv(nguoi: str) -> None:
    ui_ = __import__("core.ui", fromlist=["x"])
    ui_.sec("🌐 Lịch trống cho khách tiềm năng")
    c = LT.cai_dat()
    st.caption("Link công khai chỉ hiện **giờ còn trống** (tính từ lịch dạy ở trên), không lộ tên khách. "
               "Khách tiềm năng chọn giờ + để lại tên, SĐT → hiện thông báo ở đầu trang này.")
    if c.get("bat") and c.get("ma"):
        url = LT.link(c["ma"])
        st.code(url, language=None)
        st.link_button("👁 Xem trang khách thấy", url, use_container_width=False)
        st.code("Chào anh/chị, em gửi lịch trống của em tuần này và tuần sau ạ. Anh/chị bấm chọn giờ thuận tiện, "
                f"để lại tên + SĐT là em nhắn xác nhận ngay trong ngày nhé 💪\n{url}", language=None)
    with st.expander("⚙️ Cài đặt lịch trống", expanded=not c.get("ma")):
        a, b = st.columns(2)
        tu = a.text_input("Bắt đầu nhận khách từ", c["tu"], key="lt_tu", help="VD 06:00")
        den = b.text_input("Đến (giờ kết thúc buổi cuối)", c["den"], key="lt_den", help="VD 21:00")
        a, b = st.columns(2)
        trua = a.text_input("Giờ nghỉ (bỏ trống nếu không)", c.get("trua") or "", key="lt_trua", placeholder="VD 12:00-13:30")
        phut = b.selectbox("Độ dài 1 buổi", [45, 60, 75, 90], index=[45, 60, 75, 90].index(int(c.get("phut") or 60)), key="lt_ph",
                           format_func=lambda x: f"{x} phút")
        nghi = st.pills("Ngày nghỉ (không nhận khách)", LD.THU, selection_mode="multi",
                        default=[LD.THU[i] for i in c.get("nghi") or []], key="lt_nghi") or []
        a, b = st.columns(2)
        tuan = a.selectbox("Hiện bao nhiêu tuần", [1, 2, 3, 4], index=int(c.get("tuan") or 2) - 1, key="lt_tuan")
        bt = b.selectbox("Khách chọn trước ít nhất", [0, 2, 6, 12, 24], index=[0, 2, 6, 12, 24].index(int(c.get("bao_truoc") or 12))
                         if int(c.get("bao_truoc") or 12) in [0, 2, 6, 12, 24] else 3, key="lt_bt", format_func=lambda x: f"{x} giờ")
        bat = st.toggle("Bật link công khai", value=bool(c.get("bat")), key="lt_bat")
        a, b = st.columns(2)
        if a.button("💾 Lưu cài đặt", type="primary", use_container_width=True, key="lt_luu"):
            moi = {**c, "tu": LD.gio_tu_chu(tu) or c["tu"], "den": LD.gio_tu_chu(den) or c["den"],
                   "trua": "-".join(LD.gio_tu_chu(x) for x in trua.split("-")) if "-" in trua else "",
                   "phut": phut, "nghi": [LD.THU.index(x) for x in nghi], "tuan": tuan, "bao_truoc": bt, "bat": bat}
            if not moi.get("ma"):
                import secrets
                moi["ma"] = secrets.token_urlsafe(6).replace("-", "x").replace("_", "y")
            if LT.luu(moi, nguoi):
                st.rerun()
            st.error("Chưa lưu được, thử lại.")
        if c.get("ma") and b.button("🔄 Đổi link mới (link cũ hết hiệu lực)", use_container_width=True, key="lt_doi"):
            LT.tao_ma(nguoi)
            st.rerun()
    da = LT.yeu_cau(ca_cu=True)
    cu = [(k, v) for k, v in da if v.get("trang_thai") != "moi"]
    if cu:
        with st.expander(f"Khách tiềm năng đã liên hệ · {len(cu)}"):
            for k, v in cu[:30]:
                st.markdown(f"**{E(v.get('ten', ''))}** · {E(v.get('sdt', ''))} · " + " · ".join(E(x) for x in v.get("chon") or []))
