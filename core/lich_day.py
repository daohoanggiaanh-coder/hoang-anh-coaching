"""v5.4 (2026-12-13) — LỊCH DẠY TUẦN của HLV (giống lịch tuần bên Atlas Academy, chỉ buổi của HLV).

Nguồn buổi:
  1) Google Calendar lịch tập của phòng Atlas — đọc qua Apps Script của Atlas (action "lich", Secrets
     ATLAS_SHEETS_WEBAPP_URL / ATLAS_SHEETS_TOKEN đã có cho mục "Chép khách từ Atlas"). Tiêu đề lễ tân nhập
     "HLV - Khách" (vd "H.Anh - c Loan", nhóm "H.Anh - Lan, Hoa") → chỉ giữ sự kiện có HLV là mình.
  2) Lịch trong app (lịch cố định + buổi hẹn thêm / dời / nghỉ của khách Hoàng Anh Coaching).
Cùng khách, cùng ngày ở cả 2 nguồn → gộp làm 1 buổi (giờ theo Google Calendar vì lễ tân cập nhật ở đó).
Chỉ ĐỌC Google Calendar — không sửa gì bên Atlas.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import date, timedelta

from core import config, db, store

KEY = "cai_dat|lich_day"
TEN_HLV_MAC = ["H.Anh", "Hoàng Anh", "Đào Hoàng Anh", "HAnh"]
XUNG_HO = {"chi", "anh", "em", "co", "chu", "bac", "ong", "ba", "c", "a", "e", "be", "mr", "ms", "mrs", "pt", "hlv",
           "coach", "thay", "ce"}
THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


# ------------------------------------------------------------------ chữ
def norm(s) -> str:
    t = str(s or "").replace("đ", "d").replace("Đ", "D")
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def bo_xung_ho(n: str) -> str:
    w = n.split()
    while len(w) > 1 and w[0] in XUNG_HO:
        w.pop(0)
    return " ".join(w)


_GIO = re.compile(r"(\d{1,2})\s*(?:h|g|:|giờ|gio)\s*(\d{2})?", re.I)


def gio_tu_chu(s) -> str:
    m = _GIO.search(str(s or ""))
    if not m or int(m.group(1)) > 23:
        return ""
    return f"{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}"


def bo_gio(s: str) -> str:
    t = re.sub(r"\b[fF][12]\b", " ", _GIO.sub(" ", str(s or "")))
    return " ".join(t.split()).strip(" .,")


def key(ten) -> str:
    return bo_xung_ho(norm(bo_gio(ten)))


def tach_tieu_de(t) -> dict | None:
    """"H.Anh - Lan, Hoa - 18h" → {pt: "H.Anh", khach: ["Lan", "Hoa"], gio: "18:00"} (cùng luật với Atlas)."""
    p = [x.strip() for x in re.split(r"\s*[-–—|=]\s*|\s*:\s+", str(t or "")) if x.strip()]
    if len(p) < 2:
        return None
    gio = gio_tu_chu(" ".join(p[2:])) or gio_tu_chu(p[1])
    khach = [bo_gio(x) for x in re.split(r"\s*(?:,|&|\+|/|;)\s*|\s+(?:và|va|with)\s+", p[1], flags=re.I)]
    khach = [x for x in khach if norm(x)]
    return {"pt": p[0], "khach": khach, "gio": gio} if khach else None


# ------------------------------------------------------------------ cài đặt
def cai_dat() -> dict:
    v = db.latest("DinhDuong").get(KEY) or {}
    ten = [x for x in (v.get("ten_hlv") or []) if str(x).strip()] or TEN_HLV_MAC
    return {"ten_hlv": ten, "noi": v.get("noi") or {}}


def luu_cai_dat(ten_hlv: list[str], noi: dict, nguoi: str) -> bool:
    return db.append("DinhDuong", KEY, {"ten_hlv": ten_hlv, "noi": noi}, nguoi)


def la_toi(pt_lich: str, ten_hlv: list[str]) -> bool:
    a = norm(pt_lich)
    if not a:
        return False
    for t in ten_hlv:
        b = norm(t)
        if b and (a == b or a.replace(" ", "") == b.replace(" ", "")):
            return True
    return False


# ------------------------------------------------------------------ Google Calendar (Atlas)
def co_atlas() -> bool:
    return bool(os.environ.get("HAC_FAKE_ATLAS_LICH")) or bool(config.get("ATLAS_SHEETS_WEBAPP_URL") and config.get("ATLAS_SHEETS_TOKEN"))


def _goi_atlas(tu: str, den: str) -> dict:
    if os.environ.get("HAC_FAKE_ATLAS_LICH"):             # chỉ dùng khi chạy thử trên máy
        return json.load(open(os.environ["HAC_FAKE_ATLAS_LICH"], encoding="utf-8"))
    import requests
    try:
        r = requests.post(config.get("ATLAS_SHEETS_WEBAPP_URL"), timeout=60,
                          json={"token": config.get("ATLAS_SHEETS_TOKEN"), "action": "lich", "tu": tu, "den": den})
        d = r.json()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"không kết nối được ({type(e).__name__})"}
    return d if isinstance(d, dict) else {"ok": False, "error": "phản hồi lạ"}


def su_kien(tu: date, den: date) -> dict:
    """{ok, su_kien:[{id, tieu_de, ngay, gio, ca_ngay}], error?} — nhớ 5 phút."""
    if not co_atlas():
        return {"ok": False, "error": "chưa nối Atlas"}
    import streamlit as st

    @st.cache_data(ttl=300, show_spinner=False)
    def _c(a: str, b: str) -> dict:
        r = _goi_atlas(a, b)
        if r.get("ok"):
            r["luc"] = db.now_vn().strftime("%H:%M")
        return r
    r = _c(str(tu), str(den))
    if not r.get("ok"):
        _c.clear()
    return r


def xoa_cache():
    import streamlit as st
    st.cache_data.clear()


# ------------------------------------------------------------------ khớp khách
def _khoa_khach(k: dict) -> set[str]:
    out = set()
    ht = norm(k.get("ho_ten"))
    if ht:
        out.add(ht)
        w = ht.split()
        out.add(w[-1])
        if len(w) >= 2:
            out.add(" ".join(w[-2:]))
    for f in ("goi_khach", "ten_zalo", "ten_goi"):
        v = str(k.get(f) or "").split("|")[0]
        if norm(v):
            out.add(key(v))
    return {x for x in out if x}


def khop(ten_lich: str, ds: list[dict], noi: dict) -> str | None:
    """Tên trên lịch → mã khách trong app (chỉ khi khớp duy nhất). `noi` = tên đã nối tay {key: ma}."""
    kk = key(ten_lich)
    if not kk:
        return None
    if kk in noi:
        return noi[kk] or None
    hit = [k["ma"] for k in ds if kk in _khoa_khach(k)]
    return hit[0] if len(set(hit)) == 1 else None


# ------------------------------------------------------------------ gộp buổi
def buoi_tuan(tu: date, den: date, ds: list[dict] | None = None, cd: dict | None = None) -> dict:
    """{ok_gcal, loi, luc, items:[{ngay, gio, ten, ma, nguon:{atlas,app}, trang_thai, tieu_de}], chua_noi:[ten]}"""
    ds = store.clients() if ds is None else ds
    cd = cd or cai_dat()
    by = {k["ma"]: k for k in ds}
    hom = db.now_vn().date()
    items: list[dict] = []
    chua: dict[str, int] = {}
    G = su_kien(tu, den)
    if G.get("ok"):
        for e in G.get("su_kien") or []:
            p = tach_tieu_de(e.get("tieu_de"))
            if not p or not la_toi(p["pt"], cd["ten_hlv"]):
                continue
            nd = store._d(e.get("ngay"))
            if not nd or not tu <= nd <= den:
                continue
            gio = str(e.get("gio") or p.get("gio") or "")
            for t in p["khach"]:
                ma = khop(t, ds, cd["noi"])
                if not ma and key(t) not in cd["noi"]:
                    chua[t] = chua.get(t, 0) + 1
                items.append({"ngay": nd, "gio": gio, "ten": t, "ma": ma, "nguon": {"atlas"}, "trang_thai": "hen",
                              "tieu_de": e.get("tieu_de", ""), "nhom": len(p["khach"]) > 1})
    try:
        B = store.buoi(ds, tu, den)
    except Exception:  # noqa: BLE001
        B = []
    for b in B:
        k = by.get(b["ma"], {})
        cung = [x for x in items if x["ma"] == b["ma"] and x["ngay"] == b["ngay"] and "app" not in x["nguon"]]
        if cung:
            def _ph(g) -> int:
                try:
                    h, m = str(g).split(":")[:2]
                    return int(h) * 60 + int(m)
                except ValueError:
                    return 9999
            x = min(cung, key=lambda y: abs(_ph(y["gio"]) - _ph(b["gio"])))      # cùng ngày nhiều buổi → ghép buổi gần giờ nhất
            x["nguon"].add("app")
            x["trang_thai"] = b["trang_thai"]
            x["gio"] = x["gio"] or str(b["gio"])
            continue
        items.append({"ngay": b["ngay"], "gio": str(b["gio"]), "ten": k.get("goi_khach") or k.get("ho_ten", ""), "ma": b["ma"],
                      "nguon": {"app"}, "trang_thai": b["trang_thai"], "tieu_de": "", "nhom": False})
    for x in items:
        if x["ma"] and x["ma"] in by:
            k = by[x["ma"]]
            x["ho_ten"] = k.get("ho_ten", "")
            x["ten"] = str(k.get("goi_khach") or "").split("|")[0].strip() or k.get("ho_ten", "") or x["ten"]
        if x["trang_thai"] == "hen":
            x["trang_thai"] = "hom_nay" if x["ngay"] == hom else ("da_qua" if x["ngay"] < hom else "sap_toi")
    items.sort(key=lambda x: (x["ngay"], str(x["gio"]) or "99", x["ten"]))
    return {"ok_gcal": bool(G.get("ok")), "loi": G.get("error", ""), "luc": G.get("luc", ""), "items": items,
            "chua_noi": sorted(chua, key=lambda t: -chua[t])}


def tuan_dau(d: date) -> date:
    return d - timedelta(days=d.weekday())
