"""v5.0 — Khoá mềm phía học viên: banner sắp hết hạn · thẻ "Tạm khoá tính năng" · chế độ chỉ xem.

Không khoá đăng nhập: khách vẫn vào web, xem lại tiến bộ của mình và được mời nhắn HLV gia hạn."""
from __future__ import annotations

import streamlit as st

from core import goi
from core.ui import E

GOLD, NEN, VIEN, NGA = "#C8A458", "#111111", "#3D331E", "#F5F2EB"

GOI_GIA_HAN = [
    ("📱 Online App", "Giáo án + thực đơn + cardio cá nhân hoá trên app · HLV xem số liệu và chỉnh mỗi tuần · nhắn hỏi HLV khi cần."),
    ("🏋️ Coaching 1-1", "Tập trực tiếp cùng HLV Hoàng Anh tại phòng · kèm toàn bộ tính năng app · theo sát kỹ thuật, tạ và dinh dưỡng."),
]

CSS = f"""<style>
.km-ban{{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap;border-radius:16px;padding:12px 16px;
  margin:0 0 14px;background:#FFF4DE;border:1px solid #F0C877;color:#6B4A10}}
.km-ban.grace{{background:#FDE9DF;border-color:#E9A37F;color:#7A2E12}}
.km-ban b{{font-weight:800}}.km-ban a{{text-decoration:none!important}}
.km-btn{{display:inline-block;background:{NEN};color:{GOLD}!important;border:1px solid {GOLD};border-radius:999px;padding:7px 16px;
  font-weight:800;font-size:.88rem;white-space:nowrap}}
html[data-hac-theme=dark] .km-ban{{background:#2A2318;border-color:#6B5524;color:#F0D79A}}
html[data-hac-theme=dark] .km-ban.grace{{background:#2E1D16;border-color:#7A3D22;color:#F2B79A}}
.km-card{{background:{NEN};border:1px solid {VIEN};border-radius:24px;padding:28px 24px 24px;color:{NGA};margin:4px 0 16px}}
.km-tag{{font-size:.7rem;letter-spacing:.22em;font-weight:800;color:{GOLD}}}
.km-card h2{{font-size:1.55rem;font-weight:900;margin:.35rem 0 .2rem;color:{NGA}!important;line-height:1.25}}
.km-sub{{color:#B9B2A3;font-size:.92rem;margin:0 0 18px}}
.km-g{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0 0 16px}}
.km-o{{border:1px solid {VIEN};border-radius:16px;padding:12px 10px;text-align:center}}
.km-o b{{display:block;font-size:1.5rem;font-weight:900;color:{GOLD};line-height:1.15}}.km-o span{{font-size:.74rem;color:#B9B2A3}}
.km-safe{{border-left:3px solid {GOLD};padding:6px 12px;margin:0 0 18px;font-size:.9rem;color:{NGA}}}
.km-cta{{display:block;text-align:center;background:{GOLD};color:{NEN}!important;border-radius:999px;padding:13px 16px;font-weight:900;
  font-size:1.02rem;text-decoration:none!important;margin:0 0 18px;letter-spacing:.02em}}
.km-p{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}}
.km-p div{{border:1px solid {VIEN};border-radius:14px;padding:11px 12px;font-size:.82rem;color:#CFC8B8}}
.km-p b{{display:block;color:{NGA};font-size:.95rem;margin-bottom:3px}}
@media(max-width:640px){{.km-p{{grid-template-columns:1fr}}.km-card{{padding:22px 16px 18px}}.km-card h2{{font-size:1.3rem}}}}
.km-ro a{{color:{GOLD}!important}}.km-ro{{font-size:.84rem;border:1px dashed {GOLD};border-radius:12px;padding:8px 12px;margin:0 0 12px;color:#8A6E2F}}
html[data-hac-theme=dark] .km-ro{{color:#E2C27A}}
</style>"""

CSS_CHI_XEM = """<style>
[data-testid=stMain] :is([data-testid=stFormSubmitButton],[data-testid=stFileUploader],[data-testid=stCameraInput],
 [data-testid=stNumberInput],[data-testid=stTextInput],[data-testid=stTextArea],[data-testid=stDateInput]){pointer-events:none;opacity:.45}
</style>"""


def _zalo_btn(chu: str = "💬 Nhắn HLV gia hạn") -> str:
    return f'<a class="km-btn" href="{goi.ZALO_HLV}" target="_blank">{chu}</a>'


def banner(k: dict, ps: dict) -> None:
    """Sắp hết hạn / ân hạn: 1 dải vàng–cam gọn đầu trang Tổng quan."""
    if ps["status"] not in ("expiring_soon", "grace"):
        return
    st.markdown(CSS, unsafe_allow_html=True)
    if ps["status"] == "grace":
        nd = f"⏳ <b>Gói đã hết hạn</b> — còn <b>{goi.AN_HAN + ps['ngay_con'] + 1} ngày</b> giữ chuỗi trước khi tạm khoá tính năng."
    else:
        bits = ([f"<b>{ps['ngay_con'] + 1} ngày</b>"] if ps.get("ngay_con") is not None else []) + \
               ([f"<b>{ps['buoi_con']} buổi</b>"] if ps.get("buoi_con") is not None else [])
        nd = "🔔 Gói đồng hành còn " + " · ".join(bits) + " — gia hạn sớm để không đứt mạch tiến bộ."
    st.markdown(f'<div class="km-ban {ps["status"]}"><span>{nd}</span>{_zalo_btn()}</div>', unsafe_allow_html=True)


def _thanh_tich(k: dict) -> list[tuple[str, str]]:
    out = []
    try:
        from core import tien_do as td
        C = td.can_ngay(k["ma"])
        if len(C) >= 2:
            d = float(C["tb7"].iloc[-1]) - float(C["kg"].iloc[0])
            out.append(((("−" if d < 0 else "+") + f"{abs(d):.1f}").replace(".", ",") + " kg", "cân thay đổi"))
    except Exception:  # noqa: BLE001
        pass
    try:
        from core import buoi as bt
        out.append((str(goi.tong_quan(k).get("tong_da") or len(bt.sessions(k["ma"]))), "buổi đã tập"))
    except Exception:  # noqa: BLE001
        pass
    try:
        from core import dong_luc as dl
        dn = dl.tong_hop(k)["dai_nhat"]
        if dn:
            out.append((str(dn), "ngày chuỗi dài nhất"))
    except Exception:  # noqa: BLE001
        pass
    return out[:3] or [("—", "đang cập nhật")]


def the_khoa(k: dict, ps: dict) -> None:
    """Thẻ 'Tạm khoá tính năng' đen–vàng: thành tích + cam kết giữ dữ liệu + CTA Zalo + gói gia hạn."""
    st.markdown(CSS, unsafe_allow_html=True)
    from core import store
    goi_k, _ = store.xung(k)
    if ps["status"] == "paused":
        tag, h2 = "GÓI ĐANG BẢO LƯU", f"{goi_k[:1].upper() + goi_k[1:]} đang tạm nghỉ — HLV vẫn giữ chỗ cho mình"
        sub = (ps.get("ly_do") or "Gói đang bảo lưu.") + " Khi sẵn sàng quay lại, nhắn HLV để mở lại lịch tập và thực đơn."
        cta = "💬 Nhắn HLV khi sẵn sàng quay lại"
    else:
        tag, h2 = "TẠM KHOÁ TÍNH NĂNG", "Gói đồng hành đã kết thúc"
        sub = (ps.get("ly_do") or "") + " Cảm ơn " + goi_k + " đã đồng hành — đây là những gì mình đã làm được:"
        cta = "💬 Nhắn HLV Hoàng Anh để gia hạn"
    o = "".join(f'<div class="km-o"><b>{E(v)}</b><span>{E(n)}</span></div>' for v, n in _thanh_tich(k))
    p = "".join(f"<div><b>{E(t)}</b>{E(m)}</div>" for t, m in GOI_GIA_HAN)
    st.markdown(f'<div class="km-card"><div class="km-tag">{tag}</div><h2>{E(h2)}</h2><p class="km-sub">{E(sub)}</p>'
                f'<div class="km-g">{o}</div>'
                '<div class="km-safe">🔒 Toàn bộ dữ liệu của bạn vẫn được bảo lưu an toàn — giáo án, số đo, ảnh, thực đơn, kỷ lục. '
                'Gia hạn là dùng tiếp ngay, không mất gì.</div>'
                f'<a class="km-cta" href="{goi.ZALO_HLV}" target="_blank">{cta}</a>'
                + ("" if ps["status"] == "paused" else f'<div class="km-tag" style="margin-bottom:8px">GÓI GIA HẠN</div><div class="km-p">{p}</div>')
                + "</div>", unsafe_allow_html=True)
    st.caption("Bạn vẫn xem lại được 📈 Cân & số đo, 🏆 Thành quả và 👤 Hồ sơ của mình (chế độ chỉ xem).")


def chi_xem(ps: dict) -> None:
    """Đầu trang Cân & số đo / Thành quả / Hồ sơ khi khoá mềm: báo chỉ xem + làm mờ ô nhập (máy chủ cũng chặn ghi)."""
    st.markdown(CSS + CSS_CHI_XEM, unsafe_allow_html=True)
    st.markdown(f'<div class="km-ro">👁 Chế độ chỉ xem — {"gói đang bảo lưu" if ps["status"] == "paused" else "gói đã kết thúc"}. '
                f'Xem lại tiến bộ thoải mái; muốn ghi tiếp thì <a href="{goi.ZALO_HLV}" target="_blank"><b>nhắn HLV gia hạn</b></a>.</div>',
                unsafe_allow_html=True)


# ------------------------------------------------------------------ bọc trang cho app.py
def bao_trang(fn, k: dict, ps: dict, kieu: str):
    """kieu: 'khoa' (trang bị khoá → thẻ khoá) · 'xem' (chỉ xem) · 'chu' (Tổng quan: thẻ khoá / banner)."""
    def _khoa():
        the_khoa(k, ps)

    def _xem():
        chi_xem(ps)
        fn()

    def _chu():
        if ps["status"] in ("expired", "paused"):
            the_khoa(k, ps)
            return
        banner(k, ps)
        fn()
    g = {"khoa": _khoa, "xem": _xem, "chu": _chu}[kieu]
    g.__name__ = f"{getattr(fn, '__name__', 'trang')}_{kieu}"
    return g
