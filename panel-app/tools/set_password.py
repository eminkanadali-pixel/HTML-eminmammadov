# -*- coding: utf-8 -*-
"""Panel parolunu təyin et, yarat və ya sil.

İstifadə (panel-app qovluğundan):
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py            # gizli
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py --visible  # görünən
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py --generate # təsadüfi
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\set_password.py --clear
"""

import argparse
import getpass
import secrets
import sys
from pathlib import Path

PANEL_APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PANEL_APP / "backend"))

from app import auth  # noqa: E402

MIN_LENGTH = 8


def read_secret(visible: bool) -> str:
    if visible:
        print("(Simvollar ekranda görünəcək.)")
        return input("Yeni parol: ")
    print("(Təhlükəsizlik üçün yazdığınız simvollar GÖRÜNMƏYƏCƏK — bu normaldır.)")
    print("(Heç nə görünmürsə, sadəcə yazıb Enter basın və ya --generate ilə təsadüfi parol yaradın.)")
    return getpass.getpass("Yeni parol: ")


def main() -> int:
    parser = argparse.ArgumentParser(description="Panel parolu")
    parser.add_argument("--clear", action="store_true", help="parolu sil (auth söndürülür)")
    parser.add_argument("--visible", action="store_true", help="yazdığını ekranda göstər")
    parser.add_argument("--generate", action="store_true", help="təsadüfi güclü parol yarat")
    parser.add_argument("--password", help="parolu argümentlə ver (test üçün)")
    args = parser.parse_args()

    if args.clear:
        print("Parol silindi." if auth.clear_password() else "Parol faylı yoxdur.")
        return 0

    if args.generate:
        password = secrets.token_urlsafe(12)
        auth.save_password(password)
        print("")
        print("Yaradılan parol:  " + password)
        print("Bu parolu indi qeyd edin — bir daha göstərilməyəcək.")
        print("Dəyişmək üçün: PAROL-TEYIN.bat")
        return 0

    password = args.password or read_secret(args.visible)
    if len(password) < MIN_LENGTH:
        print(f"Parol ən azı {MIN_LENGTH} simvol olmalıdır.")
        return 1
    if not args.password and not args.visible:
        again = getpass.getpass("Təkrar: ")
        if password != again:
            print("Parollar uyğun deyil.")
            return 1
    elif not args.password:
        again = input("Təkrar: ")
        if password != again:
            print("Parollar uyğun deyil.")
            return 1

    auth.save_password(password)
    print("OK — parol təyin edildi. İndi paneli açıb bu parolla daxil olun.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

