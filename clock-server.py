#!/usr/bin/env python3
"""Small cross-platform HTTP server for the clock's Linux launcher."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from update_background import update_daily_background


ROOT = Path(__file__).resolve().parent
ONTOP_PATH = ROOT / "ontop.cfg"
CLOCK_TITLE = "FreeGoodLookingClock"
CLOCK_CLASS_PREFIX = "chrome-127.0.0.1__index.html-"


def hyprland_set_on_top(enabled: bool) -> None:
    """Apply the requested pin state to every running clock window."""
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return

    try:
        result = subprocess.run(
            ["hyprctl", "clients", "-j"],
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        )
        clients = json.loads(result.stdout)
    except (FileNotFoundError, subprocess.SubprocessError, json.JSONDecodeError):
        return

    action = "on" if enabled else "off"
    for client in clients:
        if (
            client.get("title") != CLOCK_TITLE
            or not client.get("class", "").startswith(CLOCK_CLASS_PREFIX)
            or bool(client.get("pinned")) == enabled
        ):
            continue
        address = client.get("address")
        if not address:
            continue
        selector = f"address:{address}"
        subprocess.run(
            [
                "hyprctl",
                "dispatch",
                f"hl.dsp.window.pin({{ action = '{action}', window = '{selector}' }})",
            ],
            check=False,
            capture_output=True,
            timeout=2,
        )
        if enabled:
            subprocess.run(
                [
                    "hyprctl",
                    "dispatch",
                    "hl.dsp.window.alter_zorder({ "
                    f"mode = 'top', window = '{selector}' }})",
                ],
                check=False,
                capture_output=True,
                timeout=2,
            )


def hyprland_set_opacity(opacity: float, hover_aware: bool = False) -> None:
    """Set exact opacity on every running clock window."""
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return

    try:
        result = subprocess.run(
            ["hyprctl", "clients", "-j"],
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        )
        clients = json.loads(result.stdout)
    except (FileNotFoundError, subprocess.SubprocessError, json.JSONDecodeError):
        return

    cursor = None
    if hover_aware:
        try:
            cursor_result = subprocess.run(
                ["hyprctl", "cursorpos"],
                check=True,
                capture_output=True,
                text=True,
                timeout=2,
            )
            match = re.fullmatch(r"\s*(-?\d+)\s*,\s*(-?\d+)\s*", cursor_result.stdout)
            if match:
                cursor = (int(match.group(1)), int(match.group(2)))
        except (FileNotFoundError, subprocess.SubprocessError):
            pass

    for client in clients:
        if (
            client.get("title") != CLOCK_TITLE
            or not client.get("class", "").startswith(CLOCK_CLASS_PREFIX)
        ):
            continue
        address = client.get("address")
        if not address:
            continue
        target_opacity = opacity
        if cursor is not None:
            x, y = client.get("at", (0, 0))
            width, height = client.get("size", (0, 0))
            cursor_x, cursor_y = cursor
            target_opacity = 1.0 if (
                x <= cursor_x < x + width and y <= cursor_y < y + height
            ) else 0.2
        selector = f"address:{address}"
        opacity_properties = (
            ("opacity_override", "true"),
            ("opacity_inactive_override", "true"),
            ("opacity_fullscreen_override", "true"),
            ("opacity", str(target_opacity)),
            ("opacity_inactive", str(target_opacity)),
            ("opacity_fullscreen", str(target_opacity)),
        )
        for prop, value in opacity_properties:
            subprocess.run(
                [
                    "hyprctl",
                    "dispatch",
                    "hl.dsp.window.set_prop({ "
                    f"prop = '{prop}', value = '{value}', window = '{selector}' }})",
                ],
                check=False,
                capture_output=True,
                timeout=2,
            )


class ClockRequestHandler(SimpleHTTPRequestHandler):
    server_version = "FreeGoodLookingClock/1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path.split("?", 1)[0] == "/health":
            body = b'{"app":"FreeGoodLookingClock"}'
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        path = self.path.split("?", 1)[0]
        if path == "/refresh-background":
            success, message = update_daily_background(force=True)
            body = json.dumps({"status": "ok" if success else "error", "message": message}).encode()
            self.send_response(HTTPStatus.OK if success else HTTPStatus.BAD_GATEWAY)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path not in ("/save-ontop", "/set-opacity"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1024:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if path == "/save-ontop":
                if type(payload.get("enabled")) is not bool:
                    raise ValueError
            else:
                opacity = float(payload.get("opacity"))
                if opacity not in (0.2, 1.0):
                    raise ValueError
                hover_aware = payload.get("hoverAware", False)
                if type(hover_aware) is not bool:
                    raise ValueError
        except (TypeError, ValueError, json.JSONDecodeError):
            self.send_error(HTTPStatus.BAD_REQUEST, "Invalid setting")
            return

        if path == "/save-ontop":
            enabled = payload["enabled"]
            ONTOP_PATH.write_text("1" if enabled else "0", encoding="ascii")
            hyprland_set_on_top(enabled)
        else:
            hyprland_set_opacity(opacity, hover_aware)

        body = b'{"status":"ok"}'
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        if os.environ.get("CLOCK_SERVER_VERBOSE"):
            super().log_message(format, *args)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve FreeGoodLookingClock locally")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), ClockRequestHandler)
    threading.Thread(target=update_daily_background, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
