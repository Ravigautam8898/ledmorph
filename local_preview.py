"""Run the LED clock web UI locally for design preview (no LED matrix hardware).

Usage:
    python local_preview.py
Then open http://127.0.0.1:5000
"""

import os
import shutil
import sys
import tempfile
import time
import types
from pathlib import Path

# Stub the hardware-only rgbmatrix package so ledclock.web can import on a PC.
_rgb = types.ModuleType("rgbmatrix")


class _Color:
    def __init__(self, *args, **kwargs):
        pass


class _Font:
    pass


_graphics = types.ModuleType("rgbmatrix.graphics")
_graphics.Color = _Color
_graphics.Font = _Font
_graphics.DrawText = lambda *a, **k: None
_graphics.DrawLine = lambda *a, **k: None
_rgb.graphics = _graphics
sys.modules["rgbmatrix"] = _rgb
sys.modules["rgbmatrix.graphics"] = _graphics

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ledclock.config import SettingsStore  # noqa: E402
from ledclock.web import create_app  # noqa: E402
import ledclock.core.network as net  # noqa: E402

HOTSPOT_MODE = os.environ.get("PREVIEW_HOTSPOT") == "1"

# Use realistic network values on the preview server.
net.is_wifi_connected = lambda: not HOTSPOT_MODE
net.get_wifi_ssid = lambda: None if HOTSPOT_MODE else "Home WiFi"
net.get_ip_address = lambda: None if HOTSPOT_MODE else "192.168.0.107"


class PreviewHotspot:
    def is_active(self):
        return HOTSPOT_MODE

    def stop(self):
        return None


class PreviewWiFi:
    def scan_networks(self):
        return [
            {"ssid": "Home WiFi", "signal": 82, "security": "WPA2", "frequency": "2.4GHz"},
            {"ssid": "Office-5G", "signal": 61, "security": "WPA2", "frequency": "5GHz"},
            {"ssid": "Guest Network", "signal": 38, "security": "WPA2", "frequency": "2.4GHz"},
        ]

    def get_saved_networks(self):
        return [
            {"ssid": "Home WiFi", "saved_at": time.time() - 86400 * 3},
            {"ssid": "Office-5G", "saved_at": time.time() - 86400 * 12},
        ]

    def save_credentials(self, ssid, password):
        return True

    def connect_to_network(self, ssid, password=None):
        return True, "Preview only"

    def forget_network(self, ssid):
        return True


class PreviewCalendar:
    def __init__(self):
        self.notification_manager = None

    def get_status(self):
        return {
            "is_running": True,
            "current_year_has_events": True,
            "next_year_has_events": False,
        }

    def manual_fetch(self, year=None):
        return False

    def force_fetch(self, year=None):
        return False


def main():
    preview_config = Path(tempfile.gettempdir()) / "ledclock_preview_config.json"
    source_config = ROOT / "config.json"
    if source_config.exists() and not preview_config.exists():
        shutil.copy2(source_config, preview_config)
    elif not preview_config.exists():
        preview_config = ROOT / "config.preview.json"

    store = SettingsStore(path=preview_config)
    # Sample telemetry so the weather panel has data in the preview.
    settings = store.settings
    settings.temperature_value = 24.6
    settings.humidity_value = 58.0
    settings.weather_text = "Clear sky"
    settings.weather_last_update = time.time()

    app = create_app(store)
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    app.jinja_env.auto_reload = True
    app.hotspot_manager = PreviewHotspot()
    app.wifi_manager = PreviewWiFi()
    app.indian_calendar_manager = PreviewCalendar()

    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
