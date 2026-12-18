# MORPH PIXEL CLOCK — Audit Report

- **Date:** 2026-12-18
- **Scope:** Local copy `D:\LEDCLOCK` (pulled from Pi, 146 files, hash-matched) and live Pi `192.168.0.107:/home/pi/LEDCLOCK`.
- **Pass type:** Initial audit was read-only; local fix pass applied on 2026-12-18.
- **Deployment status (initial fix pass):** Deployed to live Pi on 2026-12-18. Service unit installed in `/etc/systemd/system/`, service restarted, logs/API/WiFi scan verified, and the user confirmed the live clock display works. Old backup, old `Morphing_Clock` copy, old `/home/pi/venv` (25 MB), and empty `/home/pi/rgb_clock_project` removed from the Pi; `/home/pi/LEDCLOCK` is the only app copy. Fresh full backup saved on PC at `D:\LEDCLOCK_backup_2026-12-18.tar.gz`.
- **Latest release:** `v1.1.0` (commit `265965f`) released and deployed on 2026-12-18. Future improvement ideas are recorded in `docs/IMPROVEMENT_NOTES.md` (notes only, not implemented).

## Release v1.1.0 and Current Pi State (2026-12-18)

| Item | State |
|---|---|
| Local commit and tag | Commit `265965f` (`Release v1.1.0: redesign web settings UI`), annotated tag `v1.1.0`, pushed to `origin` (`main` and tag). |
| Release contents | Redesigned settings page (`templates/index.html`), shared dark responsive theme (`static/css/styles.css`), updated WiFi setup and hotspot landing pages (landing footer `Version 1.1.0`), updated `settings.js`/`events.js`, `local_preview.py` preview helper, and docs cleanup. |
| Pi checkout | `/home/pi/LEDCLOCK` is a git checkout at tag `v1.1.0` on `main...origin/main`; clean working tree; `git pull --ff-only` reports `Already up to date.` |
| Service | `ledclock.service` active (`running`), root MainPID `113634`, `SupplementaryGroups=i2c`; no service errors in `journalctl` since start. |
| Live checks | From LAN: `/` 200 with new UI text; `/static/css/styles.css` 200 with new theme; `/api/health` 200 (`status: ok`); `/api/settings` 200 with 72 festival date keys. |
| User data | Pi `config.json` hash `e800df67...af6` and `wifi_credentials.json` hash `d7392835...67c0` unchanged after checkout and service start; both mode `600 pi:pi`. |
| Pi cleanup | Removed app `__pycache__`, pip cache, and apt cache; trimmed `/home/pi/LEDCLOCK/rpi-rgb-led-matrix` to `fonts/` only (runtime needs fonts). Disk use 4.9G / 15G (37%); app folder 50M. Normal runtime `__pycache__` folders reappear when the service runs. |
| CPU baseline (snapshot) | About 83% of one CPU core average since service start, 54 MB RSS, 56.9°C; noted as an optimization target in `docs/IMPROVEMENT_NOTES.md`. |

## Fix Status (2026-12-18 fix pass)

| Finding | Status | Notes |
|---|---|---|
| H1 network callback mismatch + overwrite | Fixed and deployed | `NetworkMonitor` supports multiple callbacks; `main.py` uses `(old_status, new_status)` and `add_status_callback()`. |
| H2 initial network status ignored | Fixed and deployed | Initial status now updates rotation and hotspot logic without duplicate startup notifications. |
| H3 WiFi commands fail under systemd PATH | Fixed and deployed | Service PATH includes system paths; WiFi and hotspot commands use absolute paths. |
| H4 temperature unit conversion | Fixed and deployed | Stored temperature is always Celsius; display and UI convert to Fahrenheit. Unit switch no longer crashes on `None`. |
| H5 special events lost + date format conflict | Fixed and deployed | Special events stored as `MM-DD`, regular as `YYYY-MM-DD`; CSV/UI uses `DD-MM` with `*` marker and round-trips. |
| H6 stale weather method missing/wiring | Fixed and deployed | Added `is_data_stale()` to active `WeatherManager`; wired into `SmartWeatherDisplay`; loading message takes priority. |
| M11 event scroll duration uses `None` font | Fixed and deployed | Notification font synced after load/change; durations recalculate when font or scroll speed changes. |
| M1 weather event loop race | Fixed and deployed | Weather fetches serialized with a non-blocking lock; concurrent fetch requests are skipped. |
| M2 calendar response key + duplicate notifications | Fixed and deployed | Web endpoint returns `new_events_count` and `total_events_count`; success notification is owned by the web endpoint only. |
| M3 atomic config save + failure handling | Fixed and deployed | Atomic temp-file write + fsync + `os.replace`, `.bak` backup, in-memory rollback + error to API on failure, config/credential permissions restricted to `0600`. |
| M4 scraper HTTP timeout | Fixed and deployed | `requests.get(..., timeout=(5, 20))` added. |
| M5 invalid `ExecHealthCheck` | Fixed and deployed | Removed invalid systemd key; `/api/health` remains available. |
| M6 missing runtime dependencies | Fixed and deployed | Added `adafruit-circuitpython-sht31d`, `requests`, and `beautifulsoup4` to `requirements.txt`. |
| M7 LAN security | Partly fixed locally | File permissions restricted to `0600`; LAN authentication, credential encryption, and non-root service need a separate decision. |
| M8 duplicate/legacy files | Partly fixed locally | Old duplicate audit copies archived to `audit/archive/`; code duplicates still need a separate cleanup pass. |
| M9 performance/log noise | Partly fixed locally | Events hash cache plus 1-second update throttle added; pixel-by-pixel `clear_rect` remains. |
| M10 blank smart weather after sleep/wake | Fixed and deployed | `invalidate_draw_cache()` resets `_last_draw_hash` when sleep mode clears the header. |
| M12 no-change save/log noise | Fixed and deployed | `update_from_dict()` skips timestamp bump/save/notifications/weather re-init when nothing changed. |
| L1 Ruff F/E9/B findings | Fixed and deployed | `ruff check ledclock --select F,E9` and `--select B` now pass with zero findings. |
| L2 quick legacy items | Fixed and deployed | MED-5 rate limits for remaining GET endpoints; MIN-2 events throttle; MIN-7 cached sudo check; MIN-8 single iwlist scan; MIN-9 removed `hasattr`; MIN-4 removed dead header rotation types; MIN-5 BH1750 cleanup releases I2C bus. MIN-3 remains open. |
| L3 docs/data cleanup | Fixed and deployed | Removed unused `lxml` from scraper requirements; archived duplicate old audit reports; `docs/AUDIT_REPORT.md` points to current report. |
| Deploy verification fixes | Deployed | Service unit keeps `SupplementaryGroups=i2c` (I2C access). `create_matrix()` sets `drop_privileges=False` so the matrix library does not drop the app to user `daemon`; root is needed for RTC time set, WiFi/hotspot `sudo`, and atomic config writes. |

---

## 1. Live Pi Status and Logs

> This section is the initial audit snapshot from the start of the 2026-12-18 pass, before release `v1.1.0`. See "Release v1.1.0 and Current Pi State" above for the latest service state.

### Service state
- `ledclock.service`: **active (running)** since Wed 2026-12-09 21:30:22 IST.
- Main PID: `534` (`/home/pi/LEDCLOCK/.venv/bin/python -m ledclock.main`).
- `NRestarts=0`, `ExecMainStatus=0`. No failed systemd units.
- CPU usage: about **78% of one core** (average since start). Memory: about 12.4% (Pi has 416 MB RAM).
- Disk: `/` 15G, 5.6G used (42%). Load average: 0.83 / 0.87 / 0.87.
- Throttling: `vcgencmd get_throttled` returned `throttled=0x0`. Temperature: 59.1°C.
- Network: `wlan0` up at `192.168.0.107/24`; WiFi SSID command `iwgetid` is not in the shell PATH but `/usr/sbin/iwgetid` exists and the code uses the full path in fallback.
- No kernel errors for I2C, undervoltage, OOM, or watchdog in current boot.
- No app log files were found; app logs go to `journalctl` via stdout.
- `systemd-analyze verify` on the service reports: `Unknown key 'ExecHealthCheck'` (see M5).

### Journal errors (current boot, 22 total log lines)
1. **Repeating ERROR — network status callback signature mismatch** (4 occurrences):
   - Timestamps: 18:35:05, 18:38:36, 19:34:15, 19:34:36 on 2026-12-18.
   - Message:
     ```
     ledclock.core.network - ERROR - [NETWORK] Error in status callback:
     main.<locals>.on_network_connected() takes 1 positional argument but 2 were given
     ...
     File ".../ledclock/core/network.py", line 100, in _monitor_loop
       self._status_callback(old_status, new_status)
     ```
   - Cause: `NetworkMonitor` calls callbacks with `(old_status, new_status)`, but `main.py` registers `on_network_connected(new_status)` with one argument. See finding **H1**.

2. **Transient WARNING/ERROR — weather DNS failure** during network switch (18:38:10):
   ```
   ledclock.features.weather.openweathermap - ERROR - Network error:
   Cannot connect to host api.openweathermap.org:443 ssl:default
   [Temporary failure in name resolution]
   ledclock.features.weather.manager - WARNING - Failed to fetch weather data (data is None)
   ```
   This matches the period when the Pi lost internet during the hotspot/WiFi switch. It is a network condition, not a crash. The repeated warning on later failed fetches is expected behavior.

No sensor, I2C, RTC, font, display, or web server errors appear in the available logs.

---

## 2. Findings

Severity scale: **High** = broken feature or crash/regression, **Medium** = incorrect behavior or reliability/security risk, **Low** = cleanup/quality.

### High

#### H1. Network status callback mismatch + callback overwrite (confirmed live error) — ✅ Fixed and deployed
- **Files:** `ledclock/main.py:55-59`, `ledclock/core/network.py:45-48,100`, `ledclock/components/network.py:20`.
- **Problem:**
  - `NetworkMonitor` calls the callback with two arguments: `self._status_callback(old_status, new_status)`.
  - `main.py` registers `on_network_connected(new_status)` with one argument -> `TypeError` on every network status change (confirmed in journal).
  - Worse, `main.py` calls `set_status_callback(...)` on the same monitor that `NetworkManager.__init__` already configured with `self._on_network_status_change`. `set_status_callback` stores only one callback, so it **replaces** the NetworkManager callback.
- **Impact:**
  - Network notifications, buzzer connect/disconnect sounds, hotspot management, and power/network rotation updates from `NetworkManager._on_network_status_change` never run.
  - The calendar retry callback `on_network_connected` also fails with `TypeError`.
  - `NetworkManager._current_network_status` stays stale after startup, so `app._update_rtc()` uses an old internet state.
- **Suggested fix:** Support a list of callbacks (or a registration method that does not overwrite), pass `(old_status, new_status)` to all callbacks, and register both NetworkManager and calendar handlers.

#### H2. Initial network status never triggers NetworkManager change handling — ✅ Fixed and deployed
- **Files:** `ledclock/components/network.py:26-36,104`, `ledclock/core/network.py:134-141`.
- **Problem:** `NetworkManager.start()` calls `network_monitor.check_now()`, which already sets `NetworkMonitor._current_status` to the initial status. Then `_monitor_loop()` first runs and compares new status to `old_status = self._current_status` (the same value), so no status change is detected and `_on_network_status_change()` is never called for the initial state.
- **Impact:** If the Pi boots with no WiFi/internet, the 30-second hotspot auto-start timer is never scheduled. Initial network status is also not added to rotating messages. Hotspot only starts after a later status transition, and with H1 it never starts at all from a status change.
- **Suggested fix:** Call `_on_network_status_change(NetworkStatus.UNKNOWN, initial_status)` after the initial check, or make `check_now()` not silently consume the change before monitoring starts.

#### H3. WiFi scan/connect is broken when running as the systemd service — ✅ Fixed and deployed
- **Files:** `ledclock.service:12`, `ledclock/components/wifi_manager.py:75,129,135,351,390,396,405,410`, `ledclock/components/hotspot.py:131`.
- **Problem:** The service sets `Environment=PATH=/home/pi/LEDCLOCK/.venv/bin` only. Confirmed on the Pi: `/proc/534/environ` has `PATH=/home/pi/LEDCLOCK/.venv/bin` and does **not** include `/usr/bin`, `/usr/sbin`, `/bin`, or `/sbin`.
  - `wifi_manager.py` runs bare commands: `nmcli`, `sudo iwlist`, `sudo killall`, `sudo wpa_supplicant`, `sudo dhclient`, `ip`.
  - `hotspot.py` runs bare `nmcli`.
  - None are in `.venv/bin`, so these subprocess calls fail with `FileNotFoundError`.
- **Impact:** `/api/wifi/scan` returns no networks, `/api/wifi/configure` cannot connect, and hotspot WiFi disconnect step is skipped. Core network checks work only because they use full paths like `/usr/sbin/ip`.
- **Note:** `nmcli` exists at `/usr/bin/nmcli`, and NetworkManager is active, so the tool is available; only the service PATH blocks it.
- **Suggested fix:** Set service PATH to include system paths, e.g. `Environment=PATH=/home/pi/LEDCLOCK/.venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`, and/or use absolute commands in `wifi_manager.py`/`hotspot.py`.

#### H4. (Fixed and deployed)  Temperature unit conversion is double-applied and can crash when data is None
- **Files:** `ledclock/config/store.py:174-179,222-233,273`, `ledclock/features/smart_weather_display.py:40-52`, `ledclock/features/weather/manager.py:73`, `ledclock/features/display_manager.py` / `features/temperature/formatters.py`.
- **Problems:**
  1. `SettingsStore.update_from_dict()` converts `temperature_value` when `temperature_unit` changes C→F (e.g. 25.3°C becomes 77.5).
  2. `SmartWeatherDisplay.get_display_items()` converts again whenever `unit == 'F'`: `25.3 -> store 77.5 -> display 171.5°F` (verified with the same formula in a small check).
  3. `WeatherManager` always fetches in metric (`units="metric"`); after the next fetch it overwrites `temperature_value` with °C while `temperature_unit` stays `F`. The smart display then converts once (correct), but `TempHumidityDisplayManager.draw_temperature()` uses `format_temperature(value, unit)` without converting, so that path shows a Celsius number labelled °F.
  4. If `temperature_value` is `None` (e.g. before the first weather fetch or offline), switching unit executes `None * 9/5`, raising `TypeError`; `/api/settings` returns HTTP 500 after partially mutating in-memory settings and before persisting them.
  5. `settings.weather_units` is stored but `WeatherManager` ignores it (hard-codes metric).
- **Suggested fix:** Pick one place for unit conversion (prefer display-time conversion from a single stored Celsius value); guard `None`; make `weather_units` and `temperature_unit` behavior consistent.

#### H5. Special events (birthdays/anniversaries) cannot be saved; event date formats conflict — ✅ Fixed and deployed
- **Files:** `ledclock/static/js/events.js:9-52,460-492,519-526`, `ledclock/web.py:180-227,245-291`, `ledclock/components/events.py:47,60-83`.
- **Problems:**
  1. The UI emits special events as `date,*,BIRTHDAY:Name` / `date,*,ANNIVERSARY:Name` (`events.js:486-492`), but `web.py` explicitly skips lines where `year == '*'` (`web.py:265-266`). Then `payload['festivals'] = festivals` replaces the whole festivals dict (`web.py:288`). Result: special events disappear on every settings save.
  2. `GET /api/settings` builds CSV from `settings.festivals`. For a special key without a year (e.g. `24-12`), it defaults to current year and emits `24-12,2026,BIRTHDAY:...` instead of `*`; the UI then loads it as a regular event.
  3. UI date validation accepts `DD-MM`, `DD-MM-YYYY`, `YYYY-MM-DD` and stores the key as entered. `Events.update()` only checks `MM-DD` for special events and `YYYY-MM-DD` for regular events. Thus `DD-MM` keys (e.g. `24-12`) never match `%m-%d` (`12-24`), and two-part dates never match `%Y-%m-%d`.
  4. `events.js` comment shows special date keys as `24-12` (DD-MM), while backend expects `MM-DD` for recurring specials.
- **Impact:** Birthdays/anniversaries added in the UI are not persisted or never display; regular events entered without a year also never display.
- **Suggested fix:** Preserve `*` entries in backend parsing; normalize all recurring/special keys to one canonical format (e.g. `MM-DD`) and regular keys to `YYYY-MM-DD`; align CSV round-trip in `GET /api/settings`; update UI validation/formatting to match.

#### H6. (Fixed and deployed)  Weather stale handling is broken (old “CRIT-1 fixed” is not fixed in the active file)
- **Files:** `ledclock/features/weather/manager.py` (missing method), `ledclock/features/smart_weather_display.py:222`, `ledclock/app.py:100-108`, `ledclock/main.py:43-47`, legacy `ledclock/manager.py:182-194`.
- **Problem:**
  - The active `WeatherManager` has no `is_data_stale()` method. The method exists only in the unused legacy file `ledclock/manager.py:182`.
  - `SmartWeatherDisplay` accepts a `weather_manager` argument and calls `self.weather_manager.is_data_stale()`, but `app.py` creates it without a `weather_manager`, and nothing later sets `smart_weather_display.weather_manager`. So `self.weather_manager` is always `None`.
- **Impact:** Stale weather detection never works. If someone wires `weather_manager` without adding the method, every header draw will raise `AttributeError` (caught by the main loop and logged every frame). The old audit report claims this was fixed, but the main tree has drifted.
- **Suggested fix:** Add `is_data_stale()` to `ledclock/features/weather/manager.py` and pass `weather_manager` into `SmartWeatherDisplay` from `main.py`/`app.py`. Remove the conflicting legacy copy.

---

### Medium

#### M1. WeatherManager event loop shared across threads without lock
- **Files:** `ledclock/features/weather/manager.py:122-127,171-178`.
- **Problem:** `update_weather()` creates/reuses one `asyncio` loop. The background loop calls it, and `force_update()` starts a new daemon thread calling the same method. Concurrent calls can run `self._loop.run_until_complete()` at the same time or from different threads -> `RuntimeError: This event loop is already running` / non-thread-safe loop use. `force_update()` can also be called repeatedly from settings updates.
- **Impact:** Intermittent weather update failures when settings change or when a manual refresh overlaps the scheduled fetch.
- **Suggested fix:** Serialize weather fetches with a `threading.Lock`; if a fetch is already running, return/ignore the new request; or use a dedicated worker thread/queue.

#### M2. Calendar response key mismatch — new event count is always zero
- **Files:** `ledclock/features/indian_calendar_manager.py:236-241`, `ledclock/web.py:625-628`.
- **Problem:** The web endpoint returns `"events_count": new_events_count`, but `IndianCalendarManager` reads `data.get('new_events_count', 0)` (a key that does not exist) and `data.get('events_count', 0)`. So `new_events_count` is always 0. Notifications then say “Calendar Updated” instead of “Added N events”, and logs report 0 new events. The web endpoint also queues its own notification, so duplicate success notifications can appear.
- **Suggested fix:** Align the response key or read `events_count` as the new-event count; decide one owner for the notification.

#### M3. Settings save is not atomic and save failures are ignored
- **Files:** `ledclock/config/store.py:131-149,235,273`, `ledclock/web.py:293-295`, `ledclock/config/store.py:42-47`.
- **Problem:**
  - `save()` writes directly to `config.json` with `write_text()`. A power loss or process kill during write can corrupt `config.json`. On next boot, `load()` catches JSON errors, keeps defaults, and overwrites the file with defaults — losing all settings/events/festivals.
  - `update_from_dict()` calls `self.save()` and ignores the `False` return. `web.py` still returns HTTP 200 with updated settings even when disk persistence failed.
  - On the Pi, `config.json` permissions are `666` (world writable) and it contains the weather API key.
- **Suggested fix:** Write to a temp file in the same directory, `fsync`, then atomic `os.replace`; keep a `.bak`; propagate save failure to the API; restrict permissions (e.g. `600` or at least remove world write).

#### M4. Scraper HTTP request has no timeout
- **Files:** `Indian Calendar Scrapper/indian_calendar_scraper.py:68`, `ledclock/web.py` `/api/events/fetch-indian-calendar`.
- **Problem:** `requests.get(url, headers=headers)` has no `timeout=`. The Flask request handler calls it synchronously. A slow/hanging drikpanchang.com connection can hold a Flask worker thread indefinitely (and block calendar fetch retries).
- **Suggested fix:** Add an explicit timeout (e.g. `timeout=(5, 20)`) and handle `requests.Timeout`.

#### M5. Invalid systemd key `ExecHealthCheck`
- **Files:** `ledclock.service:15-17`, `ledclock/web.py:134-164`.
- **Problem:** `ExecHealthCheck` is not a systemd service directive. `systemd-analyze verify` reports `Unknown key 'ExecHealthCheck' in section [Service], ignoring`, and `systemctl show ledclock.service -p ExecHealthCheck` returns empty. The `/api/health` endpoint itself works (HTTP 200 from localhost), but nothing polls it.
- **Impact:** The intended service self-check/monitoring does not exist. The comment claiming systemd v247+ support is incorrect.
- **Suggested fix:** Remove the key and use a real watchdog (`Type=notify` + `WatchdogSec` + `sd_notify`), or an external systemd timer/healthcheck script; do not rely on an invented directive.

#### M6. `requirements.txt` is missing runtime dependencies
- **Files:** `requirements.txt`, `ledclock/features/indian_calendar_manager.py:29`, `Indian Calendar Scrapper/indian_calendar_scraper.py:18-19`, `ledclock/features/sensors/sht3x_sensor.py:21`.
- **Problem:** Main `requirements.txt` lists `rgbmatrix`, `Flask`, `aiohttp`, `smbus2`, `adafruit-circuitpython-bh1750`, but not:
  - `requests` (used by `IndianCalendarManager` and scraper)
  - `beautifulsoup4` (scraper)
  - `adafruit-circuitpython-sht31d` (SHT3X indoor sensor)
  - Optional `RPi.GPIO` for buzzer.
- **Impact:** A clean install from `requirements.txt` fails at runtime for calendar fetch and SHT3X. Pi venv happens to have these packages, except `lxml` is listed in scraper requirements but not imported (HTML parser is `html.parser`), so that requirement is unnecessary/misleading.
- **Suggested fix:** Update requirements to include needed packages; pin versions if desired; remove unused `lxml` or document it.

#### M7. Security exposure on local network and file permissions
- **Files:** `config.json`, `ledclock/secrets/wifi_credentials.json`, `ledclock/web.py` API endpoints, `ledclock/components/wifi_manager.py:416-447`.
- **Problems:**
  - Flask API has no authentication. Any device on the LAN can read `/api/settings` (includes `weather_api_key`), change settings, request Pi reboot, configure WiFi, or trigger calendar fetch. Origin/Referer checks reduce browser CSRF but allow non-browser clients and requests with no Origin/Referer.
  - On the Pi, `config.json` is `666` (world read/write) and `wifi_credentials.json` is `644`. `config.json` contains the weather API key.
  - `wifi_manager` password storage is XOR obfuscation, not encryption (acknowledged in code).
  - Service runs as `root` (`User=root`), giving the whole app root privileges.
- **Suggested fix:** Restrict file permissions; consider an auth token or bind to trusted network; move secrets out of `config.json` if possible; evaluate running service as a non-root user with required privileges only.

#### M8. Duplicate/legacy files cause drift and confusion (high maintenance risk)
- **Examples:**
  - Active `ledclock/features/weather/manager.py` is missing `is_data_stale()`, while unused `ledclock/manager.py` has it.
  - Duplicate flat modules in `ledclock/`: `bh1750_sensor.py`, `brightness.py`, `config.py`, `events.py`, `font_loader.py`, `header_rotation_manager.py`, `hotspot.py`, `layout.py`, `manager.py`, `sht3x_sensor.py`, `store.py`, `wifi_manager.py`.
  - Duplicate smart weather: active `ledclock/features/smart_weather_display.py` vs unused `ledclock/features/time_display/smart_weather_display.py`.
  - Broken duplicate `ledclock/features/manager.py` imports `.base` / `.openweathermap` which do not exist in that folder.
  - 8 backup files (`main backup.py`, `main.py.backup`, `notification_manager_backup.py`, `dht22_sensor_backup.py`, JS/CSS/HTML backups).
  - 3 copies of the old audit report: `docs/AUDIT_REPORT.md`, `ledclock/AUDIT_REPORT.md`, `ledclock/static/js/AUDIT_REPORT.md` (two are identical, one differs).
  - Unused/stale files also found on Pi: `ledclock/index.html`, `components/hotspot_fullpaths.py`, `features/rotation_manager.py`, `features/warning_display.py`, DHT22 files, `secrets/weather_api.py`, `secrets/weather_menu.py`, placeholder packages (`alarm`, `music_visualizer`, `stopwatch`).
  - `ledclock/static/js/settings.js` payload omits some UI fields that are still present in settings dataclass (e.g. `show_temperature`, weather colors); verify before cleanup whether these are intentionally hidden/deprecated.
- **Impact:** Fixes applied to the wrong copy are lost or inactive; the previous audit report claims a fix that is only in a dead file.
- **Suggested fix:** Choose one canonical module tree, remove/archive dead copies in a separate cleanup pass, and keep one audit document.

#### M9. Performance / log-noise issues
- **Files:** `ledclock/app.py:464`, `ledclock/components/events.py:48`.
- **Problem:** `Events.update()` runs every frame (~33 FPS) and computes `hash(tuple(sorted(self.settings.festivals.items())))` each frame even when nothing changes. `clear_rect()`/`fill_rect()` still loop per pixel with `SetPixel`, and smart weather/settings hashing iterates full settings. Old audit minor items MIN-2/MIN-3 remain open.
- **Impact:** Avoidable CPU load on Pi Zero 2W (observed ~78% of one core average). Not currently causing crashes.
- **Suggested fix:** Cache the festivals snapshot and only hash on settings timestamp change; throttle event checks; use matrix `Fill()`/`SetImage` if available.

#### M10. Smart weather header can stay blank after sleep/wake
- **Files:** `ledclock/app.py:402-408` sleep mode clear, `ledclock/features/smart_weather_display.py:246-247`.
- **Problem:** `SmartWeatherDisplay.draw()` returns early when `draw_hash` matches `_last_draw_hash`. Sleep mode clears `HEADER_AREA` every frame, but wake does not reset `_last_draw_hash`; if the same weather item is still current, `draw()` skips drawing until the item or brightness changes (up to the rotation duration).
- **Suggested fix:** Reset `smart_weather_display._last_draw_hash = None` when sleep mode clears the header, or include a "header cleared" state.

#### M11. Events scroll duration uses `None` font and always falls back — ✅ Fixed and deployed
- **Files:** `ledclock/app.py:87-88,243-252`, `ledclock/components/events.py:18-22,104-111`.
- **Problem:** `Events` is created with `self.fonts.notification.font`, which is `None` until `_load_fonts_and_colors()` runs. Font updates change `notification_manager` and `display` fonts, but never update `self.events.notification_font`. `Events._scroll_duration()` catches the resulting exception and returns `min_duration` (5.0s). Long event messages therefore always get 5 seconds and scroll too fast.
- **Suggested fix:** Update `events.notification_font` when the notification font changes, or pass a font getter/callback.

#### M12. `SettingsStore.update_from_dict` logs/saves even with no change; `last_updated_at` always bumps
- **Files:** `ledclock/config/store.py:214-235`.
- **Problem:** Every settings POST bumps `last_updated_at`, saves to disk, and can trigger weather service re-init even if no value changed. Not a crash, but extra disk writes and redraws; contributes to SD-card wear and CPU.
- **Suggested fix:** Skip save/notifications/weather re-init when `changes` is empty.

---

### Low / Quality

#### L1. Ruff static analysis results
- `ruff check ledclock --select F,E9`: **37 findings**, mostly unused imports and unused variables / f-strings without placeholders. Notable:
  - `ledclock/main.py:66`: `app_thread` assigned but never used.
  - `ledclock/components/events.py:46`: `current_year` assigned but never used.
  - `ledclock/components/display.py`: unused `HEADER_AREA`, `format_time`, `format_date` imports.
  - `ledclock/features/notifications/manager.py:294`: unused `NetworkStatus` import.
  - `ledclock/web.py:19,326`: unused `ClockSettings`, `sys` imports.
- `ruff check ledclock --select B`: **21 findings**, including `B023` closure loop variables in `components/events.py:110-114`, `B905` zip without `strict`, `B007` unused loop variables in `store.py`/`flag`.
- None of these are runtime crashes, but cleanup is recommended alongside bug fixes.

#### L2. Legacy audit findings still open or partly open
| Old finding | Current status |
|---|---|
| CRIT-1 `is_data_stale` missing | Fixed in active `features/weather/manager.py`. See H6. |
| CRIT-2 main loop try/except | Fixed in `app.py` inner loop. |
| MED-1 notification queue thread safety | Partly fixed (deque accesses locked; active message fields still unguarded). |
| MED-2 save permission error | Fixed: atomic save, rollback, and API error propagation. See M3. |
| MED-3 `5x8` font metrics | Fixed: maps to `5x8.bdf` with `(5,8)` metrics. |
| MED-4 no CSRF protection | Origin/Referer check added; no authentication remains. See M7. |
| MED-5 no rate limiting | Fixed: rate limits added to settings, WiFi, weather, and calendar GET endpoints; `/api/health` remains open for monitoring. |
| MED-6 save button debounce | Fixed (`_isSavingSettings`). |
| MIN-1 separator drawn each frame | Appears removed/relocated; user confirmed the live clock display works (2026-12-18). |
| MIN-2 `Events.update()` every frame | Fixed: called at most once per second; hash cached until settings timestamp changes. |
| MIN-3 `clear_rect` pixel-by-pixel | **Still open** (`fill_rect` loops `SetPixel`). |
| MIN-4 dead rotation types in HeaderRotationManager | Fixed and deployed | Active manager now handles only `smart_weather`; unused weather/temperature/humidity/info branches, durations, and transition state removed. |
| MIN-5 BH1750 cleanup no-op | Fixed and deployed | Sensor keeps the I2C bus and `cleanup()` calls `deinit()` on it, then clears the reference. |
| MIN-6 SHT3X reset cleanup | Fixed (`reset()` calls `cleanup()` first). |
| MIN-7 `_get_sudo` root check each call | Fixed: root check cached at module load. |
| MIN-8 iwlist scan twice | Fixed: fallback uses one `iwlist` scan call. |
| MIN-9 `hasattr(_brightness_transitioning)` | Fixed: attribute already initialized in `__init__`; `hasattr` removed. |

#### L3. Documentation / data files — ✅ Fixed and deployed
- Duplicate old reports archived to `audit/archive/`; `docs/AUDIT_REPORT.md` now has a note pointing to this current report.
- `config.json` on Pi has 72 festival events, all normalized to `YYYY-MM-DD`; no special events currently stored. Transient weather/sensor fields are not persisted (good).
- `Indian Calendar Scrapper/indian_calendar_events_2026.csv` exists on copy/Pi; verified on 2026-12-18 that a live 2026 scrape (104 events) matches the stored CSV and config (72 dates), and a live 2027 scrape returns 104 valid events.
- `ledclock/secrets/weather_api_keys.txt` and `config.json` contain keys; `.gitignore` excludes `config.json` and `ledclock/secrets/` from the public repo.

---

## 3. Verification Checklist and Next Pass

Completed locally and deployed on 2026-12-18 (syntax/import checks, pure-Python tests, live Pi checks, and user display check):
- [x] Fix **H1/H2** network callback handling.
- [x] Fix **H3** service PATH and command paths.
- [x] Fix **H4** temperature unit handling.
- [x] Fix **H5** special events and date normalization.
- [x] Fix **H6** weather stale method and wiring.
- [x] Fix **M11** event font sync and scroll duration.

Medium findings completed locally on 2026-12-18:
- [x] Weather update lock (**M1**) and calendar response/notification fix (**M2**).
- [x] Atomic config save, failure propagation, and file permissions (**M3**, part of **M7**).
- [x] Scraper HTTP timeout (**M4**).
- [x] Remove invalid `ExecHealthCheck` (**M5**) and update `requirements.txt` (**M6**).
- [x] Sleep/wake smart weather redraw (**M10**), no-change save skip (**M12**), and events hash cache (**M9** partial).

Quick wins completed locally on 2026-12-18:
- [x] **L1** Ruff F/E9/B findings: zero findings remaining.
- [x] **MIN-2** events update throttle and hash cache.
- [x] **MIN-7** cached sudo root check.
- [x] **MIN-8** single `iwlist` scan call.
- [x] **MIN-9** removed `hasattr` brightness check.
- [x] **MED-5** rate limits for remaining GET endpoints.
- [x] **L3** scraper requirements cleanup and old audit report archive.

Still to do:
- [ ] Decide on LAN authentication, credential encryption, and non-root service (**M7** remaining).
- [ ] Archive/remove legacy duplicate code files in a dedicated cleanup pass (**M8** remaining).
- [ ] Optimize pixel-by-pixel `clear_rect` / `fill_rect` if CPU is still high (**M9** remaining).
- [x] MIN-4 dead rotation types and MIN-5 BH1750 cleanup fixed locally.
- [ ] MIN-3 same as M9 clear_rect.
- [x] Released UI redesign as `v1.1.0` and pushed commit/tag to GitHub (2026-12-18).
- [x] Updated the Pi with a git checkout at tag `v1.1.0`; verified live UI, API, config/secrets, and service health (PID `113634`).
- [x] Cleaned Pi caches and slimmed the app matrix folder to fonts only; disk use is now 37%.
- [x] Updated Markdown docs for `v1.1.0` and added `docs/IMPROVEMENT_NOTES.md` improvement backlog (notes only).
- [ ] Implement selected findings from `docs/IMPROVEMENT_NOTES.md` in a later pass.
- [x] Deploy local fixes to the Pi, reload the systemd unit, and rerun live checks.
- [x] Deploy verified on 2026-12-18: service active as root (PID `112867`), `config.json` and `wifi_credentials.json` are `0600`, no I2C errors, API health 200, WiFi scan returns networks.
- [x] User confirmed the live clock display works.
- [x] Removed old `/home/pi/LEDCLOCK_FULL_BACKUP.tar.gz`, old `/home/pi/Morphing_Clock` copy, old `/home/pi/venv` (25 MB), and empty `/home/pi/rgb_clock_project`; fresh backup at `D:\LEDCLOCK_backup_2026-12-18.tar.gz`.
- [x] Verified calendar scraper on 2026-12-18: live 2026 scrape matches stored CSV/config; live 2027 scrape works.
- [x] Updated scraper README and run scripts to remove the unused `lxml` requirement.

---

## 4. Evidence / Commands Used (Read-Only)

- SSH to Pi: `ssh pi@192.168.0.107` (service status, journalctl, systemd-analyze verify, `vcgencmd`, tool/PATH checks).
- Local static checks: `ruff check ledclock --select F,E9`, `ruff check ledclock --select B`, `node --check` on JS files, `python -m json.tool` on config JSON.
- Local/Pi hash comparison: SHA-256 on all non-excluded files (146 files matched at copy time).
- Small pure-Python arithmetic/parse checks used to confirm double conversion and special-event CSV dropping (no project files modified).

*End of report — generated 2026-12-18; fix status updated 2026-12-18.*
