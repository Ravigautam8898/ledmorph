# MORPH Pixel Clock — Improvement Backlog

- **Date:** 2026-12-18
- **Reviewed version:** v1.1.0 (`265965f`)
- **Scope:** LED display behavior, rendering efficiency, settings/UI wiring, code cleanup, web/security, and docs.
- **Status:** Notes only. Nothing in this list is implemented yet.
- **Measured Pi baseline at review time:** service PID `113634`, about **83% of one CPU core** average since start, ~54 MB RSS, 56.9°C, disk 37% used. Display output was not viewed during this review.

Use the IDs below (for example, "implement F1, E1-E3") to pick a later batch.

---

## 1. Functional gaps and misleading controls

### F1. `Show date` toggle does nothing
- **Files:** `ledclock/templates/index.html:262`, `ledclock/static/js/settings.js:444`, `ledclock/components/display.py:51-96`.
- **Issue:** The UI saves `show_date`, but no renderer reads it. The date band still draws.
- **Fix:** Check `settings.show_date` in the render path (and clear the date band when hidden), or remove the control.

### F2. Humidity, icon, and header-rotation controls do nothing
- **Files:** `ledclock/templates/index.html:548-598`, `ledclock/features/smart_weather_display.py:65-77`, `ledclock/features/rotation_manager.py` (unused).
- **Issue:** The active header is `SmartWeatherDisplay`. It ignores `show_humidity`, `show_temp_icon`, `show_humidity_icon`, `temp_humidity_rotation`, `temp_humidity_duration`, and `temp_humidity_animation`. Those fields only exist in the unused `TempHumidityRotationManager` or dead `TempHumidityDisplayManager` path. `show_indoor_data` and the indoor calibration offsets are also not exposed in the UI.
- **Fix:** Either make these controls work in `SmartWeatherDisplay` (for example, honor `show_humidity`, add indoor/sensor controls, show icons) or remove the dead controls. Keep `temp_humidity_font`, which is active as the header font.

### F3. Rainbow time color only works with the morphing font
- **Files:** `ledclock/app.py:335-341`, `ledclock/templates/index.html:381-396`, `ledclock/config/settings.py:54-55`.
- **Issue:** The UI offers "Rainbow" for all time fonts, but `_get_per_digit_colors()` returns colors only when `time_font == "morphing"`. Plain BDF time fonts stay solid.
- **Fix:** Implement animated coloring for plain fonts (for example, redraw with a cycling color), or hide/disable Rainbow when a non-morphing font is selected.

### F4. `show_seconds=False` with morphing font freezes the digits
- **Files:** `ledclock/features/time_display/formatters.py:18-25`, `ledclock/features/time_display/morphing_clock.py:139-143`, `ledclock/static/js/settings.js:278-288`.
- **Issue:** The UI forces `show_seconds=True` for the morphing font, but an API/config value of `False` makes `format_time()` return 4 digits. `MorphingClock.set_time()` only accepts 6 digits, so the clock stops updating.
- **Fix:** Enforce the rule on the server side, or make `MorphingClock` show a clean 4-digit HH:MM layout when seconds are off.

### F5. Calendar LED messages contain emoji that the font cannot draw
- **Files:** `ledclock/features/indian_calendar_manager.py:81,144,244,256,276,310`.
- **Issue:** Messages use `❌` (U+274C) and `ℹ️` (U+2139). The 6x10 BDF font does not contain those glyphs; it does contain `°`, `▲`, and `▼`. Missing glyphs appear as blank/missing pixels on the LED.
- **Fix:** Use ASCII prefixes such as `! ` / `Info: `, or draw a small bitmap icon.

### F6. Date band can clip descenders by 1 pixel
- **Files:** `ledclock/core/layout.py:94-99,119-125`, `ledclock/templates/index.html:270-290`.
- **Issue:** For the 7x13 date font, baseline `50` with descent `2` reaches row `52`, but `DATE_AREA` ends at row `51`. Dates with `g`, `j`, `p`, `q`, or `y` (for example `Wednesday`, `January`) can lose 1 pixel.
- **Fix:** Shift the date baseline up by 1 px, grow the band by 1 px, or use a font/format that fits.

### F7. `Reset defaults` can wipe events and the weather API key
- **Files:** `ledclock/web.py:352-366`, `ledclock/static/js/settings.js:562-571,771`.
- **Issue:** Reset writes `asdict(ClockSettings())` over all settings, including `festivals` and `weather_api_key`. The button also has no confirmation dialog, unlike restart/reboot.
- **Fix:** Confirm before reset and preserve events/API key (or reset only display settings). Consider separate "Reset appearance" and "Clear events" actions.

### F8. Sleep mode leaves the time in the normal time band
- **Files:** `ledclock/app.py:401-417`, `ledclock/components/display.py:98-111`.
- **Issue:** Sleep mode only shows time, but time stays in rows 14-34 (21 px tall) with 13 blank header rows and 28 blank bottom rows. Sleep brightness can be set only down to 1%, not 0.
- **Fix:** In sleep mode, center the time vertically and optionally enlarge it. Allow brightness `0`/display-off and add configurable sleep hours instead of fixed 00:00-05:00.

### F9. Beeps ignore sleep mode and are hard-coded
- **Files:** `ledclock/components/sound.py`, `ledclock/features/buzzer/__init__.py:21-24`.
- **Issue:** Hourly beep (2500 Hz, 0.25 s) and other beeps still sound during sleep/night and have no quiet-hours setting. Frequencies and 50% duty are fixed in code.
- **Fix:** Mute beeps when sleep mode is active, add quiet hours, and expose beep volume/tone or at least warn when "every second" is enabled.

---

## 2. Efficiency and reliability

### E1. Sleep mode clears three full bands every frame
- **Files:** `ledclock/app.py:405-407`.
- **Issue:** `_render_frame()` calls `clear_rect()` on `HEADER_AREA`, `DATE_AREA`, and `NOTIF_AREA` on every ~30 ms loop iteration while sleeping. That is about 5,200 `SetPixel` calls per frame for bands that are already black.
- **Fix:** Clear those bands once when entering sleep mode, and invalidate the smart-weather cache then. Keep drawing only the time.

### E2. Morphing clock redraws unchanged digits every frame
- **Files:** `ledclock/features/time_display/morphing_clock.py:172-190`, `:342-360`.
- **Issue:** `MorphingClock.draw()` calls `digit.Draw()` for every non-morphing digit every frame. Each digit redraws all active segments through pixel loops (`_px`/`_line`), even when the digit and color have not changed. Colons are redrawn every frame too. `app.py` also redraws while the service averages ~83% of one core.
- **Fix:** Cache static digits/colons and redraw only changed digits, during morph steps, on color changes, or after an area clear. Consider an offscreen canvas/buffer or `SetImage`. Measure CPU before/after; only then claim a gain.

### E3. Plain-font time and scrolling date clear/redraw every frame
- **Files:** `ledclock/components/display.py:65-96,107-111`.
- **Issue:** For non-morphing fonts, time clears `TIME_CLEAN_AREA` and redraws every frame even when seconds are off or the string is unchanged. When the date scrolls, `DATE_AREA` is cleared and redrawn every pixel step.
- **Fix:** Cache the last time string and redraw only on change. For scrolling date, clear only the vacated strip or use a small buffer; skip redraw when `show_seconds` is off and minute has not changed.

### E4. Full `SetPixel` rectangle loops
- **Files:** `ledclock/core/layout.py:146-175`.
- **Issue:** `fill_rect()`/`clear_rect()` loop in Python over every pixel. Full-display clears and scrolling notification/date bands pay this cost repeatedly. This is the open M9/MIN-3 item from the audit.
- **Fix:** Use `matrix.Clear()` where appropriate, and investigate `SetImage`/canvas or bulk library calls for partial rectangles. Keep dirty-area clearing where it is deliberate.

### E5. Smart weather hashes every setting every frame
- **Files:** `ledclock/features/smart_weather_display.py:139-151`.
- **Issue:** `get_current_display_item()` iterates `vars(settings)` and hashes every field every frame, including sensor floats and transient weather values. Indoor temperature updates change that hash, forcing a list rebuild when it drifts.
- **Fix:** Rebuild on specific change markers (`last_updated_at`, `weather_last_update`, indoor read timestamp, unit/font) or when sensor readings change by a visible amount, not on every frame.

### E6. Per-frame housekeeping calls
- **Files:** `ledclock/app.py:450-465`, `:303-333`.
- **Issue:** SHT3X (5 s cache) and RTC (60 s check) avoid I2C reads every frame, so this is not an I2C hammer. However, wrappers still run every frame, and `_update_notification_color()` recomputes and assigns the notification color on every frame.
- **Fix:** Throttle sensor/RTC/color updates to 1 s or event-driven updates. Update notification color only when time color, mode, or displayed text changes.

### E7. Frame loop fixed sleep and fixed 33 FPS
- **Files:** `ledclock/main.py:78`, `ledclock/app.py:474-478`.
- **Issue:** The loop sleeps `refresh_seconds` after rendering, so real frame time is render time + sleep, and it keeps 33 FPS while sleeping or showing a static screen.
- **Fix:** Use a monotonic target deadline; use a lower frame rate in sleep mode or when nothing is animating/scrolling. Keep a higher rate only during morphs/scroll.

### E8. Calendar manager starts before the web server and calls localhost over HTTP
- **Files:** `ledclock/main.py:53,69`, `ledclock/features/indian_calendar_manager.py:183-219`.
- **Issue:** `indian_calendar_manager.start()` runs before `run_web_server()`. Its startup check POSTs to `http://localhost:5000/api/events/fetch-indian-calendar`, which can fail if the server is not listening yet. Retries sleep 60 s then 120 s.
- **Fix:** Start the calendar manager after the web server is running, or call the shared fetch/import function directly without a loopback HTTP request.

### E9. Weather/calendar status and cleanup
- **Files:** `ledclock/app.py:558-568`, `ledclock/components/rtc_manager.py`, `ledclock/features/weather/manager.py:85-103`.
- **Issue:** `LEDClock.cleanup()` stops network, brightness, buzzer, and SHT3X, but RTC bus cleanup is not wired into app cleanup. Weather manager uses a sleep loop, so settings changes wait until the next scheduled fetch (except manual refresh).
- **Fix:** Add RTC cleanup and consider an interruptible wait/event so a location/interval change refreshes sooner.

---

## 3. Remove, replace, or merge

### C1. Tracked backup and duplicate files
- **Files:** `ledclock/main backup.py`, `ledclock/main.py.backup`, `ledclock/features/notifications/notification_manager_backup.py`, `ledclock/features/sensors/dht22_sensor_backup.py`, `ledclock/templates/index -backup.html`, `ledclock/static/css/styles backup.css`, `ledclock/static/js/events - backup.js`, `ledclock/static/js/settings - backup.js`, `ledclock/index.html`.
- **Issue:** Old copies are still tracked and make searches, audits, and releases noisy. Running `ruff`/searches over them creates false findings.
- **Fix:** Archive outside the app repo (or delete in a dedicated commit) after confirming nothing imports them.

### C2. Dead display code and duplicate modules
- **Files/areas:**
  - `ledclock/app.py:506-522,540-553` - dead `weather` / `temperature` / `humidity` branches in `_draw_header()`; `HeaderRotationManager` returns only `smart_weather` or `None`.
  - `ledclock/features/weather_display.py` - initialized only for the dead branches above.
  - `ledclock/features/display_manager.py` plus `features/temperature/*`, `features/humidity/*` icon/position helpers - only used by the dead branches (font loading still uses the font slot).
  - `ledclock/features/rotation_manager.py` - `TempHumidityRotationManager`, unused.
  - `ledclock/features/warning_display.py` - unused and imports `WARNING_AREA`, which does not exist in `core/layout.py`.
  - `ledclock/features/time_display/smart_weather_display.py` - duplicate of active `features/smart_weather_display.py`.
  - `ledclock/header_rotation_manager.py` - legacy duplicate of `features/header_rotation_manager.py`.
  - `ledclock/components/hotspot_fullpaths.py` - duplicate hotspot implementation.
  - `ledclock/features/manager.py` - duplicate weather manager (active one is `features/weather/manager.py`).
  - `ledclock/features/sensors/dht22_sensor.py`, `dht22_sensor_alt.py` - unused sensor drivers (SHT3X is active).
  - `ledclock/clock/` legacy tree (`clock_engine.py`, `renderer.py`, `animations/morph.py`) and top-level duplicates (`events.py`, `layout.py`, `brightness.py`, `font_loader.py`, `bh1750_sensor.py`, `sht3x_sensor.py`, `store.py`, `config.py`) - verify import graph, then remove.
  - `ledclock/secrets/weather_api.py`, `weather_menu.py` - old CLI helpers (secrets folder is ignored at runtime; keep only needed keys).
- **Fix:** Remove in one cleanup pass after running an import check and smoke test. Keep `components/greetings.py` (it is used by `events.py`).

### C3. Unused or misleading settings fields
- **Files:** `ledclock/config/settings.py`.
- **Fields with no active effect:** `show_temperature`, `temperature_color_r/g/b`, `notification_font` (always 6x10 at runtime), `weather_font`, `weather_color_r/g/b` (passed to `SmartWeatherDisplay` as `color_tuple` but not used to color output), `weather_units` (weather manager always fetches metric; `temperature_unit` controls display), `temp_humidity_animation` (no references). `show_date`, `show_humidity`, `show_temp_icon`, `show_humidity_icon`, `temp_humidity_rotation`, `temp_humidity_duration` are only wired to dead code (see F1/F2).
- **Hidden but useful:** `indoor_temp_offset`, `indoor_humidity_offset`, `show_indoor_data`, `auto_brightness_lux_sensitivity`, `auto_brightness_min_lux_step`.
- **Fix:** Decide per field: wire it to the active UI, expose it, or remove it from the dataclass/UI/API. Keep migration logic for old configs until fields are gone.

### C4. Dead code inside active files
- **Files:** `ledclock/components/events.py:31-43,24,156` - `_should_show_event_for_year()` and `_previous_hour` are unused. `ledclock/core/font_loader.py:130-190` - legacy `FontSize`/`FONT_TIER_MAPPING`/tier helpers appear unused by the current UI. `ledclock/config/logging_config.py` debug helpers may be unused.
- **Fix:** Remove after confirming no dynamic imports; keep the code smaller and easier to audit.

---

## 4. Display design ideas (add / replace / merge)

### D1. Make the header configurable and easier to scan
- **Files:** `ledclock/features/smart_weather_display.py:34-133`.
- **Current behavior:** One fixed rotation of indoor, outdoor, description, feels-like, wind/UV/pressure, visibility, tomorrow, and sunrise/sunset. The main weather condition (`weather_text`, e.g. "Rain") is fetched but not shown; `.title()` description can duplicate it. A full cycle can take 40-50 s at 5 s per line.
- **Ideas:** Let the user choose/order header items and hide noisy ones; shorten defaults; show a weather icon plus condition; keep `OUT`/`IN` pairs compact. Use real sunrise/sunset timestamps for day/night instead of `6 <= hour < 18` (`smart_weather_display.py:63`).

### D2. Reduce greeting/event repetition
- **Files:** `ledclock/components/events.py:99-107,139-143`.
- **Current behavior:** The greeting appears at the start and again at the end of each rotation. Random 5-10 s/3-5 s blank delays add idle time. Greetings always rebuild when date/greeting/font changes, even when no events exist.
- **Ideas:** Make greetings optional; avoid duplicate greeting per loop; show a blank/pause only between different messages; add "Tomorrow is ..." reminders for birthdays/anniversaries the day before, or a countdown for upcoming events.

### D3. Notification band and glyph cleanup
- **Files:** `ledclock/features/notifications/display.py`, `messages.py`, `colors.py`.
- **Ideas:** Replace emoji with ASCII labels or bitmap icons (F5); wrap long messages into two passes or pause at start/end; verify long scrolling text does not disappear for a long gap before the duration ends. Keep custom color modes predictable: network/greeting/error messages currently override the selected notification color in `get_color_for_message()`.

### D4. Optional weather alert/warning display
- **Files:** `ledclock/features/warning_display.py` (currently broken/unused).
- **Idea:** Either remove it, or implement a small alert strip using OpenWeatherMap alerts when available. Keep it off the main clock layout unless a real alert exists, so it does not cost space when idle.

### D5. Quick color themes and presets
- **Files:** `ledclock/templates/index.html:375-470`.
- **Idea:** Add one-click presets such as `White`, `Warm`, `Night blue`, and `Rainbow` that fill the existing per-section color/mode controls. Keep the current detailed controls for fine tuning.

### D6. Indoor comfort information
- **Files:** `ledclock/features/smart_weather_display.py`, `sht3x_sensor.py`.
- **Idea:** Add optional dew point or heat-index/comfort word from the existing SHT3X temperature and humidity (for example `Comfort`, `Dry`, `Humid`, `Hot`). No extra sensor needed. Pair with the calibration offsets already in settings.

### D7. Birthday/anniversary and festival polish
- **Files:** `ledclock/components/events.py`, `web.py` event CSV editor.
- **Idea:** Replace the raw CSV textarea with a small table (date, type, name) plus import/export, or keep CSV as an "Advanced" option. Validate dates in the UI and show upcoming events for the next 30 days so old/distant entries are easier to catch.

### D8. Brightness and sleep refinements
- **Files:** `ledclock/components/brightness.py:106-117`, `ledclock/app.py:111-125`.
- **Ideas:** Allow configurable sleep start/end times (not fixed 00:00-05:00), allow brightness `0`/off, and expose a simple brightness curve preset. Verify that updating `settings.brightness` from auto-brightness does not overwrite the user's manual brightness when auto mode is turned off (`brightness.py:115`).

---

## 5. Web UI, security, and operations

### W1. LAN authentication and secret exposure
- **Files:** `ledclock/web.py:238-283,288-347`, `ledclock/main.py`.
- **Issue:** Flask listens on `0.0.0.0:5000` with no authentication. Any device on the LAN can change settings, reboot the Pi, or read all settings. `GET /api/settings` returns `weather_api_key` in plain text, and logs full payload/settings at INFO (`:282`, `:297`), which can leak the key if debug logging is enabled. WiFi credentials use XOR encoding, not encryption (`components/wifi_manager.py:431-456`).
- **Fix:** Add at least an optional PIN/password or restrict access, return a masked API key/has-key flag, and redact keys/passwords from logs. Treat M7 as a decision item; a non-root service is a larger change.

### W2. Validate settings writes
- **Files:** `ledclock/config/store.py:164-280`, `ledclock/web.py:288-347`.
- **Issue:** `/api/settings` accepts arbitrary keys. Type conversion treats `bool("false")` as `True`; numbers are not range-checked; transient fields (`weather_text`, `indoor_temperature`, `last_updated_at`, etc.) can be overwritten in memory by a client. Out-of-range brightness or negative intervals can cause hardware/library errors.
- **Fix:** Accept only known editable fields, clamp/validate ranges, return HTTP 400 for bad types, and add tests for the API contract.

### W3. WiFi/hotspot temp files and password policy
- **Files:** `ledclock/components/wifi_manager.py:383-397`, `ledclock/components/hotspot.py:122-145,190-205`.
- **Issue:** `wpa_supplicant_morph.conf` and `hostapd_morph.conf` are written to `/tmp` with default permissions and contain WiFi/hotspot passwords. The hotspot password is hard-coded (`morphclock`). Config files are not removed on failure.
- **Fix:** Write with mode `0600`, delete temp files on completion, and allow a user-set hotspot password. Keep SSID/password away from logs and LED display unless explicitly requested.

### W4. Diagnostics and maintenance in the web UI
- **Ideas:** Show read-only system diagnostics (CPU temperature, throttle state, disk/RAM, service uptime, WiFi signal) in the System/Network tab. Add settings backup/export/import (excluding secrets) and a "check for update" / `git pull --ff-only` action with clear risks. These are additions, not required for v1.1.0.

### W5. Web server choice
- **Files:** `ledclock/web.py:757-803`.
- **Note:** Flask's built-in threaded server is sufficient for a single-user LAN device, but it is not a production server. If exposed beyond the LAN, move to a WSGI server such as waitress and add authentication/TLS.

---

## 6. Documentation and hardware notes

### H1. Buzzer wiring guide corrected
- **File:** `docs/BUZZER_TRANSISTOR_CIRCUIT.md`.
- **Issue found:** The older text placed the 1kΩ resistor on the emitter and had ambiguous/incorrect collector and buzzer connections. That does not match a standard low-side NPN switch.
- **Action taken in this docs pass:** The guide now uses the standard circuit: `+5V -> buzzer (+)`, `buzzer (-) -> collector`, `emitter -> GND`, `GPIO 16 -> 1kΩ -> base`, with optional base pulldown and flyback diode. **Verify the physical wiring on the clock against this corrected guide before changing anything.**

### H2. Stale Pi details
- **File:** `docs/BUZZER_TRANSISTOR_CIRCUIT.md`.
- **Issue:** SSH example used old IP `192.168.0.113`.
- **Action taken:** Updated to current Pi IP `192.168.0.107`. Root `README.md` added; audit docs updated for v1.1.0.

---

## Suggested first batch for a later pass

1. **F1-F5** (controls/glyph bugs) + **E1-E2** (sleep clears, static digit redraw) — small, visible improvements.
2. **E5-E6** (per-frame hashing/housekeeping) + **C1-C3** (backup/legacy cleanup and dead fields) — reduces noise and CPU.
3. **W1-W2** (LAN auth/masking and API validation) + **D1/D2** (header config and event rotation design).
4. Remaining display features (**D4-D8**) and operations additions (**W4**) as a later feature batch.
