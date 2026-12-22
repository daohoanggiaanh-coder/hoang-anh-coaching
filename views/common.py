# Hoàng Anh Coaching v5.1 (2026-12-09) — khối giao diện dùng chung phẳng Monolith cho HLV và khách:
# dinh dưỡng · giáo án · ghi buổi tập · số tạ & kỷ lục · cân hằng ngày
from __future__ import annotations

import html
from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import db, dinh_duong as dd, giao_an as ga, store, tien_do as td, ui
from views import an_ngoai_ui as an_ui

E = html.escape
S = st.session_state


# =================================================================== dữ liệu nền
def can_pbf(ma: str) -> tuple[float | None, float | None, str]:
    """(cân mới nhất, % mỡ mới nhất, ngày cân)."""
    SD, CAN = td.so_do(ma), td.can_ngay(ma)
    moi = td.moi_nhat(SD, CAN) or {}
    pbf = None
    if not SD.empty and SD["pbf"].notna().any():
        pbf = float(SD.dropna(subset=["pbf"]).iloc[-1]["pbf"])
    ngay = moi.get("_ngay_can") or moi.get("ngay")
    kg = moi.get("can_nang")
    if kg is None or pd.isna(kg):          # lần đo mới nhất chỉ có vòng eo… → lấy lần cân gần nhất có số
        kg, ngay = None, None
        ds = []
        if not CAN.empty:
            ds += [(r["ngay"], r["kg"]) for _, r in CAN.dropna(subset=["kg"]).iterrows()]
        if not SD.empty and "can_nang" in SD:
            ds += [(r["ngay"], r["can_nang"]) for _, r in SD.dropna(subset=["can_nang"]).iterrows()]
        if ds:
            ngay, kg = max(ds, key=lambda x: str(x[0]))
    return (float(kg) if kg else None), pbf, (f"{ngay:%d/%m/%Y}" if ngay and hasattr(ngay, "strftime") else str(ngay or ""))


def ho_so_dd(k: dict) -> dict:
    """Thiết lập dinh dưỡng đã lưu + điền sẵn từ hồ sơ khách (giới tính, tuổi, cao, cân, % mỡ, ngày tập)."""
    hs = dict(db.latest("DinhDuong").get(f"hs|{k['ma']}", {}))
    kg, pbf, _ = can_pbf(k["ma"])
    hs.setdefault("gioi_tinh", k.get("gioi_tinh") or "Nam")
    from core import thong_tin as ttin                  # v2.3: hồ sơ khách là nguồn chung — ghi đè số cũ lưu riêng ở dinh dưỡng
    if k.get("gioi_tinh") in ("Nam", "Nữ"):
        hs["gioi_tinh"] = k["gioi_tinh"]
    if k.get("chieu_cao"):
        try:
            hs["cao"] = float(k["chieu_cao"])
        except ValueError:
            pass
    if k.get("muc_tieu_loai") or k.get("muc_tieu"):
        hs["muc_tieu"] = ttin.SANG_DD.get(ttin.muc_tieu(k), "giam_mo")
    if store.tuoi(k):
        hs["tuoi"] = store.tuoi(k)
    if k.get("chieu_cao"):
        hs.setdefault("cao", float(k["chieu_cao"]))
    if kg:
        hs["kg"] = kg
    if pbf and not hs.get("bo_pbf"):
        hs["pbf"] = pbf
    lich = store.lich_co_dinh(k)
    if lich:                                            # v2.6: lịch cố định (trang Khách) là nguồn duy nhất của ngày tập / số buổi
        hs["ngay_tap"] = sorted({int(x["thu"]) for x in lich})
        hs["buoi_tuan"] = len(hs["ngay_tap"])
    return hs


def luu_hs_dd(ma: str, hs: dict, nguoi: str) -> bool:
    return db.append("DinhDuong", f"hs|{ma}", {k: v for k, v in hs.items() if not k.startswith("_")}, nguoi, ma)


# =================================================================== DINH DƯỠNG
def form_dd(k: dict, hs: dict, vai: str, nguoi: str):
    """HLV sửa mọi thông số; khách chỉ sửa sở thích ăn (số bữa, giờ tập, chế độ ăn, món không ăn)."""
    hlv = vai == "hlv"
    with st.form(f"dd_f_{k['ma']}_{vai}"):
        if hlv:
            ui.sec("Thông số cơ thể")
            a, b, c, d, e = st.columns(5)
            gt = a.selectbox("Giới tính", ["Nam", "Nữ"], index=1 if str(hs.get("gioi_tinh")) == "Nữ" else 0)
            tuoi = b.number_input("Tuổi", 14, 90, int(hs.get("tuoi") or 30))
            cao = c.number_input("Cao (cm)", 120.0, 220.0, float(hs.get("cao") or 165), step=0.5)
            kg = d.number_input("Cân (kg)", 30.0, 250.0, float(hs.get("kg") or 60), step=0.1, help="Tự lấy cân mới nhất; sửa nếu cần")
            pbf = e.number_input("% mỡ (InBody)", 0.0, 60.0, float(hs.get("pbf") or 0), step=0.1, help="Để 0 nếu chưa đo")
            ui.sec("Vận động & tập luyện")
            a, b, c, d = st.columns(4)
            vd = a.selectbox("Ngoài giờ tập", list(dd.VAN_DONG), format_func=lambda x: dd.VAN_DONG[x][0],
                             index=list(dd.VAN_DONG).index(hs.get("van_dong", "nhe")) if hs.get("van_dong") in dd.VAN_DONG else 1)
            lich_k = store.lich_co_dinh(k)
            if lich_k:
                bt = int(hs.get("buoi_tuan") or len(lich_k))
                b.markdown(f"**Buổi tập / tuần:** {bt}  \n<span style='font-size:.75rem;color:#8b8577'>theo lịch cố định ở trang Khách</span>",
                           unsafe_allow_html=True)
            else:
                bt = b.number_input("Buổi tập / tuần", 0, 7, int(hs.get("buoi_tuan") or 3))
            pb = c.number_input("Phút / buổi", 20, 150, int(hs.get("phut_buoi") or 60), step=5)
            cd = d.selectbox("Cường độ", list(dd.CUONG_DO), format_func=lambda x: dd.CUONG_DO[x][0],
                             index=list(dd.CUONG_DO).index(hs.get("cuong_do", "vua")) if hs.get("cuong_do") in dd.CUONG_DO else 0)
            a, b, c = st.columns([1, 1, 2])
            cardio = a.number_input("Cardio thêm (phút / tuần)", 0, 900, int(hs.get("cardio_phut_tuan") or 0), step=15)
            bmr_ib = b.number_input("BMR trên phiếu InBody (kcal)", 0, 4000, int(hs.get("bmr_inbody") or 0), step=10,
                                    help="Có thì web dùng BMR này thay cho công thức — khớp với InBody hơn. 0 = tự tính.")
            if lich_k:
                ngay_tap = [int(x) for x in hs.get("ngay_tap") or []]
                c.markdown("**Thứ có tập:** " + ", ".join(store.THU[i] for i in ngay_tap) +
                           "  \n<span style='font-size:.75rem;color:#8b8577'>sửa ở trang Khách → Lịch tập cố định</span>", unsafe_allow_html=True)
            else:
                ngay_tap = c.multiselect("Thứ có tập (để tính ngày tập / ngày nghỉ)", list(range(7)), default=[int(x) for x in hs.get("ngay_tap") or []],
                                         format_func=lambda i: store.THU[i])
            ui.sec("Mục tiêu & đạm")
            a, b, c = st.columns(3)
            mt = a.selectbox("Mục tiêu", list(dd.MUC_TIEU), format_func=dd.MUC_TIEU.get,
                             index=list(dd.MUC_TIEU).index(hs.get("muc_tieu", "giam_mo")) if hs.get("muc_tieu") in dd.MUC_TIEU else 0)
            tdo = b.selectbox("Tốc độ", list(dd.TOC_DO), format_func=dd.TOC_DO.get,
                              index=list(dd.TOC_DO).index(hs.get("toc_do", "vua")) if hs.get("toc_do") in dd.TOC_DO else 1)
            mdam = c.selectbox("Mức đạm (g / kg cân nặng)", list(dd.MUC_DAM), index=list(dd.MUC_DAM).index(hs.get("muc_dam", "cao"))
                               if hs.get("muc_dam", "cao") in dd.MUC_DAM else 1, format_func=lambda x: dd.MUC_DAM[x]["ten"]
                               + (" (mặc định)" if x == "cao" else ""))
            a, b = st.columns(2)
            kct = a.number_input("Ghi đè kcal TB / ngày", 0, 6000, int(hs.get("kcal_tay") or 0), step=50, help="0 = để web tự tính")
            dgk = b.number_input("Ghi đè đạm (g/kg cân nặng)", 0.0, 3.5, float(hs.get("dam_g_kg") or 0), step=0.1,
                                 help="0 = theo mức đạm ở trên. Người BMI ≥ 30 có thể đặt thấp hơn (VD 1,6) để quy về cân mục tiêu")
            ui.sec("Thực phẩm bổ sung (TPBS) — web tự đề xuất theo khách")
            _bs_ten = lambda x: f"{dd.BO_SUNG[x]['icon']} {dd.BO_SUNG[x]['ten']}"  # noqa: E731
            a, b = st.columns(2)
            bs_co = a.multiselect("TPBS khách đang có / đang uống", list(dd.BO_SUNG), format_func=_bs_ten,
                                  default=[x for x in hs.get("bs_dang_co") or [] if x in dd.BO_SUNG],
                                  help="Web đánh giá từng món: tiếp tục dùng · chưa cần · nên dừng — và liều dùng theo cân nặng")
            ls_goi_y = dd.loi_song_goi_y(k.get("nghe_nghiep"))
            ls = b.multiselect("Đặc thù công việc / lối sống", list(dd.LOI_SONG), format_func=dd.LOI_SONG.get,
                               default=[x for x in (hs.get("loi_song") if hs.get("loi_song") is not None else ls_goi_y) if x in dd.LOI_SONG],
                               help=("Nghề nghiệp trong hồ sơ: " + (k.get("nghe_nghiep") or "chưa ghi")
                                     + (" → đã tick sẵn gợi ý, anh sửa lại cho đúng" if ls_goi_y and hs.get("loi_song") is None else "")))
            a, b = st.columns(2)
            bs = a.multiselect("Thêm tay món muốn khuyên", [x for x in dd.BO_SUNG if x not in dd.KHONG_KHUYEN], format_func=_bs_ten,
                               default=[x for x in (hs.get("bo_sung") if hs.get("loi_song") is not None else []) or [] if x in dd.BO_SUNG],
                               help="Ngoài các món web tự đề xuất")
            bs_an = b.multiselect("Ẩn món không muốn khuyên", list(dd.BO_SUNG), format_func=_bs_ten,
                                  default=[x for x in hs.get("bs_an") or [] if x in dd.BO_SUNG])
        ui.sec("Thói quen ăn")
        kt = st.radio("Kiểu thực đơn", ["viet", "tach"], index=0 if hs.get("kieu_td", "viet") != "tach" else 1, horizontal=True,
                      format_func={"viet": "🇻🇳 Món Việt (phở, bún, cơm phần…)", "tach": "🥡 Món tách (meal-prep: đạm · tinh bột · rau)"}.get)
        a, b, c = st.columns([1, 1.45, 1.75])                 # v4.6: ô Giờ tập rộng hơn (khỏi cắt "Tối (sau 18h)")
        sb = a.selectbox("Số bữa / ngày", [3, 4, 5, 6], index=[3, 4, 5, 6].index(int(hs.get("so_bua") or 4)))
        gt_ = b.selectbox("Giờ tập", list(dd.GIO_TAP), format_func=dd.GIO_TAP.get,
                          index=list(dd.GIO_TAP).index(hs.get("gio_tap", "chieu")) if hs.get("gio_tap") in dd.GIO_TAP else 2)
        cdo = c.multiselect("Chế độ ăn / kiêng", list(dd.CHE_DO), default=[x for x in (hs.get("che_do") or ["thuong"]) if x in dd.CHE_DO],
                            format_func=dd.CHE_DO.get)
        F = dd.foods()
        bo = st.multiselect("Món không ăn / không thích", sorted(F, key=lambda x: F[x]["ten"]),
                            default=[x for x in hs.get("bo_mon") or [] if x in F], format_func=lambda x: F[x]["ten"])
        if st.form_submit_button("💾 Lưu & tính lại", type="primary", use_container_width=True):
            moi = {**hs, "kieu_td": kt, "so_bua": sb, "gio_tap": gt_, "che_do": [x for x in cdo if x != "thuong"] or ["thuong"], "bo_mon": bo}
            if hlv:
                moi.update({"gioi_tinh": gt, "tuoi": tuoi, "cao": cao, "kg": kg, "pbf": pbf or None, "bo_pbf": not pbf,
                            "van_dong": vd, "buoi_tuan": bt, "phut_buoi": pb, "cuong_do": cd, "cardio_phut_tuan": cardio,
                            "ngay_tap": ngay_tap, "muc_tieu": mt, "toc_do": tdo, "kcal_tay": kct or None, "dam_g_kg": dgk or None, "bmr_inbody": bmr_ib or None,
                            "muc_dam": mdam, "bo_sung": bs, "bs_dang_co": bs_co, "loi_song": ls, "bs_an": bs_an})
            if luu_hs_dd(k["ma"], moi, nguoi):
                if hlv:
                    from core import thong_tin as ttin
                    ttin.dong_bo(k, nguoi, gioi_tinh=gt, chieu_cao=cao, muc_tieu_loai=ttin.tu_dd(mt, k))
                S.pop(f"dd_doi_{k['ma']}", None)
                st.toast("Đã lưu — thực đơn đã tính lại")
                st.rerun()
            st.error("Chưa lưu được — thử lại.")


ICON_NHOM = {"dam": "🍗", "sua": "🥛", "tinh_bot": "🍚", "trai_cay": "🍎", "beo": "🥑", "rau": "🥦"}
TEN_NHOM = {"dam": "Đạm", "sua": "Sữa", "tinh_bot": "Tinh bột", "trai_cay": "Trái cây", "beo": "Chất béo", "rau": "Rau"}
DD_CSS = """<style>
.dd-day{background:#111111;border-radius:18px;padding:18px 22px;color:#F5F2EB;
  border:1px solid #3D331E;border-top:2px solid #C8A458;margin:6px 0 14px}
.dd-day .k{color:#C8A458;letter-spacing:.18em;font-weight:800;font-size:.64rem}
.dd-day .big{font-size:2.2rem;font-weight:800;color:#F5F2EB;line-height:1.05;margin:6px 0 2px}
.dd-day .big small{font-size:.9rem;color:#C7C0B2;font-weight:600;margin-left:6px}
.dd-mac{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:14px}
@media(max-width:640px){.dd-mac{grid-template-columns:repeat(2,1fr)}.dd-day .big{font-size:1.8rem}}
.dd-m small{display:block;font-size:.62rem;letter-spacing:.12em;color:#BDB6A8;font-weight:800;text-transform:uppercase}
.dd-m b{font-size:1.15rem;color:#F5F2EB}.dd-m i{font-style:normal;color:#9c958a;font-size:.75rem}
.dd-m .bar{height:5px;border-radius:9px;background:#2A241B;margin-top:5px;overflow:hidden}
.dd-m .bar span{display:block;height:100%;border-radius:9px}
.dd-tl{margin:4px 0}
.dd-bua{position:relative;background:#FFFFFF;border:1px solid #E5DCCA;border-radius:16px;margin:0 0 14px}
.dd-gio{display:inline-block;font-weight:800;font-size:.74rem;color:#111111;background:#C8A458;border-radius:999px;padding:3px 10px;margin-right:10px}
.dd-bh{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:12px 16px;
  background:#111111;border-bottom:1px solid #3D331E;color:#F5F2EB;border-radius:15px 15px 0 0}
.dd-bh b{font-size:1.02rem;color:#F5F2EB}.dd-bh .kc{font-weight:800;color:#C8A458}
.dd-tag{font-size:.6rem;font-weight:900;letter-spacing:.1em;border-radius:999px;padding:3px 9px;margin-left:6px}
.dd-it{display:grid;grid-template-columns:34px 1fr auto;gap:10px;align-items:center;padding:9px 16px;border-top:1px solid #F3ECDC}
.dd-ic{width:34px;height:34px;border-radius:12px;background:#F7F1E3;display:grid;place-items:center;font-size:1.05rem}
.dd-it .n{font-weight:700;color:#1C1B19;font-size:.93rem}.dd-it .n small{display:block;color:#8b8577;font-weight:500;font-size:.72rem}
.dd-it .g{text-align:right;font-weight:900;font-size:1.05rem;color:#1C1B19;white-space:nowrap}
.dd-it .g small{display:block;font-weight:600;font-size:.7rem;color:#A3803C}
.dd-bf{display:flex;gap:14px;flex-wrap:wrap;padding:9px 16px;background:#FBF8F1;font-size:.76rem;color:#6C6860;border-top:1px solid #F0E9D8;
  border-radius:0 0 17px 17px}
.dd-bf b{color:#1C1B19}
.dd-bs{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:8px 0}
@media(max-width:640px){.dd-bs{grid-template-columns:1fr}}
.dd-bsc{background:#fff;border:1px solid #E6DCC6;border-radius:16px;padding:14px 16px}
.dd-bsc h4{margin:0 0 4px;font-size:1rem}.dd-bsc .l{font-weight:700;color:#7A5B14;font-size:.84rem;margin:4px 0}
.dd-bsc p{margin:2px 0;font-size:.82rem;color:#4a463f}.dd-bsc .w{color:#B4442F}.dd-bsc .e{color:#8b8577;font-size:.72rem;margin-top:6px}
.dd-bsc .v{color:#2E5E3A}.dd-bsc .t{display:inline-block;font-size:.72rem;font-weight:700;padding:2px 9px;border-radius:99px;margin-bottom:6px;background:#EAF3EC;color:#2E5E3A}
.dd-bsc .t.chua_can{background:#F2EEE4;color:#7a7364}.dd-bsc .t.han_che{background:#FBE9E5;color:#B4442F}
.dd-bsl{display:grid;gap:8px;margin:4px 0 12px}.dd-bsl>div{background:#fff;border:1px solid #E6DCC6;border-radius:12px;padding:10px 14px;display:flex;gap:14px;flex-wrap:wrap;font-size:.85rem}
.dd-bsl b{min-width:190px;color:#7A5B14}
.dd-qd{background:#fff;border:1px solid #E6DCC6;border-radius:16px;overflow:hidden}.dd-qd .h{font-weight:800;padding:12px 16px;background:#FBF7EE;color:#7A5B14}
.dd-qd .r{display:grid;grid-template-columns:1fr auto;gap:2px 12px;padding:10px 16px;border-top:1px solid #F0E9DA;align-items:center}
.dd-qd .r b{font-size:.92rem;color:#1B1B1B}.dd-qd .r .g{font-weight:800;color:#7A5B14;font-size:1rem;text-align:right}
.dd-qd .r small{grid-column:1/-1;color:#6f6a60;font-size:.78rem}
.dd-week{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin:6px 0 12px}
@media(max-width:760px){.dd-week{grid-template-columns:repeat(4,1fr)}}
.dd-wd{background:#fff;border:1px solid #E6DCC6;border-radius:14px;padding:10px;text-align:center}
.dd-wd.t{background:#1C1B19;border-color:#1C1B19;color:#F3ECDC}.dd-wd.t b{color:#E8C76A}
.dd-wd small{display:block;font-size:.66rem;letter-spacing:.1em;font-weight:800;opacity:.75}.dd-wd b{display:block;font-size:1.1rem}
.dd-wd i{font-style:normal;font-size:.7rem;opacity:.75}
.dd-clw{border:1px solid #E6DCC6;border-radius:14px;padding:10px 14px;margin:12px 0;background:#FBF8F1}
.dd-clw .h{font-weight:800;margin-bottom:6px;text-align:left}.dd-clw .h span{float:right;font-size:.8rem;color:#2E7D4F}
.dd-cl{display:flex;gap:10px;padding:6px 0;border-top:1px dashed #E6DCC6;text-align:left}.dd-cl .i{font-size:1.05rem}
.dd-cl b{display:block;font-size:.9rem}.dd-cl small{display:block;font-size:.78rem;opacity:.8;line-height:1.35}
html[data-hac-theme=dark] .dd-clw{background:#1A1814;border-color:#3A342A}html[data-hac-theme=dark] .dd-cl{border-color:#3A342A}
.dd-an{font-size:.8rem;padding:6px 12px 10px;border-top:1px dashed #E6DCC6;text-align:left;line-height:1.45}
.dd-an ul{margin:2px 0 4px 18px;padding:0}.dd-an li{margin:1px 0}.dd-an small{opacity:.65;font-size:.7rem}
html[data-hac-theme=dark] .dd-an{border-color:#3A342A}
</style>"""


def _thanh(v: float, m: float, mau: str) -> str:
    pct = max(0, min(100, v / m * 100 if m else 0))
    return f'<div class="bar"><span style="width:{pct:.0f}%;background:{mau}"></span></div>'


def _the_ngay(ten: str, la_tap: bool, tt: dict, m: dict, rq: float) -> str:
    def o(nhan, v, mt, dv, mau):
        return (f'<div class="dd-m"><small>{nhan}</small><b>{v:.0f}</b><i> / {mt:.0f} {dv}</i>{_thanh(v, mt, mau)}</div>')
    return (f'<div class="dd-day"><div class="k">{E(ten.upper())} · {"NGÀY TẬP 🏋️" if la_tap else "NGÀY NGHỈ 😌"}</div>'
            f'<div class="big">{tt["kcal"]:,.0f}<small>/ {m["kcal"]:,} kcal</small></div>'.replace(",", ".")
            + '<div class="dd-mac">' + o("Đạm", tt["p"], m["p"], "g", ui.MACRO_MAU["p"]) + o("Tinh bột", tt["c"], m["c"], "g", ui.MACRO_MAU["c"])
            + o("Béo", tt["f"], m["f"], "g", "#7FA6CC") + o("Rau + trái cây", rq, 400, "g", "#5BA36B") + "</div></div>")


def _bang_bua(b: dict, F: dict) -> str:
    tag = {"truoc": '<span class="dd-tag" style="background:#E8C76A;color:#1C1B19">TRƯỚC TẬP</span>',
           "sau": '<span class="dd-tag" style="background:#2E7D4F;color:#fff">SAU TẬP</span>'}.get(b["vai"], "")
    t = b["thuc"]
    dong = ""
    for m, g in sorted(b["mon"].items(), key=lambda x: ["dam", "sua", "tinh_bot", "beo", "rau", "trai_cay"].index(F[x[0]]["nhom"])):
        f = F[m]
        uoc = dd.mo_ta_luong(m, g, F)
        dong += (f'<div class="dd-it"><div class="dd-ic">{ICON_NHOM.get(f["nhom"], "🍽")}</div>'
                 f'<div class="n">{E(f["ten"])}<small>{TEN_NHOM.get(f["nhom"], "")} · {f["p"] * g / 100:.0f} g đạm</small></div>'
                 f'<div class="g">{g:g} g' + (f"<small>{E(uoc)}</small>" if uoc else "") + "</div></div>")
    tm_ = dd.ten_mon_bua(b, F)
    ten_mon = f'<span style="display:block;font-size:.78rem;color:#E8C76A;font-weight:700;margin-top:2px">🍲 {E(tm_)}</span>' if tm_ else ""
    return (f'<div class="dd-bua"><div class="dd-bh"><b><span class="dd-gio">🕒 {E(b["gio"])}</span>{E(b["ten"])}{tag}{ten_mon}</b>'
            f'<span class="kc">{t["kcal"]:.0f} kcal</span></div>{dong}'
            f'<div class="dd-bf"><span>Đạm <b>{t["p"]:.0f} g</b></span><span>Tinh bột <b>{t["c"]:.0f} g</b></span>'
            f'<span>Béo <b>{t["f"]:.0f} g</b></span><span>Xơ <b>{t["xo"]:.0f} g</b></span></div>'
            + _an_ngoai_bua(b, t, F) + "</div>")


def _an_ngoai_bua(b: dict, t: dict, F: dict) -> str:
    """v3.3: áng chừng bàn tay + món / combo ăn ngoài có calo & macro tương đương bữa này."""
    from core import an_ngoai as an
    from views import ban_tay_ui as bt
    rau = sum(g for x, g in b["mon"].items() if F[x]["nhom"] == "rau")
    combo = an.tuong_duong(t, 3, chinh=not b["bua"].startswith("phu"))
    ds = "".join(f'<li><b>{E(c["ten"])}</b> — ≈ {c["thuc"]["kcal"]:.0f} kcal · Đ {c["thuc"]["p"]:.0f} g · TB {c["thuc"]["c"]:.0f} g · '
                 f'B {c["thuc"]["f"]:.0f} g</li>' for c in combo)
    return (f'<div class="dd-an"><div>✋ <b>Áng chừng bằng bàn tay:</b> {E(bt.dong_ban_tay(t, rau))}</div>'
            f'<div style="margin-top:4px">🍜 <b>Ăn ngoài tương đương</b> (≈ {t["kcal"]:.0f} kcal, ≥ {t["p"]:.0f} g đạm):</div>'
            + (f"<ul>{ds}</ul>" if ds else "<div>Chọn món có đủ lòng bàn tay đạm như trên, tinh bột & béo vừa phải.</div>")
            + '<small>Calo món ngoài là ước lượng cho 1 phần trung bình — quán khác nhau có thể lệch 20–30 %.</small></div>')


def _the_chat_luong(ds: list[dict], tieu_de: str) -> str:
    """v3.2: thẻ đánh giá chất lượng khẩu phần (ngoài calo / macro)."""
    n_ok = sum(1 for x in ds if x["ok"])
    dong = "".join(
        f'<div class="dd-cl"><span class="i">{"✅" if x["ok"] else "⚠️"}</span><div><b>{E(x["ten"])}</b><small>{E(x["ct"])}</small></div></div>'
        for x in ds)
    return (f'<div class="dd-clw"><div class="h">🩺 {E(tieu_de)} <span>{n_ok}/{len(ds)} đạt</span></div>{dong}</div>')


def _the_bo_sung(ds: list[dict], h) -> str:
    out = ""
    for x in ds:
        lieu = x["lieu"]
        if x["id"] == "caffeine" and "với" not in lieu:
            lieu += f" — với {h.kg:g} kg: khoảng {3 * h.kg:.0f}–{6 * h.kg:.0f} mg"
        nhan = f'<span class="t {x.get("trang_thai", "")}">{E(x["nhan"])}</span>' if x.get("nhan") else ""
        vi = (f'<p class="v">🎯 Hợp với bạn vì: {E("; ".join(x["ly_do"]))}</p>' if x.get("ly_do") and x.get("trang_thai") != "chua_can"
              else f'<p>{E(x["vi_sao"])}</p>')
        khi = f' · {E(dd.KHI_TEN.get(x["khi"], ""))}' if x.get("khi") and x.get("trang_thai") != "chua_can" else ""
        out += (f'<div class="dd-bsc">{nhan}<h4>{x["icon"]} {E(x["ten"])}</h4><div class="l">{E(lieu)}{khi}</div>'
                f'{vi}<p class="w">⚠️ {E(x["luu_y"])}</p><div class="e">Mức bằng chứng: {E(x["bang_chung"])}</div></div>')
    return f'<div class="dd-bs">{out}</div>'


def dinh_duong(k: dict, vai: str, nguoi: str, q: dict | None = None):
    q = q or store.quyen(k)
    hs = ho_so_dd(k)
    hlv = vai == "hlv"
    st.markdown(DD_CSS, unsafe_allow_html=True)
    if not hs.get("cao") or not hs.get("kg"):
        st.info("Cần chiều cao và cân nặng để tính." + (" Nhập ở hồ sơ khách hoặc ngay dưới đây." if hlv else " HLV sẽ cập nhật giúp bạn."))
    if hlv:
        with st.expander("⚙️ Thông số tính thực đơn", expanded=not hs.get("_khoa")):
            form_dd(k, hs, vai, nguoi)
    elif q.get("so_thich_an"):
        with st.expander("⚙️ Sở thích ăn uống (số bữa, giờ tập, món không ăn)"):
            form_dd(k, hs, vai, nguoi)
    if not hs.get("cao") or not hs.get("kg"):
        return
    h = dd.HoSo.tu_dict(hs)
    kq = dd.tinh(h)
    F = dd.foods()
    bo = set(hs.get("bo_mon") or [])
    hom = db.now_vn().date()
    tap_set = set(dd.ngay_tap_tuan(h))
    so = hlv or q.get("chi_so_dd")
    if so:
        ui.tiles([(f"{kq['tap']['kcal']:,}".replace(",", "."), "kcal ngày tập", f"Đ {kq['tap']['p']} · TB {kq['tap']['c']} · B {kq['tap']['f']} g"),
                  (f"{kq['nghi']['kcal']:,}".replace(",", "."), "kcal ngày nghỉ", f"Đ {kq['nghi']['p']} · TB {kq['nghi']['c']} · B {kq['nghi']['f']} g"),
                  (f"{kq['dam']} g", "đạm mỗi ngày", f"{kq['dam_g_kg']:g} g/kg · {dd.MUC_DAM.get(h.muc_dam, dd.MUC_DAM['cao'])['ten'].split(' · ')[0].split(' (')[0].lower()}".replace(".", ",")),
                  (f"{kq['nuoc_nghi']:g}–{kq['nuoc_tap']:g} L", "nước / ngày", "ngày nghỉ – ngày tập")])
        if kq["kg_tuan"]:
            dich = k.get("can_muc_tieu")
            tt_ = dd.tuan_toi_dich(h, kq, float(dich)) if dich else None
            ui.note(f"<b>Dự kiến:</b> {'giảm' if kq['kg_tuan'] < 0 else 'tăng'} khoảng <b>{abs(kq['kg_tuan']):g} kg / tuần</b>"
                    + (f" → tới mục tiêu {float(dich):g} kg sau khoảng <b>{tt_:g} tuần</b>" if tt_ else "")
                    + ". Đây là ước tính; số thật theo dõi bằng cân trung bình 7 ngày.")
    if hlv:
        for g in kq["ghi"]:
            st.caption(f"⚠️ {g}")

    tabs = [("hom", "🍽 Thực đơn hôm nay"), ("tl", "🧊 Tủ lạnh")]                # v4.0
    if hlv or q.get("nhat_ky_an"):
        tabs.append(("an", "📝 Đã ăn · còn lại"))
        tabs.append(("bc", "📊 Báo cáo ăn uống"))
    tabs.append(("tuan", "📅 7 ngày"))
    if hlv or q.get("an_ngoai"):
        tabs.append(("ngoai", "🍜 Ăn ngoài"))
    if hlv or q.get("bo_sung"):
        tabs.append(("bs", "💊 Bổ sung"))
    if hlv or q.get("doi_mon"):
        tabs.append(("qd", "🔁 Món tương đương"))
    if hlv or q.get("di_cho"):
        tabs.append(("cho", "🛒 Đi chợ"))
    if so:
        tabs.append(("ct", "🧮 Cách tính"))
    # v4.6: gom 10 tab → tối đa 5 nhóm (1 hàng); nhóm có nhiều mục → chọn mục con bằng nút ngay trong nhóm
    ten_tab = dict(tabs)
    nhom = [("hom", "🍽 Hôm nay", ["hom"]), ("ghi", "📝 Ghi ăn", ["an", "tl", "bc"]),
            ("ngoai", "🍜 Ăn ngoài", ["ngoai", "qd"]), ("tuan", "📅 Tuần", ["tuan", "cho"]),
            ("them", "💊 Bổ sung", ["bs", "ct"])]
    nhom = [(g, l, [x for x in ds if x in ten_tab]) for g, l, ds in nhom]
    nhom = [(g, l, ds) for g, l, ds in nhom if ds]
    st.markdown("<style>[class*='st-key-dd_an_']{display:none!important}</style>", unsafe_allow_html=True)
    T = {}
    for (g, _, ds), tab in zip(nhom, st.tabs([l for _, l, _ in nhom])):
        with tab:
            if len(ds) == 1:
                T[ds[0]] = tab
                continue
            chon = st.segmented_control("Mục", ds, default=ds[0], format_func=lambda x: ten_tab[x], label_visibility="collapsed",
                                        key=f"dd_sub_{g}_{k['ma']}_{vai}") or ds[0]
            for x in ds:
                T[x] = st.container() if x == chon else st.container(key=f"dd_an_{x}_{k['ma']}_{vai}")
    with T["hom"]:
        a, b = st.columns([2, 1])
        thu = a.segmented_control("Ngày", list(range(7)), default=hom.weekday(), format_func=lambda i: store.THU_NGAN[i],
                                  key=f"dd_thu_{k['ma']}_{vai}")
        thu = hom.weekday() if thu is None else thu
        la_tap = b.toggle("Ngày có tập", value=thu in tap_set, key=f"dd_tap_{k['ma']}_{vai}_{thu}")
        doi = S.setdefault(f"dd_doi_{k['ma']}", {})
        ngay = dd.thuc_don_ngay(h, kq, la_tap, thu, k["ma"], doi.get(thu), bo)
        m = kq["tap"] if la_tap else kq["nghi"]
        tt = {x: sum(bb["thuc"][x] for bb in ngay) for x in ("kcal", "p", "c", "f", "xo")}
        st.markdown(_the_ngay(store.THU[thu] + (" · hôm nay" if thu == hom.weekday() else ""), la_tap, tt, m, dd.rau_qua(ngay)),
                    unsafe_allow_html=True)
        st.markdown('<div class="dd-tl">' + "".join(_bang_bua(bb, F) for bb in ngay) + "</div>", unsafe_allow_html=True)
        st.markdown(_the_chat_luong(dd.chat_luong_ngay(ngay, h, la_tap), "Chất lượng khẩu phần hôm nay"), unsafe_allow_html=True)
        with st.expander("✋ Quy tắc bàn tay & cách áng chừng khi ăn ngoài (có hình)"):
            from views import ban_tay_ui as _bt
            st.markdown(_bt.the_ban_tay(), unsafe_allow_html=True)
            if vai == "hlv" and st.toggle("🖼️ Thay hình bằng ảnh thật / ảnh AI", key="bt_ql"):
                _bt.quan_ly_anh(nguoi)
            st.markdown("\n".join(f"- {x}" for x in _bt.HUONG_DAN_AN_NGOAI))
            st.caption("Cách áng chừng bằng bàn tay theo hướng dẫn phổ biến của Precision Nutrition — bàn tay to nhỏ tỉ lệ với cơ thể nên "
                       "tự điều chỉnh theo từng người; sai số lớn hơn cân, đủ dùng khi ăn ngoài. Số phần mỗi bữa ghi ngay dưới từng bữa.")
        with st.expander("🍎 Góc chuyên gia: vi chất, lợi khuẩn, trái cây & thói quen"):
            for t_, nd_ in dd.vi_chat(h):
                st.markdown(f"**{t_}** — {E(nd_)}")
            st.markdown("**🍽 Đĩa ăn cân bằng** — ½ đĩa rau củ, ¼ đạm (thịt, cá, trứng, đậu), ¼ tinh bột ưu tiên nguyên cám "
                        "(theo mô hình Healthy Eating Plate của Harvard T.H. Chan School of Public Health).")
            st.caption("Gợi ý chung theo hồ sơ — không thay cho xét nghiệm hay tư vấn của bác sĩ / chuyên gia dinh dưỡng lâm sàng "
                       "khi có bệnh nền (tiểu đường, thận, dạ dày…).")
        if hlv or q.get("doi_mon"):
            with st.expander("🔁 Đổi món trong bữa (web tự tính lại số gram)"):
                for bb in ngay:
                    cols = st.columns(4)
                    cols[0].markdown(f"**{bb['ten']}**")
                    cho = dict(doi.get(thu, {}).get(bb["bua"], {}))
                    if bb.get("mon_id"):
                        DSM = dd.mon_viet_duoc(bb["mau"], F, h.che_do, bo)
                        ids = list(DSM)
                        x = cols[1].selectbox("Món", ids, index=ids.index(bb["mon_id"]) if bb["mon_id"] in ids else 0,
                                              format_func=lambda z: DSM[z]["ten"], key=f"dd_mv_{k['ma']}_{vai}_{thu}_{bb['bua']}",
                                              label_visibility="collapsed")
                        if x != bb["mon_id"]:
                            doi.setdefault(thu, {})[bb["bua"]] = {"mon": x}
                            st.rerun()
                        continue
                    for i, vt in enumerate(("dam", "tinh_bot", "beo")):
                        ds = dd.lua_chon(bb["mau"], vt, F, h.che_do, bo)
                        hien = bb["vai_tro"].get(vt)
                        if not ds or hien not in ds:
                            continue
                        x = cols[i + 1].selectbox({"dam": "Đạm", "tinh_bot": "Tinh bột", "beo": "Béo"}[vt], ds, index=ds.index(hien),
                                                  format_func=lambda z: F[z]["ten"], key=f"dd_s_{k['ma']}_{vai}_{thu}_{bb['bua']}_{vt}")
                        if x != hien:
                            cho[vt] = x
                            doi.setdefault(thu, {})[bb["bua"]] = cho
                            st.rerun()
                if doi.get(thu) and st.button("↩ Về thực đơn gợi ý", key=f"dd_reset_{k['ma']}_{vai}_{thu}"):
                    doi.pop(thu, None)
                    st.rerun()
        ui.note("Gram là <b>khối lượng đã nấu chín</b> (cơm, thịt, cá) — riêng yến mạch, whey là khô. Dầu trong thực đơn đã tính sẵn — "
                "nấu luộc, hấp, áp chảo ít dầu. Rau ăn thoải mái thêm nếu còn đói. Uống đủ nước "
                f"<b>{kq['nuoc_nghi']:g}–{kq['nuoc_tap']:g} lít</b> mỗi ngày.")

    if "an" in T:
        with T["an"]:
            an_ui.nhat_ky(k, vai, nguoi, h, kq, F, bo, tap_set)
    with T["tl"]:
        from views import tu_lanh_ui
        tu_lanh_ui.tab(k, vai, nguoi, h, kq, F, bo, tap_set)
    if "bc" in T:
        with T["bc"]:
            an_ui.bao_cao(k, vai, nguoi, h, kq, bo, tap_set)
    if "ngoai" in T:
        with T["ngoai"]:
            an_ui.an_ngoai(k, vai, nguoi, h, kq, bo, tap_set)

    with T["tuan"]:
        tuan = dd.thuc_don_tuan(h, kq, k["ma"], bo)
        st.markdown('<div class="dd-week">' + "".join(
            f'<div class="dd-wd{" t" if d["tap"] else ""}"><small>{store.THU_NGAN[d["thu"]]}</small>'
            f'<b>{sum(b_["thuc"]["kcal"] for b_ in d["bua"]):,.0f}</b><i>kcal · {"tập" if d["tap"] else "nghỉ"}</i>'
            f'<i><br>Đ {sum(b_["thuc"]["p"] for b_ in d["bua"]):.0f} g</i></div>'.replace(",", ".") for d in tuan) + "</div>",
            unsafe_allow_html=True)
        st.markdown(_the_chat_luong(dd.chat_luong_tuan(tuan), "Chất lượng cả tuần"), unsafe_allow_html=True)
        for d in tuan:
            with st.expander(f"{store.THU[d['thu']]} · {'ngày tập' if d['tap'] else 'ngày nghỉ'}"):
                st.markdown('<div class="dd-tl">' + "".join(_bang_bua(bb, F) for bb in d["bua"]) + "</div>", unsafe_allow_html=True)

    if "bs" in T:
        with T["bs"]:
            hs_bs = dict(hs)
            if hs_bs.get("loi_song") is None:                 # chưa thiết lập → gợi ý từ nghề nghiệp
                hs_bs["loi_song"] = dd.loi_song_goi_y(k.get("nghe_nghiep"))
            dx = dd.de_xuat_bo_sung(h, hs_bs)
            ls_txt = ", ".join(dd.LOI_SONG[x].split(" ", 1)[1].lower() for x in hs_bs.get("loi_song") or [] if x in dd.LOI_SONG)
            ui.note("<b>Không bắt buộc</b> — ăn đủ theo thực đơn là nền tảng. Đề xuất riêng theo mục tiêu "
                    f"<b>{E(dd.MUC_TIEU.get(h.muc_tieu, '').lower())}</b>" + (f", lối sống: <b>{E(ls_txt)}</b>" if ls_txt else "")
                    + ". Đang dùng thuốc, có bệnh nền, mang thai → hỏi bác sĩ trước.")
            if hlv and hs.get("loi_song") is None:
                st.caption("💡 Chưa thiết lập TPBS cho khách — vào ⚙️ Thông số tính thực đơn → mục TPBS để chọn món khách đang có và lối sống.")
            for w in dx["canh_bao"]:
                st.warning(w)
            if dx["dang_co"]:
                ui.sec(f"💊 TPBS bạn đang có ({len(dx['dang_co'])})")
                st.markdown(_the_bo_sung(dx["dang_co"], h), unsafe_allow_html=True)
            if dx["nen"]:
                ui.sec("✅ Nên dùng — hợp với bạn nhất" if not dx["dang_co"] else "➕ Nên cân nhắc thêm")
                st.markdown(_the_bo_sung(dx["nen"], h), unsafe_allow_html=True)
            if dx["lich"]:
                ui.sec("⏰ Lịch uống trong ngày")
                st.markdown('<div class="dd-bsl">' + "".join(
                    f'<div><b>{E(dd.KHI_TEN[kh])}</b><span>{" · ".join(E(x["icon"] + " " + x["ten"]) for x in ds_)}</span></div>'
                    for kh, ds_ in dx["lich"].items()) + "</div>", unsafe_allow_html=True)
            if dx["co_the"]:
                with st.expander(f"Có thể dùng thêm nếu muốn ({len(dx['co_the'])}) — không ưu tiên"):
                    st.markdown(_the_bo_sung(dx["co_the"], h), unsafe_allow_html=True)
            st.caption("Nguồn: các tuyên bố quan điểm của Hiệp hội Dinh dưỡng Thể thao Quốc tế (ISSN): đạm (Jäger et al., 2017), "
                       "creatine (Kreider et al., 2017), caffeine (Guest et al., 2021). Chọn sản phẩm có kiểm định bên thứ ba.")

    if "qd" in T:
        with T["qd"]:
            st.caption("Ăn ngoài, hết món? Đổi sang món khác cùng nhóm với lượng tương đương dưới đây.")
            # v4.6: thẻ xếp dọc thay bảng 2 cột (bảng bị cắt chữ "Gram", "Ước lượng" trên điện thoại)
            loai_qd = {"dam": ("🍗 25 g đạm tương đương", {"dam"}, 25, "p"),
                       "tb": ("🍚 40 g tinh bột tương đương", {"tinh_bot", "trai_cay"}, 40, "c"),
                       "beo": ("🥑 10 g béo tương đương", {"beo"}, 10, "f")}
            lq = st.segmented_control("Nhóm", list(loai_qd), default="dam", format_func=lambda x: loai_qd[x][0].split(" tương")[0],
                                      key=f"dd_qd_{k['ma']}_{vai}", label_visibility="collapsed") or "dam"
            tq, nh_, gq, mq = loai_qd[lq]
            st.markdown(f'<div class="dd-qd"><div class="h">{E(tq)}</div>' + "".join(
                f'<div class="r"><b>{E(ten_)}</b><span class="g">{gr:g} g</span><small>{E(ul)}</small></div>'
                for ten_, gr, ul in dd.quy_doi(nh_, gq, mq, h.che_do)) + "</div>", unsafe_allow_html=True)

    if "cho" in T:
        with T["cho"]:
            ds = dd.di_cho(dd.thuc_don_tuan(h, kq, k["ma"], bo))
            st.dataframe(pd.DataFrame([{"Món": t, "Cả tuần": f"{g / 1000:.2f} kg" if g >= 1000 else f"{g:.0f} g"} for t, g in ds]),
                         hide_index=True, use_container_width=True)
            st.caption("Khối lượng đã nấu chín (trừ đồ khô) — thịt cá sống thường nặng hơn khoảng 25–35 % (ước lượng, tuỳ món và cách nấu).")

    if "ct" in T:
        with T["ct"]:
            fig = go.Figure(go.Waterfall(
                orientation="v", measure=["absolute", "relative", "relative", "relative", "total"],
                x=["BMR (nền)", "Vận động ngoài giờ", "Buổi tập (ngày tập)", "Điều chỉnh mục tiêu", "Ngày tập"],
                y=[kq["bmr"], kq["neat"] + kq["e_cardio"], kq["e_buoi"], kq["tap"]["kcal"] - kq["tdee_tap"], 0],
                text=[f"{kq['bmr']}", f"+{kq['neat'] + kq['e_cardio']}", f"+{kq['e_buoi']}", f"{kq['tap']['kcal'] - kq['tdee_tap']:+}",
                      f"{kq['tap']['kcal']}"], textposition="outside",
                connector=dict(line=dict(color="#DDD4C0")), increasing=dict(marker=dict(color="#C8A24A")),
                decreasing=dict(marker=dict(color="#B4442F")), totals=dict(marker=dict(color="#7A5B14"))))
            st.plotly_chart(ui.layout(fig, 320, "kcal"), use_container_width=True, config={"displayModeBar": False})
            st.markdown(f"""
| Bước | Cách tính | Kết quả |
|---|---|---|
| Năng lượng nền (BMR) | {'**BMR trên phiếu InBody (HLV nhập — dùng số này)** · ' if kq.get('bmr_inbody') else ''}Mifflin-St Jeor (1990){' · Katch-McArdle theo khối nạc ' + str(kq['lbm']) + ' kg' + ('' if kq.get('bmr_inbody') else ' (dùng số này)') if kq['bmr_k'] else ''} | {str(kq['bmr_inbody']) + ' kcal (InBody) · ' if kq.get('bmr_inbody') else ''}{kq['bmr_m']} kcal{f" · {kq['bmr_k']} kcal" if kq['bmr_k'] else ''} |
| Vận động ngoài giờ | BMR × {kq['he_so']:g} (hệ số thực hành, đã gồm tiêu hoá thức ăn) | {kq['tdee_nghi'] - kq['e_cardio']} kcal |
| Buổi tập | (MET − 1) × {h.kg:g} kg × {h.phut_buoi} phút — Compendium of Physical Activities 2011 | +{kq['e_buoi']} kcal ngày tập |
| Cardio thêm | (6 − 1) × kg × giờ / 7 ngày | +{kq['e_cardio']} kcal / ngày |
| TDEE | ngày nghỉ · ngày tập · trung bình tuần | {kq['tdee_nghi']} · {kq['tdee_tap']} · {kq['tdee_tb']} kcal |
| Điều chỉnh | {dd.MUC_TIEU.get(h.muc_tieu)} · {dd.TOC_DO.get(h.toc_do)} | {kq['delta']:+} kcal / ngày |
| Đạm | {kq['cach_dam']} — HLV chọn 2 g/kg cho khách tập tạ (Morton 2018: lợi ích tăng cơ chững lại quanh 1,6 g/kg, cận trên ~2,2 g/kg; khi thâm hụt nên cao hơn — Helms 2014) | {kq['dam']} g |
| Béo | {'Nữ: 30 % năng lượng, ≥ 0,8 g/kg (mức thực hành — đủ béo cho nội tiết, hấp thu vitamin A, D, E, K)' if h.nu else 'Nam: 25–28 % năng lượng, ≥ 0,6 g/kg'} · trong khoảng AMDR 20–35 % (IOM 2005). Ưu tiên béo từ bơ, hạt, cá, trứng; dầu nấu ≤ 10 ml / bữa | ngày tập {kq['tap']['f']} g |
| Tinh bột | phần năng lượng còn lại | {kq['tap']['c']} g tập · {kq['nghi']['c']} g nghỉ |
| Chất xơ | 14 g / 1.000 kcal (IOM 2005) | ≥ {kq['tap']['xo']} g |
| Rau + trái cây | ≥ 400 g / ngày (WHO) — mỗi ngày đổi loại trái cây | ≥ 400 g |
| Nước | 35 ml / kg + 0,5 L mỗi giờ tập (ước lượng) | {kq['nuoc_nghi']:g}–{kq['nuoc_tap']:g} L |
""")
            ui.note("<b>Vì sao khác số trên app InBody?</b> InBody tính BMR theo khối nạc đo được rồi nhân hệ số vận động do app tự chọn; "
                    "web này cộng riêng năng lượng buổi tập theo số phút + cường độ, rồi <b>trừ thâm hụt</b> theo tốc độ giảm mỡ "
                    "(tối đa 25 % TDEE). So sánh đúng là so TDEE với TDEE (dòng TDEE ở bảng trên), không so với số kcal sau thâm hụt. "
                    "Muốn khớp InBody: nhập <b>BMR trên phiếu InBody</b> ở Thông số tính thực đơn, hoặc ghi đè kcal TB / ngày.")
            ui.note("Mọi công thức trên cho ra <b>ước tính ban đầu</b>, sai số thường vài trăm kcal mỗi ngày. Cách chỉnh: theo dõi "
                    "<b>cân trung bình 7 ngày</b> trong 2–3 tuần — nếu không đổi theo hướng mong muốn thì HLV chỉnh ±100–200 kcal. "
                    "Bảng thực phẩm lấy theo USDA FoodData Central (món Việt dùng loại gần nhất), sai số ±10–15 %. "
                    "Người có bệnh nền (tiểu đường, thận, tim mạch…) hoặc đang mang thai cần bác sĩ / chuyên gia dinh dưỡng duyệt.")


# =================================================================== GIÁO ÁN
def _the_bai(b: dict, truoc: dict | None = None) -> str:
    ss = f'<span class="hac-chip g">{E(b["ss"])}</span>' if b.get("ss") else ""
    x = []
    if b.get("hiep"):
        x.append(f"{b['hiep']} hiệp × {b.get('lan') or '?'} lần")
    if b.get("kg"):
        x.append(f"{b['kg']:g} kg")
    if b.get("rpe"):
        x.append(f"RPE {b['rpe']:g}")
    elif b.get("rpe_txt"):
        x.append(E(str(b["rpe_txt"])))
    from views import dong_ho_nghi as _dhn
    if b.get("nghi"):                                   # v4.7: bấm vào "nghỉ …" → đồng hồ đếm ngược
        x.append(f'<span class="hac-nghi" data-nghi="{int(b["nghi"])}">⏱ nghỉ {_dhn.chu(int(b["nghi"]))}</span>')
    elif b.get("nghi_txt"):
        g_ = _dhn.giay(b["nghi_txt"])
        x.append(f'<span class="hac-nghi" data-nghi="{g_}">⏱ nghỉ {E(str(b["nghi_txt"]))}</span>' if g_ else f"nghỉ {E(str(b['nghi_txt']))}")
    if b.get("tempo"):
        x.append(E(f"tempo {b['tempo']}"))
    tr = ""
    if truoc:
        tr = " · lần trước: " + ", ".join(f"{ga._f(s.get('kg')) or 0:g}×{ga._i(s.get('lan')) or 0}" for s in truoc["sets"][:6])
    return (f'<div class="hac-ex"><div class="n">{ss}{E(b["bai"])}</div><div class="m">{" · ".join(x)}{E(tr)}</div>'
            + (f'<div class="m">📝 {E(b["ghi_chu"])}</div>' if b.get("ghi_chu") else "") + "</div>")


def xem_giao_an(k: dict, g: dict, L: list[dict]):
    if g.get("ghi_chu"):
        ui.note(E(g["ghi_chu"]))
    buoi = g.get("buoi") or []
    if not buoi:
        st.caption("Giáo án chưa có buổi nào.")
        return
    from views import cue_ui
    cue_ui.cai()
    tabs = st.tabs([b.get("ten") or f"Buổi {i + 1}" for i, b in enumerate(buoi)])
    for t, b in zip(tabs, buoi):
        with t:
            for x in b.get("bai", []):
                st.markdown(_the_bai(x, ga.lan_truoc(k["ma"], x["bai"], L)) + cue_ui.bai(x.get("id"), x.get("bai"), loi=False),
                            unsafe_allow_html=True)
                minh_hoa(x)


def minh_hoa(x: dict):
    """Ảnh tư thế đầu / cuối + mẹo chính + lỗi hay sai (thu gọn, bấm mới mở để trang nhẹ)."""
    from core import minh_hoa as MH
    m = MH.tim(x.get("id"), x.get("bai"))
    if not m:
        return
    with st.expander("🖼 Cách tập đúng · lỗi hay sai"):
        if m["anh"]:
            cs = st.columns(2)
            for c, a, nhan in zip(cs, m["anh"], ("Tư thế bắt đầu", "Tư thế kết thúc")):
                c.image(a, caption=nhan, use_container_width=True)
            if m["gan_dung"]:
                st.caption("Ảnh minh hoạ động tác tương tự (dụng cụ / biến thể có thể khác máy ở phòng tập).")
        st.markdown(f"**✅ Mẹo:** {E(m['meo'])}")
        st.markdown("**⚠️ Hay sai:**  \n" + "  \n".join(f"• {E(z)}" for z in m["loi"]))


def sua_giao_an(k: dict, vai: str, nguoi: str, g0: dict | None):
    """Soạn / sửa giáo án. Khách chỉ sửa giáo án do chính khách tạo."""
    key = f"ga_ed_{k['ma']}_{(g0 or {}).get('_khoa', 'moi')}"
    if key not in S:
        S[key] = [dict(b) for b in (g0 or {}).get("buoi") or [{"ten": "Buổi A", "bai": []}]]
    buoi = S[key]
    tv = ga.ten_bai()
    them = S.setdefault("ga_bai_them", [])
    co = sorted({x["bai"] for b in buoi for x in b.get("bai", [])} - set(tv))
    opts = tv + sorted(set(them + co))
    a, b = st.columns([2, 1])
    ten = a.text_input("Tên giáo án", value=(g0 or {}).get("ten", "Giáo án " + db.now_vn().strftime("%m/%Y")), key=key + "_ten")
    dung = b.toggle("Đang dùng", value=bool((g0 or {}).get("dang_dung", True)), key=key + "_dd")
    gc = st.text_area("Ghi chú chung (khởi động, cardio, lưu ý chấn thương…)", value=(g0 or {}).get("ghi_chu", ""), height=70, key=key + "_gc")
    with st.popover("➕ Bài ngoài thư viện"):
        nb = st.text_input("Tên bài", key=key + "_nb")
        if st.button("Thêm vào danh sách chọn", key=key + "_nbb") and nb.strip():
            them.append(nb.strip())
            st.rerun()
    if vai == "hlv" and not (g0 or {}).get("buoi"):
        mau = config_mau()
        with st.popover("⚡ Tạo nhanh từ mẫu"):
            mk = st.selectbox("Mục tiêu", list(mau), format_func=lambda x: mau[x]["ten"], key=key + "_mau")
            st.caption(mau[mk]["cuong_do"])
            if st.button("Dùng mẫu này", key=key + "_maub"):
                buoi[0]["bai"] = mau[mk]["bai"]
                st.rerun()
    cfg = {"ss": st.column_config.TextColumn("SS", help="Cùng chữ (A, B…) = superset, tập liền nhau", width="small"),
           "bai": st.column_config.SelectboxColumn("Bài", options=opts, required=True, width="medium"),
           "hiep": st.column_config.NumberColumn("Hiệp", min_value=1, max_value=10, step=1, width="small"),
           "lan": st.column_config.TextColumn("Lần", help="VD 8-10, 12, 30 giây", width="small"),
           "kg": st.column_config.NumberColumn("Kg", min_value=0.0, step=0.5, format="%.1f", width="small"),
           "rpe": st.column_config.NumberColumn("RPE", min_value=5.0, max_value=10.0, step=0.5, width="small"),
           "nghi": st.column_config.NumberColumn("Nghỉ (s)", min_value=0, step=15, width="small"),
           "tempo": st.column_config.TextColumn("Tempo", help="VD 3-1-1", width="small"),
           "ghi_chu": st.column_config.TextColumn("Ghi chú")}
    moi = []
    for i, bb in enumerate(buoi):
        with st.container(border=True):
            c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
            tb = c1.text_input("Tên buổi", value=bb.get("ten", f"Buổi {i + 1}"), key=f"{key}_tb{i}_{len(buoi)}")
            if c2.button("🗑 Xoá buổi", key=f"{key}_xb{i}", use_container_width=True, disabled=len(buoi) == 1):
                buoi.pop(i)
                st.rerun()
            df = st.data_editor(ga.bai_df(bb.get("bai", [])), num_rows="dynamic", hide_index=True, use_container_width=True,
                                column_config=cfg, key=f"{key}_de{i}_{len(buoi)}")
            moi.append({"ten": tb.strip() or f"Buổi {i + 1}", "bai": ga.df_bai(df)})
    a, b, c = st.columns(3)
    if a.button("➕ Thêm buổi", key=key + "_tbm", use_container_width=True):
        S[key] = moi + [{"ten": f"Buổi {chr(65 + len(moi))}", "bai": []}]
        st.rerun()
    if b.button("💾 Lưu giáo án", key=key + "_luu", type="primary", use_container_width=True):
        if not any(x["bai"] for x in moi):
            st.error("Chưa có bài nào.")
        else:
            gid = ga.save_plan(k["ma"], {**(g0 or {}), "ten": ten.strip() or "Giáo án", "dang_dung": dung, "ghi_chu": gc.strip(),
                                         "buoi": moi, "tac_gia": (g0 or {}).get("tac_gia") or vai}, nguoi)
            S.pop(key, None)
            S[f"ga_chon_{k['ma']}"] = gid
            S[f"ga_sua_{k['ma']}"] = False
            st.toast("Đã lưu giáo án")
            st.rerun()
    if g0 and c.button("🗑 Xoá giáo án", key=key + "_xoa", use_container_width=True):
        ga.xoa_plan(k["ma"], g0["_khoa"], nguoi)
        S.pop(key, None)
        S.pop(f"ga_chon_{k['ma']}", None)
        S[f"ga_sua_{k['ma']}"] = False
        st.rerun()


def config_mau() -> dict:
    from core import config
    d = config.load_json("thu_vien_bai_tap.json")
    tv = {b["id"]: b["ten"] for n in d["nhom"].values() for b in n["bai"]}
    nhom = {b["id"]: nk for nk, n in d["nhom"].items() for b in n["bai"]}
    ten = {"giam_mo": "Giảm mỡ", "tang_co": "Tăng cơ", "recomp": "Recomp", "suc_khoe": "Sức khoẻ", "suc_manh": "Sức mạnh"}
    out = {}
    for mk, m in d["giao_an"].items():
        bai = []
        for _, bid, lieu in m["bai"]:
            if bid not in tv:
                continue
            hiep, _, lan = str(lieu).partition("×")
            bai.append({"bai": tv[bid], "nhom": nhom[bid], "hiep": int(hiep) if hiep.strip().isdigit() else 3, "lan": lan.strip()})
        out[mk] = {"ten": ten.get(mk, mk), "cuong_do": m.get("cuong_do", ""), "bai": bai}
    return out



def _muc_tieu_hn(kg_g, kl, tr) -> tuple:
    """v4.8: mục tiêu hôm nay cho 1 bài (dùng chung cho nút ⚡ và dòng 🎯) — tăng tiến kép:
    giữ tạ → +1 lần so với hiệp tốt nhất buổi trước (tối đa đỉnh khoảng lần); tăng tạ → về đáy khoảng lần."""
    ts = [s_ for s_ in (tr or {}).get("sets", []) if ga._i(s_.get("lan"))]
    if not ts:
        return kg_g, (kl[0] if kl else None)
    tot = max(ts, key=lambda s_: (ga._f(s_.get("kg")) or 0, ga._i(s_.get("lan")) or 0))
    k0, l0 = ga._f(tot.get("kg")) or 0, ga._i(tot.get("lan")) or 0
    if kg_g is None:
        kg_g = k0 or None
    if kg_g is not None and k0 and kg_g > k0 + 1e-6:
        return kg_g, (kl[0] if kl else l0)
    return kg_g, (min(l0 + 1, kl[1]) if kl else l0 + 1)

def ghi_buoi(k: dict, vai: str, nguoi: str, G: list[dict], L: list[dict]):
    """Ghi kg × lần từng hiệp. Điền sẵn theo giáo án + gợi ý tăng tạ từ lần trước."""
    ma = k["ma"]
    dung = [g for g in G if g.get("dang_dung")] or G
    lua = [("tu_do", "Buổi tự do (tự chọn bài)")] + [(f"{g['_khoa']}|{i}", f"{g.get('ten')} › {b.get('ten')}")
                                                    for g in dung for i, b in enumerate(g.get("buoi") or [])]
    a, b = st.columns([2, 1])
    chon = a.selectbox("Buổi tập", [x[0] for x in lua], format_func=dict(lua).get, index=1 if len(lua) > 1 else 0, key=f"gb_ch_{ma}_{vai}")
    ngay = b.date_input("Ngày", db.now_vn().date(), format="DD/MM/YYYY", max_value=db.now_vn().date(), key=f"gb_ng_{ma}_{vai}")
    if chon == "tu_do":
        bai_ga = [{"bai": x, "nhom": ga.thu_vien().get(x, {}).get("nhom", ""), "hiep": 3}
                  for x in st.multiselect("Chọn bài", ga.ten_bai(), key=f"gb_td_{ma}_{vai}")]
        gid, ten_buoi = "", "Buổi tự do"
    else:
        gid, i = chon.rsplit("|", 1)
        g = next(x for x in G if x["_khoa"] == gid)
        bai_ga, ten_buoi = g["buoi"][int(i)].get("bai", []), g["buoi"][int(i)].get("ten", "")
    if not bai_ga:
        st.caption("Chọn bài để bắt đầu ghi.")
        return
    from views import dong_ho_nghi as _dhn
    from core import buoi as _bt
    _dhn.cai()                                          # v4.7: đồng hồ nghỉ giữa hiệp
    st.markdown("<style>.hac-nghi{white-space:nowrap;background:#FAF6EB;border:1px solid #C8A458;border-radius:99px;padding:1px 8px;color:#8A6A22;font-weight:700}"
                ".gb-pr{background:#111111;border:1px solid #3D331E;color:#F5F2EB;border-radius:12px;padding:7px 12px;font-size:.84rem;margin:2px 0 6px}"
                ".gb-pr b{color:#C8A458}.gb-tr{font-size:.74rem;color:#8b8577;text-align:center}"
                "div[class*='st-key-gbs_'] [data-testid=stHorizontalBlock]{flex-wrap:nowrap!important;gap:.4rem}"
                "div[class*='st-key-gbs_'] [data-testid=stColumn]{min-width:0!important;width:auto!important}"
                "div[class*='st-key-gbs_'] :is([data-testid=stNumberInputStepDown],[data-testid=stNumberInputStepUp]){display:none}"
                "div[class*='st-key-gbs_'] input{text-align:center;font-weight:700}</style>", unsafe_allow_html=True)
    if S.get(f"gb_share_{ma}"):                         # v4.7: thẻ khoe buổi tập (Story)
        sh = S.pop(f"gb_share_{ma}")
        with st.container(border=True):
            st.markdown("### 📸 Thẻ khoe buổi tập hôm nay")
            a_, b_ = st.columns([1, 1.3], vertical_alignment="center")
            a_.image(sh["png"], use_container_width=True)
            b_.markdown(sh["mo_ta"])
            b_.download_button("⬇️ Lưu ảnh để đăng Story", sh["png"], f"buoi_tap_{sh['ngay']}.png", "image/png", type="primary",
                               use_container_width=True, key=f"gb_dlsh_{ma}_{vai}")
            b_.caption("Lưu ảnh rồi đăng Story Facebook / Zalo / Instagram — gắn thẻ HLV Hoàng Anh nhé 💪" if vai != "hlv"
                       else "Gửi ảnh cho khách qua Zalo — khách thích khoe buổi tập và kỷ lục.")
    goi_y_ = []
    for j, x in enumerate(bai_ga):                      # v4.7: 1 chạm điền sẵn kg × lần cả buổi theo mục tiêu
        tr = ga.lan_truoc(ma, x["bai"], L)
        kg_g, _ = ga.goi_y(x, tr)
        kg_g, ln_g = _muc_tieu_hn(kg_g, ga.khoang_lan(x.get("lan")), tr)
        goi_y_.append((kg_g, ln_g, int(x.get("hiep") or 3)))

    def _dien():
        for j_, (kg_, ln_, n_) in enumerate(goi_y_):
            for si_ in range(n_):
                if kg_ is not None:
                    S[f"gb_kg_{ma}_{vai}_{chon}_{j_}_{si_}"] = float(kg_)
                if ln_:
                    S[f"gb_ln_{ma}_{vai}_{chon}_{j_}_{si_}"] = int(ln_)
    st.button("⚡ Điền sẵn cả buổi theo mục tiêu", on_click=_dien, key=f"gb_dien_{ma}_{vai}_{chon}",
              help="1 chạm điền kg × lần cho mọi hiệp — tập xong hiệp nào chỉ cần sửa nếu khác. Bấm ô ⏱ nghỉ để đếm giờ nghỉ.")
    from views import cue_ui
    cue_ui.cai()
    with st.form(f"gb_f_{ma}_{vai}_{chon}"):
        ket = []
        for j, x in enumerate(bai_ga):
            tr = ga.lan_truoc(ma, x["bai"], L)
            kg_g, loi = ga.goi_y(x, tr)
            st.markdown(_the_bai(x, tr) + cue_ui.bai(x.get("id"), x.get("bai"), loi=False), unsafe_allow_html=True)
            if loi:
                st.caption(f"💡 {loi}")
            n = int(x.get("hiep") or 3)
            kl = ga.khoang_lan(x.get("lan"))
            ts_ = [s_ for s_ in (tr or {}).get("sets", []) if ga._i(s_.get("lan"))]
            if ts_:                                     # v4.8: mục tiêu hôm nay = đúng số nút ⚡ điền (khớp lời khuyên 💡)
                tot_ = max(ts_, key=lambda s_: (ga._f(s_.get("kg")) or 0, ga._i(s_.get("lan")) or 0))
                k0, l0 = ga._f(tot_.get("kg")) or 0, ga._i(tot_.get("lan")) or 0
                km_, lm_ = _muc_tieu_hn(kg_g, kl, tr)
                if k0 > 0 and km_ and lm_:
                    st.markdown(f'<div class="gb-pr">🎯 Mục tiêu hôm nay: <b>{km_:g} kg × {lm_}</b> '
                                f'<span style="opacity:.7">· buổi trước tốt nhất {k0:g} × {l0}</span></div>'
                                .replace(".", ","), unsafe_allow_html=True)
            box_ = st.container(key=f"gbs_{ma}_{vai}_{j}")
            h1, h2, h3, h4 = box_.columns([0.5, 1, 1, 0.8])
            h1.caption("Hiệp")
            h2.caption("Kg")
            h3.caption("Lần" + (f" ({kl[0]}–{kl[1]})" if kl else ""))
            h4.caption("Lần trước")
            sets = []
            for si in range(n):
                c1, c2, c3, c4 = box_.columns([0.5, 1, 1, 0.8], vertical_alignment="center")
                c1.markdown(f"<div style='text-align:center;font-weight:700;color:#8b8577'>{si + 1}</div>", unsafe_allow_html=True)
                cu_ = (tr or {}).get("sets", [])
                cu_ = cu_[si] if si < len(cu_) else None
                c4.markdown('<div class="gb-tr">' + (f"{ga._f(cu_.get('kg')) or 0:g}×{ga._i(cu_.get('lan')) or 0}" if cu_ and ga._i(cu_.get("lan"))
                                                     else "—") + "</div>", unsafe_allow_html=True)
                k_kg_ = f"gb_kg_{ma}_{vai}_{chon}_{j}_{si}"
                kg_ = c2.number_input("kg", 0.0, 400.0, value=None if (kg_g is None or k_kg_ in S) else float(kg_g), step=0.5, format="%.1f", placeholder="kg",
                                      key=k_kg_, label_visibility="collapsed")
                ln_ = c3.number_input("lần", 0, 600, value=None, step=1, placeholder="lần",
                                      key=f"gb_ln_{ma}_{vai}_{chon}_{j}_{si}", label_visibility="collapsed")
                if ln_:
                    sets.append({"kg": kg_ or 0, "lan": int(ln_)})
            ket.append({"bai": x["bai"], **({"id": x["id"]} if x.get("id") else {}), "sets": sets})
        a, b, c = st.columns(3)
        cn = a.select_slider("Cảm nhận buổi tập", [1, 2, 3, 4, 5], value=4,
                             format_func=lambda v: {1: "😫 Rất mệt", 2: "😕 Mệt", 3: "😐 Bình thường", 4: "🙂 Tốt", 5: "🔥 Rất tốt"}[v])
        tl = b.number_input("Thời lượng (phút)", 0, 240, 60, step=5)
        gc = c.text_input("Ghi chú", placeholder="VD đau nhẹ vai trái, ngủ ít…")
        if st.form_submit_button("💾 Lưu buổi tập", type="primary", use_container_width=True):
            ket = [x for x in ket if x["sets"]]
            if not ket:
                st.error("Chưa nhập số lần của hiệp nào.")
            else:
                cu = ga.ky_luc(ga.lich_su_bai(ma, L))
                lid = ga.save_log(ma, {"ngay": ngay.isoformat(), "ga_id": gid, "buoi": ten_buoi, "nguoi_ghi": vai, "bai": ket,
                                       "cam_nhan": cn, "thoi_luong": tl, "ghi_chu": gc.strip()}, nguoi)
                from core import mail as _mail
                _mail.sau_buoi(store.client(ma) or {"ma": ma}, lid, vai)   # v4.2: email báo cáo buổi cho HLV
                moi_pr = []
                for x in ket:
                    best = max((ga.e1rm(s["kg"], s["lan"]) or 0) for s in x["sets"])
                    old = cu[cu["bai"] == x["bai"]]["e1rm"]
                    if best and (old.empty or best > float(old.iloc[0])):
                        moi_pr.append(x["bai"])
                S[f"gb_pr_{ma}"] = moi_pr
                try:                                    # v4.7: thẻ khoe buổi tập
                    from core import wow as _wow, dong_luc as _dl
                    bai_ = [{"ten": x["bai"], "hiep": x["sets"]} for x in ket]
                    prs_ = [{"bai": x["bai"], **max(({"kg": ga._f(s_["kg"]) or 0, "lan": ga._i(s_["lan"]) or 0} for s_ in x["sets"]),
                                                   key=lambda v: (v["kg"], v["lan"]))} for x in ket if x["bai"] in moi_pr and cu[cu["bai"] == x["bai"]].shape[0]]
                    chuoi_ = _dl.tong_hop(k, ngay, store.quyen(k))["chuoi"] if vai != "hlv" else 0
                    tan_ = _bt.tonnage(bai_)
                    S[f"gb_share_{ma}"] = {"png": _wow.the_buoi_png(k.get("ho_ten", ""), ten_buoi or "Buổi tập", ngay, bai_, prs_, chuoi_, len(L) + 1),
                                           "ngay": ngay.isoformat(),
                                           "mo_ta": (f"**{tan_ / 1000:.1f} tấn**" if tan_ >= 1000 else f"**{tan_:,.0f} kg**").replace(",", "X").replace(".", ",").replace("X", ".")
                                           + f" tạ · {sum(len(x['sets']) for x in ket)} hiệp" + (f" · 🏆 {len(prs_)} kỷ lục mới" if prs_ else "")
                                           + (f" · 🔥 {chuoi_} ngày giữ lửa" if chuoi_ else "")}
                except Exception:  # noqa: BLE001
                    pass
                st.toast("Đã lưu buổi tập 💪")
                st.rerun()
    if S.get(f"gb_pr_{ma}"):
        st.success("🏆 Kỷ lục mới: " + ", ".join(S.pop(f"gb_pr_{ma}")))


def lich_su(k: dict, vai: str, nguoi: str, L: list[dict]):
    if not L:
        st.info("Chưa có buổi nào được ghi.")
        return
    for nk in reversed(L[-30:]):
        t = ga.tong_buoi(nk)
        ai = "HLV ghi" if nk.get("nguoi_ghi") == "hlv" else "Tự ghi"
        with st.expander(f"{pd.Timestamp(str(nk.get('ngay'))[:10]):%d/%m/%Y} · {nk.get('buoi') or 'Buổi tập'} · "
                         f"{t['bai']} bài · {t['volume']:,.0f} kg tổng · {ai}".replace(",", ".")):
            for b in nk.get("bai", []):
                st.markdown(f"**{b['bai']}** — " + " · ".join(
                    f"{ga._f(s.get('kg')) or 0:g} kg × {ga._i(s.get('lan')) or 0}" + (f" @ {s['rpe']:g}" if s.get("rpe") else "")
                    for s in b.get("sets", [])))
            if nk.get("ghi_chu"):
                st.caption(f"📝 {nk['ghi_chu']}")
            if nk.get("loi_nhan"):
                st.info(f"💬 Lời nhắn HLV: {nk['loi_nhan']}")
            if vai == "hlv" and nk.get("ghi_chu_hlv"):
                st.caption(f"🔒 Ghi chú nội bộ: {nk['ghi_chu_hlv']}")
            if vai == "hlv" and nk.get("tinh_trang"):
                st.caption(f"🩺 Thể trạng: {nk['tinh_trang']}" + (f" · sẵn sàng {nk['san_sang']}/100" if nk.get("san_sang") else "")
                           + (f" · RPE buổi {nk['rpe']}" if nk.get("rpe") else ""))
            if (vai == "hlv" or nk.get("nguoi_ghi") == "khach") and st.button("🗑 Xoá buổi này", key=f"ls_x_{nk['id']}_{vai}"):
                ga.xoa_log(k["ma"], nk["id"], nguoi)
                st.rerun()


def so_ta(k: dict, L: list[dict]):
    ls = ga.lich_su_bai(k["ma"], L)
    if ls.empty:
        st.info("Ghi buổi tập đầu tiên để thấy số tạ, kỷ lục và biểu đồ tiến bộ.")
        return
    hom = pd.Timestamp(db.now_vn().date())
    tuan = ls[ls["ngay"] >= hom - pd.Timedelta(days=6)]
    ui.tiles([(str(len({x.get("id") for x in L})), "buổi đã ghi", ""),
              (str(ga.chuoi_tuan(L, db.now_vn().date())), "tuần liên tiếp", "có ít nhất 1 buổi"),
              (f"{tuan['volume'].sum():,.0f}".replace(",", "."), "kg tổng 7 ngày", "tạ × lần"),
              (str(ls["bai"].nunique()), "bài đã tập", "")])
    ui.sec("Kỷ lục từng bài")
    kl = ga.ky_luc(ls)
    st.dataframe(pd.DataFrame([{"Bài": r["bai"], "Hiệp tốt nhất": f"{r['top_kg']:g} kg × {int(r['top_lan'])}",
                                "1RM ước tính": f"{r['e1rm']:g} kg", "Ngày": r["ngay"].strftime("%d/%m/%Y")} for _, r in kl.iterrows()]),
                 hide_index=True, use_container_width=True)
    ui.sec("Biểu đồ tiến bộ")
    nhieu = ls["bai"].value_counts().index.tolist()
    chon = st.multiselect("Bài", nhieu, default=nhieu[:3], key=f"st_ch_{k['ma']}")
    kieu = st.segmented_control("Chỉ số", ["e1rm", "top_kg", "volume"], default="e1rm", key=f"st_k_{k['ma']}",
                                format_func={"e1rm": "1RM ước tính", "top_kg": "Tạ nặng nhất", "volume": "Tổng khối lượng"}.get) or "e1rm"
    if chon:
        fig = go.Figure()
        for i, b in enumerate(chon):
            g = ls[ls["bai"] == b]
            fig.add_scatter(x=g["ngay"], y=g[kieu], mode="lines+markers", name=b, line=dict(color=ui.PAL[i % len(ui.PAL)], width=3),
                            marker=dict(size=8))
        fig.update_xaxes(tickformat="%d/%m")
        st.plotly_chart(ui.layout(fig, 340, "kg"), use_container_width=True, config={"displayModeBar": False})
    st.caption("1RM ước tính theo công thức Epley (kg × (1 + lần / 30)) — để so tiến bộ của chính bạn, không phải để thử tạ tối đa.")


def tap_luyen(k: dict, vai: str, nguoi: str, q: dict | None = None):
    ma = k["ma"]
    q = {x: True for x in store.QUYEN} if vai == "hlv" else (q or store.quyen(k))
    from core import ga_atlas
    G = [({**ga_atlas.to_simple(g, db.now_vn().date()), "_khoa": g["_khoa"]} if g.get("loai_ga") == "atlas" else g)
         for g in ga.plans(ma)]
    if not q["tu_tao_plan"]:
        G = [g for g in G if g.get("tac_gia") != "khach"]
    if not q["giao_an"]:
        G = [g for g in G if g.get("tac_gia") == "khach"]
    L = ga.logs(ma)
    tab = [x for x, on in (("ga", q["giao_an"] or q["tu_tao_plan"]), ("ghi", q["ghi_buoi"]), ("vol", q.get("volume", True)), ("ta", q["so_ta"]),
                           ("ls", q["ghi_buoi"])) if on]
    if not tab:
        st.info("Mục này HLV chưa mở cho bạn.")
        return
    ten = {"ga": "📋 Giáo án", "ghi": "✍️ Ghi buổi", "vol": "💪 Volume", "ta": "🏋️ Kỷ lục", "ls": "🗓 Lịch sử"}   # v4.6: ngắn → 1 hàng
    T = dict(zip(tab, st.tabs([ten[x] for x in tab])))
    if "vol" in T:
        with T["vol"]:
            from views import volume_ui
            volume_ui.trang(k, vai, nguoi)
    t1, t2, t3, t4 = (T.get(x) for x in ("ga", "ghi", "ta", "ls"))
    if t1 is not None:
        with t1:
            sua = S.get(f"ga_sua_{ma}", False)
            lua = [g["_khoa"] for g in G]
            a, b, c = st.columns([2.6, 1, 1.25], vertical_alignment="bottom")
            if G:
                mac = S.get(f"ga_chon_{ma}") if S.get(f"ga_chon_{ma}") in lua else lua[0]
                gid = a.selectbox("Giáo án", lua, index=lua.index(mac), key=f"ga_sel_{ma}_{vai}",
                                  format_func=lambda x: next((f"{'⭐ ' if g.get('dang_dung') else ''}{g.get('ten')} · "
                                                              f"{'HLV soạn' if g.get('tac_gia') == 'hlv' else 'tự tạo'}" for g in G if g['_khoa'] == x), x))
                S[f"ga_chon_{ma}"] = gid
                g = next(x for x in G if x["_khoa"] == gid)
            else:
                g = None
                a.caption("Chưa có giáo án." + ("" if vai == "hlv" else " Chờ HLV soạn, hoặc tự tạo plan của bạn."))
            duoc_sua = g is not None and g.get("loai_ga") != "atlas" and (vai == "hlv" or g.get("tac_gia") == "khach")
            if duoc_sua and b.button("✏️ Sửa" if not sua else "👁 Xem", key=f"ga_bsua_{ma}_{vai}", use_container_width=True):
                S[f"ga_sua_{ma}"] = not sua
                st.rerun()
            if (vai == "hlv" or q["tu_tao_plan"]) and c.button("➕ Tạo mới" if vai == "hlv" else "➕ Tạo plan", key=f"ga_moi_{ma}_{vai}",
                                                           use_container_width=True):
                S[f"ga_sua_{ma}"] = "moi"
                st.rerun()
            if sua == "moi":
                sua_giao_an(k, vai, nguoi, None)
            elif sua and duoc_sua:
                sua_giao_an(k, vai, nguoi, g)
            elif g:
                xem_giao_an(k, g, L)
    if t2 is not None:
        with t2:
            plan_hlv = ga_atlas.current(ma) if (vai != "hlv" and q["giao_an"]) else None
            tu_tao = [g for g in G if g.get("tac_gia") == "khach"]
            kieu = "hlv"
            if plan_hlv and (tu_tao or q["tu_tao_plan"]):
                kieu = st.segmented_control("Ghi theo", ["hlv", "tu"], default="hlv", key=f"gb_kieu_{ma}_{vai}",
                                            format_func={"hlv": "📋 Giáo án HLV", "tu": "✍️ Plan tự tạo / buổi tự do"}.get) or "hlv"
            if plan_hlv and kieu == "hlv":
                from views import coach_ga
                coach_ga.ghi_buoi(k, plan_hlv, nguoi, "khach")
            else:
                ghi_buoi(k, vai, nguoi, [g for g in G if g.get("loai_ga") != "atlas"] if plan_hlv else G, L)
    if t3 is not None:
        with t3:
            so_ta(k, L)
    if t4 is not None:
        with t4:
            lich_su(k, vai, nguoi, L)


# =================================================================== CÂN HẰNG NGÀY
def bieu_do_can(k: dict, CAN: pd.DataFrame, h: int = 320):
    if not len(CAN):
        st.info("Chưa có lần cân nào.")
        return
    n = len(CAN)
    buoc = 1 if n <= 16 else max(2, n // 12)               # nhiều điểm → ghi số cách quãng, luôn ghi điểm đầu + cuối
    nhan = [f"{v:g}" if (i % buoc == 0 or i == n - 1) else "" for i, v in enumerate(CAN["kg"].round(1))]
    fig = go.Figure()
    v_ = list(CAN["kg"])                                    # v4.6: số đặt phía trên đỉnh / dưới đáy → không đè lên đường kẻ
    vt = []
    for i, v in enumerate(v_):
        ke = [v_[j] for j in (i - 1, i + 1) if 0 <= j < n]
        vt.append("top center" if not ke or v >= sum(ke) / len(ke) else "bottom center")
    fig.add_scatter(x=CAN["ngay"], y=CAN["kg"], mode="lines+markers+text", name="Cân từng ngày", text=nhan,
                    textposition=vt, textfont=dict(size=12, color="#9A9284"),
                    line=dict(color=ui.XAM, width=1.5), marker=dict(size=7),
                    hovertemplate="%{x|%d/%m}: <b>%{y:.1f} kg</b><extra></extra>")
    fig.add_scatter(x=CAN["ngay"], y=CAN["tb7"], name="Trung bình 7 ngày", line=dict(color=ui.VANG, width=3.5),
                    marker=dict(size=[0] * (n - 1) + [9]), mode="lines+markers",
                    hovertemplate="%{x|%d/%m} · TB 7 ngày: <b>%{y:.1f} kg</b><extra></extra>")
    # v4.9.1: nhãn TB 7 ngày có nền + viền, đẩy lệch lên trên-trái → không đè lên đường kẻ / số cân ngày cuối
    fig.add_annotation(x=CAN["ngay"].iloc[-1], y=float(CAN["tb7"].iloc[-1]), text=f"<b>TB {CAN['tb7'].iloc[-1]:.1f}</b>".replace(".", ","),
                       showarrow=True, arrowhead=0, arrowcolor="#C8A24A", ax=-34, ay=-30, bgcolor="rgba(255,253,248,.92)",
                       bordercolor="#C8A24A", borderwidth=1, borderpad=3, font=dict(size=12, color="#8A6A1E"))
    lo, hi = float(min(CAN["kg"].min(), CAN["tb7"].min())), float(max(CAN["kg"].max(), CAN["tb7"].max()))
    dich = td._so(k.get("can_muc_tieu"))
    if dich and lo - 6 <= dich <= hi + 6:                   # mục tiêu gần → vẽ luôn đường mục tiêu
        lo, hi = min(lo, dich), max(hi, dich)
        fig.add_hline(y=dich, line_dash="dot", line_color="#2E7D4F", annotation_text=f"Mục tiêu {dich:g} kg",
                      annotation_position="bottom right")
    elif dich:                                              # mục tiêu xa → không ép trục (biểu đồ bẹp), ghi chú phía trên
        con = abs(float(CAN["tb7"].iloc[-1]) - dich)
        fig.add_annotation(xref="paper", yref="paper", x=1, y=1.08, showarrow=False, align="right",
                           text=f"🎯 Mục tiêu {dich:g} kg · còn {con:.1f} kg", font=dict(color="#2E7D4F", size=12))
    pad = max((hi - lo) * 0.18, 0.8)
    fig.update_yaxes(range=[lo - pad, hi + pad])
    fig.update_xaxes(tickformat="%d/%m")
    st.plotly_chart(ui.layout(fig, h, "kg"), use_container_width=True, config={"displayModeBar": False})


def nhap_can(k: dict, nguoi: str, CAN: pd.DataFrame, key: str):
    hom = db.now_vn().date()
    with st.form(f"can_{k['ma']}_{key}", clear_on_submit=True):
        a, b, c = st.columns([1.2, 1, 1], vertical_alignment="bottom")
        nc = a.date_input("Ngày", hom, format="DD/MM/YYYY", max_value=hom, min_value=hom - timedelta(days=60))
        kg = b.number_input("Cân (kg)", 0.0, 250.0, float(CAN["kg"].iloc[-1]) if len(CAN) else 0.0, step=0.1, format="%.1f")
        if c.form_submit_button("💾 Lưu cân", type="primary", use_container_width=True):
            if kg <= 0:
                st.error("Nhập số cân.")
            elif td.luu_can(k["ma"], nc, kg, {"name": nguoi}):
                st.toast(f"Đã lưu {kg:.1f} kg ngày {nc:%d/%m}")
                st.rerun()
            else:
                st.error("Chưa lưu được — thử lại.")
    st.caption("Cân buổi sáng sau khi thức dậy, đi vệ sinh, trước khi ăn uống. Nhìn **đường vàng (trung bình 7 ngày)** — "
               "cân từng ngày dao động 0,5–1 kg do nước, muối là bình thường.")
