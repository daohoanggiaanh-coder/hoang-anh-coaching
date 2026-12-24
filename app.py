# Hoàng Anh Coaching v5.1 (2026-12-09) — điểm vào: đăng nhập → trang HLV hoặc cổng khách
# Chạy local:  streamlit run app.py   (chưa nối Google Sheets → dữ liệu lưu data/_local, HLV đăng nhập demo / demo)
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Hoàng Anh Coaching", page_icon=str(ROOT / "assets" / "app" / "favicon.png")
                   if (ROOT / "assets" / "app" / "favicon.png").exists() else "💪", layout="wide")

def _fresh_core():
    """Streamlit Cloud sau mỗi lần đẩy bản mới đôi khi nạp lại trang (views) nhưng giữ module core.* cũ → AttributeError.
    File VERSION khác bản đang chạy → nạp lại toàn bộ core.* (config trước), rồi views.* (giống Atlas Academy v3.30)."""
    import importlib
    import sys
    cfg = sys.modules.get("core.config")
    if not cfg:
        return
    try:
        v = (ROOT / "VERSION").read_text(encoding="utf-8").split("·")[0].strip()
    except OSError:
        return
    if v and v != getattr(cfg, "VERSION", v):
        importlib.reload(cfg)
        for n in sorted(m for m in list(sys.modules) if m.startswith(("core.", "views.")) and m != "core.config"):
            try:
                importlib.reload(sys.modules[n])
            except Exception:  # noqa: BLE001
                pass


_fresh_core()
from core import auth, config, db, pwa, ui  # noqa: E402

ui.setup()
auth.sync_cookie()


def _duong_dan() -> str:
    from urllib.parse import urlparse
    try:
        return urlparse(st.context.url or "").path.strip("/").split("/")[-1]
    except Exception:  # noqa: BLE001
        return ""


pwa.chen_icon()


def man_dang_nhap():
    if "_dich" not in st.session_state:
        st.session_state["_dich"] = _duong_dan()        # mở link trang con → đăng nhập xong vào thẳng trang đó
    auth.read_browser()
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none!important}</style>",
                unsafe_allow_html=True)
    if auth.dang_doc_ve():
        # v4.6: đang đọc vé "ghi nhớ đăng nhập" (2–5 giây) → màn chờ; ô đăng nhập chỉ hiện nếu máy không có vé
        # (CSS tự hiện ô đăng nhập sau 6 giây phòng khi trình duyệt chặn thành phần đọc vé)
        st.markdown("<style>@keyframes hacHien{to{visibility:visible;opacity:1}}@keyframes hacAn{to{visibility:hidden;opacity:0;height:0}}"
                    ".st-key-hop_dn{visibility:hidden;opacity:0;animation:hacHien .3s 6s forwards}"
                    ".hac-cho{animation:hacAn .2s 6s forwards;text-align:center;padding:16vh 0 0}"
                    ".hac-cho .v{width:34px;height:34px;border:3px solid #D9B65C40;border-top-color:#D9B65C;border-radius:50%;"
                    "margin:18px auto;animation:hacQuay .8s linear infinite}@keyframes hacQuay{to{transform:rotate(360deg)}}</style>"
                    f"<div class='hac-cho'><img src='data:image/png;base64,{pwa.logo_b64()}' style='width:84px;height:84px;"
                    "border-radius:20px'><div class='v'></div><div style='font-weight:700;opacity:.75'>Đang mở…</div></div>",
                    unsafe_allow_html=True)
    _, giua, _ = st.columns([1, 1.3, 1])
    with giua, st.container(key="hop_dn"):
        st.markdown("<div style='height:4vh'></div>"
                    f"<div style='text-align:center;margin-bottom:10px'><img src='data:image/png;base64,{pwa.logo_b64()}' "
                    "style='width:92px;height:92px;border-radius:22px'></div>",
                    unsafe_allow_html=True)
        ui.hero(config.BRAND, "Chào mừng quay lại", "Giáo án · thực đơn · số tạ · tiến độ — riêng cho bạn.")
        with st.form("login"):
            u = st.text_input("Tên đăng nhập", autocomplete="username")
            p = st.text_input("Mật khẩu", type="password", autocomplete="current-password")
            nho = st.checkbox("Ghi nhớ đăng nhập trên máy này", value=True)
            if st.form_submit_button("Đăng nhập", type="primary", use_container_width=True):
                user, loi = auth.login(u, p)
                if user:
                    auth.set_user(user, nho)
                    st.rerun()
                st.error(loi)
        st.markdown("<div style='text-align:center;font-size:.8rem;opacity:.75;margin-top:8px'>Chưa có tài khoản hoặc quên mật khẩu? "
                    "Nhắn HLV Hoàng Anh để được cấp lại.</div>", unsafe_allow_html=True)
        if not db._url():
            st.markdown("<div style='text-align:center;font-size:.78rem;opacity:.7;margin-top:4px'>🧪 Đang chạy thử (chưa nối Google Sheets) — "
                        "HLV đăng nhập <b>demo / demo</b>.</div>", unsafe_allow_html=True)
    ui.footer()


from views import bang_gia_ui as _bg_ui  # noqa: E402
from views import lich_day_ui as _ld_ui  # noqa: E402
if st.query_params.get("dk"):                       # v5.3: link hồ sơ trước khi lên giáo án — khách KHÔNG thấy gì khác của app
    from views import dang_ky_ui as _dk_ui
    _dk_ui.phieu(str(st.query_params.get("dk")))
    st.stop()
if st.query_params.get("trong"):                    # v5.7: lịch trống cho khách tiềm năng — không đăng nhập, không thấy gì khác
    from views import lich_trong_ui as _lt_ui
    _lt_ui.trang_khach(str(st.query_params.get("trong")))
    st.stop()
if st.query_params.get("dy"):                       # v5.12: khách tự chọn đồng ý dữ liệu, không cần tài khoản
    from views import dong_y_ui as _dy_ui
    _dy_ui.trang_link(str(st.query_params.get("dy")))
    st.stop()
if st.query_params.get("letan"):                    # v5.11: lịch chỉ xem cho lễ tân
    _ld_ui.trang_le_tan(str(st.query_params.get("letan")))
    st.stop()
if st.query_params.get("dan") or st.query_params.get("bo"):   # v5.5.1: link thêm / bỏ nhanh lịch — giữ qua bước đăng nhập
    st.session_state["_ld_dan"] = (str(st.query_params.get("dan") or ""), str(st.query_params.get("tu") or ""),
                                   str(st.query_params.get("bo") or ""))
user = auth.current_user()
st.session_state["_khoa_mem"] = False                 # v5.0: chỉ phiên khách hết gói mới bật (đặt lại ở nhánh khách)
if not user:
    man_dang_nhap()
    st.stop()
db.tai_truoc()                                          # v2.7: lần đầu mở web — tải song song mọi bảng (nhanh hơn tải lần lượt)
if db.loi():                                            # v5.10: báo rõ thay vì hiện app trống
    st.error("Chưa đọc được dữ liệu từ Google Sheets (mạng chập chờn). Đừng nhập hay lưu gì lúc này.")
    if st.button("↻ Thử lại", type="primary"):
        db.clear()
        st.rerun()
    st.stop()

if user["role"] == "coach":
    from views import coach as V
    pages = {                                           # v3.7: chia nhóm theo việc trong ngày cho dễ tìm
        "📅 Hôm nay": [st.Page(V.lich, title="Lịch & nhắc tập", icon="📅", url_path="lich", default=True),
                      st.Page(_ld_ui.trang, title="Lịch dạy tuần", icon="🗓", url_path="lich_day"),
                      st.Page(V.tong_ket, title="Tổng kết ngày", icon="📝", url_path="tong_ket"),
                      st.Page(V.cham_soc, title="Chăm sóc khách", icon="✨", url_path="cham_soc"),
                      st.Page(V.cam_ket, title="Đèn giao thông khách", icon="🚦", url_path="cam_ket")],
        "👥 Khách hàng": [st.Page(V.khach, title="Khách & tài khoản", icon="👤", url_path="khach"),
                         st.Page(V.goi_buoi, title="Gói & buổi tập", icon="📦", url_path="goi_buoi"),
                         st.Page(_bg_ui.trang, title="Bảng giá", icon="💎", url_path="bang_gia"),
                         st.Page("views/dang_ky_trang.py", title="Hồ sơ đăng ký", icon="📝", url_path="ho_so_dk"),
                         st.Page(V.thong_ke_buoi, title="Thống kê buổi tập", icon="📊", url_path="thong_ke_buoi"),
                         st.Page("views/f1_ui.py", title="Tư vấn F1 · F2", icon="🎯", url_path="f1"),
                         st.Page(V.thau_hieu, title="Thấu hiểu khách 🔒", icon="🧠", url_path="thau_hieu"),
                         st.Page(V.khach_thay, title="Khách thấy gì", icon="👁", url_path="khach_thay"),
                         st.Page(V.dong_y, title="Đồng ý dữ liệu", icon="🔒", url_path="dong_y")],
        "🏋️ Tập luyện": [st.Page(V.tap, title="Giáo án khách", icon="🏋️", url_path="tap"),
                        st.Page(V.lo_trinh, title="Lộ trình & mục tiêu 🔒", icon="🗺", url_path="lo_trinh"),
                        st.Page(V.volume, title="Volume & bản đồ cơ", icon="💪", url_path="volume"),
                        st.Page(V.cardio, title="Cardio", icon="🏃", url_path="cardio")],
        "📈 Đo & tiến độ": [st.Page(V.tien_do, title="Tiến độ từng khách", icon="📈", url_path="tien_do"),
                          st.Page(V.tien_do_all, title="Tiến độ tất cả khách", icon="📊", url_path="tien_do_all"),
                          st.Page(V.quet_inbody, title="Quét phiếu InBody", icon="📷", url_path="quet_inbody")],
        "🍽 Dinh dưỡng": [st.Page(V.an, title="Thực đơn khách", icon="🍽", url_path="dinh_duong"),
                         st.Page(V.thuc_pham, title="Bảng thực phẩm", icon="🥗", url_path="thuc_pham")],
        "🛠 Công cụ": [st.Page(V.soan_tin, title="Soạn tin Zalo", icon="✉️", url_path="soan_tin"),
                      st.Page(V.email_bao_cao, title="Email báo cáo", icon="📧", url_path="email"),
                      st.Page(V.sao_luu, title="Sao lưu dữ liệu", icon="💾", url_path="sao_luu"),
                      st.Page(V.ho_so, title="Hồ sơ HLV & thành quả", icon="🏆", url_path="ho_so"),
                      st.Page(V.nhap_atlas, title="Chép khách từ Atlas", icon="📥", url_path="nhap_atlas")],
    }
else:
    from views import client as V
    from core import goi as _goi, store as _st
    _k = _st.client(user.get("ma_kh", ""))
    from core import xung_ho as _xh                    # v2.4: "bạn" → cách HLV gọi khách (chị Hoa, anh Tú…)
    _xh.cai()
    st.session_state["_xung_goi"] = _st.xung(_k)[0] if _k else ""
    _t = _goi.trang_thai(_k) if _k else {"vao": False, "ly_do": "Không tìm thấy hồ sơ."}
    if not _t["vao"]:                                    # v2.2: gói hết / bảo lưu / ngưng → khoá cả phiên đã ghi nhớ
        from views import goi_ui
        goi_ui.man_khoa(_k or {"ho_ten": user.get("name", "")}, _t)
        if st.button("Đăng xuất"):
            auth.logout()
            st.rerun()
        st.stop()
    _tr = _st.trang_khach(_st.quyen(_st.client(user.get("ma_kh", ""))))
    _cb = _st.co_ban(_k)
    # v5.0: KHOÁ MỀM theo hạn gói — vẫn đăng nhập; trang tính năng gắn 🔒 + thẻ gia hạn, trang tiến bộ chỉ xem
    _ps = _goi.get_package_status(_k)
    _km = _ps["status"] in ("expired", "paused")
    st.session_state["_khoa_mem"] = _km
    from views import khoa_mem_ui as _kmu
    _KHOA, _XEM = {"tong_ket", "tap_luyen", "cardio", "thuc_don", "lo_trinh"}, {"can_so_do", "thanh_qua", "tai_khoan"}

    def _P(fn, title, icon, path, default=False):
        if path == "tong_quan":
            fn = _kmu.bao_trang(fn, _k, _ps, "chu")
        elif _km and path in _KHOA:
            fn, title = _kmu.bao_trang(fn, _k, _ps, "khoa"), f"{title} 🔒"
        elif _km and path in _XEM:
            fn = _kmu.bao_trang(fn, _k, _ps, "xem")
        return st.Page(fn, title=title, icon=icon, url_path=path, default=default)
    pages = [_P(V.trang_chu, "Hôm nay" if _cb else "Tổng quan", "🏠", "tong_quan", default=True)]
    if not _cb:
        pages.append(_P(V.tong_ket, "Tổng kết ngày", "📅", "tong_ket"))
    if _cb:                                              # v2.7 + v5.1: giao diện cơ bản — chữ to, nút to, hỗ trợ nền tối
        st.markdown("<style>html{font-size:19px}.stButton button,[data-testid='stPageLink'] a{min-height:3.1rem;font-size:1.05rem}"
                    "[data-testid='stSidebarNavLink'] span{font-size:1.08rem}[data-testid='stHeaderActionElements']{display:none}"
                    "[data-testid='stPageLink'] a{border:1.5px solid #C8A458;border-radius:12px;background:#FAF6EB;justify-content:center}"
                    "html[data-hac-theme=dark] [data-testid='stPageLink'] a{background:#1A1814;border-color:#C8A458}"
                    "[data-testid='stPageLink'] p{font-weight:800}</style>", unsafe_allow_html=True)
    pages += [_P(*a_) for a_, on in (((V.tap, "Tập luyện", "🏋️", "tap_luyen"), _tr["tap"]),
                                     ((V.cardio, "Cardio", "🏃", "cardio"), _tr["cardio"]),
                                     ((V.an, "Thực đơn", "🍽", "thuc_don"), _tr["an"]),
                                     ((V.lo_trinh, "Lộ trình", "🗺", "lo_trinh"), _tr["lo_trinh"]),
                                     ((V.tien_do, "Cân & số đo", "📈", "can_so_do"), _tr["tien_do"]),
                                     ((V.thanh_qua, "Thành quả", "🏆", "thanh_qua"), _tr["thanh_qua"])) if on]
    pages.append(_P(V.tai_khoan, "Hồ sơ", "👤", "tai_khoan"))
    st.session_state["_trang_khach"] = pages[1:]          # v2.3: nút đi tới các trang ở Tổng quan

st.logo(str(ROOT / "assets" / "app" / "logo_sidebar.png"), size="large", icon_image=str(ROOT / "assets" / "app" / "logo_icon.png"))
def _the_nguoi(uri: str, nhan: str, ten: str, phu: str = "") -> str:
    from core import hinh as _h
    return (f"<div style='display:flex;gap:10px;align-items:center;margin:2px 0 12px'>{_h.the_avatar(uri, ten, 44)}"
            f"<div><div style='font-size:.66rem;letter-spacing:.14em;color:#A8A091;font-weight:700'>{nhan}</div>"
            f"<div style='font-size:1rem;font-weight:800;line-height:1.2'>{ui.E(ten)}</div>"
            + (f"<div style='font-size:.72rem;color:#A8A091'>{ui.E(phu)}</div>" if phu else "") + "</div></div>")


with st.sidebar:                                        # v2.2: tên + ảnh đại diện nhỏ
    try:
        from core import hinh as _h, store as _s2
        if user["role"] == "coach":
            st.markdown(_the_nguoi(_h.avatar_hlv(), "HUẤN LUYỆN VIÊN", user["name"]), unsafe_allow_html=True)
            _mk = st.session_state.get("hlv_kh_sel") or st.session_state.get("hlv_kh")
            if st.session_state.get("k_pick") not in (None, "__moi__"):
                _mk = st.session_state["k_pick"]
            _kx = _s2.client(_mk) if _mk else None
            if _kx:
                st.markdown(_the_nguoi(_h.avatar_khach(_kx), "ĐANG XEM KHÁCH", _kx.get("ho_ten", ""),
                                       _kx.get("trang_thai") or "Đang tập"), unsafe_allow_html=True)
        else:
            _kx = _s2.client(user.get("ma_kh", "")) or {}
            st.markdown(_the_nguoi(_h.avatar_khach(_kx) if _kx else "", "HỌC VIÊN", user["name"]), unsafe_allow_html=True)
            if _kx:
                _gd0 = "co_ban" if _s2.co_ban(_kx) else "chi_tiet"
                st.session_state["gd_khach"] = _gd0          # luôn theo hồ sơ (đổi ở hướng dẫn / HLV đổi cũng khớp)

                def _doi_gd(_kx=_kx):
                    _s2.save_client({**_kx, "giao_dien": st.session_state["gd_khach"]}, user["name"])
                st.radio("Giao diện", list(_s2.GIAO_DIEN), key="gd_khach", on_change=_doi_gd,
                         format_func=lambda x: _s2.GIAO_DIEN[x].split(" — ")[0])
                if st.button("❓ Xem hướng dẫn", use_container_width=True):
                    st.session_state.update({"ob_dang": True, "ob_i": 0})
                    st.session_state.pop("ob_xong", None)
                    st.rerun()
    except Exception:  # noqa: BLE001 — ảnh lỗi thì chỉ hiện tên
        st.markdown(f"<div style='font-size:1.05rem;font-weight:800;margin:2px 0 10px'>{ui.E(user['name'])}</div>", unsafe_allow_html=True)
nav = st.navigation(pages, position="sidebar", expanded=True)            # v2.4: khách cũng dùng menu bên trái
with st.sidebar:
    try:
        from core import nen as _nen                    # v3.2: nền sáng / tối tự động theo giờ, nhớ lựa chọn
        _nen.chon(user)
    except Exception:  # noqa: BLE001
        pass
    if st.button("Đăng xuất", use_container_width=True):
        auth.logout()
        st.rerun()
    st.caption(f"Dữ liệu: {db.backend()}")
_dich = st.session_state.pop("_dich", None)
if _dich and _dich != nav.url_path:
    _all = [x for g in (pages.values() if isinstance(pages, dict) else [pages]) for x in g]
    _to = next((x for x in _all if x.url_path == _dich), None)
    if _to:
        st.switch_page(_to)
if user["role"] == "client" and _k and not st.session_state.get("_xem_nhu"):
    from views import dong_luc_ui as _dlu                # hướng dẫn lần đầu (1 lần / khách) — hiện ở bất kỳ trang nào
    _dlu.lan_dau(_k, user["name"])
nav.run()
ui.footer()
