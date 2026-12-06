"""v4.9.1 — Thay bộ logo cho toàn app bằng 1 lệnh:  python tools/doi_logo.py

Tự tìm trong assets/ (ngoài assets/app):  *_512.png  ·  *_lockup.svg  ·  *_icon.svg
→ sinh lại toàn bộ file dùng chung trong assets/app (page_icon, Apple Touch Icon / PWA, favicon, logo màn đăng nhập,
logo Sidebar / Header, logo trên ảnh & PDF xuất cho khách).
Chưa có file mới → dựng logo HA phẳng theo bảng màu thương hiệu (không gradient / bóng / glow).

Bảng màu phẳng: nền #111111 · viền #3D331E · chữ trắng ngà #F5F2EB · vàng lì #C8A458.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
A, OUT, STATIC = ROOT / "assets", ROOT / "assets" / "app", ROOT / "static"
sys.path.insert(0, str(ROOT))
from core import config  # noqa: E402
V = "".join(ch for ch in config.VERSION if ch.isdigit())         # v5.0: phá cache theo APP_VERSION (v5.0 → 50)
NEN, VIEN, NGA, VANG = "#111111", "#3D331E", "#F5F2EB", "#C8A458"

LOGO_PHANG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="112" fill="{NEN}"/>
  <rect x="8" y="8" width="496" height="496" rx="105" fill="none" stroke="{VIEN}" stroke-width="6"/>
  <g fill="{VANG}">
    <rect x="104" y="142" width="44" height="228" rx="4"/>
    <polygon points="262,142 300,142 230,370 186,370"/>
    <polygon points="262,142 300,142 408,370 362,370"/>
    <polygon points="104,248 348,248 360,284 104,284"/>
    <polygon points="281,92 302,124 260,124"/>
  </g>
</svg>"""


def _tim(mau: str) -> Path | None:
    ds = sorted(p for p in A.rglob(mau) if OUT not in p.parents)
    return ds[0] if ds else None


def _svg_png(svg: bytes, w: int | None, h: int | None = None) -> Image.Image:
    import cairosvg
    kw = ({"output_width": w} if w else {}) | ({"output_height": h} if h else {})
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg, **kw))).convert("RGBA")


def _nen(im: Image.Image, size: int) -> Image.Image:
    """Ảnh vuông ĐẶC #111111, không bo góc (iPhone / Android tự bo) — logo giữ nguyên, chỗ trong suốt thành nền đặc."""
    bg = Image.new("RGB", (size, size), NEN)
    x = im.resize((size, size), Image.LANCZOS)
    bg.paste(x, (0, 0), x)
    return bg


def _vuong(svg_bo: str) -> str:
    """Bản logo vuông đặc (bỏ bo góc + viền) cho icon điện thoại."""
    return (svg_bo.replace('rx="112"', 'rx="0"')
            .replace(f'<rect x="8" y="8" width="496" height="496" rx="105" fill="none" stroke="{VIEN}" stroke-width="6"/>', ""))


def _wordmark(icon: Image.Image, chu: str, phu: str) -> Image.Image:
    W, H = 1290, 300
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ic = icon.resize((252, 252), Image.LANCZOS)
    im.paste(ic, (24, 24), ic)
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(str(A / "fonts" / "BeVietnamPro-Bold.ttf"), 104)
    f2 = ImageFont.truetype(str(A / "fonts" / "BeVietnamPro-SemiBold.ttf"), 46)
    d.text((326, 52), "HOÀNG ANH", font=f1, fill=chu)
    x = 330
    for c in "COACHING":                                      # giãn chữ như bản cũ
        d.text((x, 186), c, font=f2, fill=phu)
        x += d.textlength(c, font=f2) + 30
    return im


def main() -> None:
    import json
    import shutil
    p512 = next((p for p in sorted(A.rglob("*_512.png")) if OUT not in p.parents and "pwa_solid" not in p.name), None)
    lockup, icon_svg = _tim("*_lockup.svg"), _tim("*_icon.svg")
    solid, iphone = _tim("*_pwa_solid_512.png"), _tim("*_iphone_180.png")
    if p512:
        icon = Image.open(p512).convert("RGBA").resize((512, 512), Image.LANCZOS)
        vuong = Image.open(solid).convert("RGB").resize((512, 512), Image.LANCZOS) if solid else _nen(icon, 512)
    elif icon_svg:
        icon = _svg_png(icon_svg.read_bytes(), 512)
        vuong = _nen(icon, 512)
    else:
        icon = _svg_png(LOGO_PHANG.encode(), 512)
        vuong = _svg_png(_vuong(LOGO_PHANG).encode(), 512).convert("RGB")
        (OUT / "logo.svg").write_text(LOGO_PHANG, encoding="utf-8")
    # ---- trong web (nền trong suốt, giữ bo góc của logo)
    icon.save(OUT / "logo-512-bo.png", optimize=True)                       # ảnh / PDF xuất cho khách
    icon.resize((256, 256), Image.LANCZOS).save(OUT / "logo_icon.png", optimize=True)   # st.logo icon_image + đăng nhập + loading
    icon.resize((64, 64), Image.LANCZOS).save(OUT / "favicon.png", optimize=True)       # page_icon + favicon tab
    if lockup:
        wm = _svg_png(lockup.read_bytes(), None, 256)
        (OUT / "lockup.svg").write_bytes(lockup.read_bytes())
    else:
        wm = _wordmark(icon, NGA, VANG)
    bb = wm.getbbox()                                                       # cắt khoảng trống thừa bên phải của lockup
    if bb:
        wm = wm.crop((0, 0, min(wm.width, bb[2] + 8), wm.height))
    if wm.height != 256:
        wm = wm.resize((round(wm.width * 256 / wm.height), 256), Image.LANCZOS)
    wm.save(OUT / "logo_sidebar.png", optimize=True)                        # st.logo (Sidebar) — cao 256 = 128 @2x
    wm.save(OUT / "wordmark-dark.png", optimize=True)
    _wordmark(icon, NEN, "#8A6E2F").save(OUT / "wordmark-light.png", optimize=True)
    # ---- icon điện thoại: vuông ĐẶC #111111, không bo góc
    vuong.save(OUT / "icon-512.png", optimize=True)
    vuong.save(OUT / "icon-512-sq.png", optimize=True)
    vuong.resize((192, 192), Image.LANCZOS).save(OUT / "icon-192.png", optimize=True)
    (Image.open(iphone).convert("RGB").resize((180, 180), Image.LANCZOS) if iphone
     else vuong.resize((180, 180), Image.LANCZOS)).save(OUT / "apple-touch-icon.png", optimize=True)
    # ---- static/ (Streamlit phục vụ ở /app/static/… đúng kiểu MIME) + manifest phá cache
    STATIC.mkdir(exist_ok=True)
    for f in ("apple-touch-icon.png", "icon-192.png", "icon-512.png", "favicon.png", "logo_icon.png"):
        shutil.copyfile(OUT / f, STATIC / f)
    base = "https://hoang-anh-coaching.streamlit.app/~/+/app/static/"   # Streamlit Cloud: static nằm dưới /~/+/
    man = {"name": "Hoàng Anh Coaching", "short_name": "HA Coaching",
           "description": "Giáo án, thực đơn, cardio và tiến độ — riêng cho khách của HLV Hoàng Anh",
           "id": "/", "start_url": "https://hoang-anh-coaching.streamlit.app/", "scope": "https://hoang-anh-coaching.streamlit.app/",
           "display": "standalone", "background_color": NEN, "theme_color": NEN,
           "icons": [{"src": f"{base}icon-192.png?v={V}", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                     {"src": f"{base}icon-512.png?v={V}", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    for d in (OUT, STATIC):
        (d / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Nguồn:", p512 or icon_svg or "logo HA phẳng dựng sẵn", "|", lockup or "wordmark dựng từ icon + chữ")


if __name__ == "__main__":
    sys.exit(main())
