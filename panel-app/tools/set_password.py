# -*- coding: utf-8 -*-
"""Panel parolunu təyin et və ya sil.

İstifadə (panel-app qovluğundan):
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py --clear
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py --password test1234
"""

import argparse
import getpass
import sys
from pathlib import Path

PANEL_APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PANEL_APP / "backend"))

from app import auth  # noqa: E402

MIN_LENGTH = 8


def main() -> int:
    parser = argparse.ArgumentParser(description="Panel parolu")
    parser.add_argument("--clear", action="store_true", help="parolu sil (auth söndürülür)")
    parser.add_argument("--password", help="parolu argümentlə ver (test üçün)")
    args = parser.parse_args()

    if args.clear:
        print("Parol silindi." if auth.clear_password() else "Parol faylı yoxdur.")
        return 0

    password = args.password or getpass.getpass("Yeni parol: ")
    if len(password) < MIN_LENGTH:
        print(f"Parol ən azı {MIN_LENGTH} simvol olmalıdır.")
        return 1
    if not args.password:
        again = getpass.getpass("Təkrar: ")
        if password != again:
            print("Parollar uyğun deyil.")
            return 1

    auth.save_password(password)
    print("OK — parol təyin edildi. Backend-i yenidən başladın.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
