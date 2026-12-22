# Hoàng Anh Coaching v4.2 — chạy bởi GitHub Actions 21h30: email tổng kết ngày cho HLV.
# python -m scripts.mail_ngay   (cần SHEETS_WEBAPP_URL, SHEETS_TOKEN)
from __future__ import annotations

import sys
from datetime import timedelta

from core import db, mail


def main() -> int:
    if not db._url():
        print("Thiếu SHEETS_WEBAPP_URL / SHEETS_TOKEN trong GitHub Secrets — bỏ qua.")
        return 0
    if not mail.cai_dat()["cuoi_ngay"]:
        print("HLV đã tắt tổng kết cuối ngày — bỏ qua.")
        return 0
    luc = db.now_vn()
    hom = luc.date() - timedelta(days=1) if luc.hour < 12 else luc.date()   # GitHub hay chạy trễ qua nửa đêm
    ok, m = mail.gui(*mail.tong_ket_ngay(hom))
    print(("Đã gửi tổng kết → " if ok else "Chưa gửi được: ") + m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
