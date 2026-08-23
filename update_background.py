#!/usr/bin/env python3
"""Download Bing's current daily image using only the Python standard library."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import date
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
IMAGE_DIR = ROOT / "images"
TARGET = IMAGE_DIR / "today.jpg"
MARKER = IMAGE_DIR / ".lastupdate"
ATTRIBUTION = IMAGE_DIR / "today.txt"
API_URL = "https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=en-US"
MAX_IMAGE_BYTES = 20 * 1024 * 1024


def fetch(url: str, timeout: int = 20) -> bytes:
    request = Request(url, headers={"User-Agent": "FreeGoodLookingClock/1"})
    with urlopen(request, timeout=timeout) as response:
        return response.read(MAX_IMAGE_BYTES + 1)


def update_daily_background(force: bool = False) -> tuple[bool, str]:
    today = date.today().isoformat()
    if (
        not force
        and TARGET.is_file()
        and MARKER.is_file()
        and MARKER.read_text(encoding="ascii").strip() == today
    ):
        return True, "already current"

    try:
        payload = json.loads(fetch(API_URL).decode("utf-8"))
        image = payload["images"][0]
        url_base = image["urlbase"]
        if not isinstance(url_base, str) or not url_base.startswith("/"):
            raise ValueError("invalid image URL")
        image_bytes = fetch(f"https://www.bing.com{url_base}_1920x1080.jpg", timeout=25)
        if len(image_bytes) > MAX_IMAGE_BYTES or not image_bytes.startswith(b"\xff\xd8"):
            raise ValueError("invalid image response")
    except (KeyError, IndexError, TypeError, ValueError, URLError, TimeoutError, json.JSONDecodeError) as error:
        return False, str(error)

    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="clock-background-", suffix=".jpg", dir=IMAGE_DIR)
    try:
        with os.fdopen(fd, "wb") as temporary:
            temporary.write(image_bytes)
        os.replace(temp_name, TARGET)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)

    MARKER.write_text(today, encoding="ascii")
    ATTRIBUTION.write_text(str(image.get("copyright", "Bing daily image")), encoding="utf-8")
    return True, "updated"


def main() -> int:
    parser = argparse.ArgumentParser(description="Download the clock's daily background")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    success, message = update_daily_background(args.force)
    print(message)
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
