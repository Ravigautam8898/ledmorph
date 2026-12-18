from __future__ import annotations

import logging
import time
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime
from functools import wraps
from threading import Lock, Thread
from typing import Any, Dict
from urllib.parse import urlparse

# Track server start time for uptime reporting
_SERVER_START_TIME = time.time()

from flask import Flask, jsonify, render_template, request
from .features.notifications import NotificationType

from .config import SettingsStore

# ---------------------------------------------------------------------------
# Rate limiter (in-memory, per-process)
# ---------------------------------------------------------------------------


class RateLimiter:
    """Simple sliding-window rate limiter keyed by endpoint name.

    Thread-safe: uses a lock around all mutations.
    """

    def __init__(self) -> None:
        self._limits: dict[str, tuple[int, float]] = {}
        self._history: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def set_limit(self, key: str, count: int, window: float) -> None:
        """Allow at most `count` requests per `window` seconds."""
        self._limits[key] = (count, window)

    def is_allowed(self, key: str) -> bool:
        with self._lock:
            if key not in self._limits:
                return True
            limit_count, window_seconds = self._limits[key]
            now = time.time()
            cutoff = now - window_seconds
            # Prune stale entries
            self._history[key] = [t for t in self._history[key] if t > cutoff]
            if len(self._history[key]) >= limit_count:
                return False
            self._history[key].append(now)
            return True


_limiter = RateLimiter()


def rate_limit(key: str):
    """Decorator that enforces the configured rate limit for *key*."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not _limiter.is_allowed(key):
                return jsonify({"error": "Rate limit exceeded. Please slow down."}), 429
            return f(*args, **kwargs)
        return wrapper
    return decorator


SPECIAL_EVENT_PREFIXES = ("BIRTHDAY:", "ANNIVERSARY:")


def _normalize_regular_event_date(raw_date: str, year_hint: str = "") -> str:
    """Return a one-time event date in YYYY-MM-DD format."""
    parts = [p.strip() for p in raw_date.split("-")]
    if len(parts) == 3:
        if len(parts[0]) == 4 and parts[0].isdigit():
            return f"{parts[0]}-{parts[1].zfill(2)}-{parts[2].zfill(2)}"
        return f"{parts[2]}-{parts[1].zfill(2)}-{parts[0].zfill(2)}"
    if len(parts) == 2:
        year = year_hint if (year_hint.isdigit() and len(year_hint) == 4) else str(datetime.now().year)
        if not (1900 <= int(year) <= 2100):
            year = str(datetime.now().year)
        day, month = parts
        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
    return raw_date.strip()


def _normalize_special_event_date(raw_date: str) -> str:
    """Return a recurring birthday/anniversary date in MM-DD format."""
    parts = [p.strip() for p in raw_date.split("-")]
    if len(parts) == 3:
        if len(parts[0]) == 4 and parts[0].isdigit():
            month, day = parts[1], parts[2]
        else:
            day, month = parts[0], parts[1]
        return f"{month.zfill(2)}-{day.zfill(2)}"
    if len(parts) == 2:
        # The UI/CSV format is DD-MM; storage uses MM-DD.
        day, month = parts
        return f"{month.zfill(2)}-{day.zfill(2)}"
    return raw_date.strip()


# ---------------------------------------------------------------------------
# CSRF protection via Origin / Referer validation
# ---------------------------------------------------------------------------


def _get_expected_origins() -> list[str]:
    """Return a list of allowed origins derived from the Host header."""
    host = request.headers.get("Host", "")
    if not host:
        return []
    return [f"http://{host}", f"https://{host}"]


def require_same_origin(f):
    """Decorator that checks the Origin / Referer header matches the Host.

    Requests without either header are allowed (CLI / curl requests).
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        origin = request.headers.get("Origin")
        referer = request.headers.get("Referer")

        # No origin info at all  →  allow (curl, CLI tools, etc.)
        if not origin and not referer:
            return f(*args, **kwargs)

        expected = _get_expected_origins()

        if origin and origin in expected:
            return f(*args, **kwargs)

        if referer:
            try:
                parsed = urlparse(referer)
                ref_origin = f"{parsed.scheme}://{parsed.netloc}"
                if ref_origin in expected:
                    return f(*args, **kwargs)
            except Exception:
                pass

        logging.warning(
            "CSRF validation failed: origin=%s referer=%s host=%s",
            origin, referer, request.headers.get("Host", ""),
        )
        return jsonify({"error": "Invalid request origin"}), 403

    return wrapper


def create_app(settings_store: SettingsStore) -> Flask:
    """Create and configure the Flask application."""
    # Create Flask app with the web module as the package
    # This tells Flask to look for templates in the web/templates directory
    app = Flask(__name__)
    
    # Attach the settings store to the app
    app.settings_store = settings_store
    
    # Register API routes
    create_api_routes(app)
    
    return app


def create_api_routes(app) -> None:
    """Register API routes with the Flask app."""

    # Configure rate limits
    _limiter.set_limit("settings", 10, 60)        # 10 POSTs per minute
    _limiter.set_limit("reboot", 2, 60)            # 2 Pi reboots per minute
    _limiter.set_limit("restart_clock", 5, 60)      # 5 clock restarts per minute
    _limiter.set_limit("wifi_configure", 5, 60)    # 5 WiFi configs per minute
    _limiter.set_limit("wifi_forget", 5, 60)        # 5 forgets per minute
    _limiter.set_limit("weather_refresh", 3, 60)    # 3 weather refreshes per minute
    _limiter.set_limit("calendar_fetch", 3, 120)    # 3 calendar fetches per 2 minutes
    _limiter.set_limit("settings_read", 60, 60)     # 60 settings reads per minute
    _limiter.set_limit("wifi_scan", 10, 60)         # 10 WiFi scans per minute
    _limiter.set_limit("wifi_status", 60, 60)       # 60 status reads per minute
    _limiter.set_limit("wifi_saved", 30, 60)        # 30 saved-list reads per minute
    _limiter.set_limit("weather_current", 30, 60)   # 30 weather reads per minute
    _limiter.set_limit("calendar_status", 30, 60)   # 30 calendar status reads per minute
    
    @app.get("/api/health")
    def health_check() -> tuple:
        """Health check endpoint for systemd and monitoring.

        Returns HTTP 200 with status information about the clock service.
        Used by the systemd HealthCheck option to monitor service liveness.
        """
        uptime_seconds = time.time() - _SERVER_START_TIME
        hours, remainder = divmod(int(uptime_seconds), 3600)
        minutes, seconds = divmod(remainder, 60)

        settings_store = getattr(app, 'settings_store', None)
        weather_manager = getattr(app, 'weather_manager', None)
        wifi_manager = getattr(app, 'wifi_manager', None)
        hotspot_manager = getattr(app, 'hotspot_manager', None)

        return jsonify({
            "status": "ok",
            "service": "morph-pixel-clock",
            "uptime": {
                "seconds": uptime_seconds,
                "display": f"{hours}h {minutes}m {seconds}s",
            },
            "components": {
                "settings_store": settings_store is not None,
                "weather_manager": weather_manager is not None,
                "wifi_manager": wifi_manager is not None,
                "hotspot_active": hotspot_manager.is_active() if hotspot_manager else False,
            },
        }), 200

    @app.get("/")
    def index():
        """Serve the main page (landing or settings based on hotspot status)."""
        try:
            # Check if hotspot is active
            hotspot_manager = getattr(app, 'hotspot_manager', None)
            if hotspot_manager and hotspot_manager.is_active():
                # Show landing page when in hotspot mode
                logging.info("Rendering hotspot_landing.html template")
                return render_template("hotspot_landing.html")
            else:
                # Show settings page when connected to WiFi
                logging.info("Rendering index.html template")
                return render_template("index.html")
        except Exception as e:
            logging.error(f"Error rendering template: {e}")
            raise
    
    @app.get("/api/settings")
    @rate_limit("settings_read")
    def get_settings() -> Any:
        """Get current clock settings."""
        settings_store = getattr(app, 'settings_store', None)
        if settings_store is None:
            logging.error("Settings store not configured")
            return jsonify({"error": "Settings store not configured"}), 500
        settings_dict = asdict(settings_store.settings)
        # Convert festivals dict to CSV for UI
        # Split semicolon-separated events back into separate lines with year information
        if 'festivals' in settings_dict:
            festivals = settings_dict['festivals']
            csv_lines = []
            for date, names in festivals.items():
                # Split by semicolon to handle multiple events per date
                for name in names.split(';'):
                    name = name.strip()
                    if name:
                        # Preserve recurring special events with year marker '*'
                        if name.startswith(SPECIAL_EVENT_PREFIXES):
                            # Storage key is MM-DD; UI/CSV format is DD-MM.
                            display_date = date
                            date_parts = date.split('-')
                            if len(date_parts) == 2:
                                display_date = f"{date_parts[1]}-{date_parts[0]}"
                            csv_lines.append(f"{display_date},*,{name}")
                        else:
                            # Parse year from date if available, otherwise use current year
                            current_year = datetime.now().year
                            parts = date.split('-')
                            year = current_year
                            
                            if len(parts) == 3:
                                # Date includes year (YYYY-MM-DD or DD-MM-YYYY)
                                try:
                                    year = int(parts[0])
                                    if not (1900 <= year <= 2100):
                                        year = int(parts[2])
                                except ValueError:
                                    year = current_year
                            
                            csv_lines.append(f"{date},{year},{name}")
            settings_dict['festivals_csv'] = '\n'.join(csv_lines)
        logging.info(f"Returning settings: {settings_dict}")
        return jsonify(settings_dict)

    @app.post("/api/settings")
    @require_same_origin
    @rate_limit("settings")
    def update_settings() -> Any:
        """Update clock settings."""
        settings_store = getattr(app, 'settings_store', None)
        if settings_store is None:
            logging.error("Settings store not configured")
            return jsonify({"error": "Settings store not configured"}), 500
            
        try:
            payload: Dict[str, Any] = request.get_json(force=True) or {}
            logging.info(f"Received settings update request: {payload}")

            # Parse festivals_csv into festivals dict
            # Support multiple events per date by storing as comma-separated values
            if 'festivals_csv' in payload:
                csv_text = payload['festivals_csv']
                festivals = {}
                for line in csv_text.strip().split('\n'):
                    line = line.strip()
                    if not line:
                        continue
                    if ',' in line:
                        parts = line.split(',', 2)  # Split into max 3 parts: date, year, event
                        if len(parts) >= 3:
                            raw_date = parts[0].strip()
                            year = parts[1].strip()
                            name = parts[2].strip()
                            is_special = year == '*'
                        elif len(parts) == 2:
                            # Legacy format: date,event (backward compatibility)
                            raw_date = parts[0].strip()
                            year = ''
                            name = parts[1].strip()
                            is_special = name.startswith(SPECIAL_EVENT_PREFIXES)
                        else:
                            continue

                        if not name:
                            continue

                        if is_special:
                            # Special events are recurring and stored as MM-DD
                            date = _normalize_special_event_date(raw_date)
                        else:
                            # Regular events are one-time and stored as YYYY-MM-DD
                            date = _normalize_regular_event_date(raw_date, year)

                        # If date already exists, append with semicolon separator
                        if date in festivals:
                            festivals[date] = festivals[date] + ';' + name
                        else:
                            festivals[date] = name
                payload['festivals'] = festivals
                del payload['festivals_csv']

            updated = settings_store.update_from_dict(payload)
            logging.info(f"Settings updated successfully: {asdict(updated)}")
            return jsonify(asdict(updated))
        except Exception as e:
            logging.error(f"Error updating settings: {e}")
            return jsonify({"error": str(e)}), 500

    @app.post("/api/settings/reset")
    @require_same_origin
    @rate_limit("settings")
    def reset_settings() -> Any:
        """Reset settings to defaults and persist them."""
        settings_store = getattr(app, 'settings_store', None)
        if settings_store is None:
            logging.error("Settings store not configured")
            return jsonify({"error": "Settings store not configured"}), 500
            
        try:
            from .config import ClockSettings
            defaults = ClockSettings()
            settings_store.update_from_dict(asdict(defaults))
            logging.info("Settings reset to defaults")
            return jsonify(asdict(settings_store.settings))
        except Exception as e:
            logging.error(f"Error resetting settings: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.post("/api/reboot-pi")
    @require_same_origin
    @rate_limit("reboot")
    def reboot_pi() -> Any:
        """Reboot the entire Pi system."""
        import subprocess
        
        try:
            logging.info("Initiating Pi reboot...")
            # Use the full path to the sudo command to ensure it's found
            subprocess.run(['/usr/bin/sudo', 'reboot'], check=True)
            return jsonify({"message": "Pi reboot initiated"}), 200
        except subprocess.CalledProcessError as e:
            logging.error(f"Error initiating Pi reboot: {e}")
            return jsonify({"error": "Failed to initiate Pi reboot"}), 500
        except Exception as e:
            logging.error(f"Unexpected error: {e}")
            return jsonify({"error": str(e)}), 500

    @app.post("/api/restart-clock")
    @require_same_origin
    @rate_limit("restart_clock")
    def restart_clock() -> Any:
        """Restart only the ledclock service (does NOT reboot the Pi).

        Uses subprocess.Popen (not .run) because systemctl restart will kill
        the current process — we need to return the HTTP response *before*
        the process is terminated.
        """
        import subprocess

        try:
            logging.info("Restarting ledclock service...")
            subprocess.Popen(
                ['/usr/bin/sudo', '/usr/bin/systemctl', 'restart', 'ledclock.service'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return jsonify({"message": "Clock service restart initiated"}), 200
        except Exception as e:
            logging.error(f"Unexpected error restarting clock: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.get("/api/wifi/scan")
    @rate_limit("wifi_scan")
    def scan_wifi() -> Any:
        """Scan for available WiFi networks."""
        wifi_manager = getattr(app, 'wifi_manager', None)
        if not wifi_manager:
            return jsonify({"error": "WiFi manager not available"}), 500
        
        try:
            networks = wifi_manager.scan_networks()
            return jsonify({"networks": networks}), 200
        except Exception as e:
            logging.error(f"Error scanning WiFi: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.post("/api/wifi/configure")
    @require_same_origin
    @rate_limit("wifi_configure")
    def configure_wifi() -> Any:
        """Configure and connect to a WiFi network."""
        wifi_manager = getattr(app, 'wifi_manager', None)
        hotspot_manager = getattr(app, 'hotspot_manager', None)
        
        if not wifi_manager:
            return jsonify({"error": "WiFi manager not available"}), 500
        
        try:
            payload = request.get_json(force=True) or {}
            ssid = payload.get('ssid')
            password = payload.get('password')
            
            if not ssid:
                return jsonify({"error": "SSID is required"}), 400
            
            # Save credentials
            wifi_manager.save_credentials(ssid, password)
            
            # Stop hotspot if active
            if hotspot_manager and hotspot_manager.is_active():
                hotspot_manager.stop()
            
            # Connect to network
            success, message = wifi_manager.connect_to_network(ssid, password)
            
            if success:
                return jsonify({"success": True, "message": message}), 200
            else:
                return jsonify({"success": False, "message": message}), 400
                
        except Exception as e:
            logging.error(f"Error configuring WiFi: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.get("/api/wifi/status")
    @rate_limit("wifi_status")
    def wifi_status() -> Any:
        """Get current WiFi connection status."""
        try:
            from .core.network import is_wifi_connected, get_wifi_ssid, get_ip_address
            
            connected = is_wifi_connected()
            ssid = get_wifi_ssid() if connected else None
            ip = get_ip_address() if connected else None
            
            hotspot_manager = getattr(app, 'hotspot_manager', None)
            hotspot_active = hotspot_manager.is_active() if hotspot_manager else False
            
            return jsonify({
                "connected": connected,
                "ssid": ssid,
                "ip_address": ip,
                "hotspot_active": hotspot_active
            }), 200
            
        except Exception as e:
            logging.error(f"Error getting WiFi status: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.get("/api/wifi/saved")
    @rate_limit("wifi_saved")
    def get_saved_networks() -> Any:
        """Get list of saved WiFi networks."""
        wifi_manager = getattr(app, 'wifi_manager', None)
        if not wifi_manager:
            return jsonify({"error": "WiFi manager not available"}), 500
        
        try:
            networks = wifi_manager.get_saved_networks()
            return jsonify({"networks": networks}), 200
        except Exception as e:
            logging.error(f"Error getting saved networks: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.delete("/api/wifi/saved/<ssid>")
    @require_same_origin
    @rate_limit("wifi_forget")
    def forget_network(ssid: str) -> Any:
        """Forget a saved WiFi network."""
        wifi_manager = getattr(app, 'wifi_manager', None)
        if not wifi_manager:
            return jsonify({"error": "WiFi manager not available"}), 500
        
        try:
            success = wifi_manager.forget_network(ssid)
            if success:
                return jsonify({"message": f"Network '{ssid}' forgotten"}), 200
            else:
                return jsonify({"error": "Failed to forget network"}), 500
        except Exception as e:
            logging.error(f"Error forgetting network: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.get("/wifi-setup")
    def wifi_setup_page():
        """Serve the WiFi setup page."""
        try:
            return render_template("wifi_setup.html")
        except Exception as e:
            logging.error(f"Error rendering WiFi setup template: {e}")
            raise
    
    @app.get("/api/weather/current")
    @rate_limit("weather_current")
    def get_current_weather() -> Any:
        """Get current weather data."""
        weather_manager = getattr(app, 'weather_manager', None)
        if weather_manager:
            data = weather_manager.get_current_data()
            if data:
                return jsonify({
                    "temperature": data.temperature,
                    "feels_like": data.feels_like,
                    "humidity": data.humidity,
                    "weather_main": data.weather_main,
                    "weather_description": data.weather_description,
                    "weather_icon": data.weather_icon,
                    "last_update": data.timestamp
                }), 200
        return jsonify({"error": "No weather data available"}), 404
    
    @app.post("/api/weather/refresh")
    @require_same_origin
    @rate_limit("weather_refresh")
    def refresh_weather() -> Any:
        """Force refresh weather data."""
        weather_manager = getattr(app, 'weather_manager', None)
        if weather_manager:
            # Trigger immediate update
            weather_manager.force_update()
            return jsonify({"message": "Weather refresh initiated"}), 200
        return jsonify({"error": "Weather manager not available"}), 500

    @app.post("/api/events/fetch-indian-calendar")
    @require_same_origin
    @rate_limit("calendar_fetch")
    def fetch_indian_calendar() -> Any:
        """Fetch Indian calendar events from DrikPanchang and import them."""
        indian_calendar_manager = getattr(app, 'indian_calendar_manager', None)
        if not indian_calendar_manager:
            return jsonify({"error": "Indian Calendar Manager not available"}), 500
        
        try:
            import sys
            import os
            
            # Add the Indian Calendar Scrapper directory to Python path
            scraper_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Indian Calendar Scrapper")
            if scraper_dir not in sys.path:
                sys.path.insert(0, scraper_dir)
            
            # Import the scraper
            from indian_calendar_scraper import scrape_calendar_data, save_to_csv
            
            # Get year from request or use current year
            payload = request.get_json(force=True) or {}
            year = payload.get('year')
            
            if not year:
                from datetime import datetime
                year = datetime.now().year
            
            # Scrape the calendar data
            events = scrape_calendar_data(year)
            
            if not events:
                return jsonify({"error": "Failed to fetch calendar data"}), 500
            
            # Convert to festivals format — normalize DD-MM-YYYY to YYYY-MM-DD
            festivals = {}
            for event in events:
                raw_date = event['date']  # Scraper returns DD-MM-YYYY
                name = event['event_name']
                # Normalize DD-MM-YYYY to YYYY-MM-DD for consistent lookup in events.py
                parts = raw_date.split('-')
                if len(parts) == 3:
                    date = f"{parts[2]}-{parts[1]}-{parts[0]}"  # YYYY-MM-DD
                else:
                    date = raw_date
                
                # If date already exists, append with semicolon separator
                if date in festivals:
                    festivals[date] = festivals[date] + ';' + name
                else:
                    festivals[date] = name
            
            # Update settings with the new events
            settings_store = getattr(app, 'settings_store', None)
            if settings_store is None:
                return jsonify({"error": "Settings store not configured"}), 500
            
            # Merge with existing events - check for duplicates and overwrite
            existing_festivals = settings_store.settings.festivals.copy()
            new_events_count = 0
            duplicate_events_count = 0
            
            for date, new_names in festivals.items():
                # Split new names into individual events
                new_event_list = [name.strip() for name in new_names.split(';') if name.strip()]
                
                if date in existing_festivals:
                    # Get existing events for this date
                    existing_names = existing_festivals[date]
                    existing_event_list = [name.strip() for name in existing_names.split(';') if name.strip()]
                    
                    # Check for duplicates and add only new events
                    for new_event in new_event_list:
                        if new_event not in existing_event_list:
                            existing_event_list.append(new_event)
                            new_events_count += 1
                        else:
                            duplicate_events_count += 1
                    # Update the date with combined events
                    existing_festivals[date] = ';'.join(existing_event_list)
                else:
                    # No existing events for this date, add all new events
                    existing_festivals[date] = new_names
                    new_events_count += len(new_event_list)
            
            # Update settings
            settings_store.update_from_dict({'festivals': existing_festivals})
            
            # Save to CSV file for backup
            csv_filename = f"indian_calendar_events_{year}.csv"
            csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Indian Calendar Scrapper", csv_filename)
            save_to_csv(events, csv_path)
            
            # Send notification via the notification manager
            notification_manager = indian_calendar_manager.notification_manager
            if notification_manager:
                if new_events_count > 0:
                    notification_manager.queue_notification(
                        f"Added {new_events_count} events for {year}",
                        NotificationType.SUCCESS,
                        duration=4.0,
                        priority=2
                    )
                else:
                    notification_manager.queue_notification(
                        f"Calendar Updated for {year}",
                        NotificationType.SUCCESS,
                        duration=4.0,
                        priority=2
                    )
            
            return jsonify({
                "message": f"Successfully imported {new_events_count} new events for {year} (skipped {duplicate_events_count} duplicates)",
                "year": year,
                "events_count": new_events_count,
                "new_events_count": new_events_count,
                "total_events_count": len(events),
                "duplicates_skipped": duplicate_events_count,
                "csv_file": csv_filename
            }), 200
            
        except ImportError as e:
            logging.error(f"Failed to import Indian calendar scraper: {e}")
            return jsonify({"error": "Indian calendar scraper not available"}), 500
        except Exception as e:
            logging.error(f"Error fetching Indian calendar: {e}")
            return jsonify({"error": str(e)}), 500

    @app.get("/api/events/calendar-status")
    @rate_limit("calendar_status")
    def get_calendar_status() -> Any:
        """Get current status of the Indian Calendar Manager."""
        indian_calendar_manager = getattr(app, 'indian_calendar_manager', None)
        if not indian_calendar_manager:
            return jsonify({"error": "Indian Calendar Manager not available"}), 500
        
        try:
            status = indian_calendar_manager.get_status()
            return jsonify(status), 200
        except Exception as e:
            logging.error(f"Error getting calendar status: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.post("/api/events/manual-fetch")
    @require_same_origin
    @rate_limit("calendar_fetch")
    def manual_fetch_calendar() -> Any:
        """Manual fetch for current year or specified year."""
        indian_calendar_manager = getattr(app, 'indian_calendar_manager', None)
        if not indian_calendar_manager:
            return jsonify({"error": "Indian Calendar Manager not available"}), 500
        
        try:
            payload = request.get_json(force=True) or {}
            year = payload.get('year')
            
            success = indian_calendar_manager.manual_fetch(year)
            
            if success:
                return jsonify({"message": f"Manual fetch completed for year {year or 'current'}"}), 200
            else:
                return jsonify({"message": f"Manual fetch failed or events already exist for year {year or 'current'}"}), 400
                
        except Exception as e:
            logging.error(f"Error in manual fetch: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.post("/api/events/force-fetch")
    @require_same_origin
    @rate_limit("calendar_fetch")
    def force_fetch_calendar() -> Any:
        """Force fetch even if events already exist for the year."""
        indian_calendar_manager = getattr(app, 'indian_calendar_manager', None)
        if not indian_calendar_manager:
            return jsonify({"error": "Indian Calendar Manager not available"}), 500
        
        try:
            payload = request.get_json(force=True) or {}
            year = payload.get('year')
            
            success = indian_calendar_manager.force_fetch(year)
            
            if success:
                return jsonify({"message": f"Force fetch completed for year {year or 'current'}"}), 200
            else:
                return jsonify({"message": f"Force fetch failed for year {year or 'current'}"}), 400
                
        except Exception as e:
            logging.error(f"Error in force fetch: {e}")
            return jsonify({"error": str(e)}), 500


def run_web_server(store: SettingsStore, weather_manager=None, wifi_manager=None, hotspot_manager=None, indian_calendar_manager=None, host: str = "0.0.0.0", port: int = 5000) -> Thread:
    """Start the Flask app in a background thread.

    Args:
        store: SettingsStore instance
        weather_manager: Optional WeatherManager instance for weather API endpoints
        wifi_manager: Optional WiFiManager instance for WiFi endpoints
        hotspot_manager: Optional HotspotManager instance
        indian_calendar_manager: Optional IndianCalendarManager instance
        host: Host to bind to
        port: Port to bind to

    Returns the Thread object; the caller can choose to join it or let it
    run in the background. This keeps the web UI and the clock engine in
    the same process, sharing the SettingsStore.
    """
    app = create_app(store)
    
    # Attach managers if provided
    if weather_manager:
        app.weather_manager = weather_manager
        logging.info("Weather manager attached to Flask app")
    
    if wifi_manager:
        app.wifi_manager = wifi_manager
        logging.info("WiFi manager attached to Flask app")
    
    if hotspot_manager:
        app.hotspot_manager = hotspot_manager
        logging.info("Hotspot manager attached to Flask app")

    if indian_calendar_manager:
        app.indian_calendar_manager = indian_calendar_manager
        logging.info("Indian Calendar Manager attached to Flask app")

    def _run() -> None:
        # Disable the reloader because we're running in a thread.
        app.run(
            host=host,
            port=port,
            debug=False,  # Disable debug mode to avoid werkzeug.debug error
            use_reloader=False,
            threaded=True,  # handle requests in worker threads
        )

    t = Thread(target=_run, daemon=True)
    t.start()
    return t
