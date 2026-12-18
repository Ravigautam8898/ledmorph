"""Network monitoring for the LED clock."""

import logging
import threading
import time

from ..core.network import NetworkMonitor, NetworkStatus, get_wifi_ssid, get_ip_address
from ..features.notifications import NotificationType

DEBUG_MAIN = False

class NetworkManager:
    """Manages network monitoring and status updates."""

    def __init__(self, notification_manager, buzzer=None, hotspot_manager=None):
        self.notification_manager = notification_manager
        self.buzzer = buzzer
        self.hotspot_manager = hotspot_manager
        self.network_monitor = NetworkMonitor(check_interval=15.0)
        self.network_monitor.set_status_callback(self._on_network_status_change)
        self._current_network_status = NetworkStatus.UNKNOWN
        self._network_initial_check_done = False
        self._initial_status_shown = False
        self._hotspot_start_timer = None

    def start(self):
        """Start network monitoring with initial status check."""
        if not self._network_initial_check_done:
            def delayed_network_start():
                # Perform immediate check for initial status
                initial_status = self.network_monitor.check_now()
                self._current_network_status = initial_status
                
                # Queue initial network status messages
                self._show_initial_network_status(initial_status)

                # Apply initial state to rotation and hotspot logic.
                # check_now() already updated NetworkMonitor's current status,
                # so the monitor loop will not report this as a change.
                self._update_network_status_in_rotation(initial_status)
                self._manage_hotspot(NetworkStatus.UNKNOWN, initial_status)

                # Start continuous monitoring
                time.sleep(1.0)
                self.network_monitor.start()
                logging.info("Network monitoring started")

            network_thread = threading.Thread(target=delayed_network_start, daemon=True)
            network_thread.start()
            self._network_initial_check_done = True
    
    def _show_initial_network_status(self, status: NetworkStatus):
        """Show initial network status on startup."""
        if self._initial_status_shown:
            return
        
        self._initial_status_shown = True
        
        if status == NetworkStatus.NO_WIFI:
            self.notification_manager.queue_notification(
                "No WiFi",
                NotificationType.WARNING,
                duration=5.0,
                priority=2  # High priority
            )
        elif status == NetworkStatus.WIFI_NO_INTERNET:
            # Show status first, then SSID
            self.notification_manager.queue_notification(
                "No Internet",
                NotificationType.WARNING,
                duration=5.0,
                priority=2  # High priority
            )
            
            ssid = get_wifi_ssid()
            if ssid:
                self.notification_manager.queue_notification(
                    f"WiFi: {ssid}",
                    NotificationType.INFO,
                    duration=4.0,
                    priority=2  # High priority
                )
        elif status == NetworkStatus.CONNECTED:
            # Show "Connected" first, then SSID, then IP
            self.notification_manager.queue_notification(
                "Connected",
                NotificationType.SUCCESS,
                duration=3.0,
                priority=2  # High priority
            )
            
            ssid = get_wifi_ssid()
            if ssid:
                self.notification_manager.queue_notification(
                    f"WiFi: {ssid}",
                    NotificationType.SUCCESS,
                    duration=4.0,
                    priority=2  # High priority
                )
            
            ip_address = get_ip_address()
            if ip_address:
                self.notification_manager.queue_notification(
                    f"{ip_address}:5000",
                    NotificationType.INFO,
                    duration=6.0,
                    priority=2  # High priority - important for user to see
                )

    def _on_network_status_change(self, old_status: NetworkStatus, new_status: NetworkStatus):
        """Callback when network status changes."""
        if DEBUG_MAIN:
            logging.info(f"[MAIN] Network status changed: {old_status.value} -> {new_status.value}")

        self._current_network_status = new_status

        # Update rotating messages to include network status
        self._update_network_status_in_rotation(new_status)
        
        # Manage hotspot based on network status
        self._manage_hotspot(old_status, new_status)

        # Play buzzer sound for WiFi connection/disconnection (only during running clock, not initial startup)
        if old_status != NetworkStatus.UNKNOWN and self.buzzer:
            if new_status == NetworkStatus.CONNECTED and old_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
                # WiFi connected - play ascending tone
                try:
                    self.buzzer.play_wifi_connected_sound()
                    logging.info("[NETWORK] Played WiFi connected sound")
                except Exception as e:
                    logging.error(f"[NETWORK] Error playing WiFi connected sound: {e}")
            elif new_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET) and old_status == NetworkStatus.CONNECTED:
                # WiFi disconnected - play descending tone
                try:
                    self.buzzer.play_wifi_disconnected_sound()
                    logging.info("[NETWORK] Played WiFi disconnected sound")
                except Exception as e:
                    logging.error(f"[NETWORK] Error playing WiFi disconnected sound: {e}")

        if new_status == NetworkStatus.NO_WIFI:
            self.notification_manager.queue_notification(
                "No WiFi",
                NotificationType.WARNING,
                duration=5.0,
                priority=2  # High priority
            )
        elif new_status == NetworkStatus.WIFI_NO_INTERNET:
            ssid = get_wifi_ssid()
            if ssid:
                self.notification_manager.queue_notification(
                    f"WiFi: {ssid}",
                    NotificationType.INFO,
                    duration=4.0,
                    priority=2  # High priority
                )

            self.notification_manager.queue_notification(
                "No Internet",
                NotificationType.WARNING,
                duration=5.0,
                priority=2  # High priority
            )
        elif new_status == NetworkStatus.CONNECTED:
            if old_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
                ssid = get_wifi_ssid()
                if ssid:
                    self.notification_manager.queue_notification(
                        f"WiFi: {ssid}",
                        NotificationType.SUCCESS,
                        duration=4.0,
                        priority=2  # High priority
                    )

                ip_address = get_ip_address()
                if ip_address:
                    self.notification_manager.queue_notification(
                        f"{ip_address}:5000",
                        NotificationType.INFO,
                        duration=5.0,
                        priority=2  # High priority
                    )

                self.notification_manager.queue_notification(
                    "Connected",
                    NotificationType.SUCCESS,
                    duration=3.0,
                    priority=2  # High priority
                )
    
    def _manage_hotspot(self, old_status: NetworkStatus, new_status: NetworkStatus):
        """Manage hotspot based on network status changes."""
        if not self.hotspot_manager:
            return
        
        # Cancel any pending hotspot start timer
        if self._hotspot_start_timer:
            self._hotspot_start_timer.cancel()
            self._hotspot_start_timer = None
        
        # If we have no WiFi or no internet, start hotspot after delay
        if new_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
            if not self.hotspot_manager.is_active():
                logging.info("[NETWORK] No connection - scheduling hotspot start in 30 seconds")
                
                def start_hotspot_delayed():
                    # Double-check status before starting
                    if self._current_network_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
                        logging.info("[NETWORK] Starting hotspot...")
                        success = self.hotspot_manager.start()
                        
                        if success:
                            self.notification_manager.queue_notification(
                                "Connect to MORPH",
                                NotificationType.WARNING,
                                duration=10.0,
                                priority=1
                            )
                            self.notification_manager.queue_notification(
                                "Password: morphclock",
                                NotificationType.INFO,
                                duration=10.0,
                                priority=1
                            )
                        else:
                            logging.error("[NETWORK] Failed to start hotspot")
                
                self._hotspot_start_timer = threading.Timer(30.0, start_hotspot_delayed)
                self._hotspot_start_timer.daemon = True
                self._hotspot_start_timer.start()
        
        # If we're connected, stop hotspot
        elif new_status == NetworkStatus.CONNECTED:
            if self.hotspot_manager.is_active():
                logging.info("[NETWORK] Connected to WiFi - stopping hotspot")
                self.hotspot_manager.stop()
    
    def _update_network_status_in_rotation(self, status: NetworkStatus):
        """Update the rotating messages to include network status when disconnected."""
        self.notification_manager.set_network_status(status)
    
    def get_current_status(self) -> NetworkStatus:
        """Get current network status."""
        return self._current_network_status

    def stop(self):
        """Stop network monitoring and hotspot."""
        self.network_monitor.stop()
        
        # Cancel hotspot timer if pending
        if self._hotspot_start_timer:
            self._hotspot_start_timer.cancel()
            self._hotspot_start_timer = None
        
        # Stop hotspot if active
        if self.hotspot_manager and self.hotspot_manager.is_active():
            self.hotspot_manager.stop()
