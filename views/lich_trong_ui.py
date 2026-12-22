"""v5.9 (2026-12-13) — 🌐 LỊCH TRỐNG: trang công khai ?trong=<mã> hiển thị LỊCH CẢ TUẦN dạng cột ngày cạnh nhau (T2 → T7/CN,
phong cách Lịch dạy tuần Atlas — bỏ ma trận 90 ô): mỗi cột ngày xếp từ sáng đến tối các buổi đã kín kèm ảnh đại diện tròn 36px
+ ảnh HLV ở góc (ẩn tên/SĐT) xen kẽ các thẻ vàng ✓ CÒN TRỐNG theo khoảng giờ rõ ràng, bên dưới là khung bấm chọn giờ gọn nhẹ."""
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
.block-container{{max-width:1180px!important;padding-top:1rem!important}}
.lt-hero{{background:{NEN};border:1px solid {VIEN};border-top:2px solid {G};border-radius:22px;padding:22px 20px 18px;text-align:center;color:{NGA};margin:0 0 12px}}
.lt-brand{{display:inline-flex;align-items:center;justify-content:center;gap:12px}}
.lt-brand .lg{{width:52px;height:52px;border-radius:14px;display:block}}
.lt-brand .av-hlv{{width:52px;height:52px;border-radius:50%;object-fit:cover;border:2px solid {G};display:block}}
.lt-hero .k{{font-size:.66rem;letter-spacing:.24em;font-weight:800;color:{G};margin:10px 0 4px}}
.lt-hero h1{{font-size:1.48rem;font-weight:900;line-height:1.25;margin:0 0 6px;color:{NGA}!important}}
.lt-hero p{{color:#C7C0B2;font-size:.86rem;margin:0 auto;max-width:580px;line-height:1.5}}
.lt-cam{{display:flex;justify-content:center;gap:8px;flex-wrap:wrap;margin-top:12px;font-size:.74rem;color:{NGA}}}
.lt-cam span{{border:1px solid {VIEN};background:#1A1814;border-radius:99px;padding:4px 11px}}
.lt-proof{{background:#FAF6EB;border:1px solid #E5DCCA;border-radius:16px;padding:10px 16px;margin:0 0 12px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}}
.lt-proof .txt{{min-width:190px;flex:1}}
.lt-proof .tt{{font-size:.85rem;font-weight:800;color:#111111;line-height:1.3}}
.lt-proof .sub{{font-size:.74rem;color:#6B665C;margin-top:2px}}
.lt-avs{{display:flex;align-items:center;flex-wrap:nowrap}}
.lt-avs img,.lt-avs .more{{width:40px;height:40px;border-radius:50%;object-fit:cover;border:2px solid #FAF6EB;box-shadow:0 0 0 1.5px {G};margin-left:-9px;background:#1A1814;flex:0 0 auto}}
.lt-avs img:first-child{{margin-left:0}}
.lt-avs .more{{display:flex;align-items:center;justify-content:center;font-size:.72rem;font-weight:800;color:{G};background:{NEN}}}
.lt-week-wrap{{overflow-x:auto;-webkit-overflow-scrolling:touch;padding-bottom:6px;margin:8px 0 4px}}
.lt-week{{display:grid;gap:8px;align-items:stretch;min-width:100%}}
.lt-swipe{{display:none;text-align:center;font-size:.72rem;color:#8A8478;margin:0 0 6px}}
.lt-col{{background:#F3EFE6;border:1px solid #E5DCCA;border-top:3px solid transparent;border-radius:14px;padding:9px 8px;display:flex;flex-direction:column;gap:6px;min-width:0}}
.lt-col.hom{{background:#FBF5E6;border-top-color:{G}}}
.lt-col.qua{{opacity:.52}}
.lt-col .hd{{display:flex;justify-content:space-between;align-items:baseline;gap:4px;padding-bottom:6px;border-bottom:1px solid rgba(17,17,17,.08)}}
.lt-col .hd b{{font-size:.88rem;font-weight:900;color:#111111}}
.lt-col.hom .hd b{{color:#8A6A22}}
.lt-col .hd small{{font-size:.72rem;font-weight:600;color:#7A7467;margin-left:3px}}
.lt-col .hd i{{font-style:normal;font-size:.64rem;font-weight:800;padding:1px 7px;border-radius:99px;background:#FFF3CF;color:#7A5B14;white-space:nowrap}}
.lt-col .hd i.kin{{background:#E5DCCA;color:#6B665C}}
.lt-slot{{border-radius:10px;padding:7px 8px;display:flex;align-items:center;gap:8px;min-width:0;line-height:1.22}}
.lt-slot.tr{{background:#FFF8E6;border:1.5px solid {G}}}
.lt-slot.tr .ic{{width:24px;height:24px;border-radius:7px;background:{G};color:{NEN};display:flex;align-items:center;justify-content:center;font-size:.74rem;font-weight:900;flex:0 0 24px}}
.lt-slot.tr .g{{font-size:.78rem;font-weight:900;color:#111111;font-variant-numeric:tabular-nums}}
.lt-slot.tr .s{{font-size:.66rem;font-weight:700;color:#8A6A22;margin-top:1px}}
.lt-slot.ban{{background:#FFFFFF;border:1px solid rgba(17,17,17,.08);border-left:3px solid {G}}}
.lt-slot.ban .g{{font-size:.76rem;font-weight:800;color:#1C1B19;font-variant-numeric:tabular-nums}}
.lt-slot.ban .s{{font-size:.64rem;color:#7A7467;margin-top:1px}}
.lt-duo{{position:relative;width:36px;height:36px;flex:0 0 36px}}
.lt-duo .kh{{width:36px;height:36px;border-radius:50%;object-fit:cover;border:2px solid {G};display:block;background:#1A1814}}
.lt-duo .kh-ph{{width:36px;height:36px;border-radius:50%;border:1.5px solid #C9C2B4;background:#E8E2D4;color:#6B665C;display:flex;align-items:center;justify-content:center;font-size:.86rem}}
.lt-duo .hlv{{position:absolute;right:-4px;bottom:-3px;width:17px;height:17px;border-radius:50%;object-fit:cover;border:1.5px solid #FFFFFF;display:block;background:{NEN}}}
.lt-duo .hlv-t{{position:absolute;right:-4px;bottom:-3px;width:17px;height:17px;border-radius:50%;background:{NEN};color:{G};border:1.5px solid #FFFFFF;font-size:7px;font-weight:900;display:flex;align-items:center;justify-content:center}}
.lt-empty{{font-size:.72rem;color:#8A8478;text-align:center;padding:12px 4px;font-style:italic}}
.lt-lg{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:.75rem;color:#5E584C;margin:4px 2px 12px;align-items:center}}
.lt-lg span{{display:inline-flex;align-items:center;gap:6px}}.lt-lg b{{width:14px;height:14px;border-radius:4px;display:inline-block}}
.lt-lg .av-dot{{width:14px;height:14px;border-radius:50%;background:#111111;border:1.5px solid {G};display:inline-block}}
.lt-pick-row{{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin:10px 0 2px;padding-top:8px;border-top:1px solid #EAE4D7}}
.lt-pick-row b{{font-size:.92rem;font-weight:900;color:#111111}}
.lt-pick-row small{{font-size:.76rem;color:#8A6A22;font-weight:700}}
.lt-sel{{background:{NEN};border:1px solid {VIEN};border-left:4px solid {G};border-radius:16px;padding:14px 16px;color:{NGA};margin:14px 0 12px}}
.lt-sel .t{{font-size:.88rem;font-weight:800;color:{G};margin-bottom:6px}}
.lt-sel .chips{{display:flex;flex-wrap:wrap;gap:6px}}
.lt-sel .chips span{{background:#1E1B15;border:1px solid {VIEN};color:{NGA};border-radius:99px;padding:4px 10px;font-size:.76rem;font-weight:700}}
.lt-sel .empty{{font-size:.82rem;color:#A8A091}}
.lt-xong{{background:{NEN};border:1px solid {G};border-radius:26px;padding:34px 22px;text-align:center;color:{NGA};margin-top:10px}}
.lt-xong img{{width:68px;height:68px;border-radius:16px}}
.lt-xong h2{{color:{NGA}!important;font-weight:900;margin:12px 0 8px}}.lt-xong p{{color:#C7C0B2;line-height:1.6;margin:0 0 6px}}
.lt-xong a{{display:inline-block;margin-top:16px;background:{G};color:{NEN}!important;border-radius:99px;padding:12px 26px;font-weight:900;
  text-decoration:none!important}}
.lt-chu{{font-size:.8rem;color:#6B665C;margin:6px 0 10px;text-align:center}}
@media(max-width:860px){{
  .lt-swipe{{display:block}}
  .lt-week{{gap:6px}}
  .lt-col{{padding:7px 6px}}
  .lt-slot{{padding:6px 6px;gap:6px}}
  .lt-duo,.lt-duo .kh,.lt-duo .kh-ph{{width:32px;height:32px;flex:0 0 32px}}
}}
@media(max-width:600px){{
  .lt-hero{{padding:18px 14px 16px}}
  .lt-hero h1{{font-size:1.3rem}}
  .lt-avs img,.lt-avs .more{{width:34px;height:34px;margin-left:-8px}}
}}
html[data-hac-theme=dark] .lt-proof{{background:#1A1814;border-color:{VIEN}}}
html[data-hac-theme=dark] .lt-proof .tt{{color:{NGA}}}
html[data-hac-theme=dark] .lt-proof .sub,html[data-hac-theme=dark] .lt-lg,html[data-hac-theme=dark] .lt-chu{{color:#A8A091}}
html[data-hac-theme=dark] .lt-avs img,html[data-hac-theme=dark] .lt-avs .more{{border-color:#1A1814}}
html[data-hac-theme=dark] .lt-col{{background:#1A1814;border-color:{VIEN}}}
html[data-hac-theme=dark] .lt-col.hom{{background:#221D12;border-top-color:{G}}}
html[data-hac-theme=dark] .lt-col .hd{{border-bottom-color:#2E281F}}
html[data-hac-theme=dark] .lt-col .hd b{{color:{NGA}}}
html[data-hac-theme=dark] .lt-col.hom .hd b{{color:{G}}}
html[data-hac-theme=dark] .lt-col .hd small{{color:#A8A091}}
html[data-hac-theme=dark] .lt-col .hd i{{background:#342A14;color:{G}}}
html[data-hac-theme=dark] .lt-col .hd i.kin{{background:#24211B;color:#8A8478}}
html[data-hac-theme=dark] .lt-slot.tr{{background:#241E12;border-color:{G}}}
html[data-hac-theme=dark] .lt-slot.tr .g{{color:{NGA}}}
html[data-hac-theme=dark] .lt-slot.tr .s{{color:{G}}}
html[data-hac-theme=dark] .lt-slot.ban{{background:#111111;border-color:{VIEN};border-left-color:{G}}}
html[data-hac-theme=dark] .lt-slot.ban .g{{color:{NGA}}}
html[data-hac-theme=dark] .lt-slot.ban .s{{color:#A8A091}}
html[data-hac-theme=dark] .lt-duo .kh-ph{{background:#2A261E;border-color:{VIEN};color:#A8A091}}
html[data-hac-theme=dark] .lt-duo .hlv,html[data-hac-theme=dark] .lt-duo .hlv-t{{border-color:#111111}}
html[data-hac-theme=dark] .lt-pick-row{{border-top-color:#2E281F}}
html[data-hac-theme=dark] .lt-pick-row b{{color:{NGA}}}
html[data-hac-theme=dark] .lt-pick-row small{{color:{G}}}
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
    return (f'<div class="lt-proof"><div class="txt"><div class="tt">👥 Đang trực tiếp huấn luyện {so_k} học viên</div>'
            f'<div class="sub">{so_b} buổi 1-1 đã lên lịch · ô có ảnh là giờ HLV đang dạy (ẩn tên bảo mật)</div></div>'
            f'<div class="lt-avs">{avs}</div></div>')


def _duo_khach(anh: str, anh_hlv: str, hien_anh: bool) -> str:
    kh = (f'<img class="kh" src="{anh}" alt="">' if (hien_anh and anh)
          else '<div class="kh-ph">🏋️</div>')
    hlv = (f'<img class="hlv" src="{anh_hlv}" alt="">' if (hien_anh and anh_hlv)
           else '<span class="hlv-t">HA</span>')
    return f'<div class="lt-duo">{kh}{hlv}</div>'


def _lich_tuan(w0: date, K: dict, K0: dict, ban_ngay: dict, c: dict, hom: date, anh_hlv: str, hien_anh: bool, loc_buoi: str) -> str:
    """Lịch cả tuần dạng cột ngày cạnh nhau (T2 → T7/CN): mỗi cột xếp từ sáng tới tối buổi đã kín (kèm ảnh học viên) & khối vàng Trống."""
    ngay = [w0 + timedelta(days=j) for j in range(7) if j not in (c.get("nghi") or [])]
    if not ngay:
        return ""
    dai = int(c.get("phut") or 60)
    cols = []
    for d in ngay:
        qua = d < hom or d not in K
        ds = [] if qua else K[d]
        ban = ban_ngay.get(d, [])
        if loc_buoi != "Tất cả":
            a_, b_ = next((a, b) for ten_b, a, b in LT.BUOI if ten_b == loc_buoi)
            ds_f = [g for g in ds if a_ <= LT._ph(g) < b_]
            ban_f = [x for x in ban if x["tu"] < b_ and x["den"] > a_]
        else:
            ds_f, ban_f = ds, ban
        tl = LT.dong_thoi_gian(ds_f, ban_f, dai)
        kr = LT.khoang_trong(ds_f, dai)
        cls = (" hom" if d == hom else "") + (" qua" if qua else "")
        badge = ('<i class="kin">Đã qua</i>' if qua else
                 (f'<i>{len(kr)} trống</i>' if kr else
                  '<i>Nhắn Zalo</i>' if d >= hom and LT.con_gio_sap_toi(K0.get(d, []), d) else '<i class="kin">Kín</i>'))
        items_html = []
        for x in tl:
            if x["loai"] == "trong":
                items_html.append(f'<div class="lt-slot tr"><div class="ic">✓</div>'
                                  f'<div style="min-width:0"><div class="g">{E(x["nhan"])}</div>'
                                  f'<div class="s">Còn trống</div></div></div>')
            else:
                nhom = f" ({x['so']} HV)" if x.get("so", 1) > 1 else ""
                items_html.append(f'<div class="lt-slot ban">{_duo_khach(x.get("anh", ""), anh_hlv, hien_anh)}'
                                  f'<div style="min-width:0"><div class="g">{E(x["nhan"])}</div>'
                                  f'<div class="s">Đã có lịch{nhom}</div></div></div>')
        body = "".join(items_html) or '<div class="lt-empty">Không có lịch</div>'
        cols.append(f'<div class="lt-col{cls}"><div class="hd"><span><b>{LD.THU[d.weekday()]}</b>'
                    f'<small>{d:%d/%m}</small></span>{badge}</div>{body}</div>')
    lg_ban = ('<span><i class="av-dot"></i>Đã có học viên (ẩn tên)</span>' if hien_anh
              else '<span><b style="background:#C9C2B4;border:1px solid #A8A091"></b>Đã có lịch tập</span>')
    return (f'<div class="lt-week-wrap"><div class="lt-week" style="grid-template-columns:repeat({len(ngay)},minmax(136px,1fr))">{"".join(cols)}</div></div>'
            '<div class="lt-swipe">⇠ Vuốt ngang để so sánh các thứ trong tuần ⇢</div>'
            '<div class="lt-lg">'
            '<span><b style="background:#FFF8E6;border:1.5px solid #C8A458"></b>Khung giờ còn trống</span>'
            f'{lg_ban}</div>')


# ================================================================== KHÁCH (không đăng nhập)
def trang_khach(ma: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    db.tai_truoc(("KhachHang", "LichHen", "DinhDuong", "Anh", "HangCho"))
    c = LT.cai_dat()
    if db.loi():                                        # thiếu dữ liệu thì giờ bận sẽ hiện thành trống → không hiện lịch
        db.clear()
        st.info("Lịch đang tải chưa được, bạn mở lại sau ít phút hoặc nhắn Zalo HLV nhé.")
        st.link_button("💬 Nhắn HLV qua Zalo", ZALO)
        return
    hien_anh = bool(c.get("hien_anh"))
    logo = f'<img class="lg" src="data:image/png;base64,{pwa.logo_b64()}" alt="HA">'
    anh_hlv = ""
    try:
        anh_hlv = hinh.avatar_hlv() or LD.atlas_anh_hlv(LD.cai_dat()["ten_hlv"])
    except Exception:  # noqa: BLE001
        anh_hlv = ""
    av_hlv_html = f'<img class="av-hlv" src="{anh_hlv}" alt="HLV Hoàng Anh">' if anh_hlv else ""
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
    st.markdown(f'<div class="lt-hero"><div class="lt-brand">{logo}{av_hlv_html}</div>'
                '<div class="k">HOÀNG ANH COACHING</div><h1>Lịch tập 1 kèm 1<br>cùng HLV Hoàng Anh</h1>'
                '<p>Xem nhanh cả tuần bên dưới: <b>thẻ màu vàng ✓ là khung giờ còn trống</b>, '
                + ('thẻ có <b>ảnh học viên là giờ HLV đang dạy</b>. ' if hien_anh else 'thẻ trắng là giờ đã có lịch. ')
                + 'Chọn giờ thuận tiện ở bên dưới rồi để lại tên &amp; SĐT, HLV nhắn xác nhận qua Zalo trong ngày.</p>'
                f'<div class="lt-cam"><span>🏋️ Buổi {int(c.get("phut") or 60)} phút · 1 kèm 1</span><span>✅ Xác nhận qua Zalo</span>'
                '<span>🔄 Lịch thật cập nhật liên tục</span></div></div>', unsafe_allow_html=True)
    hom = db.now_vn().date()
    t0 = LD.tuan_dau(hom)
    so_tuan = max(1, min(4, int(c.get("tuan") or 2)))
    den_cuoi = t0 + timedelta(days=7 * (so_tuan + 1) - 1)
    with st.spinner("Đang tải lịch trống…"):
        items = LD.buoi_tuan(t0, den_cuoi)["items"]
        if db.loi():
            db.clear()
            st.info("Lịch đang tải chưa được, bạn mở lại sau ít phút hoặc nhắn Zalo HLV nhé.")
            return
        K = LT.khung(hom, t0 + timedelta(days=7 * so_tuan - 1), c, items=items)
        K0 = LT.khung(hom, den_cuoi, {**c, "bao_truoc": 0}, items=items)    # trống nhưng quá sát giờ để đặt trên link
        if not any(d < t0 + timedelta(days=7) for d in K):
            K.update(LT.khung(t0 + timedelta(days=7 * so_tuan), den_cuoi, c, items=items))
    if hien_anh:
        sp_html = _social_proof(LT.anh_khach_tuan(items, toi_da=10), hien_anh)
        if sp_html:
            st.markdown(sp_html, unsafe_allow_html=True)
    ban_ngay = LT.ban_theo_ngay(items, c)
    nhan = ["Tuần này", "Tuần sau"] + [f"Tuần {i + 1}" for i in range(2, so_tuan + 1)]
    tuan = [i for i in range(so_tuan + 1) if any(t0 + timedelta(days=7 * i) <= d < t0 + timedelta(days=7 * i + 7) for d in K)]
    tabs = st.tabs([f"{nhan[i]} · {t0 + timedelta(days=7 * i):%d/%m}" for i in tuan])
    dai = int(c.get("phut") or 60)
    luu_chon: dict[tuple, list[str]] = st.session_state.setdefault("_lt_sel", {})
    for i, tab in zip(tuan, tabs):
        with tab:
            w0 = t0 + timedelta(days=7 * i)
            loc_buoi = st.segmented_control("Lọc nhanh theo buổi", ["Tất cả", "Sáng", "Trưa", "Chiều", "Tối"],
                                            default="Tất cả", format_func=lambda x: BUOI_ICON.get(x, "✨ Cả ngày"),
                                            key=f"lt_loc_buoi_{i}") or "Tất cả"
            st.markdown(_lich_tuan(w0, K, K0, ban_ngay, c, hom, anh_hlv, hien_anh, loc_buoi), unsafe_allow_html=True)
            st.markdown("#### 👇 Bấm chọn giờ bạn muốn tập *(chọn được nhiều giờ)*")
            co = False
            for j in range(7):
                d = w0 + timedelta(days=j)
                if d < hom or d not in K:
                    continue
                ds = K[d]
                if loc_buoi != "Tất cả":
                    a_, b_ = next((a, b) for ten_b, a, b in LT.BUOI if ten_b == loc_buoi)
                    ds_loc = [g for g in ds if a_ <= LT._ph(g) < b_]
                else:
                    ds_loc = ds
                if not ds_loc:
                    continue
                co = True
                kr = " · ".join(LT.khoang_trong(ds_loc, dai))
                st.markdown(f'<div class="lt-pick-row"><b>{THU_DAI[d.weekday()]} · {d:%d/%m}</b>'
                            f'<small>✓ Trống {E(kr)}</small></div>', unsafe_allow_html=True)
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
                st.caption("Không có giờ trống ở khung buổi này — thử chọn buổi khác hoặc chuyển sang Tuần sau nhé.")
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
    _, giua_f, _ = st.columns([0.15, 1, 0.15])
    with giua_f:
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
    st.caption("Link công khai hiện **lịch cả tuần dạng cột (T2 → T7/CN)**: thẻ vàng ✓ là giờ trống, thẻ trắng là giờ đã kín, không hiện tên và ảnh học viên (bật ảnh ở cài đặt nếu học viên đã đồng ý). "
               "Khách chọn giờ + để lại tên, SĐT → hiện thông báo ở đầu trang này.")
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
        hien_anh = b.toggle("🖼️ Hiện ảnh học viên đang dạy", value=bool(c.get("hien_anh")), key="lt_anh",
                            help="Ai có link cũng thấy mặt học viên kèm giờ tập — chỉ bật khi học viên đã đồng ý")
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
