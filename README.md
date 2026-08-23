<div align="center">

<img src="icons/icon-512.png" width="116" alt="Clock app icon" />

# Clock

**A clean, modern desktop clock for Windows and Omarchy — with a fresh, bright wallpaper every day.**
Lightweight, ad-free, fully local, and dependency-free.

![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Omarchy-0078D6)
![Built with](https://img.shields.io/badge/built%20with-HTML%20%C2%B7%20CSS%20%C2%B7%20JS-e34f26)
![Dependencies](https://img.shields.io/badge/dependencies-none-2ea44f)
![No ads](https://img.shields.io/badge/ads%20%C2%B7%20tracking-none-2ea44f)
![License](https://img.shields.io/badge/license-MIT-blue)

<br/>

<img src="assets/screenshot.png" width="760" alt="The clock showing a frosted card with white digits over a bright daily photo" />

</div>

---

A tiny, self-contained desktop clock that looks great and gets out of your way. It opens in
its own chromeless window, always in the same spot, and shows a crisp time over a fresh
photo each day — readable on any background thanks to a frosted glass card behind the
numbers. No ads, no accounts, no telemetry, no install bloat.

> Inspired by the look of apps like *Alarm Clock HD*, rebuilt from scratch as something
> small you fully own — just HTML, CSS, and JavaScript, with small native launchers for
> Windows and Linux.

## ✨ Features

- 🕒 **Elegant, legible face** — thin modern digits, AM/PM and seconds to the side, full date below
- 🪟 **Frosted glass card** keeps the numbers crisp white over *any* background
- 🌄 **A new background every day** — auto-downloaded from Bing's photo-of-the-day and
  auto-picked for brightness & vividness
- 📌 **Always opens in the same place & size** — fixed placement on Windows and bottom-center on Omarchy
- ⬆️ **Optional always-on-top mode** — enabled by default and switchable while the clock is running
- 🎨 **Themes** — cycle the daily photo and five built-in gradients, or drop in your own photo
- ⏱️ **12/24-hour** and **show/hide seconds** toggles
- 🖥️ **Chromeless window** — no tabs, no address bar; double-click or press <kbd>F</kbd> for fullscreen
- 🔌 **Works offline** and keeps the last photo when there's no internet
- 🪶 **No build dependencies** — uses Edge on Windows or the standard Chromium/Python tools on Omarchy
- 🚫 **Private** — everything runs locally; no ads, accounts, or tracking

## 🚀 Quick start

> **Requirements:** Windows 10/11 with Microsoft Edge. That's it — no Python, Node, or admin rights.

1. **Download** this folder onto your PC (anywhere).
2. **Double-click `install.bat`.**
3. Answer three quick questions — where it should sit, launch-at-login, and daily photos.

You'll get a **Clock** shortcut on your Desktop. Open it and you're done. 🎉

### Omarchy / Hyprland

The Linux launcher uses Chromium's app mode and Hyprland's native window controls. It
accounts for display scaling, places the compact 240×105 clock at the bottom center,
floats it, and pins it above other applications.

```bash
./install-linux.sh
./clock.sh
```

`install-linux.sh` adds **Clock** to the application launcher. It requires Chromium,
Python 3, `curl`, `jq`, and Hyprland; these are included in a standard Omarchy install.
On Linux, the current Bing daily image downloads automatically at launch; click
**Daily** in the gear menu to select it and fetch a fresh copy immediately.

<details>
<summary>Prefer not to install? Just run it.</summary>

Double-click `start.bat` to serve the clock at `http://localhost:8080/` in your normal
browser, then press <kbd>F</kbd> for fullscreen. (Installing is recommended — it gives you
the chromeless, fixed-position window.)
</details>

## ⚙️ Configuration

### Move or resize the window
Edit **`window.cfg`** — four lines: `X`, `Y`, `Width`, `Height` (screen pixels) — then
relaunch. Or just re-run `install.bat` and pick a placement preset. On Omarchy, edit the
`clock_width`, `clock_height`, and `clock_margin` values near the top of `clock.sh`.

### Daily backgrounds
A fresh photo lands in `images/today.jpg` automatically:

- **Refreshes** at login, every day at **6:30 AM** (a Windows scheduled task), at local
  midnight, and whenever you focus the window.
- **Smart pick** — it scores Bing's last ~8 wallpapers for brightness and color and keeps the most vivid.
- **Get one now:** `powershell -ExecutionPolicy Bypass -File update-background.ps1 -Force`
- **Don't want photos?** Click **Theme** to switch to a gradient — it sticks.

### Themes & your own photo
Click the gear in the top-right corner to reveal the controls. **Theme** cycles daily-photo →
gradients, **Photo** loads your own image, and **12h/24h**, **Sec**, **Full**, and **Top**
control the clock format, seconds, fullscreen mode, and always-on-top mode.

### Always on top
The clock stays above other windows by default. Open the gear menu and click **Top** to
turn that behavior on or off immediately. The preference is stored locally in `ontop.cfg`
and survives restarts.

### Hover transparency (Omarchy)
Click **Fade** in the gear menu to make the clock 80% transparent while idle. It becomes
fully opaque while the pointer is over it, then fades again when the pointer leaves.
The preference is saved in the browser profile.

## 🧠 How it works

No framework, no build step. The clock is a plain web page; a few small scripts make it
feel like a native app:

| Piece | Role |
|------|------|
| **Web app** (`index.html` · `style.css` · `app.js`) | The clock UI and logic |
| **`server.ps1`** | A dependency-free local server on `127.0.0.1:8080` that serves the app and saves native window preferences (no Python/Node) |
| **`clock.vbs`** | Launches Edge in *app mode* in a dedicated profile, pins window position & size, and starts the native always-on-top helper with no visible console |
| **`set-ontop.ps1`** | Applies `ontop.cfg` to the native Edge app window while the clock is running |
| **`clock.sh`** | Launches Chromium and applies scale-aware bottom-center placement through Hyprland |
| **`clock-server.py`** | Serves the Linux app and applies changes from the native always-on-top toggle |
| **`update_background.py`** | Downloads the current Bing daily image on Linux with no extra packages |
| **`install-linux.sh`** | Adds the clock to the Linux application launcher |
| **`sw.js`** | Service worker for offline use |
| **`update-background.ps1`** | Downloads & scores the daily photo |

Because the clock runs in its **own Edge profile**, the `--window-position`/`--window-size`
flags are honored on every launch — that's the trick that keeps it from ever drifting.

## 📁 Project structure

```
FreeGoodLookingClock/
├─ install.bat / install.ps1      ← setup wizard
├─ uninstall.bat / uninstall.ps1  ← clean removal
├─ clock.vbs                      ← everyday launcher (chromeless, fixed position)
├─ window.cfg                     ← window X / Y / W / H
├─ ontop.cfg                      ← local always-on-top preference (created at runtime)
├─ server.ps1                     ← tiny local server (no dependencies)
├─ set-ontop.ps1                  ← native always-on-top helper
├─ update-background.ps1          ← daily photo downloader + scorer
├─ install-linux.sh               ← Omarchy application-launcher installer
├─ clock.sh                       ← Omarchy launcher and Hyprland placement
├─ clock-server.py                ← Linux server and always-on-top bridge
├─ update_background.py           ← Linux daily-background downloader
├─ index.html · style.css · app.js
├─ manifest.webmanifest · sw.js   ← PWA metadata + offline cache
├─ icons/                         ← app icons
└─ images/today.jpg               ← current background (overwritten daily)
```

## 🗑️ Uninstall

**Double-click `uninstall.bat`.** It stops the clock and server, removes the Desktop &
Startup shortcuts, removes the daily task, and deletes the Edge profile — then leaves the
folder for you to delete. Run `uninstall.ps1 -DryRun` first to preview, or `-KeepProfile`
to keep your settings.

## 🛠️ Built with

Plain **HTML · CSS · JavaScript**, with tiny native launchers for Windows and Linux. No
frameworks, no bundler, no `node_modules`.

## 📄 License

[MIT](LICENSE) © 2026 Jason Perr — do whatever you like; attribution appreciated.
