# Cafe menu board

A live digital menu for small shops. The menu goes on a TV and you run it from your phone. No accounts, no cloud and no monthly fee: one small Python program on a PC or a Raspberry Pi serves everything over the shop's Wi-Fi.

![The menu board on a TV, with the phone controls beside it](images/mockup-counter.jpg)

*"Sunday Crumb" is a made-up bakery, and the menu is sample content.*

## Why I built it

A small bakery took down its printed menu signs because the menu changed too often. Most digital signage services charge monthly fees and come with complicated apps. I wanted something a shop owner could run on hardware they already have and update in two taps between customers. I built it with AI coding assistance (Claude), iterating from that real request to version 2.5.

## Screens

| Cards layout | Bistro layout | Classic layout |
|---|---|---|
| ![Cards layout, rose theme](images/tv-cards-rose.jpg) | ![Bistro layout, noir theme](images/tv-bistro-noir.jpg) | ![Classic layout, chalk theme](images/tv-classic-chalk.jpg) |

| Service (tap = sold out) | Today's lineup | Items and prices | Settings |
|---|---|---|---|
| ![Service tab](images/phone-service.jpg) | ![Today tab](images/phone-today.jpg) | ![Items tab](images/phone-items.jpg) | ![Settings tab](images/phone-settings.jpg) |

## Use cases

- **Bakery or cafe:** check off the day's bake in the morning, then tap items as they sell out. Sold-out items come back at midnight on their own.
- **Coffee cart or farmers market stand:** a small board behind a portable screen, set up from the TV's own Wi-Fi QR codes.
- **Food truck:** today's specials and prices in the window, with section hours (for example lunch from 11 to 3).
- **Office or school cafeteria:** a weekly menu that staff update from a phone without IT, plus allergen symbols.
- **Taproom or bar:** the tap list, with "few left" tags and sold-out kegs crossed off.
- **Community events and fundraisers:** a bake sale or concession stand price board that volunteers can update. Kosher D/P marks are built in for community events that need them.

---

## How it works

A live menu for a TV, controlled from a phone. One small Python program runs on a computer at the shop: a Windows PC, or a small Linux board such as an Orange Pi or Raspberry Pi behind the TV. It serves two pages over the shop Wi-Fi:

- **TV screen:** `http://localhost:8080/tv` on the computer that drives the TV
- **Phone controls:** `http://<computer's address>:8080/control` on any phone on the same Wi-Fi

No accounts, no cloud, no monthly cost, and it keeps working if the internet goes down (fonts are included). Only Python 3.7 or newer is needed. The menu is saved in `data/menu.json`.

## After setup, it looks after itself

- **Plug in and go.** Power on the board and the menu fills the TV. No keyboard, mouse or login.
- **Wi-Fi setup on the TV.** If the board isn't on Wi-Fi, the TV shows two QR codes: join the board's own setup Wi-Fi, then choose the shop's Wi-Fi and type its password on the phone. The TV confirms, then shows the QR code for the phone controls and the Wi-Fi name the phone must be on.
- **Wi-Fi trouble fixes itself.** If the Wi-Fi drops for 3 minutes, the menu stays on screen and a small card shows how to reach the board through its setup Wi-Fi. Every 10 minutes it tries the saved Wi-Fi again. A new shop password? Settings › Change Wi-Fi network, or just let it fall back.
- **Phone address follows the network.** QR codes on the TV always show the board's current address and Wi-Fi name.
- **The menu is protected.** Saved safely on every change, copied every day for two weeks, restored automatically if the file is ever damaged (for example by a power cut). Settings › Backup downloads a copy to the phone and can restore it.
- **Fresh every day.** Sold-out items come back at midnight, the TV page refreshes itself overnight, and the server and screen restart on their own if anything crashes.
- **Updates and wear.** Security updates install automatically; logs are capped so the SD card lasts.

## What the phone can do

- **Service:** tap an item to mark it sold out (the TV wording is up to you), tap again to bring it back. Switch to "Tap = few left" to tag items that are almost gone. Undo shows for 5 seconds.
- **Today:** check what's in the case this morning, or use "Bring back sold-out", "Everything on" and "Clear all".
- **Items:** change names, prices and short descriptions; add a label (New, Favorite, Seasonal) or a kosher D/P mark; set hours for a section (for example Lunch 11:00 to 15:00); add, delete and reorder items; add, rename, reorder and delete categories.
- **Settings:**
  - Look: seven themes (Rose, Blush, Ivory, Noir, Midnight, Chalk, White), three layouts (Cards, Classic, Bistro), your own accent color, text size, number of columns, cross out or hide sold-out items, show or hide descriptions, the date and "$" signs.
  - Wording on the TV: sold-out and few-left wording, and 5.00 or 5 for prices.
  - Kosher: the kosher line under the date and the D/P marks.
  - Allergens: optional small symbols (gluten, milk, eggs, tree nuts, peanuts, soy, sesame, fish, vegan) set per item, with a key at the bottom of the TV.
  - Message screen: a full-screen message instead of the menu (closures, holidays).
  - Fit the screen: wide or sideways (tall) TV, and an edge margin for TVs that cut off the edges.
  - Logo: top left, top right or off, and you can upload a different logo.
  - Email sign-up QR code: a small code in the bottom corner that opens the shop's sign-up page (link and wording editable).
  - Words on the screen: shop name, the line under it, both footer lines, and an announcement banner you can switch on and off.
  - Screen schedule: blank the screen after hours.
  - Wi-Fi (on a board): see the current network, or change it.
  - Phone access: show the QR code on the TV, and whether it appears when the TV starts.
  - Backup: download the menu, or restore it from a file.
- Sold-out items come back automatically at midnight. The TV picks the column count and text size so everything fits as large as possible.

## PIN

The PIN is **on from the start: 2468**. Each phone enters it once and remembers it. Change it on day one, since every copy of this app starts with the same PIN:

- **On the phone:** Settings › Security › Change the PIN. You can also turn it off there, or choose whether it's needed for **every change** (default) or only for prices, items and settings.
- **Windows:** double-click `set-pin.bat` (leave it blank to turn the PIN off).
- **Command line:** `python3 server.py --set-pin 1234` (Windows: `py server.py --set-pin 1234`), or `--clear-pin`. On a Linux board: `sudo -u <your user> python3 /opt/menu-board/server.py --set-pin 1234`.

After 5 wrong tries a phone has to wait 5 minutes. Changes take effect right away, even while the board is running.

## User guide

Open `USER-GUIDE.html` in this folder, or `http://<board address>:8080/guide` from any phone (also linked in Settings › Help). `CHANGELOG.md` lists what changed in each version.

## Windows PC

1. Install Python from python.org (check "Add python.exe to PATH").
2. Unzip this folder and double-click `start-windows.bat`. Keep the window open. It shows the phone address and a QR code.
3. If Windows Firewall asks about Python, allow it on Private networks.
4. Scan the QR code with the phone (or type the address), then Add to Home Screen.
5. Show the TV page:
   - **Chromecast:** open `http://localhost:8080/tv` in Chrome, ⋮ › Cast › Sources › Cast tab, then F11.
   - **Roku:** Windows + K › pick the Roku › Extend, drag the TV page onto it, F11.
   - **Mini PC plugged into the TV:** double-click `start-tv-windows.bat` (opens the TV page full-screen in Edge; Alt+F4 closes it).

## Raspberry Pi that also does other jobs (Pi-hole and so on)

Use the `pi/` folder instead of `linux/`: `sudo sh pi/install.sh`, then `menu-kiosk on` or `menu-kiosk off`. It keeps your desktop and network settings. Steps are in `pi/README.txt`.

## Small Linux board behind the TV (Orange Pi, Raspberry Pi, Radxa)

The installer works on Debian-family systems: Armbian, DietPi, Raspberry Pi OS, Debian, Ubuntu. It installs Python, Chromium and the tiny "cage" kiosk display, so no desktop is needed. At boot the board starts the menu server and shows the menu full-screen on the TV.

You'll need: the board, a microSD card (16 GB or more, A1 rated), the board's 5 V power adapter, a micro-HDMI or mini-HDMI to HDMI cable (whichever the board has), and a USB keyboard for setup (an Orange Pi Zero 2W needs a USB-C to USB-A adapter for it).

1. **Flash the system.** Download the Debian "minimal" (or "server/CLI") image for your board from armbian.com (or the Raspberry Pi Imager for a Raspberry Pi). Write it to the microSD card with balenaEtcher or Raspberry Pi Imager.
2. **Boot on the TV.** Insert the card, connect HDMI to the TV and plug in the keyboard, then power on. Follow the first-boot prompts on the TV: set a password, create a user, choose your time zone (important for the midnight reset and schedule).
3. **Get it online for the install.** Plug in a network cable if you can. Otherwise connect Wi-Fi now: Armbian asks during first boot, or run `sudo nmtui` › "Activate a connection". (At the shop later, the TV's own Wi-Fi setup takes over.)
4. **Copy the app to the board.** Easiest: put `menu-board.zip` on a USB stick, plug it in, then:
   ```sh
   sudo apt install -y unzip
   lsblk                                  # find the stick, usually sda1
   sudo mount /dev/sda1 /mnt
   unzip /mnt/menu-board.zip -d ~
   sudo umount /mnt
   ```
   (Or from the Windows PC: `scp menu-board.zip <user>@<board address>:~` in PowerShell.)
5. **Install:**
   ```sh
   cd ~/menu-board
   sudo sh linux/install.sh
   sudo reboot
   ```
   It asks for the time zone (default Pacific) and a network name (default `menuboard`). Add `--yes` to accept the defaults.
6. After the reboot the menu fills the TV and shows a QR code for 90 seconds. Scan it with the phone and Add to Home Screen. If you miss it, Settings › Show QR code on the TV, or look at the address the installer printed.

**Handing it to the shop.** Set it up at home, then at the shop just plug it in. If it can't find your home Wi-Fi there, the TV walks the owner through joining the shop Wi-Fi with her phone (about a minute). If you'd rather the TV starts with setup, run Settings › Change Wi-Fi network before you unplug it at home.

**Make a spare.** Once it's set up, copy the whole SD card to a file on your PC (for example with Win32 Disk Imager's "Read"). If a card ever dies, write that file to a new card and swap it in: everything comes back, then restore the latest menu from the phone backup.

**Tips for the board**

- **Wi-Fi setup needs NetworkManager,** which Armbian and Raspberry Pi OS use. The installer tells you if it's missing. The setup screen also lists a keyboard fallback (Ctrl+Alt+F2, log in, `sudo nmtui`).
- **Give it a fixed address.** In the shop router, reserve an IP address for the board (often called "DHCP reservation"), so the phone's home-screen shortcut keeps working.
- **Move your current menu over:** copy `data/menu.json` from the PC into `/opt/menu-board/data/` on the board, then `sudo systemctl restart menu-board`.
- **Updates:** unzip a newer version and run `sudo sh linux/install.sh` again. Your menu is kept.
- **4K TV feels slow?** Make the board output 1080p. On Armbian add `extraargs=video=HDMI-A-1:1920x1080@60` to `/boot/armbianEnv.txt`; on Raspberry Pi add `video=HDMI-A-1:1920x1080@60` to the end of `/boot/firmware/cmdline.txt`. Reboot.
- **Logs:** `journalctl -u menu-board -f` (server) and `journalctl -u menu-board-screen -f` (TV screen).
- **Get a normal login back on the TV:** `sudo sh linux/uninstall.sh`, then reboot.
- **Server only, no TV screen** (for example on a home server): `sudo sh linux/install.sh --server-only`.

## Command-line options

```
python3 server.py --help
  --set-pin 1234   require a PIN for item, price and settings changes (saves and exits)
  --clear-pin      turn the PIN off (saves and exits)
  --port 8081      use another port, remembered for next time
  --no-qr          don't draw the QR code in the window
```

## Files

- `server.py`: the whole server (standard library only)
- `qr.py`: makes the QR codes
- `wait_for_server.py`: helps the Linux TV screen start cleanly
- `linux/netctl.py`: the Wi-Fi helper (installed as `/usr/local/sbin/menu-board-netctl`, the only thing allowed to run as administrator)
- `USER-GUIDE.html` (same as `public/guide.html`), `CHANGELOG.md`, `VERSION`
- `seed.json`: the starting menu (a made-up sample bakery; a typical day's items are switched on), used on first start and for "Reset to sample menu"
- `public/`: the TV page, phone page and bundled fonts (SIL Open Font License)
- `start-windows.bat`, `set-pin.bat`, `start-tv-windows.bat`, `start-linux.sh`, `linux/install.sh`, `linux/uninstall.sh`: shortcuts and installers
- `data/menu.json`, `data/config.json`, `data/backups/`: your menu, settings and daily copies (created on first start)
