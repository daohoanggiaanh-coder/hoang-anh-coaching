# Hoàng Anh Coaching v5.1 (2026-12-09) — Giáo án HLV phẳng Monolith: giáo án tuần tự xếp theo mục tiêu, trình độ, số buổi,
# dạng lịch, vùng chấn thương (8 bài / buổi, superset bụng, kết buổi strongman / HIIT); bảng sửa từng buổi;
# đổi bài khi thiếu máy; ghi buổi với thể trạng đầu buổi + điểm sẵn sàng + gợi ý tạ. Chuyển từ Atlas Academy v3.64.
from __future__ import annotations

import html
import re
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core import buoi as bt, ga_atlas as ga, store, the_trang as tt_, tu_van as tv
from views import common as C

E = html.escape
CSS = """<style>
div[class*="st-key-sets_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.4rem}
div[class*="st-key-sets_"] [data-testid="stColumn"]{min-width:0!important;width:auto!important}
div[class*="st-key-sets_"] [data-testid="stNumberInputStepDown"],div[class*="st-key-sets_"] [data-testid="stNumberInputStepUp"]{display:none}
div[class*="st-key-sets_"] input{text-align:center;font-weight:700}
div[class*="st-key-gx_"]{background:#FFFFFF;border:1px solid #E5DCCA;border-left:4px solid #C8A458;border-radius:14px;
  padding:14px 16px 8px}
div[class*="st-key-sw_"] div[data-baseweb="select"]>div{border:1px dashed #D9CBA8!important;background:#FFFDF8!important;border-radius:10px;min-height:50px}
div[class*="st-key-sw_"] div[data-baseweb="select"] div, div[class*="st-key-sw_"] div[data-baseweb="select"] span{font-weight:800!important;
  font-size:1.18rem!important;color:#1C1B19!important}
.gx-tang{background:#F3ECDC;color:#7A5B14;font-size:.68rem;font-weight:800;border-radius:999px;padding:3px 9px;letter-spacing:.06em}
.gx-lau{display:flex;align-items:center;gap:10px;margin:14px 0 6px;color:#7A5B14;font-weight:900;font-size:.8rem;letter-spacing:.14em}
.gx-lau:before,.gx-lau:after{content:"";flex:1;height:1px;background:#D9CBA8}
div[class*="st-key-kb_"]{background:#1C1B19;border-radius:16px;padding:16px 18px;color:#F3ECDC}
div[class*="st-key-kb_"] label, div[class*="st-key-kb_"] p{color:#F3ECDC!important}
.gx-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px}
.gx-n{min-width:32px;height:32px;padding:0 6px;border-radius:999px;background:#1C1B19;color:#E8C76A;font-weight:800;
  display:inline-flex;align-items:center;justify-content:center;font-size:.8rem}
.gx-b{color:#fff;font-size:.64rem;font-weight:800;letter-spacing:.09em;padding:4px 10px;border-radius:999px;text-transform:uppercase}
.gx-eq{color:#8b8577;font-size:.76rem}.gx-sw{color:#A3803C;font-size:.74rem;font-weight:600}
.gx-chips{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0 6px}
.gx-nghi{background:#FFF6DF!important;border-color:#E6C46A!important}.gx-nghi small{color:#7A5B14!important}
.gx-pr{background:#111111;border:1px solid #3D331E;color:#F5F2EB;border-radius:12px;padding:8px 12px;font-size:.84rem;margin:0 0 6px}
.gx-pr b{color:#C8A458}.gx-tr{font-size:.74rem;color:#8b8577;text-align:center;line-height:1.1}
html[data-hac-theme=dark] .gx-nghi{background:#2A2318!important;border-color:#6B5524!important}
.gx-c{background:#FBF8F1;border:1px solid #EFE6D3;border-radius:12px;padding:7px 6px;text-align:center}
.gx-c small{display:block;font-size:.58rem;letter-spacing:.12em;color:#A3803C;font-weight:800;text-transform:uppercase}
.gx-c b{display:block;font-size:.98rem;color:#1C1B19;line-height:1.3}.gx-c i{display:block;font-size:.66rem;color:#8b8577;font-style:normal}
.gx-tip{font-size:.8rem;color:#5a5448;background:#F6F1E6;border-radius:10px;padding:6px 10px;margin:2px 0 8px;text-align:center}
.gx-th{display:grid;grid-template-columns:.5fr 1fr 1fr .8fr;gap:.4rem;font-size:.62rem;letter-spacing:.12em;color:#8b8577;
  font-weight:800;text-transform:uppercase;text-align:center;margin-bottom:2px}
.gs-h{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#1C1B19;color:#fff;border-radius:14px;padding:10px 14px;margin:4px 0 8px}
.gs-ma{background:#E8C76A;color:#1C1B19;font-weight:900;font-size:.72rem;letter-spacing:.1em;border-radius:999px;padding:4px 10px}
.gs-t{font-weight:700}.gs-n{margin-left:auto;color:#D8D1C1;font-size:.78rem}
.gs-flow{font-size:.78rem;color:#6C6860;text-align:center;margin:4px 0 2px}
@media(max-width:640px){.gx-c b{font-size:.86rem}.gs-n{margin-left:0}}
html[data-hac-theme=dark] div[class*="st-key-gx_"]{background:#1A1814;border-color:#332E25;box-shadow:none}
html[data-hac-theme=dark] div[class*="st-key-sw_"] div[data-baseweb="select"]>div{background:#221F1A!important;border-color:#4A4234!important}
html[data-hac-theme=dark] div[class*="st-key-sw_"] div[data-baseweb="select"] div,
html[data-hac-theme=dark] div[class*="st-key-sw_"] div[data-baseweb="select"] span{color:#F3ECDC!important}
html[data-hac-theme=dark] .gx-c{background:#221F1A;border-color:#332E25}
html[data-hac-theme=dark] .gx-c b{color:#F3ECDC}
html[data-hac-theme=dark] :is(.gx-tip,.gx-tang){background:#2A251D;color:#D8CFBD}
html[data-hac-theme=dark] :is(.gx-lau,.gx-c small){color:#E2BE62}
html[data-hac-theme=dark] .gs-flow{color:#A8A091}
html[data-hac-theme=dark] div[class*="st-key-kb_"]{background:#080706;border:1px solid #332E25}
</style>"""


def _ten(eid):
    return ga.ex(eid)["ten"]


def _nhan_doi(x: str, goc: str) -> str:
    """Nhãn bài thay trong ô đổi bài: ＝ cùng độ khó · ↓ dễ hơn · ↑ khó hơn (chỉ HLV)."""
    d = ga.do_kho(x) - ga.do_kho(goc)
    dau = "＝" if d == 0 else ("↓ dễ hơn" if d < 0 else "↑ khó hơn")
    return f"{dau} · {_ten(x)}  ·  {ga.dang(x)[0]} · {ga.ex(x).get('dung_cu', '')} · độ khó {ga.do_kho(x)}/5"


def them_bai_ui(nguoi: str, key: str) -> None:
    """v4.4: HLV thêm bài chưa có vào thư viện — dùng được ngay trong bảng giáo án, ô đổi bài và bản đồ cơ."""
    from core import db, volume as vo
    import re
    import unicodedata
    lib = tv.library()["nhom"]
    with st.form(key=f"{key}_form", clear_on_submit=True, border=False):
        a, b = st.columns([1.6, 1])
        ten = a.text_input("Tên bài (ghi rõ thanh đòn / tạ đơn / máy…)", placeholder="VD Dumbbell Hip Thrust một chân")
        nh = b.selectbox("Nhóm động tác", list(lib), format_func=lambda x: lib[x]["ten"])
        a, b, c, d = st.columns(4)
        lo = a.selectbox("Dạng", list(ga.DANG), format_func=ga.DANG.get)
        dc = b.text_input("Dụng cụ", placeholder="VD Tạ đơn + ghế")
        kho = c.select_slider("Độ khó", [1, 2, 3, 4, 5], value=2, help="1 dễ nhất · 5 khó nhất — dùng để xếp bài thay cho khách")
        co = d.selectbox("Cơ chính", list(vo.CO), format_func=lambda x: vo.CO[x][0])
        gui = st.form_submit_button("➕ Thêm vào thư viện", type="primary")
    if not gui:
        return
    ten_s = re.sub(r"\s+", " ", ten or "").strip()
    if not ten_s:
        st.warning("Nhập tên bài trước.")
        return
    if ten_s.lower() in {x["ten"].lower() for v in lib.values() for x in v["bai"]}:
        st.info(f"**{ten_s}** đã có trong thư viện — chọn trực tiếp trong bảng.")
        return
    slug = unicodedata.normalize("NFKD", ten_s.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
    eid = "tu_" + (re.sub(r"[^a-z0-9]+", "_", slug.lower()).strip("_")[:40] or "bai")
    bai = {"id": eid, "ten": ten_s, "nhom": nh, "loai": lo, "dung_cu": dc.strip(), "kho": int(kho), "co": co}
    if db.append("GiaoAn", tv.BAI_THEM + eid, bai, nguoi, tv.THU_VIEN):
        st.toast(f"Đã thêm {ten_s} vào thư viện — chọn được ngay trong bảng")
        st.rerun()
    st.error("Chưa lưu được — kiểm tra kết nối rồi thử lại.")


def _cc(fn, *a, **kw):
    try:
        return fn(*a, alignment="center", **kw)
    except TypeError:
        return fn(*a, **kw)


def _flow(bai: list[dict]) -> str:
    nh = ga.nhan_ss(bai)
    return " → ".join(f"<b>{n_}</b> {E(it['ten'].split('(')[0].strip())}" if n_ else E(it["ten"].split("(")[0].strip())
                      for n_, it in zip(nh, bai))


def _chip(nhan: str, gia: str, phu: str = "", nghi: int = 0) -> str:
    """nghi > 0 → ô bấm được: bật đồng hồ nghỉ giữa hiệp (v4.7)."""
    at = f' data-nghi="{nghi}" title="Bấm để đếm ngược nghỉ {nghi} giây"' if nghi else ""
    return (f'<div class="gx-c{" gx-nghi" if nghi else ""}"{at}><small>{E(nhan)}{" · ⏱ bấm" if nghi else ""}</small><b>{E(gia or "—")}</b>'
            + (f"<i>{E(phu)}</i>" if phu else "") + "</div>")


def _sig(x: dict | None) -> tuple:
    x = x or {}
    return (x.get("muc_tieu"), int(x.get("trinh_do") or 0), min(max(int(x.get("buoi_tuan") or 3), 2), 6),
            tuple(sorted(x.get("han_che") or [])), x.get("kieu") or "auto")


def trang(user: dict, k: dict):
    S = st.session_state
    ma = k["ma"]
    st.markdown(CSS, unsafe_allow_html=True)
    plan = ga.current(ma)
    H = store.hens(ma)
    da = store.da_tap(k, H)
    tong = int(float(k.get("goi_buoi") or 0)) if store.loai_goi(k) == "buoi" else 0
    week = ga.week_no(plan["ngay_bat_dau"], bt.today()) if plan else 1
    CT = ga.guess_limits(k.get("chan_thuong"))
    st.markdown(f'<div style="font-size:.85rem;color:#8b8577;margin:-4px 0 6px">{E(k.get("muc_tieu") or "chưa ghi mục tiêu")} · '
                f'đã tập {da}' + (f'/{tong}' if tong else '') + f' buổi · {E(store.mo_ta_goi(k, H))}' + (f' · tuần {week} · {ga.PHASES[ga.phase_of(week)]}' if plan else "") + "</div>",
                unsafe_allow_html=True)
    if CT or k.get("chan_thuong"):
        st.markdown(f'<div style="background:#FDECEA;border:1px solid #E6A49B;border-left:5px solid #C0392B;border-radius:12px;'
                    f'padding:10px 14px;margin:6px 0"><b style="color:#C0392B">⚠️ CHẤN THƯƠNG: {E(", ".join(CT) or "xem ghi chú")}</b> — '
                    f'giáo án và bài thay thế tự tránh bài hại vùng này.<br><span style="font-size:.85rem">{E(str(k.get("chan_thuong") or ""))}</span>'
                    "</div>", unsafe_allow_html=True)
    DKEY, LKEY, VKEY = f"_ga_draft_{ma}", f"_ga_live_{ma}", f"_ga_ver_{ma}"

    def _reset():
        S[VKEY] = S.get(VKEY, 0) + 1

    def _luu(info: dict) -> bool:
        ok = ga.save(ma, {**info, "ngay_bat_dau": info.get("ngay_bat_dau") or date.today().isoformat()}, info["buoi"], user["name"])
        if ok:
            from core import thong_tin as ttin
            ttin.dong_bo(k, user["name"], muc_tieu_loai=info.get("muc_tieu"), trinh_do=info.get("trinh_do"))
        if ok:
            S.pop(DKEY, None)
            S.pop(LKEY, None)
            _reset()
        return ok

    t1, t2, t3, t4 = st.tabs(["✍️ Ghi buổi tập", "🗓 Giáo án tuần", "🏋️ Số tạ & lịch sử", "📱 Plan khách tự tạo"])

    # ============================================================== giáo án tuần
    with t2:
        if store.lich_co_dinh(k) and plan:
            from views import lich_ga_ui
            with st.expander("📅 Lịch tập sắp tới — ngày nào buổi nào (theo lịch cố định + thứ tự giáo án)"):
                lich_ga_ui.bang(k, 21)
        base = S.get(DKEY) or plan
        with st.container(border=True):
            st.markdown("**Thông số giáo án** · đổi ô nào giáo án tự xếp lại ngay")
            a, b, c = st.columns(3)
            gks = list(ga.GOALS)
            from core import thong_tin as ttin
            g0 = base["muc_tieu"] if base else ttin.muc_tieu(k)
            if base and k.get("muc_tieu_loai") and base["muc_tieu"] != ttin.muc_tieu(k):
                st.info(f"Hồ sơ khách đang ghi mục tiêu **{ttin.TEN.get(ttin.muc_tieu(k))}**, giáo án đang theo "
                        f"**{ga.GOALS.get(base['muc_tieu'])}** — chọn lại ô Mục tiêu bên dưới nếu muốn giáo án theo hồ sơ.")
            goal = a.selectbox("Mục tiêu", gks, index=gks.index(g0) if g0 in gks else 0, format_func=ga.GOALS.get, key=f"g_{ma}")
            lv = b.select_slider("Trình độ", list(range(5)), value=base["trinh_do"] if base else ttin.trinh_do(k),
                                 format_func=lambda i: ga.LEVELS[i], key=f"lv_{ma}")
            n_lich = len(store.lich_co_dinh(k))
            if n_lich:                                  # v2.6: theo lịch cố định — không hỏi lại
                pw = min(max(n_lich, 2), 6)
                if base and int(base.get("buoi_tuan") or 0) != pw and not S.get(f"pw_theo_lich_{ma}"):
                    pw = min(max(int(base["buoi_tuan"]), 2), 6)
                    st.warning(f"Giáo án đang lưu {pw} buổi / tuần, lịch cố định có {n_lich} buổi.")
                    if st.button(f"Xếp lại giáo án theo lịch ({n_lich} buổi)", key=f"pwl_{ma}"):
                        S[f"pw_theo_lich_{ma}"] = True
                        st.rerun()
                c.markdown(f"**Số buổi / tuần:** {pw}  \n<span style='font-size:.75rem;color:#8b8577'>theo lịch cố định "
                           f"({', '.join(store.THU[int(x['thu'])] for x in store.lich_co_dinh(k))})</span>", unsafe_allow_html=True)
            else:
                pw = c.select_slider("Số buổi / tuần", [2, 3, 4, 5, 6], value=min(max(base["buoi_tuan"], 2), 6) if base else 3,
                                     key=f"pw_{ma}")
            if pw == 6:
                c.caption("6 buổi: nên xen buổi nặng / nhẹ và giữ ≥ 1 ngày nghỉ hẳn; người mới thường hồi phục tốt hơn với 3–4 buổi.")
            a, b = st.columns([1.3, 1])
            kks = list(ga.KIEU_LICH)
            k0 = (base or {}).get("kieu") or ("mong_nu" if (k.get("gioi_tinh") == "Nữ" and "mông" in str(k.get("muc_tieu", "")).lower())
                                               else "auto")
            kieu = a.selectbox("Dạng lịch", kks, index=kks.index(k0) if k0 in kks else 0, format_func=ga.KIEU_LICH.get, key=f"kieu_{ma}")
            try:
                d0 = date.fromisoformat(base["ngay_bat_dau"]) if base and base.get("ngay_bat_dau") else \
                    date.fromisoformat(str(k.get("ngay_bat_dau"))[:10])
            except ValueError:
                d0 = date.today()
            start = b.date_input("Bắt đầu chương trình", value=d0, format="DD/MM/YYYY", key=f"st_{ma}")
            if ga.KIEU_MO_TA.get(kieu):
                st.caption(ga.KIEU_MO_TA[kieu])
            if kieu in ga.CHU_KY or (kieu == "auto" and pw >= 4):
                n_ck = len(ga.KIEU_SPLIT.get(kieu, {}).get(pw) or ga.SPLIT[pw])
                st.caption(f"🔁 Chu kỳ {n_ck} buổi tập lần lượt, không phụ thuộc tuần: khách tập {pw} buổi/tuần thì buổi chưa tập "
                           "nối sang đầu tuần sau — mỗi kiểu buổi vẫn đủ 2 biến thể.")
            lim = st.multiselect("Vùng cần tránh (chấn thương, đau)", list(ga.HAN_CHE), placeholder="Không có",
                                 default=base["han_che"] if base else CT, key=f"lim_{ma}")
        if set(CT) - set(lim):
            st.warning(f"Hồ sơ khách có chấn thương **{', '.join(sorted(set(CT) - set(lim)))}** nhưng giáo án chưa tránh — "
                       "thêm vào ô “Vùng cần tránh” để xếp lại.")
        params = {"muc_tieu": goal, "trinh_do": lv, "buoi_tuan": pw, "han_che": lim, "kieu": kieu}
        xep = base and st.button("🔄 Xếp lại theo mẫu (8 bài / buổi, chu kỳ)", key=f"xep_{ma}")
        if not base or _sig(base) != _sig(params) or xep:
            S[DKEY] = {**params, "ngay_bat_dau": start.isoformat(), "ghi_chu": (base or {}).get("ghi_chu", ""), "pt": user["name"],
                       "buoi": ga.generate(goal, lv, pw, k.get("gioi_tinh") or "Nam", lim, kieu)}
            _reset()
            if base:
                st.toast(f"Đã xếp lại giáo án: {ga.KIEU_LICH.get(kieu, kieu)}")
        work = S.get(DKEY) or plan
        ver = S.get(VKEY, 0)
        wk = ga.week_no(start, bt.today())
        st.markdown(f'<div class="gs-flow">Tuần {wk} · {ga.PHASES[ga.phase_of(wk)]} · liều tự đổi theo giai đoạn (tuần 1–4 · 5–8 · 9–12) · '
                    f'Cardio: {E(ga.cardio(goal, wk))}</div>', unsafe_allow_html=True)
        lib = tv.library()["nhom"]
        n_bai = sum(len(v["bai"]) for v in lib.values())
        st.caption(f"✏️ Bấm thẳng vào ô để sửa — **mọi cột đều sửa được**: **Bài** (đủ {n_bai} bài, gõ vài chữ để tìm) · **Dạng** "
                   "(Compound / Multi / Isolate / Core… — liều tự tính theo dạng mới) · **Hiệp × lần** (VD 4x8, 3x12–15, 3x40 giây) · "
                   "**RPE** (VD 7–8) · **Nghỉ** · **STT** · **SS** = superset, ghi cùng chữ A / B cho các bài tập liền nhau. "
                   "Thêm bài ở dòng trống cuối bảng. Chưa có bài cần tìm → mục **➕ Thêm bài mới vào thư viện** bên dưới.")
        # v4.4: HLV chọn được MỌI bài (không lọc theo trình độ / vùng chấn thương — chỉ cảnh báo bên dưới)
        ten_ok = [b_["ten"] for nh in lib for b_ in sorted(lib[nh]["bai"], key=lambda b_: (ga.do_kho(b_["id"]), bool(b_.get("mo_rong"))))]
        ten_ok += [it["ten"] for bu in work["buoi"] for it in bu["bai"] if it["ten"] not in ten_ok]
        cfg = {"STT": _cc(st.column_config.NumberColumn, "STT", min_value=1, max_value=30, step=1, width="small"),
               "Bài": st.column_config.SelectboxColumn("Bài tập", options=ten_ok, required=True, width="medium"),
               "Dạng": _cc(st.column_config.SelectboxColumn, "Dạng", options=list(ga.DANG.values()), width="small",
                           help="Đổi dạng bài: liều (hiệp × lần, nghỉ) tự tính lại theo dạng mới, trừ ô HLV đã ghi tay"),
               "Superset": _cc(st.column_config.TextColumn, "SS", max_chars=2, width="small"),
               "Hiệp × lần": _cc(st.column_config.TextColumn, "Hiệp × lần", width="small"),
               "RPE": _cc(st.column_config.TextColumn, "RPE", width="small"),
               "Nghỉ": _cc(st.column_config.TextColumn, "Nghỉ", width="small")}
        new_plan = []
        from views import cue_ui as _cue
        _cue.cai(True)
        for bu in work["buoi"]:
            st.markdown(f'<div class="gs-h"><span class="gs-ma">BUỔI {E(str(bu["ma"]))}</span><span class="gs-t">{E(bu["ten"])}</span>'
                        f'<span class="gs-n">{len(bu["bai"])} bài' + (" · mạch bài" if bu.get("circuit") else "") + "</span></div>",
                        unsafe_allow_html=True)
            ed = st.data_editor(pd.DataFrame(ga.bang_buoi(bu, goal, wk, lv)), column_config=cfg, num_rows="dynamic",
                                column_order=[c_ for c_ in ("STT", "Bài", "Dạng", "Superset", "Hiệp × lần", "RPE", "Nghỉ")],
                                hide_index=True, use_container_width=True, key=f"de_{ma}_{bu['ma']}_{ver}_{wk}")
            nb = ga.tu_bang(bu, ed.to_dict("records"), goal, wk, lv)
            st.markdown(f'<div class="gs-flow">{_flow(nb["bai"])}</div>', unsafe_allow_html=True)
            st.markdown(_cue.ca_buoi(nb["ma"], nb["bai"]), unsafe_allow_html=True)
            new_plan.append(nb)
        live = {**work, **params, "ngay_bat_dau": start.isoformat(), "buoi": new_plan}
        S[LKEY] = live
        with st.expander("🔁 Không có máy / máy hỏng → đổi bài tương đương cả giáo án"):
            st.caption("Đổi sang bài cùng nhóm cơ (bài cô lập: cùng cơ đích), cùng dạng, độ khó gần nhất, tránh vùng chấn thương; "
                       "giữ nguyên hiệp × lần, RPE, nghỉ và superset.")
            co = {it["id"]: it["ten"] for bu in new_plan for it in bu["bai"]}
            dcs = sorted({ga.ex(x).get("dung_cu") or "" for x in co} - {""})
            a, b = st.columns(2)
            bo = a.multiselect("Bài cần đổi", list(co), format_func=co.get, key=f"bo_{ma}_{ver}", placeholder="Chọn bài")
            dc = b.multiselect("Hoặc cả loại máy / dụng cụ", dcs, key=f"dc_{ma}_{ver}", placeholder="VD Cáp, Smith…")
            if st.button("🔁 Đổi bài", key=f"doi_{ma}", disabled=not (bo or dc)):
                moi, doi = ga.doi_bai(new_plan, set(bo), lv, lim, set(dc))
                if doi:
                    S[DKEY] = {**live, "buoi": moi}
                    _reset()
                    S["_ga_doi"] = doi
                    st.rerun()
                st.warning("Không tìm được bài thay phù hợp — chọn bài khác trong bảng.")
        if S.get("_ga_doi"):
            st.success("Đã đổi: " + " · ".join(f"{a_} → **{b_}**" for a_, b_ in S.pop("_ga_doi")))
        with st.expander("➕ Thêm bài mới vào thư viện (chưa có trong danh sách chọn)"):
            them_bai_ui(user["name"], f"tb_{ma}")
        for w in ga.check(new_plan, kieu) + ga.canh_bao_bai(new_plan, lv, lim):
            st.warning(w)
        chua_luu = not plan or plan["buoi"] != new_plan or _sig(plan) != _sig(params) or str(plan.get("ngay_bat_dau"))[:10] != start.isoformat()
        note = st.text_input("Ghi chú giáo án (khách thấy — VD khởi động, lưu ý kỹ thuật)", value=work.get("ghi_chu", ""), key=f"gc_{ma}")
        a, b = st.columns([1.4, 1])
        if a.button("💾 Lưu giáo án" + (" (có thay đổi chưa lưu)" if chua_luu else ""), type="primary" if chua_luu else "secondary",
                    use_container_width=True, key=f"save_{ma}"):
            if _luu({**live, "ghi_chu": note}):
                st.toast("Đã lưu giáo án — khách thấy ngay trên cổng khách")
                st.rerun()
            st.error("Chưa lưu được — kiểm tra kết nối rồi thử lại.")
        if plan and chua_luu and b.button("↩️ Quay về bản đã lưu", use_container_width=True, key=f"undo_{ma}"):
            S.pop(DKEY, None)
            S.pop(LKEY, None)
            for kk in (f"g_{ma}", f"lv_{ma}", f"pw_{ma}", f"kieu_{ma}", f"lim_{ma}", f"st_{ma}"):
                S.pop(kk, None)
            _reset()
            st.rerun()
        if plan and plan.get("thoi_gian"):
            st.caption(f"Bản đang dùng lưu lúc {plan['thoi_gian'][:16]}.")

    # ============================================================== ghi buổi tập
    with t1:
        if S.get("_ga_flash"):
            st.success(S.pop("_ga_flash"))
        P_ = S.get(LKEY) or plan
        if not P_:
            st.info("Chọn thông số ở tab **🗓 Giáo án tuần** — giáo án tự xếp, rồi quay lại đây để ghi buổi.")
        else:
            chua = not plan or plan["buoi"] != P_["buoi"] or _sig(plan) != _sig(P_)
            if chua:
                a, b = st.columns([2.2, 1], vertical_alignment="center")
                a.warning(f"Đang theo giáo án **{ga.KIEU_LICH.get(P_.get('kieu') or 'auto', '')}** vừa sửa, chưa lưu. "
                          "Kết thúc buổi sẽ lưu luôn giáo án này.")
                if b.button("💾 Lưu giáo án", key=f"save1_{ma}", use_container_width=True):
                    if _luu(P_):
                        st.toast("Đã lưu giáo án")
                        st.rerun()
            ghi_buoi(k, P_, user["name"], "hlv", chua, _luu)

    with t3:
        from core import giao_an as gsimple
        L = gsimple.logs(ma)
        C.so_ta(k, L)
        ui_sec = st.markdown
        ui_sec("**Lịch sử buổi** (cả buổi HLV ghi và khách tự ghi)")
        C.lich_su(k, "hlv", user["name"], L)

    with t4:
        from core import giao_an as gsimple
        tu = [g for g in gsimple.plans(ma) if g.get("tac_gia") == "khach"]
        if not tu:
            st.caption("Khách chưa tự tạo plan nào.")
        for g in tu:
            with st.expander(f"{g.get('ten')} · tạo lúc {str(g.get('_luc'))[:16]}"):
                C.xem_giao_an(k, g, gsimple.logs(ma))


@st.fragment
def ghi_buoi(k: dict, P_: dict, nguoi: str, vai: str = "hlv", chua_luu: bool = False, luu=None):
    """Ghi buổi theo giáo án HLV — dùng chung HLV và khách (khách: không có ghi chú nội bộ / lời nhắn / trừ buổi gói)."""
    S = st.session_state
    st.markdown(CSS, unsafe_allow_html=True)
    from views import dong_ho_nghi as _dhn
    _dhn.cai()                                          # v4.7: đồng hồ nghỉ giữa hiệp (bấm ô "Nghỉ")
    from views import cue_ui as _cue                    # v5.11: cue kỹ thuật + English thu gọn
    _cue.cai(vai == "hlv")
    ma = k["ma"]
    km = ma if vai == "hlv" else f"{ma}_kh"
    hlv = vai == "hlv"
    hist = bt.sessions(ma)
    CT = ga.guess_limits(k.get("chan_thuong"))
    H = store.hens(ma)
    da = store.da_tap(k, H)
    tong = int(float(k.get("goi_buoi") or 0)) if store.loai_goi(k) == "buoi" else 0
    if not hlv and S.get(f"_ga_flash_{km}"):
        st.success(S.pop(f"_ga_flash_{km}"))
        st.balloons()
    if S.get(f"_share_{km}"):                          # v4.7: thẻ khoe cả buổi (Story) — hiện ngay sau khi lưu
        sh = S.pop(f"_share_{km}")
        with st.container(border=True):
            st.markdown("### 📸 Thẻ khoe buổi tập hôm nay")
            a_, b_ = st.columns([1, 1.3], vertical_alignment="center")
            a_.image(sh["png"], use_container_width=True)
            b_.markdown(f"**{sh['tan']}** · {sh['hiep']} hiệp" + (f" · 🏆 {sh['pr']} kỷ lục mới" if sh["pr"] else "")
                        + (f" · 🔥 {sh['chuoi']} ngày giữ lửa" if sh["chuoi"] else ""))
            b_.download_button("⬇️ Lưu ảnh để đăng Story", sh["png"], f"buoi_tap_{sh['ngay']}.png", "image/png", type="primary",
                               use_container_width=True, key=f"dlsh_{km}")
            b_.caption("Lưu ảnh rồi đăng Story Facebook / Zalo / Instagram — gắn thẻ HLV Hoàng Anh nhé 💪" if not hlv
                       else "Gửi ảnh cho khách qua Zalo — khách thích khoe buổi tập và kỷ lục.")
    if S.get(f"_pr_{km}"):                             # v2.4: kỷ lục mới → thẻ ảnh để lưu / chia sẻ
        from core import wow as _wow
        prs, ngay_pr = S.pop(f"_pr_{km}")
        st.markdown(f"### 🏆 {len(prs)} kỷ lục mới!")
        cs = st.columns(min(3, len(prs)))
        for i_, p_ in enumerate(prs[:3]):
            png = _wow.the_ky_luc_png(k.get("ho_ten", ""), p_, ngay_pr)
            cs[i_].image(png, use_container_width=True)
            cs[i_].download_button("⬇️ Lưu ảnh kỷ lục", png, f"ky_luc_{p_['bai'][:20]}.png", "image/png", key=f"dlpr_{km}_{i_}",
                                   use_container_width=True)
        if hlv:
            st.caption("Gửi ảnh này cho khách qua Zalo — khách rất thích khoe kỷ lục 💪")
    mas = [b_["ma"] for b_ in P_["buoi"]]
    nx = ga.buoi_tiep(P_, hist)
    a, b = st.columns([2, 1])
    bm = a.radio("Buổi hôm nay", mas, index=mas.index(nx["ma"]), horizontal=True, key=f"bm_{km}",
                 format_func=lambda m: f"Buổi {m} · " + next(x["ten"] for x in P_["buoi"] if x["ma"] == m).split("·")[0].strip())
    ngay = b.date_input("Ngày", value=bt.today(), format="DD/MM/YYYY", key=f"ng_{km}")
    bu = next(x for x in P_["buoi"] if x["ma"] == bm)
    wk = ga.week_no(P_["ngay_bat_dau"], ngay)
    if len(mas) > 1:
        st.markdown('<div class="gs-flow">Chu kỳ ' + " → ".join(f"<b>{m}</b>" if m == nx["ma"] else m for m in mas)
                    + f" · hôm nay theo chu kỳ là <b>buổi {nx['ma']}</b></div>", unsafe_allow_html=True)
    ops = tt_.lua_chon(k.get("gioi_tinh") or "")
    with st.expander("📋 Chấm điểm sẵn sàng tập — 4 câu, 15 giây (khuyên dùng)", expanded=False):
        cs = st.columns(4)
        tl = {ma_: cs[i].select_slider(ten_, options=[1, 2, 3, 4, 5], value=3, format_func=lambda v, o=ops_: o[v - 1],
                                       key=f"ss_{km}_{bm}_{ma_}") for i, (ma_, ten_, ops_) in enumerate(tt_.CAU)}
        diem_, de_xuat = tt_.diem_san_sang(tl)
        x1, x2 = st.columns([1.2, 1], vertical_alignment="center")
        x1.markdown(f'<div style="display:flex;align-items:center;gap:12px"><div style="width:64px;height:64px;border-radius:50%;'
                    f'border:6px solid {tt_.mau_diem(diem_)};display:grid;place-items:center;font-weight:900;font-size:1.2rem">{diem_}</div>'
                    f'<div><b>Điểm sẵn sàng {diem_}/100</b><br><span style="color:#8b8577;font-size:.85rem">Đề xuất: '
                    f'{tt_.TINH_TRANG[de_xuat]["icon"]} {de_xuat}</span></div></div>', unsafe_allow_html=True)
        if x2.button("Áp dụng đề xuất", key=f"ssok_{km}_{bm}", use_container_width=True, type="primary"):
            S[f"tt_{km}_{bm}"] = de_xuat
            S[f"ssd_{km}"] = diem_
            st.rerun(scope="fragment")
    from core import chu_ky as ck_
    ck = ck_.dieu_chinh(ma, ngay, k)                  # v2.3: ngày rơi vào chu kỳ (HLV ghi, khách không thấy ngày)
    if ck and hlv:
        st.markdown(f'<div class="gx-tip" style="border-color:#E6A6C0;background:#FDF1F6">{E(ck["hlv"])} '
                    f'<span style="color:#8b8577">(chỉ HLV thấy)</span></div>', unsafe_allow_html=True)
    from core import wow as _wow
    ngu = None if (ck and ck["nang"]) else _wow.ngu_it(ma, ngay)      # v2.4: check-in ngủ < 6 tiếng
    if ngu and hlv:
        st.markdown(f'<div class="gx-tip">{E(ngu["hlv"])}</div>', unsafe_allow_html=True)
    mac_tt = "Tới tháng" if ck and ck["nang"] and hlv and "Tới tháng" in ops else "Mệt / thiếu ngủ" if ngu and hlv else "Khoẻ"
    tts = st.pills("🩺 Hôm nay " + ("khách" if hlv else "bạn") + " thấy thế nào?", ops, default=None if f"tt_{km}_{bm}" in S else mac_tt, key=f"tt_{km}_{bm}",
                   format_func=lambda x: f"{tt_.TINH_TRANG[x]['icon']} {x}") or "Khoẻ"
    tts_chon = tts
    if ck and ck["nang"] and not hlv and tts == "Khoẻ" and "Tới tháng" in ops:
        st.markdown(f'<div class="gx-tip" style="border-color:#E6C46A;background:#FFF8E6">{E(ck["khach"])}</div>', unsafe_allow_html=True)
        if not st.toggle("Hôm nay mình thấy khoẻ — tập như bình thường", value=False, key=f"ckok_{km}_{bm}"):
            tts = "Tới tháng"                             # áp mức giảm của chu kỳ nhưng không hiện chữ trên nút chọn
    elif ngu and not hlv and tts == "Khoẻ":
        st.markdown(f'<div class="gx-tip" style="border-color:#E6C46A;background:#FFF8E6">{E(ngu["khach"])}</div>', unsafe_allow_html=True)
        if not st.toggle("Hôm nay mình thấy khoẻ — tập như bình thường", value=False, key=f"nguok_{km}_{bm}"):
            tts = "Mệt / thiếu ngủ"
    cf = tt_.get(tts)
    mu, mau_ = tt_.MUC[cf["muc"]]
    if hlv:                                            # gợi ý giảm tạ theo thể trạng: chỉ HLV thấy
        st.markdown(f'<div style="display:flex;gap:10px;align-items:flex-start;border:1px solid {mau_}55;background:{mau_}12;'
                    f'border-radius:14px;padding:10px 14px;margin:2px 0 8px"><span style="background:{mau_};color:#fff;font-weight:800;'
                    f'font-size:.66rem;letter-spacing:.08em;border-radius:999px;padding:4px 10px;white-space:nowrap">{mu}</span>'
                    f'<span style="font-size:.86rem;color:#2b2822">{E(cf["loi"])}'
                    + (f' <b>Tạ gợi ý ×{cf["kg"]:.2f}'.replace(".", ",") + (f", −{cf['hiep']} hiệp" if cf["hiep"] else "") + "</b>"
                       if cf["kg"] < 1 else "") + "</span></div>", unsafe_allow_html=True)
    nhe = (cf.get("nhe") or bool(ck and ck["nghi"])) and st.toggle("🔄 Đổi sang buổi phục hồi nhẹ (không tính vào chu kỳ giáo án)", value=True, key=f"nhe_{km}_{bm}")
    if nhe:
        bu = ga.buoi_nhe(P_["trinh_do"], P_.get("han_che"))
    elif cf.get("core_nhe"):
        co_ = {x["id"] for x in bu["bai"]}
        nhe_ = [c for c in tt_.CORE_NHE if c not in co_]
        moi_ = []
        for x in bu["bai"]:
            if x["id"] in tt_.CORE_NANG and nhe_:
                e_ = ga.ex(nhe_.pop(0))
                x = {**x, **{q: e_[q] for q in ("id", "ten", "nhom", "loai", "dung_cu")}, "thay_cho": x["ten"]}
            moi_.append(x)
        bu = {**bu, "bai": moi_}
    tkey = ops.index(tts) if tts in ops else 0
    bm_luu = bu["ma"]
    st.markdown(f'<div class="gs-h"><span class="gs-ma">{"PHỤC HỒI" if bm_luu == "PH" else "BUỔI " + E(str(bm))}</span>'
                f'<span class="gs-t">{E(bu["ten"])}</span><span class="gs-n">Tuần {wk} · {E(ga.PHASES[ga.phase_of(wk)])}</span></div>',
                unsafe_allow_html=True)
    st.caption("Bấm vào **tên bài** để đổi bài: đầu danh sách là bài **cùng biến thể, cùng độ khó** (＝), sau đó **dễ dần** (↓). "
               "Ghi kg và số lần thực tế từng hiệp; để trống hiệp không tập.")
    if hlv:
        st.markdown(_cue.cau_chung(), unsafe_allow_html=True)
    nhan = ga.nhan_ss(bu["bai"])
    ids = {it["id"] for it in bu["bai"]}
    lau_cur = None
    bai = []
    for j, it0 in enumerate(bu["bai"]):
        lim_ = sorted(set(P_.get("han_che") or []) | set(CT))
        # v4.4: cùng biến thể + cùng độ khó trước, rồi xuống dần bài dễ hơn (HLV thấy thêm bài khó hơn ở cuối)
        alt = [it0["id"]] + ga.ung_vien_khach(it0["id"], ids, P_["trinh_do"], lim_, kho_hon=hlv)
        t_ = ga.tang(it0["id"])
        if t_ and t_ != lau_cur and it0.get("loai") not in ("S", "T"):
            st.markdown(f'<div class="gx-lau">{"⬇️" if t_ == 1 else "⬆️"} LẦU {t_}</div>', unsafe_allow_html=True)
            lau_cur = t_
        if it0.get("loai") in ("S", "T") and lau_cur != "ket":
            st.markdown('<div class="gx-lau">🔥 KẾT BUỔI</div>', unsafe_allow_html=True)
            lau_cur = "ket"
        with st.container(key=f"gx_{km}_{bm_luu}_{j}"):
            head = st.empty()
            eid = st.selectbox("Bài tập", alt, key=f"sw_{km}_{bm_luu}_{j}", label_visibility="collapsed",
                               format_func=lambda x, o=it0["id"]: _ten(x) if x == o else _nhan_doi(x, o))
            e = ga.ex(eid)
            it = it0 if eid == it0["id"] else {**it0, **{x: e[x] for x in ("id", "ten", "nhom", "loai", "dung_cu")},
                                                "thay_cho": it0.get("thay_cho") or it0["ten"]}
            r = ga.rx(it, P_["muc_tieu"], wk, P_["trinh_do"])
            dg, mau = ga.dang(it.get("loai") or eid)
            so = nhan[j] or str(j + 1)
            head.markdown(f'<div class="gx-h"><span class="gx-n">{E(so)}</span><span class="gx-b" style="background:{mau}">{E(dg)}</span>'
                          + (f'<span class="gx-tang">LẦU {ga.tang(eid)}</span>' if ga.tang(eid) else "")
                          + f'<span class="gx-eq">{E(str(e.get("dung_cu") or ""))}</span>'
                          + (f'<span class="gx-sw">↺ thay cho {E(it["thay_cho"])}</span>' if it.get("thay_cho") else "")
                          + "".join(f'<span class="gx-b" style="background:#C0392B">⚠️ hại {E(v)}</span>' for v in CT
                                    if eid in ga.HAN_CHE.get(v, set())) + "</div>", unsafe_allow_html=True)
            ke = nhan[j + 1] if j + 1 < len(nhan) else ""
            if nhan[j] and ke[:1] == nhan[j][:1]:
                nghi, phu_n = f"→ {ke}", "chuyển ngay, không nghỉ"
            else:
                nghi, phu_n = r["nghi"], ("sau cả cặp superset" if nhan[j] else "giữa các hiệp")
            rir = r["rir"] if r["rir"] and r["rir"] != r["rpe"] else ""
            rpe_ = tt_.rpe(r["rpe"], tts)
            if rpe_ != r["rpe"] and hlv:
                rir = f"giảm theo thể trạng (gốc {r['rpe']})"
            st.markdown('<div class="gx-chips">' + _chip("Mục tiêu", r["lieu"], "hiệp × lần")
                        + _chip("Cường độ", rpe_ or ("—" if not rir else "Kỹ thuật"), rir)
                        + _chip("Nghỉ", nghi, phu_n, _dhn.giay(nghi)) + "</div>", unsafe_allow_html=True)
            if (cue_ := _cue.bai(eid, it.get("ten"), en=hlv, lieu=r["lieu"], nghi=nghi)):
                st.markdown(cue_, unsafe_allow_html=True)
            giay = "giây" in r["lieu"]
            try:
                n_set = int(r["lieu"].split("×")[0].split("–")[-1])
            except ValueError:
                n_set = 3
            n_goi_y = tt_.so_hiep(n_set, tts, it.get("loai", ""))      # gợi ý theo thể trạng; vẫn hiện đủ dòng theo giáo án
            met = r["lieu"].rstrip().endswith(" m")
            last = bt.last_for(ma, eid, hist)
            from core import tang_tien as ttn               # v3.9: tăng tiến theo biến số + lịch sử các buổi trước
            ls_ = ttn.lich_su(hist, eid, it.get("ten", ""))
            pt_ = ttn.phan_tich(it, r["lieu"], ls_, ngay)
            st.markdown(f'<div class="gx-tip">{pt_["icon"]} '
                        + E(pt_["ngan"]).replace("**", "") + "</div>", unsafe_allow_html=True)
            if ls_:
                st.markdown('<div style="font-size:.78rem;color:#8b8577;margin:-2px 0 6px 4px">📜 Các buổi trước: '
                            + " · ".join(E(ttn.mo_ta(y, giay_="giây" in r["lieu"])) for y in ls_[:3]) + "</div>",
                            unsafe_allow_html=True)
            from views import tang_tien_ui as _ttu
            for c_ in pt_["chu_y"][:2]:
                st.markdown(f'<div class="gx-tip" style="border-color:#E6C46A;background:#FFF8E6">⚠️ {E(c_ if hlv else _ttu._cho_khach(c_))}</div>',
                            unsafe_allow_html=True)
            tk = None if giay else tt_.kg_goi_y(pt_["kg"] if pt_["kg"] is not None else bt.target_kg(it, r["lieu"], last), tts,
                                                it.get("loai", ""), bt._step(it))
            # v4.7: mục tiêu phá kỷ lục (từ hiệp tốt nhất buổi trước) + điền 1 chạm + số buổi trước cạnh từng hiệp
            hs_cu = [h_ for h_ in (last or {}).get("hiep", []) if tv.num(h_.get("lan"))]
            if hs_cu and not giay and not met:
                tot_ = max(hs_cu, key=lambda h_: (tv.num(h_.get("kg"), 0) or 0, tv.num(h_.get("lan"), 0) or 0))
                kg0, ln0 = tv.num(tot_.get("kg"), 0) or 0, int(tv.num(tot_.get("lan"), 0) or 0)
            k_kg = [f"kg_{km}_{bm_luu}_{j}_{eid}_{si}_{tkey}" for si in range(max(n_set, 1))]
            k_ln = [f"ln_{km}_{bm_luu}_{j}_{eid}_{si}" for si in range(max(n_set, 1))]
            ln_mt = int(tv.num(hs_cu[0].get("lan"), 0) or 0) if hs_cu else (ga.rep_top(r["lieu"]) or 0)
            try:
                ln_mt = ln_mt or int(re.findall(r"\d+", r["lieu"].split("×")[-1])[0])
            except (IndexError, ValueError):
                pass
            # v4.8: mục tiêu hôm nay khớp nút ⚡ — giữ tạ thì +1 lần so với hiệp tốt nhất, tăng tạ thì về đáy khoảng lần
            if hs_cu and not giay and not met:
                top_ = ga.rep_top(r["lieu"])
                try:
                    day_ = int(re.findall(r"\d+", r["lieu"].split("×")[-1])[0])
                except (IndexError, ValueError):
                    day_ = ln0
                if tk is not None and kg0 and tk > kg0 + 1e-6:
                    ln_mt = day_ or ln0
                elif ln0:
                    ln_mt = min(ln0 + 1, top_) if top_ else ln0 + 1
                if pt_["muc"] == "giam" and pt_["lan"]:   # v5.11: nghỉ lâu → về đáy khoảng lần, không +1
                    ln_mt = pt_["lan"][0]
                kg_mt = tk if tk is not None else kg0
                if kg0 > 0 and kg_mt and ln_mt:
                    st.markdown(f'<div class="gx-pr">🎯 Mục tiêu hôm nay: <b>{kg_mt:g} kg × {ln_mt}</b> '
                                f'<span style="opacity:.7">· buổi trước tốt nhất {kg0:g} × {ln0}</span></div>'
                                .replace(".", ","), unsafe_allow_html=True)

            def _dien(kk=k_kg, kl=k_ln, kg_=tk, ln_=ln_mt, n_=n_goi_y):
                for i_ in range(min(n_, len(kl))):
                    if kg_ is not None and not giay:
                        S[kk[i_]] = float(kg_)
                    if ln_:
                        S[kl[i_]] = int(ln_)
            box = st.container(key=f"sets_{km}_{bm_luu}_{j}")
            box.button("⚡ Điền sẵn theo mục tiêu", key=f"dien_{km}_{bm_luu}_{j}_{eid}", on_click=_dien,
                       help="1 chạm điền kg × lần cho các hiệp — tập xong hiệp nào chỉ cần sửa nếu khác")
            box.markdown(f'<div class="gx-th"><span>Hiệp</span><span>{"" if giay else "kg"}</span>'
                         f'<span>{"giây" if giay else "mét" if met else "lần"}</span><span>buổi trước</span></div>', unsafe_allow_html=True)
            hs = []
            for si in range(max(n_set, 1)):
                c1, c2, c3, c4 = box.columns([0.5, 1, 1, 0.8], vertical_alignment="center")
                cu_ = (last or {}).get("hiep", [])
                cu_ = cu_[si] if si < len(cu_) else None
                c4.markdown('<div class="gx-tr">' + (f"{tv.num(cu_.get('kg'), 0) or 0:g}×{int(tv.num(cu_.get('lan'), 0) or 0)}"
                                                     if cu_ and tv.num(cu_.get("lan")) else "—") + "</div>", unsafe_allow_html=True)
                tuy = si >= n_goi_y
                c1.markdown(f"<div style='text-align:center;color:{'#C9BFA9' if tuy else '#8b8577'};font-weight:700' "
                            f"title='{'Tuỳ chọn hôm nay — có thể bỏ theo thể trạng' if tuy else ''}'>{si + 1}{'*' if tuy else ''}</div>",
                            unsafe_allow_html=True)
                kg = None if giay else c2.number_input("kg", 0.0, 400.0, value=None if (tk is None or k_kg[si] in S) else float(tk), step=0.5, format="%.1f",
                                                       key=f"kg_{km}_{bm_luu}_{j}_{eid}_{si}_{tkey}", placeholder="kg",
                                                       label_visibility="collapsed")
                lan = c3.number_input("lần", 0, 600, value=None, step=1, key=f"ln_{km}_{bm_luu}_{j}_{eid}_{si}",
                                      placeholder="giây" if giay else "mét" if met else "lần", label_visibility="collapsed")
                if lan:
                    hs.append({"kg": kg or 0, "lan": lan})
            if n_goi_y < n_set:
                st.caption(f"\\* Hiệp {n_goi_y + 1}{f'–{n_set}' if n_set > n_goi_y + 1 else ''} tuỳ chọn hôm nay"
                           + (" (giảm theo thể trạng)" if hlv else " — mệt thì có thể bỏ"))
            gc = st.text_input("Ghi chú bài", key=f"gcb_{km}_{bm_luu}_{j}", placeholder="Ghi chú bài (VD đau nhẹ gối, đổi tay cầm…)",
                               label_visibility="collapsed")
            bai.append({"id": eid, "ten": it["ten"], "hiep": hs, "ghi_chu": gc, "giay": giay,
                        **({"thay_cho": it["thay_cho"]} if it.get("thay_cho") else {}), **({"ss": nhan[j]} if nhan[j] else {})})
    with st.container(key=f"kb_{km}_{bm}"):
        st.markdown("**🏁 Kết buổi**")
        from core import cardio as cdm
        ct = cdm.cai_dat(ma)["tap"]
        lo, hi = cdm.KHOANG["tap"]
        ts = f"{cdm.MAY.get(ct['may'], '')}" + (f" · dốc {float(ct['doc']):g}% · {float(ct['toc_do']):g} km/h" if ct["may"] in cdm.CO_DOC else "")
        st.markdown(f"🏃 **Cardio sau tập: {lo}–{hi} phút** — target {int(ct['phut'])} phút · {ts}")
        cd_phut = st.number_input("Cardio sau tập đã làm (phút) — để 0 nếu chưa làm", 0, 180, value=0, step=5,
                                  key=f"cd_{km}_{bm}", help="Lưu buổi sẽ ghi luôn vào mục 🏃 Cardio (tính vào target tuần)")
        cardio = f"{cd_phut} phút sau tập · {ts}" if cd_phut else "Chưa làm cardio sau tập"
        a, b = st.columns(2)
        cam = a.select_slider("Khách cảm thấy" if hlv else "Bạn cảm thấy", bt.CAM_NHAN, value="Bình thường", key=f"cn_{km}_{bm}")
        rpe = b.slider("Độ nặng cả buổi (RPE 1–10)", 1, 10, 7, key=f"rpe_{km}_{bm}")
        ghi_pt, loi, gkh, tru = "", "", "", False
        if hlv:
            ghi_pt = st.text_input("Ghi chú nội bộ (khách KHÔNG thấy)", key=f"gpt_{km}_{bm}")
            loi = st.text_area("Lời nhắn gửi khách (khách thấy trong lịch sử buổi)", height=70, key=f"loi_{km}_{bm}",
                               placeholder="VD Hôm nay squat chắc hơn hẳn! Tối nay nhớ ăn đủ đạm, ngủ trước 23h.")
            tru = st.checkbox("Tính 1 buổi trong gói (đánh dấu Đã tập trên lịch)", value=True, key=f"tru_{km}_{bm}")
        else:
            gkh = st.text_area("Gửi HLV (không bắt buộc)", height=70, key=f"gkh_{km}_{bm}",
                               placeholder="VD Hôm nay gối hơi đau ở bài lunge, squat thấy nhẹ hơn tuần trước")
        done = st.button("✅ Kết thúc buổi & lưu" + (" (lưu luôn giáo án mới)" if chua_luu else ""), type="primary",
                         use_container_width=True, key=f"done_{km}_{bm}")
    if done:
        if not any(x["hiep"] for x in bai):
            st.error("Chưa ghi hiệp nào — nhập ít nhất số lần của 1 bài.")
            return
        if chua_luu and not luu(P_):
            st.error("Chưa lưu được giáo án — kiểm tra kết nối rồi bấm lại.")
            return
        s_ = {"ngay": ngay, "ga_id": ga.KHOA.format(ma), "buoi": f"Buổi {bm_luu} · {bu['ten']}", "buoi_ma": bm_luu, "tuan": wk,
              "tinh_trang": tts if hlv else tts_chon, **({"tu_dieu_chinh": tts} if tts != tts_chon else {}), "san_sang": S.get(f"ssd_{km}", ""), "bai": bai, "cardio": cardio, "cam_nhan": cam,
              "rpe": rpe, "ghi_chu_hlv": ghi_pt, "loi_nhan": loi, "thoi_luong": 60, "nguoi_ghi": vai,
              **({"ghi_chu": gkh.strip()} if gkh.strip() else {})}
        prs = _wow.ky_luc_moi(bai, hist)
        lid = bt.save(ma, s_, nguoi)
        try:                                                          # v4.7: thẻ khoe buổi tập
            from core import dong_luc as _dl
            chuoi_ = _dl.tong_hop(k, ngay, store.quyen(k))["chuoi"] if not hlv else 0
            tan_ = bt.tonnage(bai)
            S[f"_share_{km}"] = {"png": _wow.the_buoi_png(k.get("ho_ten", ""), f"Buổi {bm_luu} · {bu['ten']}", ngay, bai, prs, chuoi_, len(hist) + 1),
                                 "tan": (f"{tan_ / 1000:.1f} tấn" if tan_ >= 1000 else f"{tan_:,.0f} kg").replace(",", "X").replace(".", ",").replace("X", "."),
                                 "hiep": sum(len(b_["hiep"]) for b_ in bai), "pr": len(prs), "chuoi": chuoi_, "ngay": str(ngay)[:10]}
        except Exception:  # noqa: BLE001
            pass
        from core import mail as _mail
        _mail.sau_buoi(k, lid, vai)                                   # v4.2: email báo cáo buổi cho HLV (gửi nền)
        if prs:
            S[f"_pr_{km}"] = (prs, ngay)
        if cd_phut:
            r_cd = {"ngay": str(ngay)[:10], "may": ct["may"], "phut": float(cd_phut), "doc": ct["doc"] if ct["may"] in cdm.CO_DOC else None,
                    "toc_do": ct["toc_do"] if ct["may"] in cdm.CO_DOC else None, "ghi_chu": f"Sau buổi {bm_luu}"}
            cdm.ghi(ma, r_cd, nguoi, vai)
        if tru:
            hom = [x for x in store.buoi([k], ngay, ngay, H) if x["trang_thai"] == "hen"]
            if hom:
                store.ghi_hen(ma, ngay, hom[0]["gio"], "xong", nguoi, hom[0].get("dia_diem", ""), goc=hom[0]["id"])
            elif not [x for x in store.buoi([k], ngay, ngay, H) if x["trang_thai"] == "xong"]:
                store.ghi_hen(ma, ngay, "—", "xong", nguoi, k.get("dia_diem", ""), "ghi từ giáo án")
        for kk in [x for x in S if str(x).startswith((f"kg_{km}_", f"ln_{km}_", f"gcb_{km}_", f"loi_{km}_", f"sw_{km}_", f"bm_{km}",
                                                      f"tt_{km}_", f"nhe_{km}_", f"gpt_{km}_", f"gkh_{km}_"))]:
            S.pop(kk, None)
        con = max(tong - da - (1 if tru else 0), 0) if tong else None
        S["_ga_flash" if hlv else f"_ga_flash_{km}"] = (f"Đã lưu buổi {bm_luu}" + (f" — gói còn {con} buổi" if con is not None else "")
                                                        if hlv else f"💪 Đã lưu buổi {bm_luu} — HLV sẽ xem và nhận xét. +30 điểm 🔥")
        st.rerun()


def _ngay_tuan(d: date) -> date:
    return d - timedelta(days=d.weekday())
