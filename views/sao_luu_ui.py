"""v5.12 (2026-12-24) — trang 💾 Sao lưu dữ liệu (chỉ HLV)."""
from __future__ import annotations

import streamlit as st

from core import config, sao_luu as sl, ui


@st.cache_data(ttl=120, show_spinner="Đang hỏi Google…")
def _tt(_lan: int) -> dict:
    return sl.tinh_trang()


def trang() -> None:
    from views.coach import _user
    _user()
    S = st.session_state
    ui.hero("SAO LƯU DỮ LIỆU", "Bản sao dữ liệu khách",
            "Mỗi đêm Google tự chép toàn bộ dữ liệu vào thư mục Drive riêng. Giữ 14 ngày gần nhất và bản đầu tháng của 6 tháng. Ảnh khách nằm ở thư mục riêng, không nằm trong bản sao này.")
    t = _tt(S.get("sl_lan", 0))
    if t.get("ok"):
        c = t.get("cuoi") or {}
        if t.get("loi"):
            st.error(f"Lần sao lưu gần đây bị lỗi: {t['loi']}")
        if sl.qua_han(t):
            st.warning("Đã hơn 36 giờ chưa có bản sao lưu mới. Bấm **Sao lưu ngay**.")
        if not t.get("hen_gio"):
            st.warning("Chưa hẹn giờ tự chạy mỗi đêm. Mở Apps Script, chạy hàm **batSaoLuu** một lần.")
        ui.tiles([(c.get("luc", "chưa có")[:10], "Lần gần nhất", c.get("luc", "")[11:]), (str(t.get("so_ban", 0)), "Bản đang giữ", ""),
                  (f"{sum((c.get('so_dong') or {}).values()):,}".replace(",", "."), "Dòng dữ liệu", "đã đếm khớp với bản gốc")])
        a, b = st.columns(2)
        if a.button("💾 Sao lưu ngay", type="primary", use_container_width=True):
            with st.spinner("Đang chép và đếm lại từng bảng…"):
                ok, m = sl.sao_luu_ngay()
            S["sl_lan"] = S.get("sl_lan", 0) + 1
            S["sl_tin"] = (ok, f"Đã sao lưu: {m}" if ok else m)
            st.rerun()
        if t.get("thu_muc"):
            b.link_button("📂 Mở thư mục trên Drive", t["thu_muc"], use_container_width=True)
        if S.get("sl_tin"):
            ok, m = S.pop("sl_tin")
            (st.success if ok else st.error)(m)
    else:
        (st.info if t.get("thu") else st.warning)(t.get("ly_do", ""))
    ui.sec("Tải về máy")
    st.caption("File Excel gồm mọi bảng, có thông tin sức khoẻ của khách. Giữ riêng, không gửi cho người khác.")
    if st.button("Chuẩn bị file Excel"):
        try:
            with st.spinner("Đang gom dữ liệu…"):
                S["sl_xlsx"] = (sl.ten_file(), sl.xuat_excel())
        except Exception as e:  # noqa: BLE001
            S.pop("sl_xlsx", None)
            st.error(f"Chưa xuất được: {e}. Thử lại sau ít phút.")
    if S.get("sl_xlsx"):
        ten, data = S["sl_xlsx"]
        st.download_button(f"⬇️ Tải {ten}", data, ten, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
    with st.expander("🛠 Cài 1 lần: bật sao lưu tự động", expanded=bool(t.get("can_cai"))):
        st.markdown(
            "1. Mở Google Sheet **Hoàng Anh Coaching · Dữ liệu** → **Tiện ích mở rộng → Apps Script**.\n"
            "2. Xoá hết code cũ trong `Code.gs`, dán toàn bộ code bên dưới, bấm **Lưu**.\n"
            "3. Chọn hàm **batSaoLuu** → **Chạy** → cấp quyền bằng Gmail của anh. Nhật ký hiện *Đã bật sao lưu mỗi đêm* là được.\n"
            "4. **Triển khai → Quản lý các lần triển khai → ✏️ → Phiên bản: Phiên bản mới → Triển khai.** URL giữ nguyên.\n"
            "5. Quay lại trang này, tải lại.")
        st.code((config.ROOT / "apps_script" / "Code.gs").read_text(encoding="utf-8"), language="javascript")
    with st.expander("🚑 Cách khôi phục khi có sự cố"):
        st.markdown((config.ROOT / "docs" / "KHOI_PHUC.md").read_text(encoding="utf-8"))
