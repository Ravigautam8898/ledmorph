# 🏗️ MORPH PIXEL CLOCK — Complete Project Audit

> **Date:** June 8, 2026
> **Scope:** Full codebase audit — web UI, clock display logic, all features, components, sensors, and edge cases
>
> **Note (2026-12-18):** This is the historical June audit. The current audit, fix status, and release/deployment state are in `audit/AUDIT_REPORT_2026-12-18.md`. The 2026-12-18 fix pass fixed H1–H6 and M11; some "✅ FIXED" notes in this old file were inactive or incomplete. Release `v1.1.0` added the redesigned web settings UI; future work is listed in `docs/IMPROVEMENT_NOTES.md`.

---

## Table of Contents

1. [🔴 Critical Issues (Will Crash)](#1--critical-issues-will-crash)
2. [🟡 Medium Issues (Functional Bugs)](#2--medium-issues-functional-bugs)
3. [🟢 Minor Issues (Code Quality)](#3--minor-issues-code-quality)
4. [Main Clock Engine (app.py)](#4-main-clock-engine)
5. [Display System (display.py, layout.py)](#5-display-system)
6. [Web UI (Flask + JS + CSS)](#6-web-ui)
7. [Notification System](#7-notification-system)
8. [Weather System](#8-weather-system)
9. [Event System](#9-event-system)
10. [Sensors](#10-sensors)
11. [Network & WiFi Components](#11-network--wifi)
12. [Smart Weather Display](#12-smart-weather-display)
13. [Header Rotation Manager](#13-header-rotation-manager)
14. [Configuration & Persistence](#14-configuration--persistence)
15. [Font System](#15-font-system)
16. [Calendar Auto-Fetch](#16-calendar-auto-fetch)
17. [Heat Map: Files by Issue Density](#17-heat-map-files-by-issue-density)

---

## 1. 🔴 Critical Issues (Will Crash)

### CRIT-1: `is_data_stale()` called but method doesn't exist — ✅ FIXED

| Field | Value |
|-------|-------|
| **File** | `ledclock/features/smart_weather_display.py` |
| **Line** | ~378 (inside `_get_weather_status_message()`) |
| **Code** | `if self.weather_manager and self.weather_manager.is_data_stale():` |
| **Problem** | `WeatherManager` had **no** `is_data_stale()` method. This raised `AttributeError`. |
| **Impact** | On the next smart weather display cycle, the main loop crashed → **clock stopped entirely**. |
| **Fix** | Added `is_data_stale()` to `WeatherManager` — returns `True` when no data or age > 2x update interval. |
| **Status** | ✅ Fixed in `weather/manager.py` — 1 method added (June 8, 2026) |

### CRIT-2: Main loop has no exception handling — ✅ FIXED

| Field | Value |
|-------|-------|
| **File** | `ledclock/app.py` |
| **Lines** | ~307-333 (inside `run()`) |
| **Code** | `while True:` loop with `try` only for `KeyboardInterrupt` |
| **Problem** | Any unhandled exception during any frame killed the entire clock. No recovery, no restart. |
| **Fix** | Wrapped main loop body in `try/except Exception` — logs error with full traceback and continues. |
| **Status** | ✅ Fixed in `app.py` — outer `KeyboardInterrupt` handler preserved (June 8, 2026) |

---

## 2. 🟡 Medium Issues (Functional Bugs)

### MED-1: Notification queue not thread-safe — ✅ FIXED

| Field | Value |
|-------|-------|
| **File** | `ledclock/features/notifications/manager.py` |
| **Lines** | ~29 (`deque()`), ~68-73 (`queue_notification`) |
| **Problem** | `self.notification_queue` (a `collections.deque`) was accessed from both the main loop frame and other threads without a lock. |
| **Impact** | Race condition: one thread could be popping while another is appending → corrupted queue or lost notifications. |
| **Fix** | Added `threading.Lock` (`_queue_lock`) protecting all `append()`, `popleft()`, and `len()` calls on the deque. New `_has_queued_items()` helper provides thread-safe emptiness checks for callers. |
| **Status** | ✅ Fixed (June 8, 2026) — all 5 access points now guarded by lock |

### MED-6: Settings save silently fails on permission error

| Field | Value |
|-------|-------|
| **File** | `ledclock/config/store.py` |
| **Lines** | ~121-125 (`save()`) |
| **Code** | `self._path.write_text(payload, encoding="utf-8")` |
| **Problem** | If `config.json` is read-only or the directory is unwritable, `write_text()` raises an exception inside `with self._lock:`. The caller (`update_from_dict()`) does not catch it. |
| **Impact** | Settings changes silently lost when save fails. |
| **Fix** | Add try/except in `save()` and return success/failure. |

### MED-3: `5x8` font maps to `5x7.bdf` with wrong metrics

| Field | Value |
|-------|-------|
| **File** | `ledclock/core/font_loader.py` |
| **Lines** | ~35-36 (`FONT_FILES`, `FONT_METRICS`) |
| **Code** | `"5x8": "rpi-rgb-led-matrix/fonts/5x7.bdf"` with metrics `(5, 8)` |
| **Problem** | The font file is 5x7 but metrics say 5x8. Vertical positioning calculations assume 8px height, but the actual font is 7px → 1px extra spacing below the text baseline. |
| **Impact** | Visual: text in 5x8 mode has 1px extra bottom padding. |
| **Fix** | Either find a true 5x8 BDF font, or update metrics to `(5, 7)`. |

### MED-4: No CSRF protection on API endpoints

| Field | Value |
|-------|-------|
| **File** | `ledclock/web.py` (all POST routes) |
| **Problem** | All write endpoints (`/api/settings`, `/api/reboot-pi`, `/api/wifi/configure`, etc.) accept POST without any CSRF token. Any website on the same network can make cross-origin requests to modify clock settings or reboot the Pi. |
| **Impact** | Security: potential for cross-site request forgery on the local network. |
| **Fix** | Add `SameSite=Lax` cookie on session, validate Origin/Referer headers, or add a simple CSRF token. |

### MED-5: No rate limiting on API endpoints

| Field | Value |
|-------|-------|
| **File** | `ledclock/web.py` |
| **Problem** | Endpoints like `/api/weather/refresh`, `/api/events/fetch-indian-calendar`, and `/api/wifi/scan` can be spammed without rate limiting. |
| **Impact** | Potential resource exhaustion (especially the calendar scrape which calls an external website). |

### MED-6: Web UI save button has no debouncing — ✅ FIXED

| Field | Value |
|-------|-------|
| **File** | `ledclock/static/js/settings.js` |
| **Lines** | ~340 (`saveSettings`) |
| **Problem** | Rapid clicks on the Save button sent multiple concurrent POST requests, each triggering full settings update, font reload, and weather manager re-init. |
| **Impact** | Redundant server load, flickering display (font reloads), potential race conditions. |
| **Fix** | Added module-level `_isSavingSettings` boolean flag. Early return if already saving; reset in `finally` block. |
| **Status** | ✅ Fixed (June 8, 2026) |

---

## 3. 🟢 Minor Issues (Code Quality)

### MIN-1: Separator line drawn every frame

| Field | Value |
|-------|-------|
| **File** | `ledclock/app.py` |
| **Lines** | ~373-376 |
| **Code** | `separator_brightness = 8` — row 13 drawn every frame |
| **Impact** | 128 `SetPixel` calls per frame (~4,224 calls/sec at 33 FPS). Minimal but unnecessary. |
| **Fix** | Only redraw if header display type changed or brightness changed. |

### MIN-2: `Events.update()` called 33 times/second

| Field | Value |
|-------|-------|
| **File** | `ledclock/app.py` main loop |
| **Code** | `self.events.update()` called every frame |
| **Impact** | Each call computes `hash(tuple(sorted(self.settings.festivals.items())))` which sorts and hashes the entire festival dict. On most frames, nothing has changed and the method returns early, but the hash computation still runs. |
| **Fix** | Cache the events check to run every N seconds (e.g., every 10 frames) or use a simpler change detection. |

### MIN-3: `clear_rect()` uses pixel-by-pixel `SetPixel()`

| Field | Value |
|-------|-------|
| **File** | `ledclock/core/layout.py` |
| **Lines** | ~98-104 |
| **Code** | `for y in ... for x in ... matrix.SetPixel(x, y, 0, 0, 0)` |
| **Impact** | Clearing the full header band (13×128=1,664 calls) happens every frame during transitions. On Pi Zero 2W this could add up. |
| **Fix** | Use the RGB matrix library's `Fill()` method if available, or reduce clear frequency. |

### MIN-4: Temperature/humidity rotation types are dead code in HeaderRotationManager

| Field | Value |
|-------|-------|
| **File** | `ledclock/features/header_rotation_manager.py` |
| **Lines** | ~126-131 (`_update_display_order`) |
| **Problem** | The `_update_display_order()` method only appends `'smart_weather'` to the display order. The `'temperature'` and `'humidity'` display types are never added, making the transition/rotation logic for those types dead code. |
| **Note** | The temperature/humidity slide/fade animation is managed by the separate `TempHumidityRotationManager`, not by `HeaderRotationManager`. |

### MIN-5: BH1750 `cleanup()` is a no-op

| Field | Value |
|-------|-------|
| **File** | `ledclock/features/sensors/bh1750_sensor.py` |
| **Lines** | ~222-227 |
| **Code** | `def cleanup(self): if self.sensor is not None: try: pass` |
| **Problem** | The cleanup method does nothing. If I2C locks are held, they won't be released. |
| **Impact** | Low — the Adafruit library handles I2C resource management. |

### MIN-6: SHT3X `reset()` creates new sensor without cleanup

| Field | Value |
|-------|-------|
| **File** | `ledclock/features/sensors/sht3x_sensor.py` |
| **Lines** | ~199-206 |
| **Code** | `self.sensor = adafruit_sht31d.SHT31D(i2c, address=self.i2c_address)` |
| **Problem** | Replaces the old `self.sensor` object without explicitly cleaning up the previous I2C connection. The old one gets garbage collected, but if there was a hardware error state, re-initializing might not clear it. |
| **Impact** | Low — the Adafruit library handles re-initialization. |

### MIN-7: `_get_sudo()` checks root each call

| Field | Value |
|-------|-------|
| **File** | `ledclock/components/hotspot.py` |
| **Lines** | ~27-31 |
| **Code** | `if os.geteuid() == 0: return []` |
| **Impact** | Called many times during hotspot start/stop. Could cache the result. |
| **Fix** | Cache `os.geteuid() == 0` result at init time. |

### MIN-8: WiFi scan triggers `iwlist` twice

| Field | Value |
|-------|-------|
| **File** | `ledclock/components/wifi_manager.py` |
| **Lines** | ~83-104 (`_scan_with_iwlist`) |
| **Code** | First call triggers scan, second call reads results. |
| **Impact** | Each scan runs two `iwlist wlan0 scan` commands. Could be optimized to a single call with `time.sleep(1)` between trigger and read. |

### MIN-9: Multiple references to `brightness` attribute checked with `hasattr`

| Field | Value |
|-------|-------|
| **File** | `ledclock/components/brightness.py` |
| **Lines** | ~117 |
| **Code** | `if not hasattr(self, '_brightness_transitioning')` |
| **Problem** | The attribute is set in `__init__` but checked with `hasattr` inconsistently. |
| **Impact** | Code smell — should initialize `_brightness_transitioning = False` in `__init__`. |

---

## 4. Main Clock Engine

### File: `ledclock/app.py`

**Architecture:**
- `LEDClock` class initialized with `ClockSettings` and optional `rtc_manager`
- Main loop: `run(refresh_seconds=0.03)` → ~33 FPS
- Each frame: time → date → scroll offset → sleep mode → brightness → sensor → RTC → settings → buzzer → events → render

**`_load_fonts_and_colors()` flow:**
1. Time font: morphing check → load BDF or update morphing settings
2. Date font: load if changed
3. Temperature/humidity font: load if changed (shared font)
4. Time color: ambient mode or manual RGB
5. Date color: ambient derived from time or manual RGB (previously fixed ✅)
6. Weather display font
7. Notification font: update references in `notification_manager` and `display`

**`_render_frame()` flow (sleep mode):**
- Active: clears header, date, notification → draws only time
- Inactive: draws header → time + date → notifications

**Edge Cases Handled ✅:**
- Sleep mode clears all non-time bands
- Font switch uses targeted area clears (previously fixed ✅)
- Settings changes trigger `_load_fonts_and_colors()`
- SHT3X error/recovery debounced via `_last_sht3x_error`
- `KeyboardInterrupt` → cleanup

**Edge Cases Missing ⚠️:**
- No try/except around main loop body (CRIT-2)
- SHT3X sensor has no retry mechanism beyond 5s read interval
- If `FontLoader.load_font()` throws, area cleared but no fallback text drawn

---

## 5. Display System

### Files: `ledclock/components/display.py`, `ledclock/core/layout.py`

**Layout Diagram (128×64):**
```
Row  0-12 (13px):  HEADER_AREA (weather, temp, humidity, smart weather)
Row 13    (1px):   Separator (brightness=8 gray)
Row 14    (1px):   Spacer
Row 15-32 (18px):  TIME_CLEAN_AREA (time band + 1px buffer for stroke bleed)
Row 32    (1px):   Gap
Row 34-49 (16px):  DATE_AREA (includes extra row for descender ghosting)
Row 49    (1px):   Gap
Row 50-63 (14px):  NOTIF_AREA (notifications, greetings, events)
```

**`clear_rect()` behavior:**
- Clamped to physical display bounds (0,0 to 127,63)
- Pixel-by-pixel `SetPixel(x, y, 0, 0, 0)` — slow but precise
- No padding: caller must create larger `Area` if needed

**`Display.draw_time_and_date()`:**
- Morphing: calls `morphing_clock.set_time()` → `update()` → `draw()`
- Text font: clears TIME_CLEAN_AREA, draws centered
- Date: redraws when text, offset, brightness, or settings change
- Date scrolling: left-continuous or bounce mode

**Edge Cases Handled ✅:**
- Date text wider than display scrolls (both directions)
- Brightness change triggers date redraw
- Settings change triggers date redraw via `last_updated_at`
- Date offset wraps correctly in both scroll modes

**Edge Cases Missing ⚠️:**
- `clear_rect()` performance issue (MIN-3)
- No FillRect — only per-pixel SetPixel

---

## 6. Web UI

### File: `ledclock/web.py` (Flask backend)

**Routes Table:**

| Method | Path | Purpose | Handler |
|--------|------|---------|---------|
| GET | `/` | Landing or settings page | Hotspot check → `hotspot_landing.html` or `index.html` |
| GET | `/api/settings` | Get all settings | `asdict(settings_store.settings)` |
| POST | `/api/settings` | Update settings | Parse payload, update store, queue notifications |
| POST | `/api/settings/reset` | Reset to defaults | Create new `ClockSettings()` and apply |
| POST | `/api/reboot-pi` | Reboot system | `sudo reboot` via subprocess |
| GET | `/api/wifi/scan` | Scan networks | Delegate to `wifi_manager.scan_networks()` |
| POST | `/api/wifi/configure` | Connect to WiFi | Save creds → stop hotspot → connect |
| GET | `/api/wifi/status` | Connection status | Network checks + hotspot status |
| GET | `/api/wifi/saved` | Saved networks | List from credentials file |
| DELETE | `/api/wifi/saved/<ssid>` | Forget network | Remove from credentials file |
| GET | `/wifi-setup` | WiFi setup page | Render `wifi_setup.html` |
| GET | `/api/weather/current` | Current weather | Return `WeatherData` or 404 |
| POST | `/api/weather/refresh` | Force refresh | Call `weather_manager.force_update()` |
| POST | `/api/events/fetch-indian-calendar` | Fetch calendar | Scrape → merge with existing → save |
| GET | `/api/events/calendar-status` | Calendar status | Return manager status |
| POST | `/api/events/manual-fetch` | Manual fetch | Delegate to `manual_fetch()` |
| POST | `/api/events/force-fetch` | Force fetch | Delegate to `force_fetch()` |

**Settings Update Flow:**
1. Client POSTs JSON to `/api/settings`
2. Parse `festivals_csv` into `festivals` dict (handle multi-event per date)
3. Call `store.update_from_dict(payload)`:
   - Track changes for notifications
   - Handle temperature unit conversion (C↔F)
   - Bump `last_updated_at` timestamp
   - Save to disk
   - Queue setting notifications
   - Re-init weather manager if weather settings changed
4. Return updated settings as JSON

**Edge Cases Handled ✅:**
- No settings store → HTTP 500
- No WiFi/hotspot → correct template rendering
- Malformed CSV → `split(',', maxsplit=2)` with graceful fallback
- Multiple events per date → semicolon-separated in dict
- Duplicate events → checked and skipped with count
- Unknown settings keys → ignored
- Type coercion → bool/int/float/str per-field
- GPS unavailable → user-friendly error
- Weather refresh → non-blocking (returns "initiated" immediately)

**Edge Cases Missing ⚠️:**
- No CSRF protection (MED-4)
- No rate limiting (MED-5)
- No input validation on reboot endpoint
- No settings load timeout

### File: `ledclock/static/js/settings.js`

**Functions:**
- `loadSettings()` — fetch → populate all form fields
- `saveSettings()` — build payload → POST → toast notification
- `resetDefaults()` — POST reset → reload
- `restartClock()` — confirm → POST reboot
- `getGPSLocation()` — geolocation API → fill lat/lng
- `refreshWeather()` — POST refresh → wait → fetch new data
- `updateMorphStrokeVisibility()` — show morph controls only when font=morphing
- `updateAutoBrightnessControls()` — disable manual when auto enabled
- `updateAmbientModeUI()` — disable color pickers when ambient enabled
- `bindLiveLabels()` — range input live updates

**Edge Cases Handled ✅:**
- Morph speed slider maps 1-10 to 0.001-0.01 (inverse)
- Toast auto-dismiss with animation
- Loading state on save button (CSS spinner)
- Welcome screen fades out after settings load
- GPS: permission denied / unavailable / timeout handled

**Edge Cases Missing ⚠️:**
- Save button not debounced (MED-6)
- `regularEventsData`/`specialEventsData` accessed with `typeof` check
- `loadSettings()` no timeout

### File: `ledclock/static/js/events.js`

**Functions:**
- `addRegularEvent()` / `addSpecialEvent()` — validate → add to data → re-render
- `deleteRegularEvent()` / `deleteSpecialEvent()` — confirm → remove → re-render
- `editRegularEvent()` / `editSpecialEvent()` — prompt → update → re-render
- `validateEventDate()` — supports DD-MM, DD-MM-YYYY, YYYY-MM-DD
- `sortDates()` — parses all formats correctly
- `loadEventsFromCSV()` — imports CSV with year handling
- `updateCSVFromEvents()` — exports to CSV with year info
- `fetchIndianCalendar()` — API call with progress bar
- `clearIndianEvents()` — filters out regular events, keeps special events
- Year grouping with month display
- `toggleYearTab()` — shows one year at a time

**Event Types:**
| UI Type | CSV Format | Storage | Display |
|---------|-----------|---------|---------|
| Regular | `date,year,name` | `date → [name, ...]` | "Today is {name}" |
| Birthday | `date,*,BIRTHDAY:Name` | `date → {type: birthday, name}` | "Today is {name}'s Birthday" + "Happy Birthday {name}" |
| Anniversary | `date,*,ANNIVERSARY:Names` | `date → {type: anniversary, name}` | "Today is {names}'s Anniversary" + "Happy Anniversary {names}" |

**Edge Cases Handled ✅:**
- Empty CSV → empty state shown
- Malformed lines → validation errors shown (up to 5)
- Duplicate dates → existing events shown with edit/delete
- Special event date conflict → shows warning
- Keyboard Enter to add events

### File: `ledclock/static/css/styles.css`

**Features:**
- CSS custom properties for theming
- Responsive: 768px, 480px, 1200px, landscape mode
- Dark theme with accent colors
- Custom scrollbar (WebKit)
- Toast animations (slide-in/out)
- Loading spinner (CSS pseudo-element)
- Print styles (hides floating actions, nav, toasts)
- Collapsible sections with smooth animation
- Event list with scroll, hover effects

---

## 7. Notification System

### File: `ledclock/features/notifications/manager.py`

**Architecture — Three-tier display system:**

```
Active Notification (one at a time)
       │
       ├── Queue (priority-based, FIFO)
       │       └── Deque of (message, type, duration, priority)
       │
       └── Rotating Messages (background rotation)
               └── greetings + events + gaps
```

**Priority System:**
- `queue_notification(message, type, duration, priority=5)`
- Higher priority interrupts current notification
- Interrupted notification is stored and resumed later
- Settings changes: priority 4
- Auto-brightness: priority 9 (lowest)
- Network status: priority 2 (highest)

**`draw()` flow:**
1. `_process_queue()` → check for expired/exhausted notifications
2. Determine display text:
   - Active notification with remaining time → show it
   - Rotating messages → show current index
   - Persistent status → show it
3. `self.display.draw()` renders to LED matrix

**Edge Cases Handled ✅:**
- Priority interruption with resume
- Auto-brightness suppression (5s timer)
- Scrolling for long text (dynamic duration calculation)
- Network status injection into rotating messages
- Color-coded by type (ERROR=red, WARNING=yellow, SUCCESS=green, INFO=blue)
- Greeting detection (time-based colors)
- Settings change animation pause (random 5-10s)

**Edge Cases Missing ⚠️:**
- Queue not thread-safe (MED-1)
- Potential infinite loop if queue pops and re-pushes same notification
- No notification timeout for rotating messages (0-duration loops instantly)
- `_rebuild_rotating_messages_with_network_status()` creates new lists while `Events.update()` may reference the old ones

### File: `ledclock/features/notifications/display.py`

**`NotificationDisplay.draw()`:**
- Calculates scroll offset based on `global_scroll_speed`
- Determines if redraw needed (text, brightness, settings change, or scrolling)
- Calls `clear_rect(NOTIF_AREA)` then `_draw_text()`

**`get_color_for_message()`:**
- Network status → WARNING/SUCCESS/INFO colors
- Greetings → time-based greeting colors
- Errors → ERROR (red)
- Default → persistent status color

---

## 8. Weather System

### Architecture

```
WeatherManager (background thread)
    │
    ├── start() → _update_loop() → sleep(interval) → update_weather()
    │                                       │
    │                                       └── retry: sleep(60s) on error
    │
    ├── update_weather() → asyncio.run(service.fetch_weather())
    │       │
    │       └── Updates 15+ settings fields (temp, humidity, wind, etc.)
    │
    ├── force_update() → threading.Thread(target=update_weather).start()
    │
    └── WeatherService (abstract)
            │
            ├── OpenWeatherMapService
            │       └── OneCall API 3.0 → aiohttp GET
            │
            └── (local_sensor — not implemented)
```

**WeatherData fields (18 total):**
| Field | Type | Source |
|-------|------|--------|
| `temperature` | float | current.temp |
| `feels_like` | float | current.feels_like |
| `humidity` | float | current.humidity |
| `weather_main` | str | current.weather[0].main |
| `weather_description` | str | current.weather[0].description |
| `weather_icon` | str | current.weather[0].icon |
| `wind_speed` | float | current.wind_speed |
| `wind_gust` | float | current.wind_gust |
| `pressure` | int | current.pressure |
| `uvi` | float | current.uvi |
| `visibility` | int | current.visibility |
| `sunrise` / `sunset` | int | current.* (unix) |
| `tomorrow_sunrise` / `tomorrow_sunset` | int | daily[1].* |
| `tomorrow_temp_max` / `tomorrow_temp_min` | float | daily[1].temp.* |
| `tomorrow_weather` | str | daily[1].weather[0].main |
| `tomorrow_uvi` | float | daily[1].uvi |
| `timestamp` | float | `time.time()` |

### Edge Cases Handled ✅:
- No API key → service= None, no fetch
- API timeout (10s aiohttp.ClientTimeout) → caught
- Invalid API key (401) → logged, returns None
- Rate limit (429) → logged, returns None
- Network error (aiohttp.ClientError) → caught
- Manual mode → no service, no fetch
- Auto-enable weather on first successful API fetch
- Force update in separate daemon thread

### Edge Cases Missing ⚠️:
- `asyncio.run()` in threaded context (previously fixed ✅ — now uses fresh loop each time)
- No retry between update intervals (only 60s sleep in exception handler)
- Temperature unit conversion path ambiguity: both `store.py` (on unit change) and `smart_weather_display.py` (on render) convert temperatures. If both fire simultaneously, double-conversion possible.

---

## 9. Event System

### File: `ledclock/components/events.py`

**Called every frame (`Events.update()`):**
1. Get current date (`%m-%d` and `%Y-%m-%d`)
2. Compare with previous date, greeting, or events hash
3. If changed:
   - Look up MM-DD (special events — birthdays, anniversaries)
   - Look up YYYY-MM-DD (regular events — festivals, holidays)
   - Parse each event value via `greetings.parse_event()`
   - Build rotating messages with: greeting → gap → events (with scroll duration) → gap → greeting

**`parse_event()` (from `greetings.py`):**
| Input | Output |
|-------|--------|
| `"Christmas"` | `("Today is Christmas", None, False)` |
| `"BIRTHDAY:Rahul"` | `("Today is Rahul's Birthday", "Happy Birthday Rahul", True)` |
| `"ANNIVERSARY:Ravi and Jyoti"` | `("Today is Ravi and Jyoti's Anniversary", "Happy Anniversary Ravi and Jyoti", True)` |

**Date Lookup:**
- Special: `now.strftime("%m-%d")` → `"06-08"` → looks for MM-DD key
- Regular: `now.strftime("%Y-%m-%d")` → `"2026-06-08"` → looks for YYYY-MM-DD key
- Both respect `show_regular_events` / `show_special_events` toggles
- Date normalization fixed ✅ (was DD-MM-YYYY mismatch, now YYYY-MM-DD)

### Edge Cases Handled ✅:
- Multiple events per date (semicolon-separated)
- Empty festivals dict → no events
- Scrolling durations dynamically calculated for long event text
- Greeting re-triggers on hour boundaries (5am, 12pm, 5pm, 8pm, 11pm)
- Initial delay (random 5-10s) before first event shows
- Inter-event gaps (random 3-5s between multiple events)

### Edge Cases Missing ⚠️:
- Called every frame (33 FPS) — compute `hash(tuple(sorted(festivals)))` each time
- No upper bound on event messages — 100+ events on same day = massive rotating message list
- Malformed event value (e.g., `"BIRTHDAY"` without name) → `"Today is BIRTHDAY's Birthday"`

---

## 10. Sensors

### SHT3X (Indoor Temp/Humidity) — `ledclock/features/sensors/sht3x_sensor.py`

| Property | Value |
|----------|-------|
| I2C Address | 0x44 (default) or 0x45 |
| Read Interval | 5 seconds |
| Range | -40°C to +125°C, 0-100% RH |
| Library | `adafruit_circuitpython_sht31d` |
| Default cache | 22°C, 50% RH |

**Error handling:**
- Library not installed → logs error, `error_message` set
- Read failure → logs (debounced), preserves cached values
- Out-of-range → logs (debounced), `error_message` set
- Heater support → can remove condensation

**Edge Cases Handled ✅:**
- Dummy mode for testing
- Debounced error logging (`_last_logged_error`)
- Cached fallback on read failure
- Range validation (-40 to 125°C, 0-100% RH)
- Error/recovery notifications queued only on state change

### BH1750 (Ambient Light) — `ledclock/features/sensors/bh1750_sensor.py`

| Property | Value |
|----------|-------|
| I2C Address | 0x23 (default) or 0x5C |
| Read Interval | 5 seconds |
| Range | 1-65535 lux |
| Library | `adafruit_circuitpython_bh1750` |
| Default cache | 200 lux |

**Brightness Calculation:**
```
lux → interpolate(comfort_curve) → power(1/gain) → power(sensitivity) → scale(min, max)
```
- Comfort curve: 7 lux→normalized_comfort breakpoints
- Adaptive hysteresis: minimum lux step + fractional sensitivity prevents flickering
- Hysteresis: `lux_diff < max(min_lux_step, abs(last_lux) * lux_sensitivity)` → skip update

**Edge Cases Handled ✅:**
- Dummy mode for testing
- Debounced error logging
- Cached fallback on read failure
- Hysteresis prevents brightness flickering
- Only logs on brightness change (not every frame)

**Edge Cases Missing ⚠️:**
- `cleanup()` is a no-op (MIN-5) — Adafruit handles cleanup, but I2C lock not explicitly released

### DS3231 RTC — `ledclock/features/sensors/ds3231_rtc.py`

| Property | Value |
|----------|-------|
| I2C Address | 0x68 |
| Sync Interval | 1 hour |
| Library | `smbus2` |
| Temp Sensor | Internal (±3°C accuracy) |

**Sync Strategy:**
- Internet available → sync RTC from system time (hourly)
- Internet unavailable → sync system from RTC (once at startup)
- Sanity check: RTC year >= 2024 before syncing system time
- Root-aware: uses sudo only when not running as root

**Edge Cases Handled ✅:**
- `smbus2` not installed → falls back to dummy mode
- RTC not accessible → logs error, dummy mode
- Invalid RTC time (year < 2024) → refuses to sync system
- `datetime.now()` fallback in dummy mode
- `time.sleep()` bounded subprocess calls

**Edge Cases Missing ⚠️:**
- `sync_to_system()` uses `subprocess.run(['sudo', 'date', '-s', time_str])` — if date command fails silently (wrong timezone, system restrictions), clock continues with wrong time
- No fallback if RTC temperature read fails (just returns None)

---

## 11. Network & WiFi Components

### NetworkMonitor — `ledclock/core/network.py`

| Property | Value |
|----------|-------|
| Check Interval | 15 seconds |
| Debug Flag | `DEBUG_NETWORK = True` (always on) |

**Status States:**
1. `CONNECTED` — WiFi + internet available
2. `WIFI_NO_INTERNET` — WiFi connected but no internet
3. `NO_WIFI` — No WiFi connection
4. `UNKNOWN` — Initial state

**Detection Methods:**
- WiFi: `iwgetid -r` (primary), `ip addr show wlan0` (fallback), `/sys/class/net/wlan0/operstate` (final fallback)
- Internet: Socket connection to 8.8.8.8:53, 1.1.1.1:53, 208.67.222.222:53

**Edge Cases Handled ✅:**
- `iwgetid` not found → alternative methods
- `subprocess.TimeoutExpired` → returns False
- All hosts unreachable → returns False
- Thread-safe status access with lock

### NetworkManager — `ledclock/components/network.py`

**Flow:**
1. Startup: delayed check (1s) → show initial status → start continuous monitoring
2. On status change:
   - Play buzzer sound (if not initial UNKNOWN state)
   - Queue notifications (Connected / No WiFi / No Internet)
   - Manage hotspot (start after 30s delay / stop on connect)
   - Update rotating messages with network status

**Edge Cases Handled ✅:**
- Initial status shown with priority (before greeting rotation starts)
- Buzzer sounds only after initial UNKNOWN state (not at boot)
- Hotspot starts after 30-second delay (cancel pending on reconnect)
- Hotspot timer cancelled on `stop()`

### HotspotManager — `ledclock/components/hotspot.py`

| Property | Value |
|----------|-------|
| SSID | `MORPH` |
| Password | `morphclock` |
| Interface | `wlan0` |
| IP | `192.168.4.1` |
| DHCP Range | `192.168.4.2-192.168.4.20` |

**Start Sequence:**
1. Disconnect WiFi (stop wpa_supplicant, kill processes)
2. Configure interface (rfkill, iw reg, ip link, ip addr)
3. Create config files (hostapd + dnsmasq in /tmp)
4. Start dnsmasq (DHCP server)
5. Start hostapd (access point)

**Edge Cases Handled ✅:**
- Root-aware (sudo only when needed)
- Existing hostapd/dnsmasq killed before starting
- Interface reset on cleanup
- Config files cleaned up on stop
- All subprocesses have timeout bounds

### WiFiManager — `ledclock/components/wifi_manager.py`

| Property | Value |
|----------|-------|
| Credentials file | `secrets/wifi_credentials.json` |
| Password encoding | XOR with key `MORPH_LED_CLOCK_2024` |
| Scan methods | `nmcli` (primary), `iwlist` (fallback) |
| Connect methods | `nmcli` (primary), `wpa_supplicant` (fallback) |

**Edge Cases Handled ✅:**
- Credentials directory created if missing
- Duplicate SSIDs filtered on scan
- Signal strength sorting (descending)
- Password encoding (basic obfuscation)
- Saved network listing without passwords
- Network forgetting

**Edge Cases Missing ⚠️:**
- Password obfuscation is XOR — trivially reversible (documented as "basic obfuscation")
- `_scan_with_iwlist` calls `iwlist` twice (MIN-8)
- No network prioritization (doesn't try strongest signal first when connecting)

---

## 12. Smart Weather Display

### File: `ledclock/features/smart_weather_display.py`

**Display Items (in order):**
1. Indoor data (`IN:25.3°C` / `Hum 65%`) — if `show_indoor_data` enabled
2. Outdoor temp + humidity (`OUT:25.3°C` / `Hum 65%`)
3. Weather description (e.g., "Scattered Clouds")
4. Feels like (`Feels 24.5°C`)
5. Wind + UV if daytime & UV≥3, else Wind + Pressure
6. If calm: "Calm" + UV or Pressure
7. Pressure + Visibility if <5km
8. Tomorrow forecast (`Tmrw Clouds 30°/20°C`) with split colors
9. Sunrise/sunset next event

**Color System (previously fixed ✅):**
- Temperature: regex `r'([\d.]+)\s*°'` → `get_temperature_color()`
- Humidity: regex `r'([\d.]+)\s*%'` → `get_humidity_color()`
- UV: `r'uv\s*([\d.]+)'` → `get_uvi_color()`
- Wind: `"m/s"` or `"gust"` in text → `get_wind_color()`
- Pressure: `"hpa"` in text → gray (200,200,200)
- Visibility: `"vis"` in text → light gray (180,180,180)
- Sunrise/sunset: `"sunrise"` or `"sunset"` → `get_sunrise_sunset_color()`
- Fallback: `get_weather_condition_color()`

**`_get_weather_status_message()`:**
- No service selected → "Select Weather API"
- No API key → "Weather API Key Needed"
- Stale data → "Stale weather data" (⚠️ calls non-existent `is_data_stale()`)
- Loading → "Loading weather..."

**Tomorrow Split Rendering:**
- `"Tmrw Clouds"` left-aligned
- `"30°/20°C"` split into `"30°"` and `"/20°C"` — each gets independent color
- Right-aligned (right edge = `header_area.x1 - 2`)

**Edge Cases Handled ✅:**
- No API key → status message
- No service selected → status message
- Loading state → status message
- Indoor data enabled but no sensor → skips indoor item
- Tomorrow split with independent colors
- Draw hash caching prevents unnecessary redraws

**Edge Cases Missing ⚠️:**
- **CRIT-1**: `is_data_stale()` called but doesn't exist on `WeatherManager` ✅ FIXED
- Settings hash computation iterates all settings every draw call
- `draw()` called even when display_type ≠ 'smart_weather' (but draw hash prevents redundant redraws)

---

## 13. Header Rotation Manager

### File: `ledclock/features/header_rotation_manager.py`

**Architecture:**
- Manages rotation between display types in the header band
- Currently only `'smart_weather'` is in the display order
- Transition duration: 0.5s fade
- Smart weather has internal rotation (advances on timer)

**`_update_display_order()`:**
- If `weather_enabled`: order = `['smart_weather']`
- Note: 'temperature' and 'humidity' types are never added to order (handled by `TempHumidityRotationManager` separately)

**Edge Cases Handled ✅:**
- Nothing enabled → `(None, -1.0)` → header clears
- Only one item → no rotation needed
- Transition state tracked via `_is_transitioning`

**Edge Cases Missing ⚠️:**
- Temperature/humidity types are dead code in this manager (MIN-4)
- Smart weather internal rotation `advance_cycle()` called on timer

---

## 14. Configuration & Persistence

### File: `ledclock/config/store.py`

**SettingsStore:**
- JSON file at `project_root/config.json`
- Thread-safe with `threading.Lock`
- `_TRANSIENT_FIELDS` (22 fields) excluded from save:
  - `indoor_temperature`, `indoor_humidity`
  - `temperature_value`, `humidity_value`
  - `weather_text`, `weather_description`, `weather_last_update`
  - `feels_like`, `wind_speed`, `wind_gust`, `pressure`, `uvi`, `visibility`
  - `tomorrow_temp_max`, `tomorrow_temp_min`, `tomorrow_weather`, `tomorrow_uvi`
  - `sunrise_time`, `sunset_time`, `tomorrow_sunrise_time`, `tomorrow_sunset_time`
  - `last_updated_at`

**`load()` flow:**
1. File exists? → No → write defaults, return
2. Read JSON → parse → type-coerce each field onto existing ClockSettings instance
3. Parse error? → keep defaults, overwrite file

**`update_from_dict()` flow:**
1. Lock → track changes → apply each field
2. Temperature unit change → convert temperature value
3. Bump `last_updated_at`
4. Save to disk
5. Queue setting notifications
6. Pause rotating messages (random 5-10s)
7. Re-init weather manager if weather settings changed
8. Force immediate weather fetch if weather-critical settings changed

**Edge Cases Handled ✅:**
- Missing file → write defaults
- Corrupted JSON → keep defaults, overwrite
- Unknown keys → ignored
- Type coercion failure → `continue` per-field
- Unit change → C↔F conversion with `round(..., 1)`
- Notifications for changes, grouped by color family

**Edge Cases Missing ⚠️:**
- File permissions → unhandled exception (MED-2)
- `save()` called even on empty change sets (no new values)
- `last_updated_at` bumped even when nothing changed

### File: `ledclock/config/settings.py`

**ClockSettings dataclass (73 fields):**

| Category | Fields | Count |
|----------|--------|-------|
| Global | `last_updated_at` | 1 |
| Basic | `use_24h`, `brightness`, `auto_brightness` + 6 sub-settings | 10 |
| Date/Time | `show_date`, `date_format`, `show_seconds`, `date_scroll_direction` | 4 |
| Visual | `time_color_rgb`, `date_color_rgb`, `time_ambient_mode`, `date_ambient_mode` | 8 |
| Font | `time_font`, `date_font`, `notification_font`, `temp_humidity_font` | 4 |
| Morph | `morph_stroke_width`, `morph_speed`, `morph_flash_enabled` + color | 6 |
| Temperature | `show_temperature`, `temperature_unit`, `temperature_value`, `temperature_color_rgb` | 6 |
| Humidity | `show_humidity`, `humidity_value`, `show_humidity_icon`, `show_humidity_icon` (repeated?) | 4 |
| Temp/Humidity common | `temp_humidity_rotation`, `temp_humidity_duration`, `temp_humidity_animation`, `show_temp_icon` | 6 |
| Weather | `weather_enabled`, `weather_text`, `weather_service`, `weather_api_key` + 15 more | 21 |
| Events | `festivals`, `show_regular_events`, `show_special_events` | 3 |
| Buzzer | `beep_enabled`, `beep_hourly`, `beep_minute`, `beep_second` | 4 |
| Sleep | `sleep_mode_enabled` + 4 sub-settings, `sleep_mode_auto_lux` + 2 sub-settings | 8 |
| Indoor | `show_indoor_data`, `indoor_temperature`, `indoor_humidity`, `indoor_temp_offset`, `indoor_humidity_offset` | 5 |

**Note:** `show_humidity_icon` appears twice in the dataclass definition — likely a copy-paste duplication.

---

## 15. Font System

### File: `ledclock/core/font_loader.py`

**Available Fonts:**

| Name | Size | File Path | Metrics |
|------|------|-----------|---------|
| morphing | — | Built-in (vector segments) | — |
| 9x18 | 9×18 | `rpi-rgb-led-matrix/fonts/9x18.bdf` | (9, 18) |
| 7x13 | 7×13 | `rpi-rgb-led-matrix/fonts/7x13.bdf` | (7, 13) |
| 6x10 | 6×10 | `rpi-rgb-led-matrix/fonts/6x10.bdf` | (6, 10) |
| 5x8 | 5×8? | `rpi-rgb-led-matrix/fonts/5x7.bdf` | (5, 8) ⚠️ Mismatch |
| 4x6 | 4×6 | `rpi-rgb-led-matrix/fonts/4x6.bdf` | (4, 6) |

**Logical Tiers:**
| Tier | Font | Usage |
|------|------|-------|
| `LARGE` | 9x18 | Time band |
| `MEDIUM` | 7x13 | Date band |
| `SMALL` | 5x8 | Notifications, sensors |

**FontSet dataclass:**
```python
class FontSet:
    time: FontEntry       # time_font
    date: FontEntry       # date_font
    temperature: FontEntry  # temp_humidity_font
    humidity: FontEntry     # shares temperature's font
    notification: FontEntry # notification_font
```

**Edge Cases Handled ✅:**
- Font file not found → fallback to 9x18
- Font load exception → caught, fallback loaded
- Morphing→text transition clears only TIME_CLEAN_AREA
- Text→morphing transition clears only TIME_CLEAN_AREA
- Temperature/humidity share font

**Edge Cases Missing ⚠️:**
- 5x8 → 5x7.bdf metrics mismatch (MED-3)
- Temperature font change cascades to smart_weather_display (✅ handled — `reset_cycle()` called)
- Notification font change cascades to `notification_manager` and `display` (✅ handled — mutliple references updated)

---

## 16. Calendar Auto-Fetch

### File: `ledclock/features/indian_calendar_manager.py`

**Architecture (previously simplified ✅):**

Three timing paths:
1. **Startup** (`_check_and_fetch_on_startup()`):
   - Check if current year has events
   - If not, fetch via localhost API call
   - If Dec 31, also fetch next year
   - One-shot, runs once at boot

2. **Midnight Dec 31** (`_schedule_midnight_dec_31_check()`):
   - One-shot `threading.Timer` scheduled at startup
   - Fires at 23:59 on Dec 31
   - Catches case where clock runs continuously through Dec 31

3. **Network Reconnect** (`check_and_fetch_when_connected()`):
   - Called when WiFi connects after being offline
   - Safety net for startup fetch failures

**Duplicate Prevention:**
```python
self.last_fetch_attempt["2026-check"] = today's date
```
Same year never fetched more than once per day.

**Edge Cases Handled ✅:**
- Year already has events → nothing happens (0 fetches)
- First time, has network → 1 fetch at startup
- First time, no network → 1 fetch when network connects
- Dec 31, no next-year events → 1 fetch via timer
- Network reconnect → retries startup fetch

**Edge Cases Missing ⚠️:**
- None remaining (previously cleaned up — removed hourly monitor, dead code, unused imports) ✅

---

## 17. Heat Map: Files by Issue Density

| File | Critical | Medium | Minor | Total |
|------|----------|--------|-------|-------|
| `smart_weather_display.py` | 1 | 0 | 0 | 1 |
| `app.py` | 1 | 0 | 1 | 2 |
| `notifications/manager.py` | 0 | 1 | 0 | 1 |
| `config/store.py` | 0 | 1 | 0 | 1 |
| `core/font_loader.py` | 0 | 1 | 0 | 1 |
| `web.py` | 0 | 2 | 0 | 2 |
| `static/js/settings.js` | 0 | 1 | 0 | 1 |
| `core/layout.py` | 0 | 0 | 1 | 1 |
| `components/events.py` | 0 | 0 | 1 | 1 |
| `features/header_rotation_manager.py` | 0 | 0 | 1 | 1 |
| `sensors/bh1750_sensor.py` | 0 | 0 | 1 | 1 |
| `sensors/sht3x_sensor.py` | 0 | 0 | 1 | 1 |
| `components/hotspot.py` | 0 | 0 | 1 | 1 |
| `components/wifi_manager.py` | 0 | 0 | 1 | 1 |
| `components/brightness.py` | 0 | 0 | 1 | 1 |
| **Total** | **2** | **6** | **9** | **17** |

---

## Summary

| Severity | Count | Key Fixes Needed |
|----------|-------|------------------|
| 🔴 Critical | 2 | Add `is_data_stale()` to WeatherManager; wrap main loop in try/except |
| 🟡 Medium | 6 | Thread safety, CSRF, rate limiting, font metrics, permission handling, button debounce |
| 🟢 Minor | 9 | Code cleanup, optimization, dead code removal |

---

*This audit was generated on June 8, 2026 by reviewing every source file in the project. Findings will be updated as fixes are applied.*
