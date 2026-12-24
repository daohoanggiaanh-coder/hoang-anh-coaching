"""v5.12 (2026-12-24) — SỰ ĐỒNG Ý CỦA KHÁCH về dữ liệu: 3 mục tách riêng, không mục nào được chọn sẵn.

Lưu ở bảng HangCho (không cần sửa Apps Script), CHỈ GHI THÊM — mỗi lần đồng ý hoặc rút là 1 dòng mới, dòng cũ giữ nguyên:
  dyk|<mã khách>|<mục>|<ngẫu nhiên> = {ma, muc, gia_tri, luc, phien_ban, noi_dung (đúng câu khách đã đọc), cach}
  dyl|<token>                       = link riêng để khách tự xác nhận, không cần tài khoản
trang_thai luôn khác "cho" để không lẫn vào hàng chờ gửi Zalo (store.hang_cho).
"""
from __future__ import annotations

import secrets

from core import db, store

BASE = "https://hoang-anh-coaching.streamlit.app/"
PHIEN_BAN = "v1 · 2026-12-24"
MUC: dict[str, tuple[str, str]] = {
    "suc_khoe": ("Hồ sơ sức khoẻ và số đo",
                 "Tôi đồng ý để HLV Hoàng Anh lưu và dùng thông tin sức khoẻ, chấn thương, số đo cơ thể của tôi để lên giáo án và thực đơn. "
                 "Tôi hiểu đây là dữ liệu cá nhân nhạy cảm."),
    "anh": ("Ảnh theo dõi cơ thể",
            "Tôi đồng ý để HLV Hoàng Anh chụp và lưu ảnh cơ thể của tôi để theo dõi tiến bộ. Ảnh này không dùng để quảng bá."),
    "quang_ba": ("Dùng ảnh trước và sau để giới thiệu",
                 "Tôi đồng ý để HLV Hoàng Anh đăng ảnh trước và sau cùng kết quả tập của tôi để giới thiệu dịch vụ."),
}
CACH_HLV = ["Khách nhắn Zalo", "Khách ký giấy", "Khách nói trực tiếp"]


def ghi(ma: str, muc: str, gia_tri: bool, cach: str, nguoi: str, luc: str = "", phien_ban: str = "", noi_dung: str = "") -> bool:
    if muc not in MUC or not str(ma or "").strip():
        return False
    return db.append("HangCho", f"dyk|{ma}|{muc}|{secrets.token_hex(5)}",
                     {"ma": ma, "muc": muc, "gia_tri": bool(gia_tri), "luc": luc or db.now_str(), "phien_ban": phien_ban or PHIEN_BAN,
                      "noi_dung": noi_dung or MUC[muc][1], "cach": cach, "trang_thai": "dong_y"}, nguoi, ma, bo_qua_khoa=True)


def _tat_ca() -> list[dict]:
    return [v for k, v in db.latest("HangCho").items() if k.startswith("dyk|")]


def lich_su(ma: str) -> list[dict]:
    """Mới nhất trước."""
    return [v for v in _tat_ca() if v.get("ma") == ma][::-1]


def _hien_tai() -> dict[tuple[str, str], dict]:
    out: dict[tuple[str, str], dict] = {}
    for v in _tat_ca():                                  # theo thứ tự ghi → dòng sau cùng thắng
        out[(str(v.get("ma")), str(v.get("muc")))] = v
    return out


def trang_thai(ma: str) -> dict[str, bool | None]:
    """{mục: True đồng ý · False không / đã rút · None chưa hỏi}."""
    h = _hien_tai()
    return {m: (bool(h[(ma, m)].get("gia_tri")) if (ma, m) in h else None) for m in MUC}


def da_tu_choi(muc: str) -> set[str]:
    """Mã các khách đang KHÔNG đồng ý mục này (đã rút hoặc từ chối)."""
    return {ma for (ma, m), v in _hien_tai().items() if m == muc and not v.get("gia_tri")}


def chua_xac_nhan(ds: list[dict]) -> list[dict]:
    """Khách chưa trả lời mục bắt buộc (sức khoẻ). KHÔNG khoá ai — chỉ để HLV nhắc."""
    h = _hien_tai()
    return [k for k in ds if (k["ma"], "suc_khoe") not in h]


def tu_phieu(ma: str, d: dict | None, nguoi: str) -> bool:
    """Chuyển lựa chọn trên phiếu đăng ký online sang hồ sơ khách, giữ nguyên giờ khách bấm và câu khách đã đọc."""
    if not isinstance(d, dict):
        return True
    nd = d.get("noi_dung") or {}
    return all([ghi(ma, m, bool(d[m]), "Phiếu đăng ký online", nguoi, d.get("luc", ""), d.get("phien_ban", ""), nd.get(m, ""))
                for m in MUC if m in d])


def goi_phieu(chon: dict[str, bool]) -> dict:
    return {**{m: bool(chon.get(m)) for m in MUC}, "luc": db.now_str(), "phien_ban": PHIEN_BAN, "noi_dung": {m: MUC[m][1] for m in MUC}}


# ------------------------------------------------------------------ link xác nhận (khách không cần tài khoản)
def tao_link(ma: str, nguoi: str) -> str | None:
    """Mỗi khách 1 link, dùng lại link cũ nếu có."""
    for k, v in db.latest("HangCho").items():
        if k.startswith("dyl|") and v.get("ma") == ma and v.get("trang_thai") == "link":
            return f"{BASE}?dy={k[4:]}"
    t = secrets.token_urlsafe(16)
    return f"{BASE}?dy={t}" if db.append("HangCho", f"dyl|{t}", {"ma": ma, "trang_thai": "link", "tao": db.now_str()}, nguoi, ma) else None


def khach_cua_link(token: str) -> dict | None:
    v = db.latest("HangCho").get(f"dyl|{token}")
    return store.client(v["ma"]) if v and v.get("trang_thai") == "link" and v.get("ma") else None


def tin_zalo(k: dict, link: str) -> str:
    goi, toi = store.xung(k)
    return (f"{goi[:1].upper() + goi[1:]} ơi, {toi} đang sắp xếp lại hồ sơ khách cho cẩn thận hơn 🙏\n"
            f"{goi[:1].upper() + goi[1:]} bấm link này, chọn những gì đồng ý để {toi} lưu (mất khoảng 1 phút):\n{link}\n"
            f"Mục nào không thích thì cứ bỏ trống, việc tập vẫn như bình thường ạ.")
