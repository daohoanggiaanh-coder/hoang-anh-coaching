"""v5.1 (2026-12-09) — 🚦 Đèn giao thông đầu ngày (HLV) · 💰 radar gia hạn · 📄 báo cáo hành trình · ✨ tin Zalo theo tính cách."""
from __future__ import annotations

import time
import unicodedata

import streamlit as st

from core import config, db, den
from core.ui import E

CSS = """<style>
.dn-sum{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:4px 0 12px;align-items:stretch}
.dn-sum a{text-decoration:none!important;color:inherit!important;display:block;height:100%}
.dn-s{border-radius:14px;padding:12px 14px;border:1px solid #E5DCCA;background:#FFFFFF;height:100%;
  display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}
.dn-s b{display:block;font-size:1.7rem;font-weight:900;line-height:1.1}.dn-s span{font-size:.76rem;color:#6F685B;margin-top:3px;line-height:1.25}
.dn-s.do b{color:#B4442F}.dn-s.vang b{color:#B8862A}.dn-s.xanh b{color:#1E7B4A}.dn-s.gh b{color:#6B4BA3}
html[data-hac-theme=dark] .dn-s{background:#1A1814;border-color:#3D331E}html[data-hac-theme=dark] .dn-s span{color:#A8A091}
@media(max-width:640px){.dn-sum{grid-template-columns:repeat(2,minmax(0,1fr))}}
.dn-ld{margin:2px 0;font-size:.88rem}.dn-kh{margin:2px 0;font-size:.86rem;color:#1E7B4A}
html[data-hac-theme=dark] .dn-kh{color:#7BD3A0}
.dn-rd{display:inline-block;background:#EFE7FA;color:#4B2F80;border-radius:99px;padding:1px 9px;font-size:.76rem;font-weight:700}
html[data-hac-theme=dark] .dn-rd{background:#2A2236;color:#C9B3F0}
</style>"""


def _du_lieu(DS: list[dict]) -> list[dict]:
    """Tính 1 lần / 5 phút / phiên (mỗi khách đọc nhiều bảng) — bấm 🔄 để tính lại ngay."""
    S = st.session_state
    key = ("dn_cache", tuple(sorted(k["ma"] for k in DS)), db.now_vn().date())
    c = S.get("dn_cache")
    if c and c[0] == key and time.time() - c[1] < 300:
        return c[2]
    R = den.tat_ca(DS)
    S["dn_cache"] = (key, time.time(), R)
    return R


def tom_tat(DS: list[dict], link: bool = True):
    """Dải 4 ô đầu trang HLV: số khách đỏ / vàng / xanh / sắp hết gói."""
    st.markdown(CSS, unsafe_allow_html=True)
    R = _du_lieu(DS)
    n = {m: sum(r["mau"] == m for r in R) for m in ("do", "vang", "xanh")}
    gh = sum(1 for r in R if r.get("radar"))
    o = [("do", n["do"], "🔴 cần nhắn ngay"), ("vang", n["vang"], "🟡 cần chỉnh nhẹ"), ("xanh", n["xanh"], "🟢 đang chạy tốt"),
         ("gh", gh, "💰 sắp hết (≤ 21 ngày)")]
    html = "".join((f'<a href="/cam_ket" target="_self">' if link else "") + f'<div class="dn-s {c}"><b>{v}</b><span>{t}</span></div>'
                   + ("</a>" if link else "") for c, v, t in o)
    st.markdown(f'<div class="dn-sum">{html}</div>', unsafe_allow_html=True)
    return R


def _ten_file(k: dict) -> str:
    t = unicodedata.normalize("NFKD", (k.get("ho_ten") or k["ma"]).replace("đ", "d").replace("Đ", "D"))
    return t.encode("ascii", "ignore").decode().strip().replace(" ", "-") or k["ma"]


def bang(DS: list[dict]):
    """Bảng đầy đủ trên trang 🔥 Cam kết khách."""
    from core import hanh_trinh, thau_hieu as th, zalo
    from core import hinh
    S = st.session_state
    a, b = st.columns([5, 1], vertical_alignment="bottom")
    with a:
        R = tom_tat(DS, link=False)
    if b.button("🔄 Tính lại", key="dn_lai", help="Số liệu được tính sẵn 5 phút / lần cho nhanh"):
        S.pop("dn_cache", None)
        st.rerun()
    chon = st.segmented_control("Xem", ["do", "vang", "xanh", "gh"], default="do", key="dn_loc",
                                format_func=lambda x: {"do": "🔴 Đỏ", "vang": "🟡 Vàng", "xanh": "🟢 Xanh", "gh": "💰 Sắp hết gói"}[x]) or "do"
    ds = [r for r in R if (r.get("radar") if chon == "gh" else r["mau"] == chon)]
    if not ds:
        st.caption("Không có khách nào ở nhóm này 👍")
    hom = db.now_vn().date()
    for r in ds:
        k = r["k"]
        ma = k["ma"]
        with st.container(border=True):
            c1, c2 = st.columns([3, 1.2], vertical_alignment="center")
            rd = (f' <span class="dn-rd">💰 {E(r["radar"]["mo_ta"])}</span>' if r.get("radar") else "")
            c1.markdown(f"<div style='display:flex;gap:10px;align-items:center'>{hinh.the_avatar(hinh.avatar_khach(k), k['ho_ten'], 42)}"
                        f"<div><b>{E(k['ho_ten'])}</b> {den.TEN_MAU[r['mau']][0]}{rd}<br><span style='font-size:.78rem;color:#8b8577'>"
                        + (f"Báo cáo gần nhất {r['lan_cuoi']:%d/%m}" if r.get("lan_cuoi") else "Chưa báo cáo")
                        + ("" if r.get("online", True) else " · chưa dùng web") + "</span></div></div>", unsafe_allow_html=True)
            if r.get("t"):
                c2.markdown(f"<div style='text-align:right;font-size:.8rem;color:#8b8577'>🔥 {r['t']['chuoi']} ngày · "
                            f"{r['t']['diem_tuan']} điểm tuần</div>", unsafe_allow_html=True)
            ld = "".join(f'<div class="dn-ld">• {E(x["hlv"])}</div>' for x in r["ly_do"])
            kh = "".join(f'<div class="dn-kh">★ {E(x["hlv"])}</div>' for x in r["khen"][:3])
            if ld or kh:
                st.markdown(ld + kh, unsafe_allow_html=True)
            zl = zalo.link(k.get("sdt"))
            btns = st.columns(3 if zl else 2)
            if btns[0].button("✨ Tin Zalo tuần", key=f"dn_tin_{ma}", use_container_width=True):
                S[f"dn_mo_{ma}"] = "tin" if S.get(f"dn_mo_{ma}") != "tin" else None
            if btns[1].button("📄 Báo cáo hành trình", key=f"dn_ht_{ma}", use_container_width=True,
                              type="primary" if r.get("radar") else "secondary"):
                S[f"dn_mo_{ma}"] = "ht" if S.get(f"dn_mo_{ma}") != "ht" else None
            if zl:
                btns[2].link_button("💬 Mở Zalo", zl, use_container_width=True)
            mo = S.get(f"dn_mo_{ma}")
            if mo == "tin":
                hs = th.ho_so(ma)
                pc, _ = th.phong_cach(hs)
                ds_pc = ["ket_qua", "nhiet_tinh", "on_dinh", "phan_tich"]
                pc_ = st.selectbox("Giọng tin nhắn", ds_pc, index=ds_pc.index(pc) if pc in ds_pc else 2, key=f"dn_pc_{ma}",
                                   format_func=lambda x: th.PHONG_CACH[x][0] + (" · theo hồ sơ khách" if x == pc else ""))
                if not pc:
                    st.caption("Khách chưa làm Bảng hỏi 2 phút / chưa ghi Thấu hiểu → mặc định giọng nhẹ nhàng. Chọn giọng khác nếu cần.")
                if hs.get("nhan"):
                    st.caption(f"Khách muốn được nhắn: {hs['nhan']}")
                st.code(den.tin_zalo(k, r, pc_), language=None, wrap_lines=True)
                st.caption("Bấm biểu tượng sao chép góc phải → dán Zalo. Đọc lướt và sửa 1–2 chữ cho đúng giọng mình trước khi gửi.")
            elif mo == "ht":
                loi = st.text_area("Lời nhắn HLV / đề xuất giai đoạn tiếp (in trên ảnh, tối đa ~4 dòng)", key=f"dn_loi_{ma}", height=90,
                                   placeholder="VD: 12 tuần tới mình tập trung gọn eo và tăng sức mạnh — em giữ lịch T2-T4-T6 cho chị nhé.")
                if st.button("🖼 Tạo ảnh báo cáo", key=f"dn_htb_{ma}", type="primary"):
                    with st.spinner("Đang vẽ ảnh…"):
                        S[f"dn_png_{ma}"] = hanh_trinh.anh(k, loi)
                png = S.get(f"dn_png_{ma}")
                if png:
                    x1, x2 = st.columns([1, 1.2], vertical_alignment="center")
                    x1.image(png, use_container_width=True)
                    x2.download_button("⬇️ Tải ảnh gửi Zalo", png, f"{config.VERSION}_{hom:%Y-%m-%d}_Hanh-trinh_{_ten_file(k)}.png",
                                       "image/png", type="primary", use_container_width=True, key=f"dn_htd_{ma}")
                    x2.caption("Gửi kèm đề xuất gói tiếp theo trước khi hết gói 1–2 tuần — khách thấy rõ mình đã đi được bao xa.")
