"""v5.8 (2026-12-13) — 🌐 LỊCH TRỐNG: trang công khai ?trong=<mã> cho khách tiềm năng chọn giờ tập (không đăng nhập,
không lộ tên khách khác) — lịch tuần gọn theo giờ tròn, hiện ảnh đại diện tròn các học viên đang dạy, tóm tắt khoảng giờ trống,
lọc theo buổi Sáng/Trưa/Chiều/Tối, hỗ trợ đầy đủ nền sáng & tối + cài đặt cho HLV ở trang Lịch dạy tuần."""
from __future__ import annotations

import html
from datetime import date, timedelta

import streamlit as st

from core import db, hinh, lich_day as LD, lich_trong as LT, pwa, store

E = html.escape
G, NEN, VIEN, NGA = "#C8A458", "#111111", "#3D331E", "#F5F2EB"
ZALO = "https://zalo.me/0566068768"
THU_DAI = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
BUOI_ICON = {"Sáng": "☀️ Sáng", "Trưa": "🌤 Trưa", "Chiều": "🌇 Chiều", "Tối": "🌙 Tối"}

CSS = f"""<style>
[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl],[data-testid=stExpandSidebarButton],header [data-testid=stLogo]{{display:none!important}}
.block-container{{max-width:780px!important;padding-top:1.1rem!important}}
.lt-hero{{background:{NEN};border:1px solid {VIEN};border-top:2px solid {G};border-radius:24px;padding:26px 20px 22px;text-align:center;color:{NGA};margin:0 0 12px}}
.lt-brand{{display:inline-flex;align-items:center;justify-content:center;gap:12px}}
.lt-brand .lg{{width:56px;height:56px;border-radius:14px;display:block}}
.lt-brand .av-hlv{{width:56px;height:56px;border-radius:50%;object-fit:cover;border:2px solid {G};display:block}}
.lt-hero .k{{font-size:.68rem;letter-spacing:.24em;font-weight:800;color:{G};margin:12px 0 6px}}
.lt-hero h1{{font-size:1.55rem;font-weight:900;line-height:1.25;margin:0 0 8px;color:{NGA}!important}}
.lt-hero p{{color:#C7C0B2;font-size:.88rem;margin:0 auto;max-width:520px;line-height:1.55}}
.lt-cam{{display:flex;justify-content:center;gap:8px;flex-wrap:wrap;margin-top:14px;font-size:.75rem;color:{NGA}}}
.lt-cam span{{border:1px solid {VIEN};background:#1A1814;border-radius:99px;padding:4px 11px}}
.lt-proof{{background:#FAF6EB;border:1px solid #E5DCCA;border-radius:18px;padding:12px 16px;margin:0 0 14px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}}
.lt-proof .txt{{min-width:180px;flex:1}}
.lt-proof .tt{{font-size:.84rem;font-weight:800;color:#111111;line-height:1.3}}
.lt-proof .sub{{font-size:.74rem;color:#6B665C;margin-top:2px}}
.lt-avs{{display:flex;align-items:center;flex-wrap:nowrap}}
.lt-avs img,.lt-avs .more{{width:38px;height:38px;border-radius:50%;object-fit:cover;border:2px solid #FAF6EB;box-shadow:0 0 0 1.5px {G};margin-left:-10px;background:#1A1814;flex:0 0 auto}}
.lt-avs img:first-child{{margin-left:0}}
.lt-avs .more{{display:flex;align-items:center;justify-content:center;font-size:.72rem;font-weight:800;color:{G};background:{NEN}}}
.lt-wrap{{background:#FFFFFF;border:1px solid #E5DCCA;border-radius:18px;padding:12px 12px 10px;margin:6px 0 12px}}
.lt-grid{{display:grid;gap:4px;font-variant-numeric:tabular-nums;align-items:center}}
.lt-grid .h{{font-size:.74rem;font-weight:800;text-align:center;color:#111111;line-height:1.2;padding:4px 2px 6px;border-radius:8px}}
.lt-grid .h.hom{{background:#FAF6EB;color:#8A6A22;border:1px solid {G}}}
.lt-grid .h small{{display:block;font-weight:600;color:#7A7467;font-size:.64rem;margin-top:1px}}
.lt-grid .g{{font-size:.7rem;font-weight:700;color:#6B665C;text-align:right;padding-right:6px}}
.lt-grid .c{{height:38px;border-radius:9px;font-size:.72rem;display:flex;align-items:center;justify-content:center;gap:4px;font-weight:800;overflow:hidden}}
.lt-grid .c.tr{{background:#FFF8E6;border:1.5px solid {G};color:#8A6A22}}
.lt-grid .c.tr .lbl{{display:inline}}
.lt-grid .c.tr30{{background:#FFFDF6;border:1.5px dashed {G};color:#9A7A2E;font-size:.68rem}}
.lt-grid .c.ban{{background:#F3EFE6;border:1px solid #E5DCCA;color:#8A8478}}
.lt-grid .c.ban img{{width:26px;height:26px;border-radius:50%;object-fit:cover;border:1.5px solid {G};display:block}}
.lt-grid .c.ban .dot{{width:8px;height:8px;border-radius:50%;background:#B8B0A0;display:inline-block}}
.lt-grid .c.ban .m{{font-size:.6rem;font-weight:700;color:#8A8478}}
.lt-grid .c.qua{{background:#F7F5F0;color:#CBC4B6}}
.lt-grid .c.trua{{background:repeating-linear-gradient(45deg,#F6F4EE,#F6F4EE 4px,#ECE7DC 4px,#ECE7DC 8px)}}
.lt-lg{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:.74rem;color:#5E584C;margin:10px 2px 2px;align-items:center}}
.lt-lg span{{display:inline-flex;align-items:center;gap:6px}}.lt-lg b{{width:14px;height:14px;border-radius:4px;display:inline-block}}
.lt-lg .av-dot{{width:14px;height:14px;border-radius:50%;background:#111111;border:1.5px solid {G};display:inline-block}}
.lt-daycard{{background:#FAF8F3;border:1px solid #E5DCCA;border-radius:14px;padding:10px 14px;margin:12px 0 6px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}}
.lt-daycard .d{{font-size:.94rem;font-weight:900;color:#111111}}
.lt-daycard .d small{{font-weight:600;color:#7A7467;font-size:.78rem;margin-left:6px}}
.lt-daycard .rg{{display:flex;flex-wrap:wrap;gap:5px}}
.lt-daycard .rg span{{background:#FFF8E6;border:1px solid {G};color:#7A5B14;font-size:.72rem;font-weight:800;padding:2px 9px;border-radius:99px}}
.lt-daycard.kin{{opacity:.62;padding:8px 14px}}
.lt-daycard.kin .rg span{{background:#EFECE4;border-color:#D9D2C3;color:#8A8478}}
.lt-sel{{background:{NEN};border:1px solid {VIEN};border-left:4px solid {G};border-radius:16px;padding:14px 16px;color:{NGA};margin:12px 0}}
.lt-sel .t{{font-size:.86rem;font-weight:800;color:{G};margin-bottom:6px}}
.lt-sel .chips{{display:flex;flex-wrap:wrap;gap:6px}}
.lt-sel .chips span{{background:#1E1B15;border:1px solid {VIEN};color:{NGA};border-radius:99px;padding:4px 10px;font-size:.76rem;font-weight:700}}
.lt-sel .empty{{font-size:.82rem;color:#A8A091}}
.lt-xong{{background:{NEN};border:1px solid {G};border-radius:26px;padding:34px 22px;text-align:center;color:{NGA};margin-top:10px}}
.lt-xong img{{width:68px;height:68px;border-radius:16px}}
.lt-xong h2{{color:{NGA}!important;font-weight:900;margin:12px 0 8px}}.lt-xong p{{color:#C7C0B2;line-height:1.6;margin:0 0 6px}}
.lt-xong a{{display:inline-block;margin-top:16px;background:{G};color:{NEN}!important;border-radius:99px;padding:12px 26px;font-weight:900;
  text-decoration:none!important}}
.lt-chu{{font-size:.8rem;color:#6B665C;margin:6px 0 10px;text-align:center}}
@media(max-width:560px){{
  .lt-hero{{padding:22px 14px 18px}}
  .lt-hero h1{{font-size:1.34rem}}
  .lt-wrap{{padding:9px 7px 8px}}
  .lt-grid{{gap:3px}}
  .lt-grid .g{{font-size:.62rem;padding-right:3px}}
  .lt-grid .h{{font-size:.66rem}}
  .lt-grid .c{{height:34px;border-radius:7px;font-size:.66rem}}
  .lt-grid .c.tr .lbl{{display:none}}
  .lt-grid .c.ban img{{width:23px;height:23px}}
  .lt-avs img,.lt-avs .more{{width:34px;height:34px;margin-left:-8px}}
}}
html[data-hac-theme=dark] .lt-proof{{background:#1A1814;border-color:{VIEN}}}
html[data-hac-theme=dark] .lt-proof .tt{{color:{NGA}}}
html[data-hac-theme=dark] .lt-proof .sub{{color:#A8A091}}
html[data-hac-theme=dark] .lt-avs img,html[data-hac-theme=dark] .lt-avs .more{{border-color:#1A1814}}
html[data-hac-theme=dark] .lt-wrap{{background:#161411;border-color:{VIEN}}}
html[data-hac-theme=dark] .lt-grid .h{{color:{NGA}}}
html[data-hac-theme=dark] .lt-grid .h.hom{{background:#241E12;color:{G};border-color:{G}}}
html[data-hac-theme=dark] .lt-grid .h small,html[data-hac-theme=dark] .lt-grid .g,html[data-hac-theme=dark] .lt-lg,html[data-hac-theme=dark] .lt-chu{{color:#A8A091}}
html[data-hac-theme=dark] .lt-grid .c.tr{{background:#241E12;border-color:{G};color:{G}}}
html[data-hac-theme=dark] .lt-grid .c.tr30{{background:#1D1911;border-color:{G};color:{G}}}
html[data-hac-theme=dark] .lt-grid .c.ban{{background:#201E1A;border-color:#2F2A20;color:#8A8478}}
html[data-hac-theme=dark] .lt-grid .c.ban .dot{{background:#595346}}
html[data-hac-theme=dark] .lt-grid .c.qua{{background:#13120F;color:#3A362E}}
html[data-hac-theme=dark] .lt-grid .c.trua{{background:repeating-linear-gradient(45deg,#181612,#181612 4px,#221F18 4px,#221F18 8px)}}
html[data-hac-theme=dark] .lt-daycard{{background:#1A1814;border-color:{VIEN}}}
html[data-hac-theme=dark] .lt-daycard .d{{color:{NGA}}}
html[data-hac-theme=dark] .lt-daycard .d small{{color:#A8A091}}
html[data-hac-theme=dark] .lt-daycard .rg span{{background:#241E12;border-color:{G};color:{G}}}
html[data-hac-theme=dark] .lt-daycard.kin .rg span{{background:#201E1A;border-color:#2F2A20;color:#8A8478}}
</style>"""


def _gio(g: str) -> str:
    return store.gio_s(g)


def _social_proof(info: dict, hien_anh: bool) -> str:
    if not hien_anh or not info.get("anhs"):
        return ""
    anhs = info["anhs"]
    du = max(0, int(info.get("tong_anh") or 0) - len(anhs))
    avs = "".join(f'<img src="{u}" alt="">' for u in anhs) + (f'<span class="more">+{du}</span>' if du else "")
    so_k = info.get("so_khach") or len(anhs)
    so_b = info.get("so_buoi") or 0
    return (f'<div class="lt-proof"><div class="txt"><div class="tt">👥 Đang trực tiếp đồng hành cùng {so_k} học viên</div>'
            f'<div class="sub">{so_b} buổi 1-1 đã lên lịch trong khung này · ô có ảnh là khung giờ đã kín (ẩn tên bảo mật)</div></div>'
            f'<div class="lt-avs">{avs}</div></div>')


# ================================================================== KHÁCH (không đăng nhập)
def trang_khach(ma: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    c = LT.cai_dat()
    hien_anh = bool(c.get("hien_anh", True))
    logo = f'<img class="lg" src="data:image/png;base64,{pwa.logo_b64()}" alt="HA">'
    av_hlv = ""
    if hien_anh:
        try:
            u_hlv = hinh.avatar_hlv()
            if u_hlv:
                av_hlv = f'<img class="av-hlv" src="{u_hlv}" alt="HLV Hoàng Anh">'
        except Exception:  # noqa: BLE001
            av_hlv = ""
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
    st.markdown(f'<div class="lt-hero"><div class="lt-brand">{logo}{av_hlv}</div>'
                '<div class="k">HOÀNG ANH COACHING</div><h1>Chọn giờ tập<br>cùng HLV Hoàng Anh</h1>'
                '<p>Ô <b>màu vàng ✓</b> là khung giờ còn trống — ô có <b>ảnh học viên</b> là khung giờ HLV đang dạy. '
                'Chọn các khung giờ thuận tiện rồi để lại tên &amp; SĐT, HLV nhắn xác nhận qua Zalo trong ngày.</p>'
                f'<div class="lt-cam"><span>🏋️ Buổi {int(c.get("phut") or 60)} phút · 1 kèm 1</span><span>✅ Xác nhận qua Zalo</span>'
                '<span>🔄 Lịch thật cập nhật liên tục</span></div></div>', unsafe_allow_html=True)
    hom = db.now_vn().date()
    t0 = LD.tuan_dau(hom)
    so_tuan = max(1, min(4, int(c.get("tuan") or 2)))
    den_cuoi = t0 + timedelta(days=7 * (so_tuan + 1) - 1)
    with st.spinner("Đang tải lịch trống…"):
        items = LD.buoi_tuan(t0, den_cuoi)["items"]
        K = LT.khung(hom, t0 + timedelta(days=7 * so_tuan - 1), c, items=items)
        if not any(d < t0 + timedelta(days=7) for d in K):          # tuần này hết ngày làm việc → mở thêm tuần kế tiếp
            K.update(LT.khung(t0 + timedelta(days=7 * so_tuan), den_cuoi, c, items=items))
    if hien_anh:
        sp_html = _social_proof(LT.anh_khach_tuan(items, toi_da=10), hien_anh)
        if sp_html:
            st.markdown(sp_html, unsafe_allow_html=True)
    ban_ngay = LT.ban_theo_ngay(items, c)
    nhan = ["Tuần này", "Tuần sau"] + [f"Tuần {i + 1}" for i in range(2, so_tuan + 1)]
    tuan = [i for i in range(so_tuan + 1) if any(t0 + timedelta(days=7 * i) <= d < t0 + timedelta(days=7 * i + 7) for d in K)]
    tabs = st.tabs([f"{nhan[i]} · {t0 + timedelta(days=7 * i):%d/%m}" for i in tuan])
    moc_h = LT.moc_gio_tron(c)
    K0 = LT.khung(min(K), max(K), {**c, "bao_truoc": -100000}, items=items) if K else {}
    dai = int(c.get("phut") or 60)
    luu_chon: dict[tuple, list[str]] = st.session_state.setdefault("_lt_sel", {})
    for i, tab in zip(tuan, tabs):
        with tab:
            _luoi(t0 + timedelta(days=7 * i), K, K0, ban_ngay, moc_h, c, hom, hien_anh)
            st.markdown("#### 👇 Bấm chọn giờ bạn muốn tập *(chọn được nhiều giờ)*")
            loc_buoi = st.segmented_control("Lọc nhanh theo buổi", ["Tất cả", "Sáng", "Trưa", "Chiều", "Tối"],
                                            default="Tất cả", format_func=lambda x: BUOI_ICON.get(x, "✨ Tất cả"),
                                            key=f"lt_loc_buoi_{i}") or "Tất cả"
            co = False
            for j in range(7):
                d = t0 + timedelta(days=7 * i + j)
                if d < hom or d not in K:
                    continue
                co = True
                ds = K[d]
                if loc_buoi != "Tất cả":
                    a_, b_ = next((a, b) for ten_b, a, b in LT.BUOI if ten_b == loc_buoi)
                    ds_loc = [g for g in ds if a_ <= LT._ph(g) < b_]
                else:
                    ds_loc = ds
                khoang = LT.khoang_trong(ds_loc, dai)
                hom_tag = " · Hôm nay" if d == hom else ""
                if not ds_loc:
                    ly_do = f"Hết giờ {loc_buoi.lower()}" if ds else "Đã kín lịch"
                    st.markdown(f'<div class="lt-daycard kin"><div class="d">{THU_DAI[d.weekday()]}'
                                f'<small>{d:%d/%m}{hom_tag}</small></div><div class="rg"><span>{E(ly_do)}</span></div></div>',
                                unsafe_allow_html=True)
                    continue
                rg_html = "".join(f"<span>✓ {E(r)}</span>" for r in khoang)
                st.markdown(f'<div class="lt-daycard"><div class="d">{THU_DAI[d.weekday()]}'
                            f'<small>{d:%d/%m}{hom_tag}</small></div><div class="rg">{rg_html}</div></div>',
                            unsafe_allow_html=True)
                for ten_b, a, b in LT.BUOI:
                    if loc_buoi != "Tất cả" and ten_b != loc_buoi:
                        continue
                    g_ = [g for g in ds_loc if a <= LT._ph(g) < b]
                    if not g_:
                        continue
                    k_sel = (d, ten_b)
                    mac = [g for g in luu_chon.get(k_sel, []) if g in g_]
                    sel = st.pills(BUOI_ICON[ten_b], g_, selection_mode="multi", default=mac,
                                   format_func=_gio, key=f"lt_{d}_{ten_b}")
                    luu_chon[k_sel] = list(sel or [])
            if not co:
                st.caption("Tuần này đã qua hết ngày làm việc — chuyển sang tab Tuần sau nhé.")
    chon: list[str] = []
    for d in sorted(K):
        if d < hom:
            continue
        for ten_b, _, _ in LT.BUOI:
            for g in luu_chon.get((d, ten_b), []):
                if g in K[d]:
                    chon.append(f"{THU_DAI[d.weekday()]} {d:%d/%m} · {_gio(g)}")
    if chon:
        chips = "".join(f"<span>{E(x)}</span>" for x in chon)
        st.markdown(f'<div class="lt-sel"><div class="t">✅ Bạn đã chọn {len(chon)} khung giờ</div>'
                    f'<div class="chips">{chips}</div></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="lt-sel"><div class="t">🗓 Chưa chọn khung giờ nào</div>'
                    '<div class="empty">Bấm vào các nút giờ trống ở trên (có thể chọn 2–3 khung để HLV dễ xếp lịch cố định hằng tuần).</div></div>',
                    unsafe_allow_html=True)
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
            st.session_state.pop("_lt_sel", None)
            st.session_state["_lt_xong"] = (ten.strip(), chon)
            st.rerun()
        else:
            st.error("Chưa gửi được, bạn thử lại hoặc nhắn Zalo HLV giúp mình nhé.")
    st.markdown(f'<div class="lt-chu">Hoặc nhắn trực tiếp: <a href="{ZALO}" target="_blank">Zalo HLV Hoàng Anh</a></div>',
                unsafe_allow_html=True)


def _o_gio(d: date, p: int, K: dict, K0: dict, ban_ngay: dict, trua: list[int], hom: date, hien_anh: bool) -> str:
    """1 ô theo giờ tròn [p, p+60): ưu tiên hiện ảnh học viên nếu đã kín; hiện vàng ✓ nếu còn trống."""
    g0, g30 = LT._g(p), LT._g(p + 30)
    if trua and len(trua) == 2 and trua[0] >= 0 and p < trua[1] and trua[0] < p + 60:
        return '<div class="c trua" title="Giờ nghỉ trưa"></div>'
    if d < hom or d not in K:
        # Ngày đã qua trong tuần: vẫn hiện ảnh mờ nhẹ nếu có buổi dạy để thấy lịch sống động, không thì để trống nhạt
        b_ = [x for x in ban_ngay.get(d, []) if x["tu"] < p + 60 and p < x["den"]]
        if b_ and hien_anh and b_[0].get("anh"):
            return f'<div class="c qua" style="opacity:.45" title="Đã hoàn thành"><img src="{b_[0]["anh"]}" style="width:22px;height:22px;border-radius:50%;object-fit:cover" alt=""></div>'
        return '<div class="c qua"></div>'
    if g0 in K[d]:
        return f'<div class="c tr" title="Còn trống lúc {E(_gio(g0))}">✓<span class="lbl"> Trống</span></div>'
    if g30 in K[d]:
        return f'<div class="c tr30" title="Còn trống từ {E(_gio(g30))}">✓ {E(_gio(g30))}</div>'
    b_ = [x for x in ban_ngay.get(d, []) if x["tu"] < p + 60 and p < x["den"]]
    if b_:
        anh = next((x["anh"] for x in b_ if x.get("anh")), "")
        if hien_anh and anh:
            them = f'<span class="m">+{len(b_) - 1}</span>' if len(b_) > 1 else ""
            return f'<div class="c ban" title="Đã có học viên đặt lịch"><img src="{anh}" alt="">{them}</div>'
        return '<div class="c ban" title="Đã có lịch tập"><span class="dot"></span></div>'
    if g0 in K0.get(d, []) or g30 in K0.get(d, []):
        return '<div class="c qua" title="Quá sát giờ tập"></div>'
    return '<div class="c ban" title="Đã có lịch tập"><span class="dot"></span></div>'


def _luoi(w0: date, K: dict, K0: dict, ban_ngay: dict, moc_h: list[int], c: dict, hom: date, hien_anh: bool) -> None:
    """Lịch tuần gọn theo giờ tròn (6h–20h): vàng ✓ = còn trống, ảnh tròn học viên = đã có lịch (không lộ tên)."""
    ngay = [w0 + timedelta(days=j) for j in range(7) if j not in (c.get("nghi") or [])]
    if not ngay:
        return
    trua = [LT._ph(t) for t in str(c.get("trua") or "").split("-")] if "-" in str(c.get("trua") or "") else []
    o = [f'<div class="lt-wrap"><div class="lt-grid" style="grid-template-columns:42px repeat({len(ngay)},minmax(0,1fr))"><div></div>']
    for d in ngay:
        cls = " hom" if d == hom else ""
        o.append(f'<div class="h{cls}">{LD.THU[d.weekday()]}<small>{d:%d/%m}</small></div>')
    for p in moc_h:
        o.append(f'<div class="g">{p // 60}h</div>')
        for d in ngay:
            o.append(_o_gio(d, p, K, K0, ban_ngay, trua, hom, hien_anh))
    o.append("</div>")
    lg_ban = ('<span><i class="av-dot"></i>Đã có học viên (ẩn tên)</span>' if hien_anh
              else '<span><b style="background:#F3EFE6;border:1px solid #D9D2C3"></b>Đã có lịch tập</span>')
    o.append('<div class="lt-lg">'
             '<span><b style="background:#FFF8E6;border:1.5px solid #C8A458"></b>Còn trống — chọn được</span>'
             '<span><b style="background:#FFFDF6;border:1.5px dashed #C8A458"></b>Trống từ :30</span>'
             f'{lg_ban}'
             '<span><b style="background:#F7F5F0;border:1px solid #E5DCCA"></b>Đã qua / sát giờ</span>'
             '</div></div>')
    st.markdown("".join(o), unsafe_allow_html=True)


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
    st.caption("Link công khai hiện **khung giờ còn trống** kèm ảnh đại diện tròn học viên đang dạy (không lộ tên / SĐT). "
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
        a, b = st.columns(2)
        bat = a.toggle("Bật link công khai", value=bool(c.get("bat")), key="lt_bat")
        hien_anh = b.toggle("🖼️ Hiện ảnh học viên đang dạy", value=bool(c.get("hien_anh", True)), key="lt_anh",
                            help="Hiện ảnh đại diện tròn của các học viên trên khung giờ đã kín & dải tổng quan (tuyệt đối không lộ tên / SĐT)")
        a, b = st.columns(2)
        if a.button("💾 Lưu cài đặt", type="primary", use_container_width=True, key="lt_luu"):
            moi = {**c, "tu": LD.gio_tu_chu(tu) or c["tu"], "den": LD.gio_tu_chu(den) or c["den"],
                   "trua": "-".join(LD.gio_tu_chu(x) for x in trua.split("-")) if "-" in trua else "",
                   "phut": phut, "nghi": [LD.THU.index(x) for x in nghi], "tuan": tuan, "bao_truoc": bt,
                   "bat": bat, "hien_anh": hien_anh}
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
