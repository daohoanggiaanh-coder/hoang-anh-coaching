"""v4.7: đồng hồ nghỉ giữa hiệp — nổi ở cuối màn hình, chạy trên trình duyệt (không tải lại trang).
Bấm vào ô "Nghỉ" (có thuộc tính data-nghi) là đếm ngược; hết giờ rung + kêu 2 tiếng."""
from __future__ import annotations

import json
import re

import streamlit.components.v1 as components

_CSS = """#hac-rest{position:fixed;left:50%;bottom:78px;transform:translateX(-50%);z-index:999999;display:none;align-items:center;gap:12px;
background:#17140F;color:#F3ECDC;border:1px solid rgba(232,199,106,.55);border-radius:999px;padding:8px 10px 8px 8px;
box-shadow:0 10px 30px rgba(0,0,0,.35);font-family:inherit;min-width:280px}
#hac-rest .r{position:relative;width:54px;height:54px}#hac-rest svg{width:54px;height:54px;transform:rotate(-90deg)}
#hac-rest circle{fill:none;stroke-width:3.2}#hac-rest .bg{stroke:#3A3429}#hac-rest .fg{stroke:#E2BE62;stroke-linecap:round;transition:stroke-dasharray .25s linear}
#hac-rest .t{position:absolute;inset:0;display:grid;place-items:center;font-weight:800;font-size:.92rem}
#hac-rest .m{display:flex;flex-direction:column;line-height:1.2;flex:1}#hac-rest .m b{font-size:.9rem}#hac-rest .m small{color:#A8A091;font-size:.74rem}
#hac-rest button{background:#2A251D;color:#F3ECDC;border:1px solid #3A3429;border-radius:999px;padding:7px 11px;font-weight:700;cursor:pointer;font-size:.8rem}
#hac-rest.xong{background:#1F5136;border-color:#7BD3A0;animation:hacNhay .6s ease 3}
@keyframes hacNhay{50%{transform:translateX(-50%) scale(1.06)}}
[data-nghi]{cursor:pointer}[data-nghi]:hover{outline:2px solid #E2BE62;outline-offset:1px}"""

_JS = r"""(function(){
var box,t0,dur,iv,CSS=%CSS%;
function fmt(x){x=Math.max(0,Math.ceil(x));return Math.floor(x/60)+':'+('0'+x%60).slice(-2);}
function ve(){if(box&&document.body.contains(box))return;box=document.createElement('div');box.id='hac-rest';
 box.innerHTML='<div class="r"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.5" class="bg"/><circle cx="18" cy="18" r="15.5" class="fg"/></svg><span class="t"></span></div>'+
 '<div class="m"><b>Nghỉ giữa hiệp</b><small>Hít thở sâu · uống nước</small></div><button data-a="p">+15s</button><button data-a="x">✕</button>';
 document.body.appendChild(box);
 box.addEventListener('click',function(e){var a=e.target.getAttribute('data-a');if(a==='p'){dur+=15;tick();}if(a==='x'){dung();}});
 if(!document.getElementById('hac-rest-css')){var s=document.createElement('style');s.id='hac-rest-css';s.textContent=CSS;document.head.appendChild(s);}}
function dung(){clearInterval(iv);if(box)box.style.display='none';}
function beep(){try{var c=new(window.AudioContext||window.webkitAudioContext)();[0,.38].forEach(function(d){var o=c.createOscillator(),g=c.createGain();
 o.frequency.value=880;o.connect(g);g.connect(c.destination);g.gain.setValueAtTime(.3,c.currentTime+d);g.gain.exponentialRampToValueAtTime(.001,c.currentTime+d+.3);
 o.start(c.currentTime+d);o.stop(c.currentTime+d+.32);});}catch(e){}}
function tick(){var con=dur-(Date.now()-t0)/1000;box.querySelector('.t').textContent=fmt(con);
 box.querySelector('.fg').style.strokeDasharray=(97.4*Math.max(con,0)/dur)+' 97.4';
 if(con<=0){clearInterval(iv);if(!box.classList.contains('xong')){box.classList.add('xong');box.querySelector('.m b').textContent='Vào hiệp tiếp! 💪';
  box.querySelector('.m small').textContent='Hết giờ nghỉ';try{navigator.vibrate&&navigator.vibrate([300,150,300]);}catch(e){}beep();
  setTimeout(function(){if(box.classList.contains('xong'))dung();},5000);}}}
function bat(sec){ve();dur=sec;t0=Date.now();box.style.display='flex';box.classList.remove('xong');
 box.querySelector('.m b').textContent='Nghỉ giữa hiệp '+fmt(sec);box.querySelector('.m small').textContent='Hít thở sâu · uống nước';
 clearInterval(iv);iv=setInterval(tick,250);tick();}
document.addEventListener('click',function(e){var el=e.target&&e.target.closest&&e.target.closest('[data-nghi]');
 if(el){var s=parseInt(el.getAttribute('data-nghi'));if(s>0)bat(s);}},true);
window.hacRest=bat;})();"""


def cai() -> None:
    """Gắn đồng hồ vào trang (1 lần / trang — gọi lại không sao)."""
    js = _JS.replace("%CSS%", json.dumps(_CSS))
    components.html("<script>(function(){try{var P=window.parent.document;if(P.getElementById('hac-rest-js'))return;"
                    "var s=P.createElement('script');s.id='hac-rest-js';s.textContent=" + json.dumps(js) + ";P.head.appendChild(s);}catch(e){}})();</script>",
                    height=0)


def giay(nghi: str) -> int:
    """'60–90 giây' → 90 · '2–3 phút' → 180 · '→ A2' (superset) → 0."""
    s = str(nghi or "")
    if "→" in s:
        return 0
    so = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", s)]
    if not so:
        return 0
    v = max(so)
    return int(v * 60) if "phút" in s else int(v)


def chu(sec: int) -> str:
    """v4.8: 120 → "2 phút", 90 → "1 phút 30", 45 → "45 giây" (gọn, không rớt dòng)."""
    sec = int(sec or 0)
    if sec < 60:
        return f"{sec} giây"
    p_, g_ = divmod(sec, 60)
    return f"{p_} phút" + (f" {g_}" if g_ else "")
