# Changelog

## 2.5.3 (2026-12-06)
- **Manual mode** on the Raspberry Pi: `menu-kiosk start` runs the menu just this time (status and QR code in the terminal, then Enter opens it full screen) and `menu-kiosk stop` stops it. Nothing changes at boot.
- `menu-kiosk status` now says which mode is active: KIOSK, MANUAL or OFF.

## 2.5.2 (2026-12-06)
- `menu-kiosk status` shows the phone and TV addresses with a QR code to scan; the installer and `menu-kiosk on` show it too.
- `menu-kiosk uninstall` removes everything, including the saved menu.
- Kiosk browser runs with graphics acceleration off, which fixes a white screen on the Raspberry Pi 3.

## 2.5.1 (2026-12-06)
- **Raspberry Pi kiosk that turns on and off** (`pi/` folder) for a Pi that also does other jobs, such as Pi-hole. `sudo sh pi/install.sh` copies the app without changing the network, the Pi's name or the desktop. `menu-kiosk on` shows the menu full screen at every boot with only power and HDMI; `menu-kiosk off` stops it and puts things back. See `pi/README.txt`.
- Works on Raspbian Buster and newer (Python 3.7 or later).

## 2.5 (2026-11-28)
- **Allergen and vegan symbols** (optional, off by default): gluten, milk, eggs, tree nuts, peanuts, soy, sesame, fish, and vegan. Small, muted line icons next to item names; set per item in the Items tab.
- A key at the bottom of the TV explains only the symbols in use, with an editable note ("Please ask us about allergens.").
- Icons are built in, so they look the same on every computer.

## 2.4 (2026-11-28)
- **Sold-out wording** is now editable (Sold out, Gone for today, or your own words).
- **"Few left" state:** switch the Service tab to "Tap = few left" to tag an item with "Almost gone" (wording editable). Resets at midnight with sold-out items.
- **Kosher options:** a kosher line under the date (off by default, wording editable) and D (dairy) / P (parve) marks per item, with an automatic legend.
- **Section hours:** show a section only at certain times, for example Lunch 11:00 to 15:00.
- **Message screen:** replace the menu with a full-screen message (closures, holidays, private events).
- **Price style:** show 5.00 or 5 (7.50 stays 7.50).

## 2.3 (2026-11-28)
- **PIN on by default.** The starting PIN is 2468. Each phone enters it once on a new PIN screen and remembers it.
- **Security settings on the phone** (Settings › Security): change the PIN, turn it off, and choose whether it's needed for every change (default) or only for prices, items and settings.
- After 5 wrong PIN tries, that phone has to wait 5 minutes.
- A banner reminds you while the PIN is still the default.
- The setup Wi-Fi password is only shared while the setup Wi-Fi is actually running.
- **User guide** at `/guide` on the board, linked from Settings › Help, and included as `USER-GUIDE.html`.
- Fixed: on Windows, the Settings tab could fail to open.
- Zip files now include the version number in their name.

## 2.2 (2026-11-28)
- **A full sample menu** as the starting menu (a typical day switched on; special-order cakes saved but off).
- **Three new themes** (Blush, Noir, Midnight) for seven in total, and **three layouts**: Cards, Classic, Bistro.
- **Logo** in the top left or right corner, with logo upload from the phone.
- **Email sign-up QR code** in the bottom corner, with editable wording and link.

## 2.1 (2026-11-28)
- **Wi-Fi setup from the TV.** With no network, the board starts its own setup Wi-Fi and the TV shows QR codes to join it and choose the shop Wi-Fi from a phone.
- Automatic recovery: falls back to the setup Wi-Fi after 3 minutes offline, retries the saved Wi-Fi every 10 minutes.
- "Connected!" screen with the phone QR code and the Wi-Fi name to use.
- Every QR code on the TV names the Wi-Fi the phone must be on.
- Daily menu backups (14 days), automatic restore of a damaged menu file, download and restore from the phone.
- Item labels: New, Favorite, Seasonal.
- TV page refreshes itself overnight.
- Installer asks for time zone and network name, turns on security updates, and limits log size.

## 2.0 (2026-11-28)
- **Settings on the phone:** four themes, accent color, text size, columns, sold-out style, descriptions, date, $ signs.
- Sideways (tall) TVs and an edge margin for TVs that cut off the edges.
- Editable shop name, tagline, footer lines and an announcement banner.
- Screen schedule to blank the TV after hours.
- QR code shown on the TV at startup and on demand.
- **Items tab:** descriptions, reordering, and category add, rename, reorder and delete.
- Fonts bundled, so it works without internet.
- **Linux installer** for Armbian, Raspberry Pi OS, Debian and Ubuntu: starts at boot, full-screen on the TV, no desktop needed.
- `start-tv-windows.bat` for a Windows PC plugged into the TV.

## 1.1 (2026-11-28)
- QR code in the server window and on the start page to open the phone controls.
- Optional PIN for price and item changes (`--set-pin`, `set-pin.bat`).
- Clearer startup instructions.

## 1.0 (2026-11-28)
- First working version: TV page, phone controls (Service, Today, Prices, Settings), live updates over the local network, sold-out with undo, midnight reset.
