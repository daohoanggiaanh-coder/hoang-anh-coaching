# Hoàng Anh Coaching v5.11 (2026-12-22) — cue kỹ thuật ngắn (Việt = Anh) cho từng bài + câu tiếng Anh cho PT dạy khách nước ngoài
"""Dữ liệu: data/cue_bai.txt (sửa thẳng được). Bài HLV tự thêm chưa có cue → trả None, giao diện tự ẩn."""
from __future__ import annotations

import functools
import re

from core import config

CO = {  # mã cơ → (Việt, Anh)
    "q": ("đùi trước", "the front of your thighs"), "h": ("đùi sau", "your hamstrings"), "g": ("mông", "your glutes"),
    "gm": ("mông bên", "the side of your glutes"), "ad": ("đùi trong", "your inner thighs"), "c": ("bắp chân", "your calves"),
    "ch": ("ngực", "your chest"), "uc": ("ngực trên", "your upper chest"), "lat": ("xô", "the sides of your back"),
    "ub": ("lưng giữa", "your upper back"), "lb": ("lưng dưới (nhẹ)", "your lower back, lightly"),
    "fd": ("vai trước", "the front of your shoulders"), "sd": ("vai giữa", "the side of your shoulders"),
    "rd": ("vai sau", "the back of your shoulders"), "sm": ("khớp vai", "your shoulders"), "sa": ("quanh bả vai", "around your shoulder blades"),
    "tr": ("cầu vai", "your traps"), "bi": ("tay trước", "your biceps"), "tri": ("tay sau", "your triceps"), "fa": ("cẳng tay", "your forearms"),
    "ab": ("bụng", "your abs"), "ob": ("eo", "the side of your waist"), "hf": ("gập hông", "the front of your hips"),
    "nk": ("cổ trước", "the front of your neck"), "tho": ("lưng trên", "your upper back"), "hip": ("khớp hông", "your hips"),
    "full": ("toàn thân", "your whole body"), "heart": ("nhịp tim tăng", "your heart rate going up"),
}

CAU = [  # câu dùng chung mọi bài: (nhóm, [(Anh, Việt)])
    ("👋 Bắt đầu buổi", [("Hi, how are you feeling today?", "Hôm nay bạn thấy thế nào?"), ("Did you sleep well?", "Bạn ngủ ngon không?"),
                         ("Any pain or injury today?", "Hôm nay có đau hay chấn thương gì không?"), ("Let's warm up first.", "Mình khởi động trước nhé."),
                         ("Watch me first, then you try.", "Xem tôi làm trước rồi bạn thử.")]),
    ("🏋️ Trong hiệp", [("Ready? Let's go.", "Sẵn sàng chưa? Bắt đầu."), ("Breathe in on the way down, breathe out as you push.", "Hít vào khi hạ, thở ra khi đẩy."),
                        ("Slow down.", "Chậm lại."), ("Good, keep going!", "Tốt, tiếp tục!"), ("Two more reps!", "Còn 2 lần nữa!"), ("Last one!", "Lần cuối!"),
                        ("I've got you.", "Tôi đỡ bạn rồi."), ("Put the weight down slowly.", "Đặt tạ xuống từ từ.")]),
    ("🛠 Sửa tư thế", [("Stop there. Let me show you.", "Dừng ở đó. Để tôi làm mẫu."), ("Keep your back straight.", "Giữ lưng thẳng."),
                       ("Relax your shoulders.", "Thả lỏng vai."), ("Is it OK if I touch your back to correct you?", "Tôi chạm vào lưng bạn để chỉnh được không?"),
                       ("Let's use a lighter weight.", "Mình dùng tạ nhẹ hơn nhé."), ("Perfect, just like that.", "Chuẩn rồi, đúng như vậy.")]),
    ("❓ Hỏi cảm giác", [("Where do you feel it?", "Bạn cảm nhận ở đâu?"), ("Is it too heavy or too light?", "Nặng quá hay nhẹ quá?"),
                          ("How hard was that, from one to ten?", "Hiệp đó nặng mấy điểm, từ 1 đến 10?"), ("How many more could you do?", "Bạn còn làm được mấy lần nữa?")]),
    ("⚠️ An toàn", [("Does it hurt anywhere?", "Có đau ở đâu không?"), ("Stop if you feel sharp pain.", "Dừng ngay nếu đau nhói."),
                    ("Do you feel dizzy? Sit down and rest.", "Bạn chóng mặt à? Ngồi nghỉ đi."), ("Drink some water.", "Uống chút nước đi.")]),
    ("🏁 Kết buổi", [("Great job today!", "Hôm nay bạn làm rất tốt!"), ("Let's stretch for five minutes.", "Mình giãn cơ 5 phút nhé."),
                     ("You may feel sore for a day or two. That's normal.", "Bạn có thể nhức cơ 1–2 ngày, bình thường thôi."),
                     ("See you next time!", "Hẹn gặp buổi sau!")]),
]


@functools.lru_cache(maxsize=1)
def _bang() -> dict[str, dict]:
    out = {}
    for dong in (config.DATA_DIR / "cue_bai.txt").read_text(encoding="utf-8").splitlines():
        if not dong.strip() or dong.startswith("#"):
            continue
        p = dong.strip().split("|")
        cues = [tuple(s.strip() for s in x.split(" = ", 1)) for x in p[2:] if " = " in x]
        co = [CO[c] for c in p[1].split() if c in CO]
        out[p[0]] = {"cue": cues, "co_vi": ", ".join(c[0] for c in co), "co_en": " and ".join(c[1] for c in co)}
    return out


def tim(eid: str | None = None, ten: str | None = None) -> dict | None:
    """{cue: [(việt, anh)], co_vi, co_en, loi: [lỗi hay sai]} theo mã bài hoặc tên bài."""
    from core import minh_hoa
    m = minh_hoa.tim(eid, ten)
    i = eid if eid in _bang() else (m or {}).get("id")
    v = _bang().get(i)
    return {**v, "loi": (m or {}).get("loi", [])} if v else None


def _so(s: str) -> str:
    return re.sub(r"\s*[–-]\s*", " to ", s.strip())


def lieu_en(lieu: str, nghi: str = "") -> tuple[str, str] | None:
    """'4×8–12' + '60–90 giây' → ('4 sets of 8 to 12 reps. Rest 60 to 90 seconds.', '4 hiệp × 8–12 lần · nghỉ 60–90 giây').
    Không đọc chắc được thì trả None (thà ẩn còn hơn nói sai)."""
    m = re.fullmatch(r"\s*(\d+(?:\s*[–-]\s*\d+)?)\s*[×x]\s*(\d+(?:\s*[–-]\s*\d+)?)\s*(giây|m|lần|)\s*(?:/|mỗi)?\s*(bên|chân|tay)?\s*", str(lieu or ""))
    if not m:
        return None
    dv = {"giây": "seconds", "m": "meters"}.get(m[3], "reps")
    en = f"{_so(m[1])} {'set' if m[1] == '1' else 'sets'} of {_so(m[2])} {dv}" + (" on each side" if m[4] else "") + "."
    vi = f"{m[1]} hiệp × {m[2]} {m[3] or 'lần'}" + (f" mỗi {m[4]}" if m[4] else "")
    n = re.fullmatch(r"\s*(\d+(?:\s*[–-]\s*\d+)?)\s*(giây|phút)\s*", str(nghi or ""))
    if n:
        en += f" Rest {_so(n[1])} {'seconds' if n[2] == 'giây' else 'minute' if n[1] == '1' else 'minutes'}."
        vi += f" · nghỉ {n[1]} {n[2]}"
    return en, vi
