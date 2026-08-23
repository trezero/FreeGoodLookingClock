#!/usr/bin/env bash
set -euo pipefail

clock_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
applications_dir=${XDG_DATA_HOME:-"$HOME/.local/share"}/applications
desktop_file="$applications_dir/freegoodlookingclock.desktop"

mkdir -p "$applications_dir"
escaped_root=${clock_root// /\\ }

{
  printf '%s\n' '[Desktop Entry]'
  printf '%s\n' 'Type=Application'
  printf '%s\n' 'Name=Clock'
  printf '%s\n' 'Comment=Bottom-center always-on-top desktop clock'
  printf 'Exec=%s/clock.sh\n' "$escaped_root"
  printf 'Icon=%s/icons/icon-512.png\n' "$escaped_root"
  printf '%s\n' 'Terminal=false'
  printf '%s\n' 'Categories=Utility;Clock;'
  printf '%s\n' 'StartupNotify=false'
} >"$desktop_file"

chmod +x "$clock_root/clock.sh" "$clock_root/clock-server.py" \
  "$clock_root/update_background.py" "$desktop_file"
command -v update-desktop-database >/dev/null 2>&1 \
  && update-desktop-database "$applications_dir" >/dev/null 2>&1 || true

printf 'Installed Clock launcher: %s\n' "$desktop_file"
printf 'Run it from the app launcher or with: %s/clock.sh\n' "$clock_root"
