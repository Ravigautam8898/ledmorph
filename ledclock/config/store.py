"""Settings store with JSON persistence."""

import json
import logging
import os
import shutil
from dataclasses import asdict
from pathlib import Path
from threading import Lock

from .settings import ClockSettings


CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config.json"


class SettingsStore:
    """Thread-safe settings store with JSON persistence."""

    def __init__(self, path: Path = CONFIG_PATH) -> None:
        self._path = path
        self._lock = Lock()
        self._settings = ClockSettings()
        self._notification_manager = None  # Will be set by the clock engine
        logging.debug("SettingsStore initialized with defaults: %s", self._settings)
        self.load()
    
    def set_notification_manager(self, notification_manager):
        """Set the notification manager for settings update notifications."""
        self._notification_manager = notification_manager
        logging.debug("Notification manager attached to SettingsStore")

    @property
    def settings(self) -> ClockSettings:
        """Get current settings."""
        return self._settings

    def load(self) -> None:
        """Load settings from JSON file."""
        if not self._path.exists():
            logging.debug("Config file %s does not exist; writing defaults", self._path)
            self.save_locked()
            return

        try:
            raw = self._path.read_text(encoding="utf-8")
            logging.debug("Loading settings from %s: %s", self._path, raw)
            data = json.loads(raw)
        except Exception as exc:
            logging.error("Failed to load config %s: %s; keeping defaults", self._path, exc)
            self.save_locked()
            return

        # Map json fields onto the existing ClockSettings instance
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

            # --- Font family/size migration ---
            # If time_font is set to a concrete font but family/size are at
            # defaults (morphing/large), infer the correct family+size.
            self._migrate_time_font()
            self._restrict_permissions()

    def _migrate_time_font(self):
        """Infer time_font_family/time_font_size from the resolved time_font."""
        from ..core.font_loader import FontLoader
        s = self._settings
        if s.time_font != "morphing" and s.time_font_family == "morphing":
            family, size = FontLoader.infer_family_size(s.time_font)
            s.time_font_family = family
            s.time_font_size = size
            logging.debug(
                "Migrated time font: '%s' → family='%s', size='%s'",
                s.time_font, family, size,
            )

    # Fields that are set dynamically — exclude from disk writes
    _TRANSIENT_FIELDS = {
        "indoor_temperature",
        "indoor_humidity",
        "temperature_value",
        "humidity_value",
        "weather_text",
        "weather_description",
        "weather_last_update",
        "feels_like",
        "wind_speed",
        "wind_gust",
        "pressure",
        "uvi",
        "visibility",
        "tomorrow_temp_max",
        "tomorrow_temp_min",
        "tomorrow_weather",
        "tomorrow_uvi",
        "sunrise_time",
        "sunset_time",
        "tomorrow_sunrise_time",
        "tomorrow_sunset_time",
        "last_updated_at",
    }

    def _restrict_permissions(self, path: Path = None) -> None:
        """Restrict a config/credential file to owner read/write (0600)."""
        target = path or self._path
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass

    def save(self) -> bool:
        """Save settings to disk atomically. Assumes lock is already held.

        Transient/dynamic fields (sensor readings, weather data) are excluded
        to avoid pointless disk writes every frame. Writes go to a temporary
        file in the same directory, then os.replace() swaps it in. A .bak
        copy of the previous file is kept when possible.

        Returns:
            True on success, False if the file could not be written.
        """
        tmp_path = self._path.with_name(self._path.name + ".tmp")
        backup_path = self._path.with_name(self._path.name + ".bak")
        try:
            raw = asdict(self._settings)
            for key in self._TRANSIENT_FIELDS:
                raw.pop(key, None)
            payload = json.dumps(raw, indent=2, sort_keys=True, default=str)
            logging.debug("Saving settings to %s: %s", self._path, payload)
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            if self._path.exists():
                try:
                    shutil.copy2(self._path, backup_path)
                    self._restrict_permissions(backup_path)
                except OSError as exc:
                    logging.warning("Could not write config backup %s: %s", backup_path, exc)
            os.replace(tmp_path, self._path)
            self._restrict_permissions()
            return True
        except Exception as exc:
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                pass
            logging.error("Failed to save settings to %s: %s", self._path, exc, exc_info=True)
            return False

    def save_locked(self) -> bool:
        """Save settings to disk with lock acquisition.

        Returns:
            True on success, False if the file could not be written.
        """
        with self._lock:
            return self.save()

    def update_from_dict(self, updates: dict) -> ClockSettings:
        """Apply partial updates and persist to disk.

        Unknown keys are ignored; basic type conversions are handled.
        This mutates the existing ClockSettings instance in-place.
        """
        with self._lock:
            logging.debug("update_from_dict called with: %s", updates)
            
            # Track changes for notifications
            changes = []
            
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

                # Track if value actually changed
                if current_value != new_value:
                    changes.append((key, current_value, new_value))
                    logging.info(f"Setting changed: {key} from {current_value} to {new_value}")
                
                setattr(self._settings, key, new_value)
            
            # No changes: do not bump the update flag, save, or notify.
            if not changes:
                return self._settings

            # Bump global settings update flag so renderers can detect changes
            old_last_updated = getattr(self._settings, "last_updated_at", 0.0)
            try:
                from time import time as _now
                self._settings.last_updated_at = _now()
            except Exception:
                logging.exception("Failed to update last_updated_at timestamp")
            
            # temperature_value is always stored in Celsius. Conversion to
            # Fahrenheit happens only in display/UI code, so changing the unit
            # must not alter the stored value.

            if not self.save():
                # Roll back in-memory changes when persistence fails.
                for key, old_value, _ in changes:
                    setattr(self._settings, key, old_value)
                self._settings.last_updated_at = old_last_updated
                raise RuntimeError(f"Failed to save settings to {self._path}")
            
            # Post-save side effects (notifications, weather refresh) — never let
            # errors here propagate; settings are already persisted.
            try:
                self._queue_setting_notifications(changes)
                if self._notification_manager:
                    import random
                    pause_duration = random.uniform(5.0, 10.0)
                    self._notification_manager.pause_rotating_messages(pause_duration)
                    logging.debug(
                        "Paused rotating messages for %.1fs after settings change",
                        pause_duration,
                    )

                # Re-initialize weather manager only when weather settings change.
                if (self._notification_manager and
                        hasattr(self._notification_manager, "weather_manager") and
                        self._notification_manager.weather_manager):
                    changed_keys = {k for (k, _, _) in changes}
                    weather_keys = {
                        "weather_service",
                        "weather_api_key",
                        "weather_latitude",
                        "weather_longitude",
                        "weather_units",
                    }
                    if changed_keys.intersection(weather_keys):
                        wm = self._notification_manager.weather_manager
                        wm._update_service()
                        logging.info("Weather-related settings changed, triggering immediate fetch")
                        wm.force_update()
            except Exception:
                logging.exception("Non-critical error after settings save (notifications/weather)")
            
            return self._settings
    
    def _queue_setting_notifications(self, changes):
        """Queue notifications for setting changes.
        
        Args:
            changes: List of (setting_name, old_value, new_value) tuples
        """
        if not self._notification_manager:
            return
        
        # Import here to avoid circular dependency
        try:
            from ..features.notifications import NotificationType
        except ImportError:
            logging.warning("Could not import NotificationType for notifications")
            return
        
        # Check if auto brightness is being toggled
        auto_brightness_toggled = False
        auto_brightness_new_value = None
        for key, _old_val, new_val in changes:
            if key == 'auto_brightness':
                auto_brightness_toggled = True
                auto_brightness_new_value = new_val
                break
        
        # If auto brightness is being toggled, suppress brightness change notifications
        # from the main loop temporarily to avoid conflicts
        if auto_brightness_toggled:
            self._notification_manager.suppress_auto_brightness_notifications(duration=5.0)
            logging.debug("Auto brightness toggled, suppressing auto brightness notifications")
        
        # Group color changes to avoid multiple notifications
        color_groups = {
            'time_color': ['time_color_r', 'time_color_g', 'time_color_b'],
            'date_color': ['date_color_r', 'date_color_g', 'date_color_b'],
            'weather_color': ['weather_color_r', 'weather_color_g', 'weather_color_b'],
            'morph_flash_color': ['morph_flash_r', 'morph_flash_g', 'morph_flash_b'],
        }
        
        color_changes = {group: False for group in color_groups}
        processed_keys = set()
        
        # Check for color group changes
        for key, _old_val, _new_val in changes:
            for group_name, group_keys in color_groups.items():
                if key in group_keys:
                    color_changes[group_name] = True
                    processed_keys.add(key)
        
        # Queue color change notifications (one per color group)
        for group_name, changed in color_changes.items():
            if changed:
                if group_name == 'time_color':
                    self._notification_manager.queue_notification(
                        "Time Color Updated",
                        NotificationType.SETTING,
                        duration=2.5
                    )
                elif group_name == 'date_color':
                    self._notification_manager.queue_notification(
                        "Date Color Updated",
                        NotificationType.SETTING,
                        duration=2.5
                    )
                elif group_name == 'weather_color':
                    self._notification_manager.queue_notification(
                        "Weather Color Updated",
                        NotificationType.SETTING,
                        duration=2.5
                    )
                elif group_name == 'morph_flash_color':
                    self._notification_manager.queue_notification(
                        "Flash Color Updated",
                        NotificationType.SETTING,
                        duration=2.5
                    )
        
        # Consolidate font changes: if both time_font_family and time_font_size
        # changed together, show a single combined notification.
        changed_keys = {k for k, _, _ in changes}
        if 'time_font_family' in changed_keys and 'time_font_size' in changed_keys:
            family_new = next(v for (k, _, v) in changes if k == 'time_font_family')
            size_new = next(v for (k, _, v) in changes if k == 'time_font_size')
            processed_keys.add('time_font_family')
            processed_keys.add('time_font_size')
            processed_keys.add('time_font')  # JS also sends resolved time_font — skip redundant individual notification
            self._notification_manager.queue_notification(
                f"Font: {family_new.title()} · {size_new.title()}",
                NotificationType.SETTING,
                duration=2.5,
                priority=4
            )
            logging.info(f"Queued consolidated font notification: {family_new.title()} · {size_new.title()}")
        # If only one of the two changed (unusual), fall through to individual handling below.

        # Queue notifications for other changes
        for key, old_val, new_val in changes:
            if key in processed_keys:
                continue
            
            # Skip internal/non-user-facing settings
            if key in ['last_updated_at', 'temperature_value', 'humidity_value', 
                      'weather_text', 'festivals']:
                continue
            
            # Get notification message
            message = self._notification_manager.get_setting_notification(key, old_val, new_val)
            if message:
                # Determine duration based on message length
                duration = 2.5 if len(message) <= 20 else 3.5
                
                self._notification_manager.queue_notification(
                    message,
                    NotificationType.SETTING,
                    duration=duration,
                    priority=4  # Medium priority - can interrupt auto-brightness
                )
                logging.info(f"Queued notification for {key}: {message}")
            else:
                logging.debug(f"No notification message generated for {key} change from {old_val} to {new_val}")
        
        # Special case: When auto brightness is turned ON, show current brightness level AFTER the toggle message
        if auto_brightness_toggled and auto_brightness_new_value:
            # Queue a follow-up notification showing the current brightness
            current_brightness = getattr(self._settings, 'brightness', 50)
            self._notification_manager.queue_notification(
                f"Auto Bri: {current_brightness}%",
                NotificationType.BRIGHTNESS,
                duration=2.5
            )
            logging.debug(f"Queued auto brightness level notification: {current_brightness}%")
