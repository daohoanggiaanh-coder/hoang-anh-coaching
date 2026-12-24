"""v5.3 — Phiếu "Hồ sơ trước khi lên giáo án" (link công khai, không cần đăng nhập).

Link:  https://hoang-anh-coaching.streamlit.app/?dk=<mã>
  · HLV tạo link riêng cho từng khách (gọi đúng tên) hoặc 1 link chung.
  · Lưu ở bảng HangCho:  dkl|<mã> = link · dk|<mã> (link riêng) hoặc dk|<mã>|<số> (link chung) = hồ sơ khách gửi.
Khách CHỈ thấy phiếu này — không thấy giáo án, menu hay dữ liệu khác.
"""
from __future__ import annotations

import secrets

from core import db, store

BASE = "https://hoang-anh-coaching.streamlit.app/"
MUC_TIEU = ["Giảm mỡ – giảm cân", "Giảm mỡ & săn chắc / tăng cơ", "Tăng cơ – tăng cân", "Khoẻ mạnh – dẻo dai – giảm đau mỏi",
            "Tăng sức mạnh – hiệu suất thể thao", "Lấy lại vóc dáng sau sinh"]
LOAI_MT = {MUC_TIEU[0]: "giam_mo", MUC_TIEU[1]: "recomp", MUC_TIEU[2]: "tang_co", MUC_TIEU[3]: "suc_khoe",
           MUC_TIEU[4]: "suc_manh", MUC_TIEU[5]: "giam_mo"}
VUNG = ["Bụng – eo", "Mông", "Đùi – chân", "Bắp tay", "Ngực", "Lưng – tư thế", "Vai", "Toàn thân"]
NOI_TAP = ["Phòng gym đầy đủ máy", "Ở nhà – có tạ đơn / dây kháng lực", "Ở nhà – không có dụng cụ", "Kết hợp gym và nhà"]
THOI_LUONG = ["45 phút", "60 phút", "75 phút", "90 phút"]
DAU = ["Không có", "Cổ", "Vai", "Lưng trên", "Lưng dưới", "Hông", "Gối", "Cổ chân", "Cổ tay / khuỷu tay"]
BENH = ["Không có", "Huyết áp", "Tim mạch", "Tiểu đường / tiền tiểu đường", "Hen suyễn", "Tuyến giáp", "Rối loạn nội tiết", "Khác"]
DAC_BIET = ["Không", "Đang mang thai", "Sau sinh dưới 6 tháng", "Sau sinh 6–12 tháng", "Mới phẫu thuật (dưới 6 tháng)"]
SO_BUA = ["2 bữa", "3 bữa", "3 bữa + 1–2 bữa phụ", "Không cố định"]
AN_NGOAI = ["Hầu như tự nấu", "Ăn ngoài 1 bữa / ngày", "Ăn ngoài 2 bữa / ngày", "Gần như ăn ngoài hết"]
CHE_DO = ["Ăn bình thường", "Ăn chay", "Ăn kiêng tinh bột / keto", "Nhịn ăn gián đoạn"]
RUOU = ["Không uống", "Thỉnh thoảng", "1–2 lần / tuần", "Từ 3 lần / tuần (hay tiếp khách)"]
NUOC = ["Dưới 1 lít", "1–2 lít", "Trên 2 lít"]
BUOC = ["Dưới 4.000 bước", "4.000–7.000 bước", "7.000–10.000 bước", "Trên 10.000 bước", "Không rõ"]
STRESS = ["Thấp", "Vừa", "Cao", "Rất cao"]
PHONG_CACH = {"Nói thẳng, đi thẳng vào việc, thích thử thách": "ket_qua",
              "Vui vẻ, nhiều năng lượng, hay đổi bài mới": "nhiet_tinh",
              "Nhẹ nhàng, từ từ, an toàn là trên hết": "on_dinh",
              "Giải thích rõ lý do, có số liệu cụ thể": "phan_tich"}
BO_CUOC = ["Bận công việc / tăng ca", "Đi công tác", "Con nhỏ / việc gia đình", "Ăn ngoài, tiếp khách nhiều", "Ngủ ít / stress",
           "Đau mỏi / chấn thương", "Mau chán", "Không thấy kết quả nhanh", "Chưa từng bỏ cuộc"]
LIEN_LAC = ["Zalo", "Gọi điện", "Messenger"]
NGAY = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def _hc() -> dict:
    return db.latest("HangCho")


def tao_link(ten: str, goi: str, nguoi: str) -> str | None:
    ma = secrets.token_urlsafe(6).replace("-", "x").replace("_", "y")
    ok = db.append("HangCho", f"dkl|{ma}", {"loai": "rieng" if ten.strip() else "chung", "ten": ten.strip(), "goi": goi.strip(),
                                            "tao": db.now_str(), "trang_thai": "link"}, nguoi)
    return ma if ok else None


def link(ma: str) -> str:
    return f"{BASE}?dk={ma}"


def doc_link(ma: str) -> dict | None:
    v = _hc().get(f"dkl|{ma}")
    return v if v and v.get("trang_thai") == "link" else None


def links() -> list[tuple[str, dict]]:
    return sorted(((k[4:], v) for k, v in _hc().items() if k.startswith("dkl|") and v.get("trang_thai") == "link"),
                  key=lambda x: x[1].get("tao", ""), reverse=True)


def da_gui(ma: str) -> dict | None:
    return _hc().get(f"dk|{ma}")


def gui(ma: str, lk: dict, data: dict) -> bool:
    key = f"dk|{ma}" if lk.get("loai") == "rieng" else f"dk|{ma}|{secrets.token_hex(3)}"
    return db.append("HangCho", key, {**data, "_link": ma, "gui_luc": db.now_str(), "trang_thai": "moi"}, "khach_dk")


def ho_so_moi(ca_cu: bool = False) -> list[tuple[str, dict]]:
    ds = [(k, v) for k, v in _hc().items() if k.startswith("dk|") and v.get("ho_ten")
          and (ca_cu or v.get("trang_thai") == "moi")]
    return sorted(ds, key=lambda x: x[1].get("gui_luc", ""), reverse=True)


def danh_dau(key: str, v: dict, trang_thai: str, nguoi: str, ma_kh: str = "") -> bool:
    return db.append("HangCho", key, {**{a: b for a, b in v.items() if not str(a).startswith("_") or a == "_link"},
                                      "trang_thai": trang_thai, "ma_kh_tao": ma_kh}, nguoi)


def tao_khach(v: dict, nguoi: str) -> str | None:
    """Hồ sơ → khách mới (điền sẵn hồ sơ đầy đủ + Thấu hiểu khách). Trả mã khách."""
    from core import thau_hieu as th
    DS = store.clients()
    ma = store.ma_moi(DS)
    ct = ", ".join(x for x in v.get("dau", []) if x != "Không có")
    if v.get("dau_mo_ta"):
        ct = (ct + " — " if ct else "") + v["dau_mo_ta"]
    benh = ", ".join(x for x in v.get("benh", []) if x != "Không có")
    if v.get("dac_biet") and v["dac_biet"] != "Không":
        benh = (benh + " · " if benh else "") + v["dac_biet"]
    mt = v.get("muc_tieu", "") + (f" · ưu tiên {', '.join(v['vung'])}" if v.get("vung") else "")
    k = {"ma": ma, "ho_ten": v.get("ho_ten", ""), "sdt": v.get("sdt", ""), "ten_zalo": v.get("ho_ten", ""),
         "goi_khach": v.get("_goi", ""), "trang_thai": "Đang tập", "ngay_sinh": f"{v.get('nam_sinh')}-01-01" if v.get("nam_sinh") else "",
         "gioi_tinh": v.get("gioi_tinh", ""), "chieu_cao": v.get("chieu_cao", ""), "muc_tieu": mt,
         "muc_tieu_loai": LOAI_MT.get(v.get("muc_tieu"), ""), "can_mong_muon": v.get("can_dich") or "",
         "can_muc_tieu": v.get("can_dich") or "", "chan_thuong": ct, "benh_nen": benh, "thuoc": v.get("thuoc", ""),
         "nghe_nghiep": v.get("nghe_nghiep", ""), "khu_vuc": v.get("khu_vuc", ""), "kinh_nghiem": v.get("kinh_nghiem", ""),
         "mon_da_tap": ", ".join(v.get("mon_da_tap", [])), "buoi_co_the": v.get("so_buoi", ""),
         "khung_gio": ", ".join(v.get("khung_gio", [])), "cong_viec": v.get("cong_viec", ""), "giac_ngu": v.get("giac_ngu", ""),
         "ly_do": v.get("ly_do", ""), "email": v.get("email", ""),
         "ghi_chu": f"Hồ sơ đăng ký online {v.get('gui_luc', '')[:10]} · cân {v.get('can_nang', '')} kg · nơi tập: {v.get('noi_tap', '')}"}
    if not store.save_client(k, nguoi):
        return None
    from core import dong_y
    dong_y.tu_phieu(ma, v.get("dong_y"), nguoi)            # v5.12: chuyển 3 mục đồng ý, giữ giờ khách bấm
    pc = PHONG_CACH.get(v.get("phong_cach", ""))
    th.luu(ma, {"rao_can": [x for x in v.get("bo_cuoc", []) if x in th.RAO_CAN],
                "ks_diem": {pc: 2} if pc else {}, "nhan": th.NHAN[1],
                "ghi_chu_dk": v.get("ghi_them", "")}, nguoi)
    return ma


# ------------------------------------------------------------------ tóm tắt cho HLV
def tom_tat(v: dict) -> list[tuple[str, list[tuple[str, str]]]]:
    j = lambda x: ", ".join(x) if isinstance(x, list) else str(x or "")  # noqa: E731
    return [
        ("👤 Cá nhân", [("Họ tên", v.get("ho_ten")), ("SĐT / Zalo", v.get("sdt")), ("Năm sinh", v.get("nam_sinh")),
                        ("Giới tính", v.get("gioi_tinh")), ("Chiều cao · cân", f"{v.get('chieu_cao')} cm · {v.get('can_nang')} kg"),
                        ("Vòng eo", f"{v.get('vong_eo')} cm" if v.get("vong_eo") else ""), ("Nghề nghiệp", v.get("nghe_nghiep")),
                        ("Công việc", v.get("cong_viec")), ("Khu vực", v.get("khu_vuc"))]),
        ("🎯 Mục tiêu", [("Mục tiêu", v.get("muc_tieu")), ("Vùng ưu tiên", j(v.get("vung"))), ("Cân mong muốn", v.get("can_dich")),
                         ("Mốc thời gian", v.get("moc")), ("Vì sao bây giờ", v.get("ly_do")), ("Mức quyết tâm", f"{v.get('quyet_tam')}/10")]),
        ("🏋️ Tập luyện", [("Kinh nghiệm", v.get("kinh_nghiem")), ("Môn đã tập", j(v.get("mon_da_tap"))),
                           ("Số buổi / tuần", v.get("so_buoi")), ("Ngày tập được", j(v.get("ngay"))), ("Khung giờ", j(v.get("khung_gio"))),
                           ("Thời lượng", v.get("thoi_luong")), ("Nơi tập", v.get("noi_tap")), ("Thích / ngại bài", v.get("bai_thich"))]),
        ("🩺 Sức khoẻ", [("Đau / chấn thương", j(v.get("dau"))), ("Mô tả", v.get("dau_mo_ta")), ("Bệnh lý", j(v.get("benh"))),
                         ("Thuốc", v.get("thuoc")), ("Trường hợp đặc biệt", v.get("dac_biet")), ("BS hạn chế vận động", v.get("bs_han_che"))]),
        ("🍽 Ăn uống & sinh hoạt", [("Số bữa", v.get("so_bua")), ("Ăn ngoài", v.get("an_ngoai")), ("Chế độ ăn", v.get("che_do")),
                                    ("Không ăn / dị ứng", v.get("khong_an")), ("Rượu bia", v.get("ruou")), ("Nước", v.get("nuoc")),
                                    ("TPBS đang dùng", v.get("tpbs")), ("Giấc ngủ", v.get("giac_ngu")), ("Stress", v.get("stress")),
                                    ("Bước chân / ngày", v.get("buoc"))]),
        ("💬 Đồng hành", [("Phong cách muốn", v.get("phong_cach")), ("Hay bỏ cuộc vì", j(v.get("bo_cuoc"))),
                          ("Liên lạc qua", v.get("lien_lac")), ("Muốn HLV biết thêm", v.get("ghi_them"))]),
    ]
