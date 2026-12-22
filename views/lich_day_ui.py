"""v5.4.1 (2026-12-13): ảnh khách + ảnh HLV ở góc như Atlas. v5.4 (2026-12-13) — 🗓 LỊCH DẠY TUẦN (chỉ HLV thấy): lịch tuần kiểu Atlas, chỉ buổi HLV dạy.
Nguồn: Google Calendar phòng Atlas (lọc theo tên HLV) + lịch trong app. Xem core/lich_day.py."""
from __future__ import annotations

import html
from datetime import timedelta

import streamlit as st

from core import db, lich_day as LD, store, ui

E = html.escape
VANG, XANH = "#C8A458", "#5B7A99"

CSS = """<style>
.ld-week{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:8px;margin:6px 0 8px}
.ld-day{background:#F3EFE6;border-radius:12px;padding:8px 7px;min-height:150px;border-top:3px solid transparent}
.ld-day.hom{background:#FBF5E6;border-top-color:#C8A458}
.ld-day .h{font-weight:800;font-size:.82rem;margin-bottom:6px;color:#1C1B19;display:flex;justify-content:space-between}
.ld-day.hom .h{color:#9A7A2E}
.ld-day .h small{font-weight:500;color:#8A8478}
.ld-day .h i{font-style:normal;font-weight:700;font-size:.7rem;background:#111111;color:#F5F2EB;border-radius:999px;padding:0 7px}
.ld-chip{background:#FFFFFF;border:1px solid rgba(17,17,17,.08);border-left:4px solid #C8A458;border-radius:10px;padding:7px 8px 6px;
  margin:0 0 7px;line-height:1.25;box-shadow:0 2px 8px -6px rgba(20,16,8,.25)}
.ld-chip .r{display:flex;align-items:center;gap:7px}
.ld-av{border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.74rem;font-weight:800;color:#111111}
.ld-chip .r{gap:10px!important}
.ld-chip .g{font-weight:800;font-size:.8rem;color:#111111;font-variant-numeric:tabular-nums}
.ld-chip .n{font-size:.76rem;font-weight:600;color:#1C1B19;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;word-break:break-word}
.ld-chip .f{display:flex;justify-content:space-between;gap:4px;margin-top:5px;padding-top:4px;border-top:1px solid rgba(17,17,17,.06);
  font-size:.62rem;color:#6B665C;white-space:nowrap}
.ld-chip.da_tap{border-left-color:#2E7D4F}
.ld-chip.da_qua{opacity:.72}
.ld-chip.huy{background:#F3F1EC;border-left-color:#C9C2B4;opacity:.6}
.ld-chip.huy .n,.ld-chip.huy .g{text-decoration:line-through}
.ld-chip.ngoai{border-left-color:#5B7A99}
.ld-empty{font-size:.7rem;color:#A8A091;text-align:center;padding-top:18px}
.ld-lg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.74rem;color:#6B665C;margin:2px 0 8px}
.ld-lg span{display:inline-flex;align-items:center;gap:5px}
.ld-lg b{width:12px;height:12px;border-radius:3px;display:inline-block}
.ld-src{font-size:.82rem;color:#4A4740;margin:2px 0 6px}
.ld-hn{display:flex;gap:8px;overflow-x:auto;padding:2px 0 8px}
.ld-hn .c{flex:0 0 auto;background:#111111;color:#F5F2EB;border-radius:12px;padding:8px 12px;min-width:112px}
.ld-hn .c b{display:block;color:#C8A458;font-size:.95rem;font-variant-numeric:tabular-nums}
.ld-hn .c span{font-size:.8rem;font-weight:600}
.st-key-ld_nav [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:6px!important}
.st-key-ld_nav [data-testid="stColumn"]{min-width:0!important;width:auto!important;flex:1 1 0!important}
.st-key-ld_nav button{padding-left:4px!important;padding-right:4px!important;white-space:nowrap}
@media (max-width:900px){.ld-week{grid-template-columns:repeat(2,minmax(0,1fr))}.ld-day{min-height:90px}}
html[data-hac-theme=dark] .ld-day{background:#1A1814}
html[data-hac-theme=dark] .ld-day.hom{background:#221D12}
html[data-hac-theme=dark] .ld-day .h{color:#F5F2EB}
html[data-hac-theme=dark] .ld-day .h i{background:#C8A458;color:#111111}
html[data-hac-theme=dark] .ld-chip{background:#111111;border-color:#3D331E}
html[data-hac-theme=dark] .ld-chip .g,html[data-hac-theme=dark] .ld-chip .n{color:#F5F2EB}
html[data-hac-theme=dark] .ld-chip .f{color:#A8A091;border-top-color:#3D331E}
html[data-hac-theme=dark] .ld-chip.huy{background:#1A1814}
html[data-hac-theme=dark] .ld-src,html[data-hac-theme=dark] .ld-lg{color:#A8A091}
</style>"""

NHAN = {"da_tap": "✓ đã tập", "xong": "✓ đã tập", "huy": "nghỉ", "da_qua": "đã qua", "hom_nay": "hôm nay", "sap_toi": ""}


def _tat(ten: str) -> str:
    w = LD.bo_xung_ho(LD.norm(ten)).split() or ["?"]
    return w[-1][:1].upper() + (w[-2][:1].upper() if len(w) > 1 and len(w[-1]) < 3 else "")


def _duo(x: dict, col: str, anh_hlv: str, size: int = 34) -> str:
    """Ảnh khách + ảnh nhỏ HLV ở góc (giống Atlas)."""
    nho = max(int(size * 0.5), 15)
    if x.get("anh"):
        kh = (f'<img src="{x["anh"]}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;'
              f'border:2px solid {col};display:block" alt="">')
    else:
        kh = (f'<div class="ld-av" style="width:{size}px;height:{size}px;background:{col}">'
              f'{E(_tat(x["ho_ten"] if x.get("ho_ten") else x["ten"]))}</div>')
    hlv = (f'<img src="{anh_hlv}" style="width:{nho}px;height:{nho}px;border-radius:50%;object-fit:cover;border:1.5px solid #fff;'
           f'display:block;box-shadow:0 1px 3px rgba(0,0,0,.25)" alt="">' if anh_hlv else
           f'<div style="width:{nho}px;height:{nho}px;border-radius:50%;background:#111111;color:#C8A458;border:1.5px solid #fff;'
           f'font-size:{nho * .42:.0f}px;font-weight:800;display:grid;place-items:center">HA</div>')
    return (f'<div style="position:relative;width:{size}px;height:{size}px;flex:0 0 {size}px">{kh}'
            f'<div style="position:absolute;right:-{nho // 3}px;bottom:-{nho // 4}px">{hlv}</div></div>')


def _chip(x: dict, anh_hlv: str = "") -> str:
    tt = "da_tap" if x["trang_thai"] == "xong" else x["trang_thai"]
    ngoai = not x.get("ma")
    col = XANH if ngoai else VANG
    nguon = " + ".join(n for n, c in (("Atlas", "atlas"), ("App", "app"), ("Cố định", "tay")) if c in x["nguon"])
    nhan = NHAN.get(tt, "")
    tip = (f' title="{E(x.get("ho_ten") or x["ten"])}' + (f' · Google Calendar: {E(x["tieu_de"])}' if x.get("tieu_de") else "") + '"')
    return (f'<div class="ld-chip {tt}{" ngoai" if ngoai else ""}"{tip}><div class="r">'
            f'{_duo(x, col, anh_hlv)}'
            f'<div style="min-width:0;flex:1"><div class="g">{E(store.gio_s(x["gio"]) or "—")}</div>'
            f'<div class="n">{E(x["ten"])}{" 👥" if x.get("nhom") else ""}</div></div></div>'
            f'<div class="f"><span>{E(nhan)}</span><span style="color:{col};font-weight:700">{E(nguon)}</span></div></div>')


def _luoi(it: list[dict], W0, hom, anh_hlv: str) -> str:
    cols = []
    for i in range(7):
        dd = W0 + timedelta(days=i)
        day = [x for x in it if x["ngay"] == dd]
        n = len([x for x in day if x["trang_thai"] != "huy"])
        cols.append(f'<div class="ld-day{" hom" if dd == hom else ""}"><div class="h"><span>{LD.THU[i]} <small>{dd:%d/%m}</small></span>'
                    + (f"<i>{n}</i>" if n else "") + "</div>"
                    + ("".join(_chip(x, anh_hlv) for x in day) or '<div class="ld-empty">Trống</div>') + "</div>")
    return '<div class="ld-week">' + "".join(cols) + "</div>"


def _dai_hom_nay(hn: list[dict], anh_hlv: str) -> str:
    return ('<div class="ld-hn">' + "".join(
        f'<div class="c" style="display:flex;gap:10px;align-items:center">{_duo(x, XANH if not x.get("ma") else VANG, anh_hlv, 38)}'
        f'<div><b>{E(store.gio_s(x["gio"]) or "—")}</b><span>{E(x["ten"])}</span></div></div>' for x in hn) + "</div>")


# ================================================================== LỄ TÂN (v5.11) — link riêng ?letan=<mã>, chỉ xem
def trang_le_tan(ma: str) -> None:
    import hmac
    st.markdown(CSS + "<style>[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl],[data-testid=stExpandSidebarButton],"
                "header [data-testid=stLogo]{display:none!important}.block-container{max-width:1180px!important}</style>", unsafe_allow_html=True)
    db.tai_truoc(("KhachHang", "LichHen", "DinhDuong", "Anh"))
    c = LD.le_tan()
    if db.loi():
        db.clear()
        st.info("Chưa tải được lịch, bạn mở lại sau ít phút nhé.")
        return
    if not c.get("bat") or not c.get("ma") or not hmac.compare_digest(ma.encode(), str(c["ma"]).encode()):
        st.info("Link lịch đã hết hiệu lực. Bạn hỏi HLV Hoàng Anh để nhận link mới nhé.")
        return
    S = st.session_state
    hom = db.now_vn().date()
    t0 = LD.tuan_dau(hom)
    W0 = max(min(S.get("_lt_tuan", t0), t0 + timedelta(days=28)), t0 - timedelta(days=7))
    it = LD.buoi_tuan(W0, W0 + timedelta(days=6))["items"]
    try:
        from core import hinh
        anh_hlv = hinh.avatar_hlv() or LD.atlas_anh_hlv(LD.cai_dat()["ten_hlv"])
    except Exception:  # noqa: BLE001
        anh_hlv = ""
    hd = [x for x in it if x["trang_thai"] != "huy"]
    hn = [x for x in hd if x["ngay"] == hom]
    ui.hero("LỊCH DẠY · LỄ TÂN", "HLV Hoàng Anh", f"{W0:%d/%m} – {W0 + timedelta(days=6):%d/%m/%Y} · {len(hd)} buổi"
            + (f" · hôm nay {len(hn)} buổi" if W0 == t0 else ""))
    if hn:
        st.markdown(_dai_hom_nay(hn, anh_hlv), unsafe_allow_html=True)
    a, b, d = st.container(key="ld_nav").columns(3)
    for cot, nhan, w in ((a, "‹ Trước", W0 - timedelta(days=7)), (b, "Tuần này", t0), (d, "Sau ›", W0 + timedelta(days=7))):
        if cot.button(nhan, use_container_width=True, key=f"let_{nhan}", type="primary" if nhan == "Tuần này" and W0 == t0 else "secondary"):
            S["_lt_tuan"] = w
            st.rerun()
    st.markdown(_luoi(it, W0, hom, anh_hlv), unsafe_allow_html=True)
    st.caption("Chỉ xem · lịch tự cập nhật khi HLV đổi, bấm tải lại trang để thấy bản mới nhất. Link nội bộ, vui lòng không chuyển ra ngoài.")


def _cai_le_tan(nguoi: str) -> None:
    ui.sec("🛎 Link lịch cho lễ tân")
    c = LD.le_tan()
    st.caption("Chỉ xem: ảnh, tên, giờ của khách trong tuần. Không có SĐT, không vào được phần nào khác của app. "
               "Ai có link đều xem được, nên chỉ gửi trong nội bộ; lỡ lộ thì bấm đổi link.")
    if c.get("bat") and c.get("ma"):
        st.code(f"{LD.BASE}?letan={c['ma']}", language=None)
    a, b = st.columns(2)
    if a.button("🔄 Đổi link mới (link cũ hết hiệu lực)" if c.get("ma") else "✨ Tạo link lễ tân", key="let_tao", use_container_width=True):
        if LD.luu_le_tan(True, nguoi, moi=True):
            st.rerun()
        st.error("Chưa lưu được, thử lại.")
    if c.get("bat") and c.get("ma") and b.button("Tắt link", key="let_tat", use_container_width=True):
        if LD.luu_le_tan(False, nguoi):
            st.rerun()
        st.error("Chưa lưu được, thử lại.")


def trang():
    from views.coach import _user
    u = _user()
    st.markdown(CSS, unsafe_allow_html=True)
    hom = db.now_vn().date()
    S = st.session_state
    S.setdefault("_ld_tuan", LD.tuan_dau(hom))
    W0 = S["_ld_tuan"]
    ds = store.clients()
    if st.session_state.get("_ld_dan"):
        _link_nhanh(u, ds, hom)
    from views import lich_trong_ui as LTU
    LTU.thong_bao_hlv(u.get("name", "HLV"))
    kq_ = st.session_state.pop("ld_kq", [])
    if kq_:
        st.success("Đã cập nhật lịch:  \n" + "  \n".join(kq_))
    cd = LD.cai_dat()
    with st.spinner("Đang đọc lịch…"):
        R = LD.buoi_tuan(W0, W0 + timedelta(days=6), ds, cd)
    it = R["items"]
    try:
        from core import hinh
        anh_hlv = hinh.avatar_hlv() or LD.atlas_anh_hlv(cd["ten_hlv"])
    except Exception:  # noqa: BLE001
        anh_hlv = ""
    hd = [x for x in it if x["trang_thai"] != "huy"]
    ui.hero("LỊCH DẠY", f"{len(hd)} buổi tuần này",
            f"{W0:%d/%m} – {W0 + timedelta(days=6):%d/%m/%Y} · {len({x.get('ma') or LD.key(x['ten']) for x in hd})} khách"
            + (f" · hôm nay {len([x for x in hd if x['ngay'] == hom])} buổi" if W0 <= hom <= W0 + timedelta(days=6) else ""))

    if R["ok_gcal"]:
        n_at = len([x for x in it if "atlas" in x["nguon"]])
        st.markdown(f'<div class="ld-src"><span style="color:#2E7D4F">●</span> <b>Đã đọc Google Calendar Atlas</b> · '
                    f'{n_at} buổi có tên HLV <b>{E(", ".join(cd["ten_hlv"]))}</b> · cập nhật {E(R["luc"])}'
                    f' — cộng thêm buổi trong lịch app.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="ld-src"><span style="color:#B4442F">●</span> Chưa đọc được Google Calendar Atlas'
                    f'{" (" + E(R["loi"]) + ")" if R["loi"] else ""} — đang hiện lịch trong app.</div>', unsafe_allow_html=True)

    # hôm nay — dải nhanh cho điện thoại
    if W0 <= hom <= W0 + timedelta(days=6):
        hn = [x for x in hd if x["ngay"] == hom]
        if hn:
            st.markdown(_dai_hom_nay(hn, anh_hlv), unsafe_allow_html=True)

    nav = st.container(key="ld_nav")
    a, b, c, d = nav.columns([1, 1.1, 1, 1], vertical_alignment="bottom")
    if a.button("‹ Trước", use_container_width=True, key="ld_tr"):
        S["_ld_tuan"] -= timedelta(days=7)
        st.rerun()
    if b.button("Tuần này", use_container_width=True, key="ld_nay", type="primary" if W0 == LD.tuan_dau(hom) else "secondary"):
        S["_ld_tuan"] = LD.tuan_dau(hom)
        st.rerun()
    if c.button("Sau ›", use_container_width=True, key="ld_sau"):
        S["_ld_tuan"] += timedelta(days=7)
        st.rerun()
    if d.button("↻ Tải", use_container_width=True, key="ld_tl", help="Đọc lại Google Calendar ngay (bình thường tự nhớ 5 phút)"):
        LD.xoa_cache()
        st.rerun()

    st.markdown(_luoi(it, W0, hom, anh_hlv), unsafe_allow_html=True)
    st.markdown('<div class="ld-lg"><span><b style="background:#C8A458"></b>Khách trong app</span>'
                '<span><b style="background:#5B7A99"></b>Chỉ có trên lịch Atlas</span>'
                '<span><b style="background:#2E7D4F"></b>Đã tập</span>'
                '<span><b style="background:#C9C2B4"></b>Nghỉ (gạch ngang)</span><span>👥 buổi nhóm</span></div>',
                unsafe_allow_html=True)
    if not it:
        st.info("Tuần này chưa có buổi nào. Lễ tân nhập lịch trên Google Calendar Atlas với tiêu đề **H.Anh - Tên khách** "
                "là lịch tự hiện ở đây.")

    _them_lich(u, ds, hom)
    _cai_le_tan(u.get("name", "HLV"))
    LTU.cai_dat_hlv(u.get("name", "HLV"))

    # ------------------------------------------------------------ cài đặt
    with st.expander("⚙️ Tên của bạn trên lịch Atlas · nối tên khách", expanded=False):
        st.caption("Lịch chỉ lấy sự kiện có phần HLV (trước dấu “-”) trùng một trong các tên dưới đây. Không phân biệt hoa thường, dấu, dấu chấm.")
        txt = st.text_input("Tên HLV trên lịch (cách nhau bằng dấu phẩy)", ", ".join(cd["ten_hlv"]), key="ld_ten")
        noi = dict(cd["noi"])
        if R["chua_noi"]:
            st.markdown(f"**Tên khách trên lịch chưa khớp với khách trong app** · {len(R['chua_noi'])}  \n"
                        "<span style='font-size:.8rem;color:#8A8478'>Không nối vẫn hiện trên lịch (màu xanh xám). "
                        "Nối để buổi đó gộp với lịch app và hiện đúng tên khách.</span>", unsafe_allow_html=True)
            by = {k["ma"]: k for k in ds}
            opt = [""] + sorted(by, key=lambda m: str(by[m].get("ho_ten", "")).lower()) + ["-"]
            for i, t in enumerate(R["chua_noi"][:20]):
                pick = st.selectbox(f"“{t}” là", opt, key=f"ld_n_{i}",
                                    format_func=lambda m: "Chưa chọn" if not m else ("Không phải khách app — chỉ hiện tên" if m == "-"
                                                                                       else f"{by[m].get('ho_ten', '')} · {m}"))
                if pick:
                    noi[LD.key(t)] = "" if pick == "-" else pick
        if st.button("Lưu", type="primary", key="ld_luu"):
            ten = [x.strip() for x in txt.split(",") if x.strip()] or LD.TEN_HLV_MAC
            if LD.luu_cai_dat(ten, noi, u.get("name", "HLV")):
                LD.xoa_cache()
                st.success("Đã lưu.")
                st.rerun()
            else:
                st.error("Chưa lưu được, thử lại.")


def _ten_thu(ts) -> str:
    return " ".join(LD.THU[int(t)] for t in sorted(ts))


def _them_lich(u: dict, ds: list[dict], hom):
    """v5.5 — ➕ Thêm lịch khách: lịch cố định hằng tuần (khách trong app → lưu vào hồ sơ khách; ngoài app → chỉ lịch dạy)."""
    ui.sec("➕ Thêm lịch khách")
    nguoi = u.get("name", "HLV")
    by = {k["ma"]: k for k in ds}
    dang = sorted([k for k in ds if (k.get("trang_thai") or "Đang tập") == "Đang tập"], key=lambda k: str(k.get("ho_ten", "")).lower())
    t1, t2, t3, t4 = st.tabs(["Thêm 1 khách", "Dán nhiều dòng", "Lịch cố định đang có", "📷 Ảnh khách ngoài app"])
    with t4:
        _anh_ngoai(nguoi)
    with t1:
        NGOAI = "__ngoai__"
        ma = st.selectbox("Khách", [NGOAI] + [k["ma"] for k in dang], key="ld_k",
                          format_func=lambda m: "✍️ Khách ngoài app (gõ tên)" if m == NGOAI else
                          f"{by[m].get('ho_ten', '')}" + (f" · {by[m].get('goi_khach')}" if by[m].get("goi_khach") else ""))
        ten = st.text_input("Tên khách (như lễ tân ghi, vd chú Nam)", key="ld_ten_k") if ma == NGOAI else ""
        thu = st.pills("Ngày trong tuần", LD.THU, selection_mode="multi", key="ld_thu") or []
        a, b = st.columns(2)
        gio = a.time_input("Giờ", value=None, step=900, key="ld_gio")
        tu = b.date_input("Áp dụng từ", value=LD.tuan_dau(hom), format="DD/MM/YYYY", key="ld_tu")
        if st.button("➕ Thêm lịch", type="primary", key="ld_them",
                     disabled=not thu or gio is None or (ma == NGOAI and not ten.strip())):
            ok, mo = LD.them_lich(ten if ma == NGOAI else ma, [LD.THU.index(x) for x in thu], gio.strftime("%H:%M"), tu, nguoi, ds,
                                  la_ma=ma != NGOAI)
            if ok:
                st.success(f"Đã thêm: {mo}")
                st.rerun()
            else:
                st.error(f"Chưa thêm được: {mo}")
    with t2:
        st.caption("Mỗi khách 1 dòng: **tên · ngày · giờ**. Ngày viết liền như 246 (T2-T4-T6), 357, hoặc “thứ 3”, CN. "
                   "Khác giờ thì cách nhau dấu phẩy: *chị Hoa thứ 3 17h30, thứ 7 13h30*.")
        txt = st.text_area("Danh sách", key=f"ld_dan{st.session_state.get('ld_dan_n', 0)}", height=170,
                           placeholder="chú Nam 246 17h30\nVy 246 16h30\nchị Hoa thứ 3 17h30, thứ 7 13h30")
        ds_doc, loi = [], []
        for dong in (txt or "").splitlines():
            if not dong.strip():
                continue
            r = LD.doc_dong(dong)
            (ds_doc.extend(r) if r else loi.append(dong.strip()))
        if ds_doc:
            noi = LD.cai_dat()["noi"]
            for r in ds_doc:
                m_ = LD.khop(r["ten"], ds, noi)
                r["ma"] = m_
                st.markdown(f"• **{E(r['ten'])}** — {_ten_thu(r['thu'])} · {store.gio_s(r['gio'])} · "
                            + (f"<span style='color:#2E7D4F'>khách trong app: {E(by[m_].get('ho_ten', ''))}</span>" if m_ else
                               "<span style='color:#5B7A99'>ngoài app (chỉ hiện ở lịch dạy)</span>"), unsafe_allow_html=True)
        for l_ in loi:
            st.markdown(f"<span style='color:#B4442F'>⚠ Không đọc được ngày / giờ: {E(l_)}</span>", unsafe_allow_html=True)
        tu2 = st.date_input("Áp dụng từ", value=LD.tuan_dau(hom), format="DD/MM/YYYY", key="ld_tu2")
        if st.button(f"➕ Thêm {len(ds_doc)} lịch", type="primary", key="ld_them_n", disabled=not ds_doc):
            kq = []
            for r in ds_doc:
                ok, mo = LD.them_lich(r["ma"] or r["ten"], r["thu"], r["gio"], tu2, nguoi, store.clients(), la_ma=bool(r["ma"]))
                kq.append(("✅ " if ok else "❌ ") + mo)
            S = st.session_state
            S["ld_kq"] = kq
            S["ld_dan_n"] = S.get("ld_dan_n", 0) + 1
            st.rerun()
    with t3:
        dong = []
        for k in dang:
            for x in LD.store.lich_co_dinh(k):
                if x.get("den") and (store._d(x["den"]) or hom) < hom:
                    continue
                dong.append({"ma": k["ma"], "ten": k.get("ho_ten", ""), "thu": [int(x["thu"])], "gio": str(x.get("gio", "")), "app": True})
        for x in LD.lich_rieng():
            if x.get("den") and (store._d(x["den"]) or hom) < hom:
                continue
            dong.append({"ma": None, "ten": x["ten"], "thu": list(x["thu"]), "gio": str(x["gio"]), "app": False})
        gom: dict = {}
        for d in dong:
            g = gom.setdefault((d["ma"] or LD.key(d["ten"]), d["gio"]), {**d, "thu": []})
            g["thu"] = sorted(set(g["thu"]) | set(d["thu"]))
        if not gom:
            st.caption("Chưa có lịch cố định nào.")
        for i, d in enumerate(sorted(gom.values(), key=lambda d: (LD.norm(d["ten"]), d["gio"]))):
            a, b = st.columns([4, 1], vertical_alignment="center")
            a.markdown(f"**{E(d['ten'])}** · {_ten_thu(d['thu'])} · {store.gio_s(d['gio'])}"
                       + ("" if d["app"] else " <span style='font-size:.75rem;color:#5B7A99'>ngoài app</span>"), unsafe_allow_html=True)
            if b.button("Bỏ", key=f"ld_x_{i}", use_container_width=True, help="Bỏ lịch này từ hôm nay (các buổi đã qua giữ nguyên)"):
                ok = all(LD.xoa_lich(d["ma"], d["ten"], t, d["gio"], hom, nguoi) for t in d["thu"])
                (st.success if ok else st.error)("Đã bỏ." if ok else "Chưa bỏ được.")
                st.rerun()


def _link_nhanh(u: dict, ds: list[dict], hom):
    """v5.5.1 — link soạn sẵn ?dan=<các dòng>&tu=YYYY-MM-DD: HLV mở link, xem trước, bấm 1 nút là thêm hết lịch."""
    from datetime import date
    v_ = tuple(st.session_state.get("_ld_dan") or ("", "", ""))
    txt, tu_s, bo_txt = (v_ + ("", "", ""))[:3]
    try:
        tu = date.fromisoformat(tu_s)
    except ValueError:
        tu = LD.tuan_dau(hom)
    dong = [r for l_ in txt.splitlines() for r in LD.doc_dong(l_)]
    bo = []
    for l_ in bo_txt.splitlines():
        r_ = LD.doc_dong(l_)
        if r_:
            bo += r_
        elif LD.gio_tu_chu(l_):                          # "chú Nam 6h" → bỏ mọi ngày lúc 6h
            g_ = LD._GIO.search(l_)
            bo.append({"ten": l_[:g_.start()].strip(" ,:-"), "thu": [], "gio": LD.gio_tu_chu(l_)})
    if not dong and not bo:
        return
    by = {k["ma"]: k for k in ds}
    noi = LD.cai_dat()["noi"]
    n_ = len(dong) + len(bo)
    with st.container(border=True):
        st.markdown(f"#### 📥 Cập nhật nhanh lịch cố định" + (f" · thêm từ {tu:%d/%m/%Y}" if dong else ""))
        for r in bo:
            r["ma"] = LD.khop(r["ten"], ds, noi)
            st.markdown(f"• 🗑 **Xoá hẳn** lịch **{E(r['ten'])}** — {_ten_thu(r['thu']) if r['thu'] else 'mọi ngày'} · "
                        f"{store.gio_s(r['gio'])}" + (f" · <span style='color:#2E7D4F'>{E(by[r['ma']].get('ho_ten', ''))}</span>"
                                                      if r["ma"] else ""), unsafe_allow_html=True)
        for r in dong:
            r["ma"] = LD.khop(r["ten"], ds, noi)
            st.markdown(f"• ➕ **{E(r['ten'])}** — {_ten_thu(r['thu'])} · {store.gio_s(r['gio'])} · "
                        + (f"<span style='color:#2E7D4F'>khách trong app: {E(by[r['ma']].get('ho_ten', ''))}</span>" if r["ma"] else
                           "<span style='color:#5B7A99'>ngoài app</span>"), unsafe_allow_html=True)
        a, b = st.columns(2)
        if a.button(f"✅ Cập nhật cả {n_} mục", type="primary", use_container_width=True, key="ld_ln_ok"):
            kq = [LD.xoa_han(r["ma"] or r["ten"], r["gio"], r["thu"], u.get("name", "HLV"), store.clients()) for r in bo]
            kq += [LD.them_lich(r["ma"] or r["ten"], r["thu"], r["gio"], tu, u.get("name", "HLV"), store.clients(), la_ma=bool(r["ma"]))
                   for r in dong]
            st.query_params.clear()
            st.session_state.pop("_ld_dan", None)
            st.session_state["_ld_tuan"] = LD.tuan_dau(tu)
            st.session_state["ld_kq"] = [("✅ " if ok else "❌ ") + mo for ok, mo in kq]
            if not dong:
                st.session_state["_ld_tuan"] = LD.tuan_dau(hom)
            st.rerun()
        if b.button("Bỏ qua", use_container_width=True, key="ld_ln_bo"):
            st.query_params.clear()
            st.session_state.pop("_ld_dan", None)
            st.rerun()


def _anh_ngoai(nguoi: str):
    """v5.6 — ảnh đại diện cho khách chưa có trong app (hiện trên lịch như Atlas)."""
    ten_ds = sorted({x["ten"] for x in LD.lich_rieng()}, key=LD.norm)
    if not ten_ds:
        st.caption("Chưa có khách ngoài app nào. Khách trong app thì đổi ảnh ở hồ sơ khách.")
        return
    AR = LD.anh_rieng()
    st.markdown('<div style="display:flex;flex-wrap:wrap;gap:12px;margin:4px 0 10px">' + "".join(
        f'<div style="text-align:center;font-size:.72rem;width:64px">'
        + (f'<img src="{AR[LD.key(t)]}" style="width:52px;height:52px;border-radius:50%;object-fit:cover;border:2px solid #5B7A99">'
           if AR.get(LD.key(t)) else
           f'<div style="width:52px;height:52px;border-radius:50%;background:#5B7A99;color:#111;font-weight:800;display:grid;'
           f'place-items:center;margin:auto">{E(_tat(t))}</div>')
        + f'<div style="margin-top:3px">{E(t)}</div></div>' for t in ten_ds) + "</div>", unsafe_allow_html=True)
    ten = st.selectbox("Khách", ten_ds, key="ld_a_ten")
    f = st.file_uploader("Chọn ảnh (chụp chân dung hoặc toàn thân đều được)", type=["jpg", "jpeg", "png", "webp"],
                         key=f"ld_a_f_{LD.key(ten)}")
    if f is None:
        return
    data = f.getvalue()
    y0, r0 = LD.mac_dinh_cat(data)
    a, b = st.columns(2)
    y = a.slider("Vị trí khuôn mặt (trên ↔ dưới)", 0, 100, y0, key=f"ld_a_y_{LD.key(ten)}_{f.file_id}")
    r = b.slider("Thu phóng (nhỏ = gần mặt)", 15, 100, r0, key=f"ld_a_r_{LD.key(ten)}_{f.file_id}")
    from core import hinh
    xem = hinh.cat_vuong(data, y, r, 160)
    if xem:
        st.markdown(f'<img src="{hinh.data_uri(xem)}" style="width:96px;height:96px;border-radius:50%;object-fit:cover;'
                    f'border:3px solid #C8A458">', unsafe_allow_html=True)
    if st.button(f"💾 Lưu ảnh cho {ten}", type="primary", key="ld_a_luu", disabled=not xem):
        ok = LD.luu_anh(ten, data, y, r, nguoi)
        (st.success if ok else st.error)("Đã lưu ảnh." if ok else "Chưa lưu được, thử lại.")
        if ok:
            st.rerun()
