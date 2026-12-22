"""v5.11 (2026-12-22) — cue kỹ thuật ngắn dưới mỗi bài + nút 🇬🇧 English thu gọn (chỉ HLV). Dùng <details> nên không làm chậm trang."""
from __future__ import annotations

import html
import json

import streamlit as st
import streamlit.components.v1 as components

from core import cue

E = html.escape
CSS = """<style>
.hac-cue{border-left:3px solid #C8A458;padding:2px 0 2px 10px;margin:4px 0 6px;font-size:.88rem;line-height:1.5;color:#1C1B19;text-align:left}
.hac-cue .co{color:#7A5B14;font-size:.8rem;font-weight:700}
details.hac-dt{margin:0 6px 6px 0;font-size:.84rem;text-align:left;color:#1C1B19}
details.hac-dt>summary{display:inline-flex;align-items:center;min-height:34px;cursor:pointer;list-style:none;border:1px solid #D9CBA8;border-radius:999px;
  padding:3px 12px;font-size:.76rem;font-weight:700;color:#7A5B14;background:transparent}
details.hac-dt>summary::-webkit-details-marker{display:none}
details.hac-dt>summary:after{content:"▾";margin-left:6px}details.hac-dt[open]>summary:after{content:"▴"}
.hac-dts{display:flex;flex-wrap:wrap;align-items:flex-start}.hac-dts details[open]{flex-basis:100%}
.hac-en{margin:6px 0 2px;border:1px solid #E5DCCA;border-radius:12px;padding:4px 12px}
.hac-en .d{display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid rgba(17,17,17,.07)}
.hac-en .d:last-child{border-bottom:0}.hac-en b{display:block;font-size:.95rem;line-height:1.35}.hac-en small{color:#6B665C;font-size:.78rem}
.hac-en .nh{font-weight:800;color:#7A5B14;font-size:.78rem;padding:8px 0 2px}
[data-noi]{cursor:pointer;flex:0 0 36px;height:36px;border-radius:50%;border:1px solid #D9CBA8;display:grid;place-items:center;font-size:.95rem}
[data-noi].dang{background:#C8A458}
.hac-loi{margin:6px 0 2px;color:#4A4740;line-height:1.6}
.hac-bt{font-weight:800;margin:10px 0 0}
html[data-hac-theme=dark] :is(.hac-cue,details.hac-dt){color:#F3ECDC}
html[data-hac-theme=dark] :is(.hac-cue .co,details.hac-dt>summary,.hac-en .nh){color:#E2BE62}
html[data-hac-theme=dark] :is(details.hac-dt>summary,[data-noi]){border-color:#4A4234}
html[data-hac-theme=dark] .hac-en{border-color:#332E25}html[data-hac-theme=dark] .hac-en .d{border-bottom-color:#2E281F}
html[data-hac-theme=dark] :is(.hac-en small,.hac-loi){color:#A8A091}
</style>"""

_JS = r"""(function(){document.addEventListener('click',function(e){var el=e.target&&e.target.closest&&e.target.closest('[data-noi]');if(!el)return;
try{var S=window.speechSynthesis;S.cancel();var u=new SpeechSynthesisUtterance(el.getAttribute('data-noi'));u.lang='en-US';u.rate=.85;
var v=S.getVoices().filter(function(x){return /^en[-_]US/i.test(x.lang);})[0];if(v)u.voice=v;
el.classList.add('dang');u.onend=u.onerror=function(){el.classList.remove('dang');};S.speak(u);}catch(x){}},true);})();"""


def cai(en: bool = False) -> None:
    """Kiểu chữ + (HLV) loa đọc câu tiếng Anh bằng giọng có sẵn của máy."""
    st.markdown(CSS, unsafe_allow_html=True)
    if en:
        components.html("<script>(function(){try{var P=window.parent.document;if(P.getElementById('hac-noi-js'))return;"
                        "var s=P.createElement('script');s.id='hac-noi-js';s.textContent=" + json.dumps(_JS) + ";P.head.appendChild(s);}catch(e){}})();</script>",
                        height=0)


def _dong(en: str, vi: str) -> str:
    return f'<div class="d"><span data-noi="{E(en)}" title="Nghe phát âm">🔊</span><span><b>{E(en)}</b><small>{E(vi)}</small></span></div>'


def _en(c: dict, lieu: str = "", nghi: str = "") -> str:
    ln = cue.lieu_en(lieu, nghi)
    return ('<div class="hac-en">' + (_dong(*ln) if ln else "") + "".join(_dong(a, v) for v, a in c["cue"])
            + (_dong(f"You should feel {c['co_en']}." if "going up" in c["co_en"] else f"You should feel this in {c['co_en']}.",
                     f"Bạn sẽ cảm nhận ở: {c['co_vi']}") if c["co_en"] else "") + "</div>")


def dong_cue(c: dict) -> str:
    return (f'<div class="hac-cue">{" · ".join(E(v) for v, _ in c["cue"])}'
            + (f'<br><span class="co">💪 Cảm nhận: {E(c["co_vi"])}</span>' if c["co_vi"] else "") + "</div>")


def bai(eid: str | None, ten: str | None, en: bool = False, lieu: str = "", nghi: str = "", loi: bool = True) -> str:
    """HTML dưới 1 bài: cue luôn hiện, lỗi hay sai + tiếng Anh thu gọn."""
    c = cue.tim(eid, ten)
    if not c:
        return ""
    d = ""
    if loi and c["loi"]:
        d += ('<details class="hac-dt"><summary>⚠️ Lỗi hay sai</summary><div class="hac-loi">'
              + "<br>".join(f"• {E(x)}" for x in c["loi"]) + "</div></details>")
    if en:
        d += f'<details class="hac-dt"><summary>🇬🇧 English</summary>{_en(c, lieu, nghi)}</details>'
    return dong_cue(c) + (f'<div class="hac-dts">{d}</div>' if d else "")


def cau_chung() -> str:
    return ('<details class="hac-dt"><summary>🇬🇧 Câu tiếng Anh thường dùng khi dạy</summary><div class="hac-en">'
            + "".join(f'<div class="nh">{E(n)}</div>' + "".join(_dong(a, v) for a, v in ds) for n, ds in cue.CAU) + "</div></details>")


def ca_buoi(ma: str, ds: list[dict]) -> str:
    """Tab Giáo án tuần: cue + tiếng Anh cả buổi trong 1 nút."""
    b = "".join(f'<div class="hac-bt">{i}. {E(x["ten"])}</div>{h}' for i, x in enumerate(ds, 1)
                if (h := bai(x.get("id"), x.get("ten"), en=True, loi=False)))
    return f'<details class="hac-dt"><summary>🎯 Cue kỹ thuật + English · buổi {E(str(ma))}</summary>{b}</details>' if b else ""
