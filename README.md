# MORPH Pixel Clock

A Raspberry Pi Zero 2 W LED matrix clock with a 128x64 HUB75 RGB display.
Current release: **v1.1.0**.

## What it does

- Shows time, date, weather, indoor temperature/humidity, events, and notifications.
- Uses a morphing seven-segment clock font or standard BDF fonts.
- Supports two header lines per item: indoor/outdoor readings, feels-like, wind, UV, pressure, tomorrow, and sunrise/sunset.
- Adjusts brightness from a BH1750 light sensor and supports time/lux sleep mode.
- Keeps time with a DS3231 RTC and fetches weather from OpenWeatherMap.
- Has a web settings UI at port `5000`, a WiFi setup page, and a hotspot fallback (`MORPH` / `morphclock`).
- Scrapes Indian calendar events from DrikPanchang and stores them as local events.

## Hardware

See [docs/HARDWARE_CONNECTIONS.md](docs/HARDWARE_CONNECTIONS.md) for GPIO, I2C, and power wiring.

- Raspberry Pi Zero 2 W
- 128x64 HUB75 LED matrix
- BH1750 light sensor
- SHT3X indoor temperature/humidity sensor
- DS3231 RTC
- Passive buzzer on GPIO 16

## Local UI preview

Use the preview helper to try the web UI without LED hardware or sensors:

```bash
python local_preview.py
```

Open `http://127.0.0.1:5000`. The server uses mock WiFi, weather, and calendar data.
The real `config.json` is not changed.

## Live Pi

- SSH: `ssh pi@192.168.0.107`
- App folder: `/home/pi/LEDCLOCK`
- Service: `ledclock.service` (systemd, runs as root because it needs I2C/GPIO, RTC, WiFi tools, and config writes)
- Web UI: `http://192.168.0.107:5000`
- Health check: `http://192.168.0.107:5000/api/health`

The Pi runs a git checkout at tag `v1.1.0`.

## Update the Pi from GitHub

```bash
ssh pi@192.168.0.107
cd /home/pi/LEDCLOCK
git pull --ff-only
sudo systemctl restart ledclock.service
```

Check the service and health endpoint:

```bash
systemctl is-active ledclock.service
curl -s http://127.0.0.1:5000/api/health
```

## Important files and secrets

- `config.json` stores user settings and is ignored by git.
- `ledclock/secrets/` stores WiFi credentials and weather keys and is ignored by git.
- Keep both at permission mode `600` and owned by `pi:pi`.
- Do not overwrite these files when updating the app.
- The `rpi-rgb-led-matrix/fonts` folder is needed at runtime for BDF fonts.

## Documentation

- [audit/AUDIT_REPORT_2026-12-18.md](audit/AUDIT_REPORT_2026-12-18.md) - current audit, fixes, release, and deployment state
- [docs/IMPROVEMENT_NOTES.md](docs/IMPROVEMENT_NOTES.md) - prioritized improvement backlog (notes only, not implemented)
- [docs/AUDIT_REPORT.md](docs/AUDIT_REPORT.md) - historical June 2026 audit
- [docs/HARDWARE_CONNECTIONS.md](docs/HARDWARE_CONNECTIONS.md) - wiring summary
- [docs/SHT3X_WIRING_GUIDE.md](docs/SHT3X_WIRING_GUIDE.md) - SHT3X wiring
- [docs/BUZZER_TRANSISTOR_CIRCUIT.md](docs/BUZZER_TRANSISTOR_CIRCUIT.md) - buzzer driver circuit
- [Indian Calendar Scrapper/README.md](Indian Calendar Scrapper/README.md) - calendar scraper usage
