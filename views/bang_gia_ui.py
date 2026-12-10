"""v5.1 — 💎 Bảng giá (CHỈ HLV): xem đẹp để chụp màn hình · tải ảnh dọc gửi Zalo · sửa giá (lưu Sheet riêng)."""
from __future__ import annotations

import streamlit as st

from core import bang_gia as bg
from core import config, db, ui
from core.ui import E

CSS = f"""<style>
.bg-wrap{{background:{bg.NEN};border:1px solid {bg.VIEN};border-radius:26px;padding:30px 26px 26px;color:{bg.NGA}}}
.bg-hd{{text-align:center;margin-bottom:18px}}.bg-hd .t{{font-size:.74rem;letter-spacing:.24em;font-weight:800;color:{bg.GOLD}}}
.bg-hd h2{{font-size:2rem;font-weight:900;margin:.2rem 0 .1rem;color:{bg.NGA}!important}}.bg-hd p{{color:{bg.MUTE};font-size:.84rem;margin:0}}
.bg-nh{{display:flex;align-items:center;gap:12px;margin:22px 0 12px;font-size:.8rem;letter-spacing:.2em;font-weight:800;color:{bg.GOLD}}}
.bg-nh:after{{content:"";flex:1;height:1px;background:{bg.VIEN}}}
.bg-g{{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px}}
.bg-c{{position:relative;background:{bg.CARD};border:1px solid {bg.VIEN};border-radius:20px;padding:20px 18px 16px}}
.bg-c.nb{{border:2px solid {bg.GOLD};background:#221D14}}
.bg-tag{{display:inline-block;background:{bg.GOLD};color:{bg.NEN};border-radius:99px;padding:2px 10px;font-size:.66rem;font-weight:900;
  letter-spacing:.08em;margin-bottom:8px}}
.bg-c h4{{text-align:left!important;margin:0 0 6px;font-size:1.06rem;font-weight:800;color:{bg.NGA}!important}}
.bg-gia{{font-size:1.75rem;white-space:nowrap;font-weight:900;color:{bg.GOLD2};line-height:1.1}}.bg-gia small{{font-size:.86rem;color:{bg.MUTE};font-weight:600}}
.bg-phu{{color:#7BD3A0;font-weight:700;font-size:.8rem;margin-top:4px}}
.bg-c ul{{margin:10px 0 0;padding-left:18px}}.bg-c li{{font-size:.84rem;color:#D9D2C2;margin:3px 0}}
.bg-ck{{margin-top:22px;border-top:1px solid {bg.VIEN};padding-top:14px;font-size:.84rem;color:{bg.NGA}}}
.bg-ck div{{margin:4px 0}}.bg-ck b{{color:{bg.GOLD}}}
.bg-ft{{display:flex;justify-content:space-between;align-items:end;margin-top:18px;font-size:.8rem;color:{bg.MUTE}}}
.bg-ft b{{color:{bg.GOLD};font-size:1rem}}
</style>"""

MAU = """# Nhóm | Tên gói | Giá | Đơn vị | Dòng phụ | quyền lợi 1; quyền lợi 2; … | x = nổi bật
Online | Tên gói A | 0 | /tháng | Dòng phụ | Quyền lợi 1; Quyền lợi 2 |
Online | Tên gói B | 0 | /tháng | | Quyền lợi 1; Quyền lợi 2 | x"""


def trang():
    from views.coach import _user
    u = _user() or {}
    ui.hero("BẢNG GIÁ", "Bảng giá dịch vụ", "Chỉ HLV thấy — chụp màn hình hoặc tải ảnh dọc gửi khách qua Zalo. "
                                           "Giá lưu trong Google Sheet riêng, không nằm trong code.")
    d = bg.doc()
    ds = d["ds"]
    hom = db.now_vn().date()
    if not ds:
        st.info("Chưa có bảng giá — mở **✏️ Sửa bảng giá** bên dưới để nhập.")
    else:
        _ve(ds, hom)
        png = bg.anh(ds, config.VERSION, hom)
        a, b = st.columns([1, 1])
        a.download_button("🖼 Tải ảnh bảng giá (gửi Zalo)", png, f"{config.VERSION}_{hom:%Y-%m-%d}_Bang-gia_Hoang-Anh-Coaching.png",
                          "image/png", type="primary", use_container_width=True)
        b.caption("Ảnh dọc khổ điện thoại, nền đen–vàng, có số phiên bản + ngày áp dụng.")
        with st.expander("👀 Xem trước ảnh"):
            st.image(png, width=360)
    with st.expander("✏️ Sửa bảng giá", expanded=not ds):
        st.caption("Mỗi dòng 1 gói: **Nhóm | Tên gói | Giá | Đơn vị | Dòng phụ | quyền lợi 1; quyền lợi 2 | x** (x = gói nổi bật). "
                   "Giá gõ 3000000, 3tr, 2tr7 hoặc 450k đều được; 0 = \"Liên hệ\". Dòng bắt đầu bằng # là ghi chú.")
        txt = st.text_area("Bảng giá", value=bg.ra_van_ban(ds) if ds else MAU, height=320, key="bg_txt", label_visibility="collapsed")
        moi = bg.doc_van_ban(txt)
        st.caption(f"Đọc được {len(moi)} gói.")
        if st.button("💾 Lưu bảng giá", type="primary", key="bg_luu"):
            if not moi:
                st.error("Chưa đọc được gói nào — kiểm tra lại dấu | giữa các cột.")
            elif bg.luu(moi, d.get("ghi_chu", ""), u.get("name", "HLV")):
                st.toast("Đã lưu bảng giá")
                st.rerun()
            else:
                st.error("Chưa lưu được — thử lại.")


def _ve(ds: list[dict], hom) -> None:
    h = [CSS, '<div class="bg-wrap"><div class="bg-hd"><div class="t">HOÀNG ANH COACHING</div><h2>Bảng giá dịch vụ</h2>'
              f'<p>Áp dụng từ {hom:%d/%m/%Y} · {config.VERSION}</p></div>']
    for ten, l in bg.nhom(ds):
        h.append(f'<div class="bg-nh">{E(ten.upper())}</div><div class="bg-g">')
        for g in l:
            nb = g.get("noi_bat")
            gia = bg.vnd(g.get("gia") or 0)
            dv = f' <small>{E(g["don_vi"])}</small>' if g.get("don_vi") and g.get("gia") else ""
            ql = "".join(f"<li>{E(q)}</li>" for q in g.get("quyen_loi") or [])
            h.append(f'<div class="bg-c{" nb" if nb else ""}">' + ('<span class="bg-tag">ĐƯỢC CHỌN NHIỀU NHẤT</span>' if nb else "")
                     + f'<h4>{E(g["ten"])}</h4><div class="bg-gia">{E(gia)}{dv}</div>'
                     + (f'<div class="bg-phu">{E(g["phu"])}</div>' if g.get("phu") else "") + f"<ul>{ql}</ul></div>")
        h.append("</div>")
    h.append('<div class="bg-ck"><b>CAM KẾT</b>' + "".join(f"<div>✓ {E(s)}</div>" for s in bg.CAM_KET) + "</div>"
             '<div class="bg-ft"><div><b>HLV Hoàng Anh</b><br>Zalo 0566 068 768</div><div>Kỷ luật hôm nay — thân hình ngày mai</div></div></div>')
    st.markdown("".join(h), unsafe_allow_html=True)
