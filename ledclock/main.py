"""Main entry point for the LED clock application."""

import logging

from .config import SettingsStore
from .config.logging_config import setup_logging
from .web import run_web_server
from .app import LEDClock
from .features.weather import WeatherManager
from .core.network import NetworkStatus
from .components.hotspot import HotspotManager
from .components.wifi_manager import WiFiManager
from .components.rtc_manager import RTCManager
from .features.indian_calendar_manager import IndianCalendarManager


def main() -> None:
    """Main entry point for the LED clock application."""
    # Setup logging with debug flag (set DEBUG_ENABLED in logging_config.py)
    setup_logging()

    print("=" * 50)
    print("MORPH PIXEL CLOCK")
    print("=" * 50)
    print("Starting up the clock...")

    store = SettingsStore()
    
    # Initialize RTC manager early (before clock)
    rtc_manager = RTCManager(use_dummy=False)
    logging.info("RTC manager initialized")
    
    clock = LEDClock(store.settings, rtc_manager=rtc_manager)

    store.set_notification_manager(clock.notification_manager)

    # Initialize WiFi and hotspot managers
    hotspot_manager = HotspotManager(ssid="MORPH", password="morphclock")
    wifi_manager = WiFiManager()
    logging.info("WiFi and hotspot managers initialized")

    # Initialize weather manager
    weather_manager = WeatherManager(store.settings, clock.notification_manager)
    weather_manager.start()
    logging.info("Weather manager initialized and started")

    clock.notification_manager.weather_manager = weather_manager
    if clock.smart_weather_display:
        clock.smart_weather_display.weather_manager = weather_manager

    # Initialize Indian Calendar Manager
    indian_calendar_manager = IndianCalendarManager(store, clock.notification_manager)
    indian_calendar_manager.start()
    logging.info("Indian Calendar Manager initialized and started")
    
    # Add network status callback to calendar manager without replacing
    # the callback that NetworkManager registered.
    def on_network_connected(old_status, new_status):
        if new_status == NetworkStatus.CONNECTED:
            indian_calendar_manager.check_and_fetch_when_connected()

    clock.network_manager.network_monitor.add_status_callback(on_network_connected)

    # Pass hotspot manager to network manager
    clock.network_manager.hotspot_manager = hotspot_manager
    logging.info("Hotspot manager attached to network manager")

    # Start web server with all managers (handles app creation + threading)
    run_web_server(
        store,
        weather_manager=weather_manager,
        wifi_manager=wifi_manager,
        hotspot_manager=hotspot_manager,
        indian_calendar_manager=indian_calendar_manager,
    )

    try:
        clock.run(refresh_seconds=0.03)  # ~33 FPS — balances smoothness and CPU usage
    finally:
        weather_manager.stop()
        logging.info("Weather manager stopped")
        
        # Stop Indian Calendar Manager
        indian_calendar_manager.stop()
        logging.info("Indian Calendar Manager stopped")
        
        # Stop hotspot if active
        if hotspot_manager.is_active():
            hotspot_manager.stop()
            logging.info("Hotspot stopped")


if __name__ == "__main__":
    main()
