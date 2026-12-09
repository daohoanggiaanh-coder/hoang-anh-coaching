# Hoàng Anh Coaching v5.1 (2026-12-09) — giao diện phẳng Monolith (#111111 / #3D331E / #F5F2EB / #C8A458), gọn trên điện thoại & chế độ tối
from __future__ import annotations

import html

import streamlit as st

from core import config

E = html.escape
VANG, VANG_D, DEN, KEM, XAM, VIEN = "#C8A458", "#8A6A22", "#111111", "#F5F2EB", "#8b8577", "#3D331E"
PAL = ["#C8A458", "#8A6A22", "#2E7D4F", "#B4442F", "#4B6A88", "#8E6BB0"]
MACRO_MAU = {"p": "#B4442F", "c": "#C8A458", "f": "#4B6A88"}

CSS = """
<style>
html,body,.stMarkdown,.stButton button,input,textarea,select{font-family:'BeVietnamPro',system-ui,sans-serif}
h1,h2,h3,h4{letter-spacing:-.01em}
.block-container{padding-top:1.25rem;max-width:1100px;padding-bottom:6.5rem!important}
[data-testid=stSidebarLogo]{height:2.8rem!important;max-height:2.8rem!important;width:auto!important;max-width:15rem!important;border:none!important;box-shadow:none!important;background:none!important} [data-testid=stSidebarHeader] a,[data-testid=stLogoLink]{border:none!important;background:none!important;box-shadow:none!important;padding:0!important}
[data-testid="stSidebar"]{background:#111111;border-right:1px solid #3D331E}
[data-testid="stSidebar"] *{color:#F5F2EB}
[data-testid="stSidebar"] button{background:#1D1A15!important;border:1px solid #3D331E!important;box-shadow:none!important}
[data-testid="stSidebar"] button:hover{border-color:#C8A458!important}
[data-testid="stSidebar"] button p{color:#C8A458!important;font-weight:700}
[data-testid="stSidebarNav"] a[aria-current="page"]{background:#2A2213!important;border-radius:9px}
/* v5.1: nút chính (primary & primaryFormSubmit) chữ đen trên vàng lì #C8A458 — tương phản rõ, phẳng tuyệt đối */
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"],
.stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"],.stFormSubmitButton button[kind="primaryFormSubmit"],
.stDownloadButton button[kind="primary"],.stLinkButton a[kind="primary"]{
  background:#C8A458!important;border:1px solid #C8A458!important;color:#111111!important;box-shadow:none!important}
[data-testid="stBaseButton-primary"] *,[data-testid="stBaseButton-primaryFormSubmit"] *,
.stButton button[kind="primary"] *,.stFormSubmitButton button[kind="primary"] *,.stFormSubmitButton button[kind="primaryFormSubmit"] *,
.stDownloadButton button[kind="primary"] *,.stLinkButton a[kind="primary"] *{color:#111111!important;font-weight:800!important}
[data-testid="stBaseButton-primary"]:hover,[data-testid="stBaseButton-primaryFormSubmit"]:hover,
.stButton button[kind="primary"]:hover,.stFormSubmitButton button[kind="primary"]:hover,.stFormSubmitButton button[kind="primaryFormSubmit"]:hover{
  background:#D6B46A!important;border-color:#D6B46A!important}
/* v5.1: hero phẳng theo bộ nhận diện Monolith (#111111 + viền #3D331E + chữ #F5F2EB + nhấn #C8A458) */
.hac-hero{box-sizing:border-box;max-width:100%;overflow-wrap:break-word;background:#111111;border-radius:18px;padding:20px 24px;color:#F5F2EB;
  margin-bottom:14px;border:1px solid #3D331E;border-top:2px solid #C8A458}
.hac-hero small{color:#C8A458;letter-spacing:.18em;font-weight:800;font-size:.66rem}
.hac-hero .t{font-size:1.6rem;font-weight:800;color:#F5F2EB;line-height:1.22;margin:4px 0 2px}
.hac-hero .s{color:#C7C0B2;font-size:.88rem}
.hac-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:4px 0 14px;align-items:stretch}
@media(max-width:700px){.hac-tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.hac-hero{padding:16px 16px}.hac-hero .t{font-size:1.3rem}}
.hac-tile{background:#FFFFFF;border:1px solid #E5DCCA;border-radius:14px;padding:12px 14px;
  display:flex;flex-direction:column;justify-content:center;align-items:center;height:100%;text-align:center}
.hac-tile b{display:block;font-size:1.45rem;color:#111111;line-height:1.15}
.hac-tile small{color:#777063;font-size:.74rem;letter-spacing:.03em;margin-top:2px;line-height:1.25}
.hac-tile i{font-style:normal;font-size:.72rem;color:#2E7D4F;font-weight:700;margin-top:3px;line-height:1.25}
.hac-sec{font-weight:800;color:#8A6A22;letter-spacing:.12em;font-size:.76rem;margin:18px 0 8px;text-transform:uppercase;text-align:center}
/* v2.8: căn giữa thống nhất — tiêu đề, ô số, chỉ số, hàng tab; tên + đoạn văn dài giữ bên trái */
[data-testid="stMetric"]{text-align:center}[data-testid="stMetric"] > div{justify-content:center;width:100%}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"]{justify-content:center;display:flex}
.stMainBlockContainer [data-testid="stMarkdownContainer"] :is(h1,h2,h3,h4,h5){text-align:center}
.stTabs [role="tablist"]{justify-content:center}
.stMainBlockContainer [data-testid="stElementContainer"]:has(> [data-testid="stButtonGroup"]){align-self:center;width:auto!important;max-width:100%}
[data-testid="stButtonGroup"]{display:flex;flex-direction:column;align-items:center;max-width:100%}
[data-testid="stButtonGroup"] [data-testid="stWidgetLabel"]{justify-content:center;width:100%}
[data-testid="stButtonGroup"] [role="radiogroup"],[data-testid="stButtonGroup"] > div:last-child{flex-wrap:wrap!important;justify-content:center!important;max-width:100%!important}
.hac-d{text-align:center}
.tk-o{justify-content:center;text-align:center;flex-direction:column;align-items:center}
.gd-c,.gd-vol div,.an-con div{text-align:center}
.hac-card{background:#FFFFFF;border:1px solid #E5DCCA;border-radius:14px;padding:14px 16px;margin:8px 0}
.hac-card h4{margin:0 0 4px;font-size:1.02rem}
.hac-ex{background:#FFFFFF;border:1px solid #E5DCCA;border-left:4px solid #C8A458;border-radius:14px;padding:10px 14px;margin:8px 0}
.hac-ex .n{font-weight:800;font-size:1.02rem}
.hac-ex .m{color:#6C6860;font-size:.82rem;margin-top:2px}
.hac-chip{display:inline-block;font-size:.66rem;font-weight:800;letter-spacing:.06em;border-radius:999px;padding:3px 9px;
  color:#F5F2EB;background:#111111;margin-right:4px}
.hac-chip.g{background:#C8A458;color:#111111}.hac-chip.x{background:#2E7D4F}.hac-chip.r{background:#B4442F}.hac-chip.m{background:#8b8577}
.hac-meal{background:#FFFFFF;border:1px solid #E5DCCA;border-radius:14px;padding:12px 16px;margin:10px 0}
.hac-meal .h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
.hac-meal .h b{font-size:1.02rem}.hac-meal .h span{color:#8b8577;font-size:.8rem}
.hac-meal table{width:100%;border-collapse:collapse;margin-top:6px;font-size:.88rem;border:none}
.hac-meal tr{border:none}
.hac-meal td{padding:5px 2px;border:none;border-top:1px solid #F0E9D8}
.hac-meal td.g{text-align:right;font-weight:800;white-space:nowrap}
.hac-meal td.u{color:#8b8577;font-size:.78rem;text-align:right;white-space:nowrap;padding-left:8px}
.hac-bar{display:flex;height:9px;border-radius:9px;overflow:hidden;margin:8px 0 2px;background:#F3ECDC}
.hac-bar i{display:block;height:100%}
.hac-note{background:#F6F2E8;border:1px solid #E5DCCA;border-left:3px solid #C8A458;border-radius:12px;padding:10px 14px;color:#4a463f;font-size:.84rem;margin:8px 0}
.hac-note.gold{background:#FBF6E8;border-color:#C8A458;color:#4A3A15}
.hac-b{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#FFFFFF;border:1px solid #E5DCCA;border-left:4px solid #C8A458;
  border-radius:14px;padding:10px 14px;margin:6px 0 2px}
.hac-b .t{font-weight:900;font-size:1.05rem;min-width:62px}.hac-b .n{font-weight:800}.hac-b .m{color:#777063;font-size:.8rem}
.hac-d{margin:14px 0 4px;font-weight:900;color:#8A6A22;letter-spacing:.1em;font-size:.78rem}
.hac-foot{color:#9a9385;font-size:.72rem;text-align:center;margin:36px 0 8px}
div[data-testid="stMetricValue"]{font-weight:800;letter-spacing:-.01em}
.hac-hero .t{letter-spacing:-.015em}
.hac-hero{text-align:center}.hac-hero>div[style*="flex"]{justify-content:center;text-align:left}
/* ---------- v5.1: tab & nút bấm phẳng (không bóng 3D) ---------- */
.stTabs [role="tablist"]{gap:6px!important;flex-wrap:wrap!important;border-bottom:none!important;box-shadow:none!important;padding:2px 0 8px;overflow:visible!important}
.stTabs [data-testid="stTab"]{background:#F3EFE6!important;border:1px solid #DFD5BF!important;border-radius:11px!important;
  padding:8px 13px!important;height:auto!important;margin:0!important;box-shadow:none!important;transition:border-color .12s,background .12s}
.stTabs [data-testid="stTab"]::after,.stTabs [data-testid="stTab"]::before{display:none!important}
.stTabs [data-testid="stTab"] p{font-weight:700!important;font-size:.88rem!important;color:#111111!important}
.stTabs [data-testid="stTab"]:hover{border-color:#C8A458!important;background:#FAF6EB!important}
.stTabs [data-testid="stTab"][aria-selected="true"]{background:#111111!important;border-color:#111111!important;box-shadow:none!important}
.stTabs [data-testid="stTab"][aria-selected="true"] p{color:#C8A458!important}
@media(max-width:640px){
  .stTabs [role="tablist"]{gap:4px!important}
  .stTabs [data-testid="stTab"]{padding:7px 7px!important}
  .stTabs [data-testid="stTab"] p{font-size:.75rem!important;letter-spacing:-.01em}
  [data-testid="stButtonGroup"] button{padding:4px 8px!important;min-height:2rem!important;font-size:.78rem!important}
  [data-testid="stButtonGroup"] button p{font-size:.78rem!important}
}
/* v2.3 + v5.1: menu trang phẳng, gọn chiều cao thanh bên để thấy đủ 6 nhóm + tài khoản */
[data-testid="stTopNavLink"]{border:1px solid #DFD5BF!important;background:#F3EFE6!important;border-radius:11px!important;
  padding:6px 12px!important;margin:0 3px!important;box-shadow:none!important}
[data-testid="stTopNavLink"]:hover{border-color:#C8A458!important;background:#FAF6EB!important}
[data-testid="stTopNavLink"][aria-current="page"]{background:#111111!important;border-color:#111111!important}
[data-testid="stTopNavLink"][aria-current="page"] *{color:#C8A458!important}
[data-testid="stTopNavLink"] span{font-weight:700!important}
[data-testid="stSidebarNavLink"]{border:1px solid #2A2418!important;background:#171512!important;border-radius:9px!important;
  margin:1px 0!important;padding:3px 9px!important;min-height:1.92rem!important}
/* v3.7 + v5.1: tiêu đề 6 nhóm menu — chữ vàng lì, gọn khoảng cách */
[data-testid="stNavSectionHeader"]{color:#C8A458!important;font-weight:800!important;letter-spacing:.06em;font-size:.73rem!important;
  margin:9px 0 3px!important;padding:2px 2px 3px!important;border-bottom:1px solid #3D331E}
[data-testid="stNavSectionHeader"] *{color:#C8A458!important;font-weight:800!important}
[data-testid="stSidebarNavLink"]:hover{border-color:#C8A458!important;background:#221E16!important}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:#2A2213!important;border:1.5px solid #C8A458!important}
[data-testid="stSidebarNavLink"][aria-current="page"] *{color:#C8A458!important;font-weight:800!important}
[data-testid="stSidebarNavLink"] span{font-weight:600;font-size:.86rem}
html[data-hac-theme=dark] [data-testid="stTopNavLink"]{background:#1A1814!important;border-color:#3D331E!important}
html[data-hac-theme=dark] [data-testid="stTopNavLink"][aria-current="page"]{background:#C8A458!important;border-color:#C8A458!important}
html[data-hac-theme=dark] [data-testid="stTopNavLink"][aria-current="page"] *{color:#111111!important}
/* nút đi tới trang (trang chủ khách) — chỉ hiện trên điện thoại (máy tính đã có menu bên trái), 2 nút / hàng */
@media (min-width:768px){.st-key-hac_di_toi{display:none!important}}
.st-key-hac_di_toi [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:8px!important}
.st-key-hac_di_toi [data-testid="stColumn"]{min-width:0!important;width:50%!important;flex:1 1 50%!important}
.st-key-hac_di_toi [data-testid="stPageLink"] a{border:1px solid #DFD5BF;background:#FFFFFF;border-radius:12px;padding:12px 10px;
  justify-content:center;box-shadow:none}
.st-key-hac_di_toi [data-testid="stPageLink"] a:hover{border-color:#C8A458;background:#FAF6EB}
.st-key-hac_di_toi [data-testid="stPageLink"] p{font-weight:800}
html[data-hac-theme=dark] .st-key-hac_di_toi [data-testid="stPageLink"] a{background:#1A1814;border-color:#3D331E}
[data-testid="stExpander"] details{border:1px solid #DFD5BF!important;border-radius:12px!important;background:#FFFFFF}
[data-testid="stExpander"] summary{font-weight:700}
[data-testid="stExpander"] summary:hover{background:#FAF6EB}
html[data-hac-theme=dark] .stTabs [data-testid="stTab"]{background:#1A1814!important;border-color:#3D331E!important}
html[data-hac-theme=dark] .stTabs [data-testid="stTab"] p{color:#F5F2EB!important}
html[data-hac-theme=dark] .stTabs [data-testid="stTab"][aria-selected="true"]{background:#C8A458!important;border-color:#C8A458!important}
html[data-hac-theme=dark] .stTabs [data-testid="stTab"][aria-selected="true"] p{color:#111111!important}
html[data-hac-theme=dark] [data-testid="stExpander"] details{background:#1A1814;border-color:#3D331E!important}
html[data-hac-theme=dark] [data-testid="stExpander"] summary:hover{background:#231F18}
/* v5.1: sửa st.segmented_control / st.pills rõ chữ & không co rút trên chế độ tối */
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button{background:#1A1814!important;border:1px solid #3D331E!important;color:#F5F2EB!important}
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button *{color:#F5F2EB!important}
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[aria-checked="true"],
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[aria-pressed="true"],
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[kind="segmented_controlActive"],
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[kind="pillsActive"]{
  background:#C8A458!important;border-color:#C8A458!important;color:#111111!important}
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[aria-checked="true"] *,
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[aria-pressed="true"] *,
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] *,
html[data-hac-theme=dark] [data-testid="stButtonGroup"] button[kind="pillsActive"] *{color:#111111!important;font-weight:800!important}
/* ---------- giao diện tối (html[data-hac-theme=dark] do pwa.py tự đặt theo nền của app) ---------- */
html[data-hac-theme=dark] :is(.hac-tile,.hac-card,.hac-ex,.hac-meal,.hac-b,.dd-bua,.dd-bsc,.dd-wd:not(.t),.cd-d,.dl-m,.dl-b){
  background:#1A1814!important;border-color:#3D331E!important;color:#F5F2EB;box-shadow:none}
html[data-hac-theme=dark] :is(.hac-tile b,.hac-ex .n,.hac-card h4,.dd-it .n,.dd-it .g,.dd-bsc h4,.cd-d .t,.dl-m,.dl-m .t,.dl-b .t,.dd-wd b,.hac-meal .h b,.hac-b .t,.hac-b .n){color:#F5F2EB!important}
html[data-hac-theme=dark] :is(.hac-tile small,.hac-ex .m,.dd-it .n small,.cd-d small,.cd-d .p,.cd-d .t i,.dl-m .s,.dl-b .m,.hac-meal .h span,
  .hac-meal td.u,.hac-b .m,.dd-bsc .e,.dd-wd i,.dd-wd small,.dd-bsc p){color:#A8A091!important}
html[data-hac-theme=dark] :is(.hac-sec,.hac-d,.dd-bsc .l,.dd-it .g small){color:#C8A458!important}
html[data-hac-theme=dark] .hac-note{background:#1A1814!important;border-color:#3D331E!important;border-left-color:#C8A458!important;color:#D8D1C2!important}
html[data-hac-theme=dark] .hac-note.gold{background:#241E12!important;border-color:#C8A458!important;color:#F5F2EB!important}
html[data-hac-theme=dark] :is(.dd-qd,.dd-bsl>div){background:#1A1814!important;border-color:#3D331E!important}
html[data-hac-theme=dark] .hac-nghi{background:#2A2318!important;border-color:#6B5524!important;color:#C8A458!important}
html[data-hac-theme=dark] .gb-tr,html[data-hac-theme=dark] .gx-tr{color:#A8A091!important}
html[data-hac-theme=dark] .dd-qd .h{background:#221E18!important;color:#C8A458!important}html[data-hac-theme=dark] .dd-qd .r{border-color:#2A251D!important}
html[data-hac-theme=dark] :is(.dd-qd .r b,.dd-bsl span){color:#F5F2EB!important}html[data-hac-theme=dark] .dd-qd .r small{color:#A8A091!important}
html[data-hac-theme=dark] :is(.dd-qd .r .g,.dd-bsl b,.dd-bsc .v){color:#C8A458!important}
html[data-hac-theme=dark] .dd-bsc .t{background:#192B1E!important;color:#9FD3A6!important}html[data-hac-theme=dark] .dd-bsc .t.chua_can{background:#26221B!important;color:#A8A091!important}
html[data-hac-theme=dark] .dd-bsc .t.han_che{background:#341B17!important;color:#F0A08F!important}
html[data-hac-theme=dark] .dd-bf{background:#14120F!important;border-color:#2A251D!important;color:#A8A091}
html[data-hac-theme=dark] .dd-bf b{color:#F5F2EB}
html[data-hac-theme=dark] :is(.dd-ic,.cd-d .bar,.hac-bar,.dl-14 div[style*="EEE8DA"]){background:#26221B!important}
html[data-hac-theme=dark] :is(.dd-it,.hac-meal td){border-color:#2A251D!important}
html[data-hac-theme=dark] :is(.cd-d.x,.dl-m.x){background:#132419!important;border-color:#2E7D4F!important}
html[data-hac-theme=dark] .cd-d.m{background:#2A1714!important;border-color:#6B2E22!important}
html[data-hac-theme=dark] .cd-d.h{border-color:#C8A458!important}
html[data-hac-theme=dark] .dl-m.x .s{color:#5CC48A!important}
html[data-hac-theme=dark] .hac-tile i{color:#5CC48A}
html[data-hac-theme=dark] .hac-foot{color:#6f685c}
</style>
"""


def setup():
    st.markdown(CSS, unsafe_allow_html=True)
    can_giua_bang()


_TEN_COT = ("gói","tình trạng gói","tài khoản","khách", "họ tên", "tên", "bài", "món", "nhóm cơ", "mục tiêu", "giai đoạn", "ghi chú", "nội dung", "lý do", "thực phẩm",
            "cơ", "mô tả", "lịch")


def _cot_ten(c) -> bool:
    c = str(c).lower()
    return any(c == x or c.startswith(x + " ") or c.startswith(x) and len(c) <= len(x) + 3 for x in _TEN_COT)


def can_giua_bang():
    """v2.8: mọi st.dataframe căn giữa, trừ cột tên / chữ dài (căn trái) — không phải sửa từng bảng."""
    from streamlit.delta_generator import DeltaGenerator
    goc = DeltaGenerator.dataframe
    if getattr(goc, "_hac_cg", False):
        return

    def df(self, data=None, *a, column_config=None, **kw):
        try:
            cols = list(getattr(data, "columns", []))
            cfg = dict(column_config or {})
            for c in cols:
                al = "left" if _cot_ten(c) else "center"
                v = cfg.get(c)
                if v is None:
                    cfg[c] = st.column_config.Column(alignment=al)
                elif isinstance(v, dict) and not v.get("alignment"):
                    cfg[c] = {**v, "alignment": al}
            column_config = cfg or None
        except Exception:  # noqa: BLE001 — lỗi gì thì vẫn hiện bảng như cũ
            pass
        return goc(self, data, *a, column_config=column_config, **kw)
    df._hac_cg = True
    DeltaGenerator.dataframe = df
    st.dataframe = lambda *a, **kw: df(st._main, *a, **kw)


def hero(kicker: str, title: str, sub: str = "", avatar: str = ""):
    noi = f'<small>{E(kicker)}</small><div class="t">{E(title)}</div>' + (f'<div class="s">{sub}</div>' if sub else "")
    if avatar:
        noi = f'<div style="display:flex;gap:14px;align-items:center">{avatar}<div>{noi}</div></div>'
    st.markdown(f'<div class="hac-hero">{noi}</div>', unsafe_allow_html=True)


def tiles(items: list[tuple[str, str, str]]):
    """[(số, nhãn, dòng phụ)]"""
    st.markdown('<div class="hac-tiles">' + "".join(
        f'<div class="hac-tile"><b>{E(str(a))}</b><small>{E(b)}</small>' + (f"<i>{E(c)}</i>" if c else "") + "</div>"
        for a, b, c in items) + "</div>", unsafe_allow_html=True)


def sec(t: str):
    st.markdown(f'<div class="hac-sec">{E(t)}</div>', unsafe_allow_html=True)


def note(t: str):
    st.markdown(f'<div class="hac-note">{t}</div>', unsafe_allow_html=True)


def macro_bar(p: float, c: float, f: float):
    tong = max(p * 4 + c * 4 + f * 9, 1)
    seg = "".join(f'<i style="width:{v / tong * 100:.1f}%;background:{MACRO_MAU[k]}"></i>'
                  for k, v in (("p", p * 4), ("c", c * 4), ("f", f * 9)))
    st.markdown(f'<div class="hac-bar">{seg}</div>', unsafe_allow_html=True)


def layout(fig, h=320, y_title=""):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.2), yaxis_title=y_title, hovermode="x unified",
                      font=dict(family="BeVietnamPro, system-ui, sans-serif"))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(160,150,130,.25)")
    return fig


def footer():
    st.markdown(f'<div class="hac-foot">{config.BRAND} · {config.VERSION_LABEL}</div>', unsafe_allow_html=True)
