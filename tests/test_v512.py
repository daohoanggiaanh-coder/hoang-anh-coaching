"""v5.12 — sao lưu + đồng ý dữ liệu."""
import io
import json
import shutil
import subprocess
from datetime import datetime

import pytest

from core import config, dang_ky as dk, db, dong_y as dy, hinh, sao_luu as sl, store
from tests.test_core import _khach, tam  # noqa: F401


def test_apps_script_sao_luu():
    if not shutil.which("node"):
        pytest.skip("không có node")
    r = subprocess.run(["node", str(config.ROOT / "tests/js/test_sao_luu.js")], capture_output=True, text=True)
    assert r.returncode == 0 and "OK" in r.stdout, r.stderr


def test_dong_y_ghi_them_khong_ghi_de():
    _khach()
    assert dy.trang_thai("R001") == {"suc_khoe": None, "anh": None, "quang_ba": None} and dy.chua_xac_nhan(store.clients())
    assert dy.ghi("R001", "quang_ba", True, "Cổng khách", "Lan") and dy.ghi("R001", "quang_ba", False, "Cổng khách", "Lan")
    assert dy.trang_thai("R001")["quang_ba"] is False and [x["gia_tri"] for x in dy.lich_su("R001")] == [False, True]
    assert all(x["luc"] and x["phien_ban"] and x["noi_dung"] and x["cach"] for x in dy.lich_su("R001"))
    assert not dy.ghi("R001", "muc_la", True, "x", "x") and not dy.ghi("", "anh", True, "x", "x")
    assert dy.da_tu_choi("quang_ba") == {"R001"} and dy.da_tu_choi("anh") == set()
    assert store.hang_cho() == []                                        # không lẫn vào hàng chờ gửi Zalo


def test_khach_het_goi_van_rut_duoc(monkeypatch):
    import streamlit as st
    _khach()
    monkeypatch.setitem(st.session_state, "_khoa_mem", True)
    assert not db.append("NhatKy", "x", {"a": 1}, "Lan", "R001")
    assert dy.ghi("R001", "anh", False, "Cổng khách", "Lan") and dy.trang_thai("R001")["anh"] is False


def test_rut_quang_ba_an_anh_thanh_qua():
    _khach()
    _khach("R002")
    for ma in ("R001", "R002", ""):
        hinh.luu_transform({"ten": f"ca {ma}", "ma_kh": ma, "dong_y": True, "hien": True, "anh_ds": ["a"]}, "HLV")
    assert len(hinh.transforms()) == 3
    dy.ghi("R001", "quang_ba", False, "Link xác nhận", "khach_link")
    assert {t["ten"] for t in hinh.transforms()} == {"ca R002", "ca "} and len(hinh.transforms(ca_an=True)) == 3
    dy.ghi("R001", "quang_ba", True, "Link xác nhận", "khach_link")
    assert len(hinh.transforms()) == 3


def test_phieu_chuyen_sang_khach_giu_gio():
    ma = dk.tao_link("Mới", "chị", "HLV")
    d = {"ho_ten": "Trần Văn Mới", "sdt": "0901234567", "dong_y": {**dy.goi_phieu({"suc_khoe": True}), "luc": "2026-12-20 08:00:00"}}
    assert dk.gui(ma, dk.doc_link(ma), d)
    kh = dk.tao_khach(dk.ho_so_moi()[0][1], "HLV")
    assert dy.trang_thai(kh) == {"suc_khoe": True, "anh": False, "quang_ba": False}
    assert {x["luc"] for x in dy.lich_su(kh)} == {"2026-12-20 08:00:00"}
    kh2 = dk.tao_khach({"ho_ten": "Hồ sơ cũ"}, "HLV")                    # phiếu trước v5.12 không có mục này
    assert kh2 and dy.trang_thai(kh2)["suc_khoe"] is None


def test_link_dong_y():
    _khach()
    a = dy.tao_link("R001", "HLV")
    assert a == dy.tao_link("R001", "HLV") and dy.khach_cua_link(a.split("dy=")[1])["ma"] == "R001"
    assert dy.khach_cua_link("bay-ba") is None and a in dy.tin_zalo(store.client("R001"), a)


def test_xuat_excel_day_du_va_so_sanh():
    from core import auth
    _khach(sdt="0901234567", ghi_chu="=1+1\x07")
    auth.save_account("R001", "lan", "matkhau1", "HLV")
    dai = "ă" * 40000
    assert db.append("NhatKy", "dai", {"t": dai}, "HLV", "R001")
    f = sl.xuat_excel()
    acc = [r for r in db.rows("TaiKhoan")][0]
    h = json.loads(acc["du_lieu"])["hash"]
    d = sl.doc_excel(io.BytesIO(f))
    assert set(d) == set(db.BANG) and all(len(d[b]) == len(db.rows(b)) for b in db.BANG)
    assert h not in d["TaiKhoan"][0][4] and json.loads(d["NhatKy"][0][4])["t"] == dai
    assert json.loads(d["KhachHang"][0][4])["sdt"] == "0901234567"
    db.append("CanNang", "R001|1", {"kg": 60}, "x", "R001")
    moi = sl.doc_excel(io.BytesIO(sl.xuat_excel()))
    assert all(r["dat"] for r in sl.so_sanh(d, moi))                     # gốc nhiều dòng hơn là bình thường
    assert [r["bang"] for r in sl.so_sanh(moi, d) if not r["dat"]] == ["CanNang"]


def test_xuat_excel_khong_xuat_file_thieu(monkeypatch):
    db.clear()
    monkeypatch.setattr(db, "_fetch", lambda b: None if b == "SoDo" else [])
    with pytest.raises(RuntimeError):
        sl.xuat_excel()


def test_qua_han():
    t = {"cuoi": {"luc": "2026-12-24 02:10"}}
    assert not sl.qua_han(t, datetime(2026, 12, 25, 2, 30)) and sl.qua_han(t, datetime(2026, 12, 26, 2, 30)) and sl.qua_han({"cuoi": None})
