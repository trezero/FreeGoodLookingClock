#!/usr/bin/env bash
set -euo pipefail

clock_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
clock_url=http://127.0.0.1:8080/index.html
clock_title=FreeGoodLookingClock
clock_class_prefix=chrome-127.0.0.1__index.html-
clock_width=240
clock_height=105
clock_margin=4

find_browser() {
  local candidate
  for candidate in chromium chromium-browser google-chrome-stable google-chrome brave-browser; do
    if command -v "$candidate" >/dev/null 2>&1; then
      command -v "$candidate"
      return 0
    fi
  done
  return 1
}

browser=$(find_browser) || {
  notify-send "Clock" "Chromium or Chrome is required." 2>/dev/null || true
  printf 'Chromium or Chrome is required.\n' >&2
  exit 1
}

server_pid=
cleanup() {
  if [[ -n ${server_pid:-} ]]; then
    kill "$server_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

if ! curl --silent --fail --max-time 1 http://127.0.0.1:8080/health \
  | grep --quiet 'FreeGoodLookingClock'; then
  state_dir=${XDG_STATE_HOME:-"$HOME/.local/state"}/freegoodlookingclock
  mkdir -p "$state_dir"
  nohup python3 "$clock_root/clock-server.py" \
    >"$state_dir/server.log" 2>&1 </dev/null &
  server_pid=$!
  for _ in $(seq 1 30); do
    if curl --silent --fail --max-time 1 http://127.0.0.1:8080/health \
      | grep --quiet 'FreeGoodLookingClock'; then
      break
    fi
    sleep 0.1
  done
fi

if ! curl --silent --fail --max-time 1 http://127.0.0.1:8080/health \
  | grep --quiet 'FreeGoodLookingClock'; then
  notify-send "Clock" "Could not start: local port 8080 is unavailable." 2>/dev/null || true
  printf 'Could not start the clock server; port 8080 may already be in use.\n' >&2
  exit 1
fi

if [[ ! -f "$clock_root/ontop.cfg" ]]; then
  printf '1' >"$clock_root/ontop.cfg"
fi

data_dir=${XDG_DATA_HOME:-"$HOME/.local/share"}/freegoodlookingclock/chromium
mkdir -p "$data_dir"

clock_address=
browser_pid=
if [[ -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]] && command -v hyprctl >/dev/null 2>&1; then
  clock_address=$(hyprctl clients -j | jq -r \
    --arg title "$clock_title" --arg class_prefix "$clock_class_prefix" \
    '.[] | select(.title == $title and (.class | startswith($class_prefix))) | .address' \
    | head -n 1)
fi

if [[ -z "$clock_address" ]]; then
  "$browser" \
    --app="$clock_url" \
    --user-data-dir="$data_dir" \
    --no-first-run \
    --no-default-browser-check \
    --disable-session-crashed-bubble \
    >/dev/null 2>&1 &
  browser_pid=$!
fi

if [[ -z ${HYPRLAND_INSTANCE_SIGNATURE:-} ]] || ! command -v hyprctl >/dev/null 2>&1; then
  [[ -z "$browser_pid" ]] || wait "$browser_pid" || true
  exit 0
fi

if [[ -z "$clock_address" ]]; then
  for _ in $(seq 1 50); do
    clock_address=$(hyprctl clients -j | jq -r \
      --arg title "$clock_title" --arg class_prefix "$clock_class_prefix" \
      '.[] | select(.title == $title and (.class | startswith($class_prefix))) | .address' \
      | head -n 1)
    [[ -n "$clock_address" ]] && break
    sleep 0.1
  done
fi
if [[ -z "$clock_address" ]]; then
  [[ -z "$browser_pid" ]] || wait "$browser_pid" || true
  exit 0
fi

client=$(hyprctl clients -j | jq -c --arg address "$clock_address" \
  '.[] | select(.address == $address)')
monitor_id=$(jq -r '.monitor' <<<"$client")
monitor=$(hyprctl monitors -j | jq -c --argjson id "$monitor_id" \
  '.[] | select(.id == $id)')

monitor_x=$(jq -r '.x' <<<"$monitor")
monitor_y=$(jq -r '.y' <<<"$monitor")
monitor_width=$(jq -r '(.width / .scale) | floor' <<<"$monitor")
monitor_height=$(jq -r '(.height / .scale) | floor' <<<"$monitor")
reserved_bottom=$(jq -r '.reserved[3] // 0' <<<"$monitor")
clock_x=$((monitor_x + (monitor_width - clock_width) / 2))
clock_y=$((monitor_y + monitor_height - reserved_bottom - clock_height - clock_margin))
selector="address:$clock_address"

hyprctl dispatch "hl.dsp.window.float({ action = 'on', window = '$selector' })" >/dev/null
hyprctl dispatch "hl.dsp.window.resize({ x = $clock_width, y = $clock_height, relative = false, window = '$selector' })" >/dev/null
hyprctl dispatch "hl.dsp.window.move({ x = $clock_x, y = $clock_y, relative = false, window = '$selector' })" >/dev/null

if [[ $(tr -d '[:space:]' <"$clock_root/ontop.cfg") != 0 ]]; then
  hyprctl dispatch "hl.dsp.window.pin({ action = 'on', window = '$selector' })" >/dev/null
  hyprctl dispatch "hl.dsp.window.alter_zorder({ mode = 'top', window = '$selector' })" >/dev/null
fi

if [[ -n "$browser_pid" ]]; then
  wait "$browser_pid" || true
elif [[ -n "$server_pid" ]]; then
  while hyprctl clients -j | jq -e --arg address "$clock_address" \
    '.[] | select(.address == $address)' >/dev/null; do
    sleep 1
  done
fi
