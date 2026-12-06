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
A, OUT = ROOT / "assets", ROOT / "assets" / "app"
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


def _svg_png(svg: bytes, w: int, h: int | None = None) -> Image.Image:
    import cairosvg
    kw = {"output_width": w} | ({"output_height": h} if h else {})
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg, **kw))).convert("RGBA")


def _nen(im: Image.Image, size: int) -> Image.Image:
    """Ảnh vuông không trong suốt (iOS tô đen chỗ trong suốt) — đặt lên nền #111111."""
    bg = Image.new("RGB", (size, size), NEN)
    x = im.resize((size, size), Image.LANCZOS)
    bg.paste(x, (0, 0), x)
    return bg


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
    p512, lockup, icon_svg = _tim("*_512.png"), _tim("*_lockup.svg"), _tim("*_icon.svg")
    if p512:
        icon = Image.open(p512).convert("RGBA").resize((512, 512), Image.LANCZOS)
    elif icon_svg:
        icon = _svg_png(icon_svg.read_bytes(), 512)
    else:
        icon = _svg_png(LOGO_PHANG.encode(), 512)
        (OUT / "logo.svg").write_text(LOGO_PHANG, encoding="utf-8")
    icon.save(OUT / "icon-512.png", optimize=True)
    _nen(icon, 512).save(OUT / "icon-512-sq.png", optimize=True)
    icon.resize((192, 192), Image.LANCZOS).save(OUT / "icon-192.png", optimize=True)
    _nen(icon, 180).save(OUT / "apple-touch-icon.png", optimize=True)
    icon.resize((64, 64), Image.LANCZOS).save(OUT / "favicon.png", optimize=True)
    if lockup:                                                # lockup có sẵn chữ → dùng nguyên cho nền tối
        wm = _svg_png(lockup.read_bytes(), 1290)
        wm.save(OUT / "wordmark-dark.png", optimize=True)
        (OUT / "lockup.svg").write_bytes(lockup.read_bytes())
    else:
        _wordmark(icon, NGA, VANG).save(OUT / "wordmark-dark.png", optimize=True)
    _wordmark(icon, NEN, "#8A6E2F").save(OUT / "wordmark-light.png", optimize=True)
    print("Nguồn:", p512 or icon_svg or "logo HA phẳng dựng sẵn", "|", lockup or "wordmark dựng từ icon + chữ")


if __name__ == "__main__":
    sys.exit(main())
