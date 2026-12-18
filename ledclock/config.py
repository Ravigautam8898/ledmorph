import json
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import Lock

import logging


CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


@dataclass
class ClockSettings:
    """Shared clock settings used by both the LED renderer and the web UI.

    This is the single source of truth; the clock engine reads from this
    object, and the web/API writes to it.
    """

    use_24h: bool = True
    brightness: int = 50
    date_scroll_speed: float = 0.5  # pixels per frame when scrolling (0.1 = very slow, 5.0 = very fast)
    space_width_adjust: int = -3  # negative = tighter spaces

    # Date / time formats (Python strftime)
    date_format: str = "%a %d %b %Y"
    
    # Phase 3: Visual customization
    time_color_r: int = 255  # Red component (0-255)
    time_color_g: int = 255  # Green component (0-255)
    time_color_b: int = 255  # Blue component (0-255)
    date_color_r: int = 255  # Red component (0-255)
    date_color_g: int = 255  # Green component (0-255)
    date_color_b: int = 255  # Blue component (0-255)
    font_name: str = "9x18"  # Available: 9x18, 10x20, 7x13, 6x10, 5x8, 4x6
    show_seconds: bool = True  # Show/hide seconds in time display


class SettingsStore:
    """Thread-safe settings store with JSON persistence."""

    def __init__(self, path: Path = CONFIG_PATH) -> None:
        self._path = path
        self._lock = Lock()
        self._settings = ClockSettings()
        logging.debug("SettingsStore initialized with defaults: %s", self._settings)
        self.load()

    @property
    def settings(self) -> ClockSettings:
        return self._settings

    def load(self) -> None:
        if not self._path.exists():
            logging.debug("Config file %s does not exist; writing defaults", self._path)
            self.save_locked()  # create default file
            return

        try:
            raw = self._path.read_text(encoding="utf-8")
            logging.debug("Loading settings from %s: %s", self._path, raw)
            data = json.loads(raw)
        except Exception as exc:
            logging.error("Failed to load config %s: %s; keeping defaults", self._path, exc)
            # If config is invalid, keep defaults and overwrite on next save.
            self.save_locked()
            return

        # Map json fields onto the existing ClockSettings instance,
        # falling back to defaults. We do NOT replace the object so
        # any references (e.g. in the clock engine) stay valid.
        defaults = asdict(ClockSettings())

        with self._lock:
            logging.debug("Applying loaded settings onto existing ClockSettings: %s", data)
            for key, default_value in defaults.items():
                if not hasattr(self._settings, key):
                    continue

                if key in data:
                    value = data[key]
                else:
                    value = default_value

                current_value = getattr(self._settings, key)

                if isinstance(current_value, bool):
                    new_value = bool(value)
                elif isinstance(current_value, int):
                    try:
                        new_value = int(value)
                    except (TypeError, ValueError):
                        continue
                elif isinstance(current_value, float):
                    try:
                        new_value = float(value)
                    except (TypeError, ValueError):
                        continue
                elif isinstance(current_value, str):
                    new_value = str(value)
                else:
                    new_value = value

                setattr(self._settings, key, new_value)

    def save(self) -> None:
        """Save settings to disk. Assumes lock is already held if called from update_from_dict."""
        payload = json.dumps(asdict(self._settings), indent=2, sort_keys=True)
        logging.debug("Saving settings to %s: %s", self._path, payload)
        self._path.write_text(payload, encoding="utf-8")
    
    def save_locked(self) -> None:
        """Save settings to disk with lock acquisition."""
        with self._lock:
            self.save()

    def update_from_dict(self, updates: dict) -> ClockSettings:
        """Apply partial updates and persist to disk.

        Unknown keys are ignored; basic type conversions are handled where
        reasonable (e.g. JSON booleans and numbers).

        Important: this mutates the existing ClockSettings instance
        in-place so any references (e.g. in the clock engine) see
        live updates.
        """
        with self._lock:
            logging.debug("update_from_dict called with: %s", updates)
            for key, value in updates.items():
                if not hasattr(self._settings, key):
                    logging.debug("Ignoring unknown setting key: %s", key)
                    continue

                current_value = getattr(self._settings, key)

                # Basic normalization for known types
                if isinstance(current_value, bool):
                    new_value = bool(value)
                elif isinstance(current_value, int):
                    try:
                        new_value = int(value)
                    except (TypeError, ValueError):
                        continue
                elif isinstance(current_value, float):
                    try:
                        new_value = float(value)
                    except (TypeError, ValueError):
                        continue
                elif isinstance(current_value, str):
                    new_value = str(value)
                else:
                    new_value = value

                setattr(self._settings, key, new_value)

            self.save()
            return self._settings
