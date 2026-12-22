"""v5.9 (2026-12-13) — bổ sung dự phòng lấy ảnh khách đủ 3 nguồn (app → ảnh ngoài app → Atlas) để không sót ảnh khách trên lịch.
v5.4.1 (2026-12-13) — thêm ảnh khách + ảnh HLV như Atlas, khớp tên HLV / khách theo luật Atlas.
v5.4 (2026-12-13) — LỊCH DẠY TUẦN của HLV (giống lịch tuần bên Atlas Academy, chỉ buổi của HLV).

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


def luu_cai_dat(ten_hlv: list[str], noi: dict, nguoi: str, **them) -> bool:
    """Gộp với cài đặt cũ (giữ lịch cố định khách ngoài app, cài đặt lịch trống…)."""
    v = {a: b for a, b in (db.latest("DinhDuong").get(KEY) or {}).items() if not str(a).startswith("_")}
    if "DinhDuong" in db.loi():                          # chưa đọc được cài đặt cũ → không ghi đè
        return False
    v.update({"ten_hlv": ten_hlv, "noi": noi, **them})
    return db.append("DinhDuong", KEY, v, nguoi)


BASE = "https://hoang-anh-coaching.streamlit.app/"


def le_tan() -> dict:
    """v5.11: link lịch chỉ xem cho lễ tân {bat, ma}."""
    return dict((db.latest("DinhDuong").get(KEY) or {}).get("le_tan") or {})


def luu_le_tan(bat: bool, nguoi: str, moi: bool = False) -> bool:
    import secrets
    c, cd = le_tan(), cai_dat()
    ma = secrets.token_urlsafe(12).replace("-", "x").replace("_", "y") if moi or not c.get("ma") else c["ma"]
    return luu_cai_dat(cd["ten_hlv"], cd["noi"], nguoi, le_tan={"bat": bat, "ma": ma})


def _khop_cuoi(full: str, toks: list[str]) -> bool:
    """"h anh" ~ "dao hoang anh": chữ cuối trùng, các chữ trước là chữ đầu (luật Atlas)."""
    w = norm(full).split()
    if not toks or len(toks) > len(w) or w[-1] != toks[-1]:
        return False
    return all(x == y or (len(x) == 1 and y.startswith(x)) for x, y in zip(toks[:-1], w[len(w) - len(toks):-1]))


def la_toi(pt_lich: str, ten_hlv: list[str]) -> bool:
    a = norm(pt_lich)
    if not a:
        return False
    for cand in dict.fromkeys([a, bo_xung_ho(a)]):
        for t in ten_hlv:
            b = norm(t)
            if not b:
                continue
            if cand == b or cand.replace(" ", "") == b.replace(" ", ""):
                return True
            if len(cand.split()) >= 2 and _khop_cuoi(b, cand.split()):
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


# ------------------------------------------------------------------ danh sách khách + ảnh bên Atlas
def _thu_nho(b64: str, px: int = 96) -> str:
    """Ảnh base64 (Atlas) → data URI ảnh vuông nhỏ (nhẹ trang)."""
    b64 = str(b64 or "").strip()
    if len(b64) < 100:
        return ""
    if b64.startswith("data:"):
        b64 = b64.split(",", 1)[-1]
    try:
        import base64
        import io

        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
        im = ImageOps.fit(im, (px, px), centering=(0.5, 0.3))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:  # noqa: BLE001
        return ""


def _doc_atlas(sheet: str) -> list[dict]:
    if os.environ.get("HAC_FAKE_ATLAS_LICH"):
        return json.load(open(os.environ["HAC_FAKE_ATLAS_LICH"], encoding="utf-8")).get(sheet, [])
    from core import nhap_kh_atlas as NA
    return NA.doc(sheet)


def atlas_khach() -> list[dict]:
    """Khách bên Atlas (bản mới nhất theo ma_kh, bỏ khách đã xoá): {ma_kh, ho_ten, pt, anh, trang_thai} — nhớ 30 phút."""
    if not co_atlas():
        return []
    import streamlit as st

    @st.cache_data(ttl=1800, show_spinner=False)
    def _c() -> list[dict]:
        try:
            rows = _doc_atlas("KhachHang")
        except Exception:  # noqa: BLE001
            return []
        rows = sorted(rows, key=lambda r: str(r.get("thoi_gian") or ""))
        by: dict[str, dict] = {}
        for r in rows:
            m = str(r.get("ma_kh") or "").strip()
            if m:
                by[m] = r
        out = []
        for m, r in by.items():
            if str(r.get("xoa") or "").strip().lower() in ("1", "true", "x", "co", "có"):
                continue
            out.append({"ma_kh": m, "ho_ten": str(r.get("ho_ten") or "").strip(), "pt": str(r.get("pt") or "").strip(),
                        "trang_thai": str(r.get("trang_thai") or ""), "anh": _thu_nho(r.get("anh_dai_dien"))})
        return [x for x in out if x["ho_ten"]]
    return _c()


def atlas_anh_hlv(ten_hlv: list[str]) -> str:
    """Ảnh HLV bên Atlas: hồ sơ Đội ngũ PT trước, chưa có thì ảnh đại diện ở Bảng tin — nhớ 30 phút."""
    if not co_atlas():
        return ""
    import streamlit as st

    @st.cache_data(ttl=1800, show_spinner=False)
    def _c(ten: tuple) -> str:
        for sheet, fn, fa, loc in (("DoiNgu", "ten", "anh", None), ("TuongTac", "tu", "noi_dung", "anh_dai_dien")):
            try:
                rows = sorted(_doc_atlas(sheet), key=lambda r: str(r.get("thoi_gian") or ""), reverse=True)
            except Exception:  # noqa: BLE001
                continue
            for r in rows:
                if loc and str(r.get("loai") or "") != loc:
                    continue
                if la_toi(r.get(fn), list(ten)) or any(norm(t) and norm(r.get(fn)).endswith(norm(t)) for t in ten):
                    u = _thu_nho(r.get(fa), 120)
                    if u:
                        return u
        return ""
    return _c(tuple(ten_hlv))


def khop_atlas(ten_lich: str, ak: list[dict], ten_hlv: list[str]) -> dict | None:
    """Tên trên lịch → khách Atlas (luật Atlas: trùng họ tên / đuôi họ tên; trùng nhiều → ưu tiên khách của mình, đang tập)."""
    n0 = norm(bo_gio(ten_lich))
    for n in dict.fromkeys([n0, bo_xung_ho(n0)]):
        if not n:
            continue
        c = [k for k in ak if norm(k["ho_ten"]) == n] or [k for k in ak if (" " + norm(k["ho_ten"])).endswith(" " + n)]
        if len(c) > 1:
            c = [k for k in c if la_toi(k["pt"], ten_hlv) or any(_khop_cuoi(k["pt"], norm(t).split()) for t in ten_hlv)] or c
        if len(c) > 1:
            c = [k for k in c if (k.get("trang_thai") or "Đang tập") == "Đang tập"] or c
        if len(c) == 1:
            return c[0]
    return None


def cua_toi_atlas(k: dict | None, ten_hlv: list[str]) -> bool:
    return bool(k) and (la_toi(k["pt"], ten_hlv) or any(_khop_cuoi(k["pt"], norm(t).split()) for t in ten_hlv))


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


def khop(ten_lich: str, ds: list[dict], noi: dict, ho_ten_atlas: str = "") -> str | None:
    """Tên trên lịch → mã khách trong app (chỉ khi khớp duy nhất). `noi` = tên đã nối tay {key: ma}.
    Có họ tên đầy đủ bên Atlas → so họ tên trước."""
    kk = key(ten_lich)
    if not kk:
        return None
    if kk in noi:
        return noi[kk] or None
    if ho_ten_atlas:
        hit = [k["ma"] for k in ds if norm(k.get("ho_ten")) == norm(ho_ten_atlas)]
        if len(set(hit)) == 1:
            return hit[0]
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
    ak = atlas_khach() if co_atlas() else []
    pts_atlas = {norm(k["pt"]) for k in ak if k.get("pt")}
    if G.get("ok"):
        for e in G.get("su_kien") or []:
            p = tach_tieu_de(e.get("tieu_de"))
            if not p:
                continue
            nd = store._d(e.get("ngay"))
            if not nd or not tu <= nd <= den:
                continue
            toi = la_toi(p["pt"], cd["ten_hlv"])
            if not toi and pts_atlas:                     # luật Atlas: "Anh" → HLV duy nhất có tên cuối "Anh" bên Atlas
                tk = bo_xung_ho(norm(p["pt"])).split()
                ung = {x for x in pts_atlas if tk and (_khop_cuoi(x, tk) or (len(tk) == 1 and tk[0] in x.split()))}
                toi = bool(ung) and all(la_toi(x, cd["ten_hlv"]) or any(_khop_cuoi(x, norm(t).split()) for t in cd["ten_hlv"])
                                        for x in ung)
            # tên HLV lạ (không phải HLV nào bên Atlas) → xét khách có phải của mình không (giống Atlas: lấy HLV phụ trách khách)
            la = not toi and not any(_khop_cuoi(x, norm(p["pt"]).split()) or x == norm(p["pt"]) for x in pts_atlas)
            gio = str(e.get("gio") or p.get("gio") or "")[:5]
            for t in p["khach"]:
                ka = khop_atlas(t, ak, cd["ten_hlv"]) if ak else None
                if toi and ka and not cua_toi_atlas(ka, cd["ten_hlv"]) and khop(t, ds, cd["noi"]):
                    ka = None                             # trùng tên với khách HLV khác → tin khách trong app
                if not (toi or (la and cua_toi_atlas(ka, cd["ten_hlv"]))):
                    continue
                if any(x["ngay"] == nd and x["gio"] == gio and key(x["ten_lich"]) == key(t) for x in items):
                    continue
                ma = khop(t, ds, cd["noi"], ka["ho_ten"] if ka else "")
                if not ma and not ka and key(t) not in cd["noi"]:
                    chua[t] = chua.get(t, 0) + 1
                items.append({"ngay": nd, "gio": gio, "ten": t, "ho_ten": ka["ho_ten"] if ka else "", "ten_lich": t, "ma": ma,
                              "nguon": {"atlas"}, "trang_thai": "hen", "tieu_de": e.get("tieu_de", ""),
                              "nhom": len(p["khach"]) > 1, "anh": (ka or {}).get("anh", "")})
    AR = anh_rieng()
    for x in items:
        if not x.get("anh") and AR.get(key(x.get("ten_lich"))):
            x["anh"] = AR[key(x["ten_lich"])]
    for r in buoi_rieng(tu, den):                         # v5.5: lịch cố định của khách ngoài app
        cung = [x for x in items if x["ngay"] == r["ngay"] and x.get("ten_lich") and key(x["ten_lich"]) == key(r["ten"])]
        if cung:
            cung[0]["nguon"].add("tay")
            if not cung[0].get("anh") and AR.get(key(r["ten"])):
                cung[0]["anh"] = AR[key(r["ten"])]
            continue
        ka = khop_atlas(r["ten"], ak, cd["ten_hlv"]) if ak else None
        items.append({"ngay": r["ngay"], "gio": r["gio"], "ten": r["ten"], "ho_ten": ka["ho_ten"] if ka else "", "ten_lich": r["ten"],
                      "ma": None, "nguon": {"tay"}, "trang_thai": "hen", "tieu_de": "", "nhom": False,
                      "anh": AR.get(key(r["ten"])) or (ka or {}).get("anh", "")})
    # v5.5.2: lịch dạy hiện cả khách đã quá hạn gói trong app (vẫn đang tập thật) — đánh dấu "hết gói" để HLV nhắc gia hạn
    from core import goi as _goi
    KT = {}
    for k in ds:
        try:
            KT[k["ma"]] = _goi.ngay_ket_thuc(k)
        except Exception:  # noqa: BLE001
            KT[k["ma"]] = None
    ds_mo = store.mo_han(ds, den)
    try:
        B = store.buoi(ds_mo, tu, den)
        for b in B:
            b["het_goi"] = bool(KT.get(b["ma"]) and b["ngay"] > KT[b["ma"]])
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
            x["het_goi"] = b.get("het_goi", False)
            x["gio"] = x["gio"] or str(b["gio"])
            continue
        items.append({"ngay": b["ngay"], "gio": str(b["gio"]), "ten": k.get("goi_khach") or k.get("ho_ten", ""), "ten_lich": "",
                      "ma": b["ma"], "nguon": {"app"}, "trang_thai": b["trang_thai"], "tieu_de": "", "nhom": False, "anh": "",
                      "het_goi": b.get("het_goi", False)})
    for x in items:
        if x["ma"] and x["ma"] in by:
            k = by[x["ma"]]
            x["ho_ten"] = k.get("ho_ten", "")
            ht = str(k.get("ho_ten") or "")
            ht = ht.title() if ht.isupper() else ht
            x["ten"] = str(k.get("goi_khach") or "").split("|")[0].strip() or ht or x["ten"]
            if not x.get("anh"):
                try:
                    from core import hinh
                    x["anh"] = hinh.avatar_khach(k)
                except Exception:  # noqa: BLE001
                    pass
        if not x.get("anh") and AR:                       # v5.9: thử khớp ảnh đã tải lên ở mục Ảnh khách ngoài app
            cands = [x.get("ten_lich"), x.get("ten"), x.get("ho_ten")]
            if x.get("ma") and x["ma"] in by:
                k_ = by[x["ma"]]
                cands += [str(k_.get("goi_khach") or "").split("|")[0], k_.get("ten_zalo"), k_.get("ho_ten")]
            for c_ in cands:
                kc = key(c_)
                if kc and AR.get(kc):
                    x["anh"] = AR[kc]
                    break
        if not x.get("anh") and ak:                       # v5.9: chưa có ảnh trong app → lấy ảnh bên Atlas nếu khớp
            ka2 = khop_atlas(x.get("ho_ten") or x.get("ten") or x.get("ten_lich") or "", ak, cd["ten_hlv"])
            if ka2 and ka2.get("anh"):
                x["anh"] = ka2["anh"]
        if x["trang_thai"] == "hen":
            x["trang_thai"] = "hom_nay" if x["ngay"] == hom else ("da_qua" if x["ngay"] < hom else "sap_toi")
    items.sort(key=lambda x: (x["ngay"], str(x["gio"]) or "99", x["ten"]))
    return {"ok_gcal": bool(G.get("ok")), "loi": G.get("error", ""), "luc": G.get("luc", ""), "items": items,
            "chua_noi": sorted(chua, key=lambda t: -chua[t])}


def tuan_dau(d: date) -> date:
    return d - timedelta(days=d.weekday())


# ------------------------------------------------------------------ v5.5: thêm lịch khách (lịch cố định hằng tuần)
_THU_SO = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4, "7": 5, "8": 6}


def doc_thu(s: str) -> list[int]:
    """"246" / "2,4,6" / "thứ 3" / "T3 T5" / "cn" → [0, 2, 4] (T2 = 0 … CN = 6)."""
    t = norm(s).replace("chu nhat", " 8 ").replace("cn", " 8 ")
    out: list[int] = []
    for so in re.findall(r"\d+", t):
        for ch in so:
            if ch in _THU_SO and _THU_SO[ch] not in out:
                out.append(_THU_SO[ch])
    return sorted(out)


def doc_dong(dong: str) -> list[dict]:
    """"chú Nam 246 17h30" · "chị Hoa thứ 3 17h30, thứ 7 13h30" · "Tú 356 18h30"
    → [{ten, thu:[...], gio}] (mỗi cặp ngày–giờ 1 mục)."""
    s = str(dong or "").strip(" -•*\t")
    if not s:
        return []
    ms = [x for x in (re.search(r"(?:\bth[ứu]\b|\bt\d|\bcn\b|\bch[ủu] nh[ậa]t\b|\b[2-8]{1,7}\b)", s, re.I),
                      _GIO.search(s)) if x]
    if not ms:
        return []
    bd = min(x.start() for x in ms)
    ten = s[:bd].strip(" ,:-")
    con = s[bd:]
    out = []
    for phan in re.split(r"[,;]|\bvà\b", con):
        g = gio_tu_chu(phan)
        thu_txt = _GIO.sub(" ", phan)
        thu = doc_thu(re.sub(r"th[ứu]", " ", thu_txt, flags=re.I).replace("T", " ").replace("t", " "))
        if thu and g:
            out.append({"ten": ten, "thu": thu, "gio": g})
        elif thu and out:
            out[-1]["thu"] = sorted(set(out[-1]["thu"]) | set(thu))
        elif g and out and not out[-1].get("gio"):
            out[-1]["gio"] = g
    if out and not out[0]["ten"]:
        return []
    return out


def lich_rieng(cd: dict | None = None) -> list[dict]:
    """Lịch cố định của khách KHÔNG có trong app (chỉ hiện trên Lịch dạy tuần)."""
    v = db.latest("DinhDuong").get(KEY) or {}
    return [x for x in (v.get("rieng") or []) if x.get("ten") and "thu" in x]


def _luu_rieng(ds: list[dict], nguoi: str) -> bool:
    v = dict(db.latest("DinhDuong").get(KEY) or {})
    if "DinhDuong" in db.loi():
        return False
    v = {a: b for a, b in v.items() if not str(a).startswith("_")}
    v.setdefault("ten_hlv", TEN_HLV_MAC)
    v["rieng"] = ds
    return db.append("DinhDuong", KEY, v, nguoi)


def them_lich(ten_hoac_ma: str, thu: list[int], gio: str, tu: date, nguoi: str, ds: list[dict] | None = None,
              la_ma: bool = False) -> tuple[bool, str]:
    """Khách trong app → thêm vào lịch cố định của khách (mọi trang trong app đều thấy).
    Khách ngoài app → lưu riêng cho Lịch dạy tuần. → (ok, mô tả)."""
    ds = store.clients() if ds is None else ds
    gio = gio_tu_chu(gio) or str(gio)[:5]
    if not thu or not gio:
        return False, "thiếu ngày hoặc giờ"
    ma = ten_hoac_ma if la_ma else khop(ten_hoac_ma, ds, cai_dat()["noi"])
    if ma:
        k = next((x for x in ds if x["ma"] == ma), None)
        if not k:
            return False, "không thấy khách"
        L = store.lich_co_dinh(k)
        moi = 0
        for t in thu:
            if not any(int(x["thu"]) == t and str(x.get("gio")) == gio and not x.get("den") for x in L):
                L.append({"thu": t, "gio": gio, "tu": tu.isoformat()})
                moi += 1
        k = {**k, "lich": L}
        ok = store.save_client(k, nguoi) if moi else True
        return ok, f"{k.get('ho_ten', '')} (khách trong app) · thêm {moi} buổi/tuần"
    R = lich_rieng()
    R = [x for x in R if not (key(x["ten"]) == key(ten_hoac_ma) and str(x.get("gio")) == gio and set(x["thu"]) == set(thu))]
    R.append({"ten": ten_hoac_ma.strip(), "thu": thu, "gio": gio, "tu": tu.isoformat()})
    return _luu_rieng(R, nguoi), f"{ten_hoac_ma.strip()} (ngoài app) · {len(thu)} buổi/tuần"


def xoa_lich(ma: str | None, ten: str, thu: int, gio: str, tu: date, nguoi: str, ds: list[dict] | None = None) -> bool:
    """Bỏ 1 buổi cố định từ ngày `tu` (các tuần trước giữ nguyên)."""
    if ma:
        ds = store.clients() if ds is None else ds
        k = next((x for x in ds if x["ma"] == ma), None)
        if not k:
            return False
        L = []
        for x in store.lich_co_dinh(k):
            if int(x["thu"]) == thu and str(x.get("gio")) == gio and not x.get("den"):
                if x.get("tu") and (store._d(x["tu"]) or date.min) >= tu:
                    continue
                x = {**x, "den": (tu - timedelta(days=1)).isoformat()}
            L.append(x)
        return store.save_client({**k, "lich": L}, nguoi)
    R = []
    for x in lich_rieng():
        if key(x["ten"]) == key(ten) and str(x.get("gio")) == gio and thu in x["thu"] and not x.get("den"):
            con = [t for t in x["thu"] if t != thu]
            R.append({**x, "thu": [thu], "den": (tu - timedelta(days=1)).isoformat()})
            if con:
                R.append({**x, "thu": con})
            continue
        R.append(x)
    return _luu_rieng(R, nguoi)


def buoi_rieng(tu: date, den: date) -> list[dict]:
    out = []
    for x in lich_rieng():
        a, b = store._d(x.get("tu")) or date.min, store._d(x.get("den")) or date.max
        d = tu
        while d <= den:
            if d.weekday() in x["thu"] and a <= d <= b:
                out.append({"ngay": d, "gio": str(x["gio"]), "ten": x["ten"]})
            d += timedelta(days=1)
    return out


def xoa_han(ten_hoac_ma: str, gio: str, thu: list[int] | None, nguoi: str, ds: list[dict] | None = None) -> tuple[bool, str]:
    """v5.5.4 — XOÁ HẲN lịch cố định (cả các tuần đã qua) của 1 khách theo giờ (và ngày, nếu có)."""
    ds = store.clients() if ds is None else ds
    gio = gio_tu_chu(gio) or str(gio)[:5]
    ma = khop(ten_hoac_ma, ds, cai_dat()["noi"]) if not any(k["ma"] == ten_hoac_ma for k in ds) else ten_hoac_ma
    if ma:
        k = next(x for x in ds if x["ma"] == ma)
        L = store.lich_co_dinh(k)
        giu = [x for x in L if not (str(x.get("gio")) == gio and (not thu or int(x["thu"]) in thu))]
        n = len(L) - len(giu)
        ok = store.save_client({**k, "lich": giu}, nguoi) if n else True
        return ok, f"{k.get('ho_ten', '')} · bỏ {n} buổi/tuần lúc {store.gio_s(gio)}"
    R = lich_rieng()
    giu = []
    n = 0
    for x in R:
        if key(x["ten"]) == key(ten_hoac_ma) and str(x.get("gio")) == gio:
            con = [t for t in x["thu"] if thu and t not in thu]
            n += len(x["thu"]) - len(con)
            if con:
                giu.append({**x, "thu": con})
            continue
        giu.append(x)
    return (_luu_rieng(giu, nguoi) if n else True), f"{ten_hoac_ma} · bỏ {n} buổi/tuần lúc {store.gio_s(gio)}"


# ------------------------------------------------------------------ v5.6: ảnh đại diện khách ngoài app
KEY_ANH = "lich_day_anh|"


def mac_dinh_cat(data: bytes) -> tuple[int, int]:
    """Ảnh dọc (toàn thân) → mặt ở ~30 % chiều cao; ảnh vuông / ngang → giữa ảnh."""
    try:
        import io

        from PIL import Image, ImageOps
        w, h = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).size
        return (31, 40) if h > w * 1.3 else (50, 80)
    except Exception:  # noqa: BLE001
        return 50, 80


def luu_anh(ten: str, data: bytes, y: float, r: float, nguoi: str) -> bool:
    import base64

    from core import hinh
    b = hinh.cat_vuong(data, y, r, 160)
    if not b:
        return False
    return db.append("DinhDuong", KEY_ANH + key(ten), {"ten": ten, "anh": base64.b64encode(b).decode()}, nguoi)


def xoa_anh(ten: str, nguoi: str) -> bool:
    return db.append("DinhDuong", KEY_ANH + key(ten), {"ten": ten, "xoa": "1"}, nguoi)


def anh_rieng() -> dict[str, str]:
    """{key(tên): data URI} ảnh khách ngoài app."""
    out = {}
    for k_, v in db.latest("DinhDuong").items():
        if k_.startswith(KEY_ANH) and v.get("anh"):
            out[k_[len(KEY_ANH):]] = "data:image/jpeg;base64," + str(v["anh"])
    return out
