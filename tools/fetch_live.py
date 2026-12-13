# -*- coding: utf-8 -*-
"""DEPRECATED köhnə giriş nöqtəsi.

Tarixi uyğunluq üçün saxlanılır: əsl iş `fetch_all.py`-dədir.
Köhnə `fetch_live.py` pipeline-ı `tools/_legacy/fetch_live.py`-ə arxivlənib.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fetch_all import main  # noqa: E402


if __name__ == "__main__":
    print("QEYD: fetch_live.py köhnəlmişdir; fetch_all.py işə salınır.")
    raise SystemExit(main())
