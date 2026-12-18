"""Network connectivity utilities with WiFi and internet monitoring."""

import socket
import logging
import subprocess
import time
import threading
from typing import Optional, Callable
from enum import Enum

logger = logging.getLogger(__name__)

# Debug flag - set to False to disable network debug logs
DEBUG_NETWORK = True


class NetworkStatus(Enum):
    """Network connection status."""
    CONNECTED = "connected"              # WiFi connected and internet available
    WIFI_NO_INTERNET = "wifi_no_internet"  # WiFi connected but no internet
    NO_WIFI = "no_wifi"                  # No WiFi connection
    UNKNOWN = "unknown"                  # Status unknown


class NetworkMonitor:
    """Monitor WiFi and internet connectivity with automatic detection."""
    
    def __init__(self, check_interval: float = 10.0):
        """Initialize network monitor.
        
        Args:
            check_interval: Seconds between connectivity checks (default: 10)
        """
        self.check_interval = check_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._current_status = NetworkStatus.UNKNOWN
        self._previous_status = NetworkStatus.UNKNOWN
        self._status_callbacks: list[Callable[[NetworkStatus, NetworkStatus], None]] = []
        self._lock = threading.Lock()
        
        if DEBUG_NETWORK:
            logger.info("[NETWORK] NetworkMonitor initialized with check_interval=%.1fs", check_interval)
    
    def set_status_callback(self, callback: Callable[[NetworkStatus, NetworkStatus], None]) -> None:
        """Replace the status callback with a single callback.

        Args:
            callback: Function that takes (old_status, new_status) as parameters
        """
        self._status_callbacks = [callback] if callback else []
        if DEBUG_NETWORK:
            logger.debug("[NETWORK] Status callback registered")

    def add_status_callback(self, callback: Callable[[NetworkStatus, NetworkStatus], None]) -> None:
        """Add a callback without replacing existing registrations.

        Args:
            callback: Function that takes (old_status, new_status) as parameters
        """
        if callback and callback not in self._status_callbacks:
            self._status_callbacks.append(callback)
            if DEBUG_NETWORK:
                logger.debug("[NETWORK] Additional status callback registered")
    
    def get_current_status(self) -> NetworkStatus:
        """Get current network status."""
        with self._lock:
            return self._current_status
    
    def start(self) -> None:
        """Start monitoring network connectivity in background thread."""
        if self._running:
            logger.warning("[NETWORK] Monitor already running")
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("[NETWORK] Network monitoring started")
    
    def stop(self) -> None:
        """Stop monitoring network connectivity."""
        if not self._running:
            return
        
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
        logger.info("[NETWORK] Network monitoring stopped")
    
    def _monitor_loop(self) -> None:
        """Main monitoring loop running in background thread."""
        while self._running:
            try:
                # Check network status
                new_status = self._check_network_status()
                
                with self._lock:
                    old_status = self._current_status
                    self._current_status = new_status
                
                # Detect status change
                if new_status != old_status:
                    if DEBUG_NETWORK:
                        logger.info(f"[NETWORK] Status changed: {old_status.value} -> {new_status.value}")
                    
                    # Call all registered callbacks
                    for callback in list(self._status_callbacks):
                        try:
                            callback(old_status, new_status)
                        except Exception as e:
                            logger.error(f"[NETWORK] Error in status callback: {e}", exc_info=True)
                
                # Wait before next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"[NETWORK] Error in monitor loop: {e}", exc_info=True)
                time.sleep(self.check_interval)
    
    def _check_network_status(self) -> NetworkStatus:
        """Check current network status.
        
        Returns:
            NetworkStatus indicating current connectivity state
        """
        # First check if WiFi is connected
        if not is_wifi_connected():
            if DEBUG_NETWORK:
                logger.debug("[NETWORK] No WiFi connection detected")
            return NetworkStatus.NO_WIFI
        
        # WiFi is connected, now check internet
        if not is_internet_available():
            if DEBUG_NETWORK:
                logger.debug("[NETWORK] WiFi connected but no internet")
            return NetworkStatus.WIFI_NO_INTERNET
        
        # Both WiFi and internet are available
        if DEBUG_NETWORK:
            logger.debug("[NETWORK] WiFi and internet connected")
        return NetworkStatus.CONNECTED
    
    def check_now(self) -> NetworkStatus:
        """Perform immediate network check and return status.
        
        Returns:
            Current NetworkStatus
        """
        status = self._check_network_status()
        with self._lock:
            self._current_status = status
        return status


def is_wifi_connected() -> bool:
    """Check if WiFi is connected.
    
    Returns:
        True if WiFi is connected, False otherwise
    """
    try:
        # Try using iwgetid command (works on most Linux systems)
        result = subprocess.run(
            ['iwgetid', '-r'],
            capture_output=True,
            text=True,
            timeout=2
        )
        
        # If command succeeds and returns SSID, WiFi is connected
        if result.returncode == 0 and result.stdout.strip():
            if DEBUG_NETWORK:
                ssid = result.stdout.strip()
                logger.debug(f"[NETWORK] WiFi connected to: {ssid}")
            return True
        
        if DEBUG_NETWORK:
            logger.debug("[NETWORK] iwgetid returned no SSID")
        return False
        
    except FileNotFoundError:
        # iwgetid not available, try alternative method
        if DEBUG_NETWORK:
            logger.debug("[NETWORK] iwgetid not found, trying alternative method")
        return _is_wifi_connected_alternative()
    except subprocess.TimeoutExpired:
        logger.warning("[NETWORK] WiFi check timed out")
        return False
    except Exception as e:
        logger.error(f"[NETWORK] Error checking WiFi: {e}")
        return False


def _is_wifi_connected_alternative() -> bool:
    """Alternative method to check WiFi connection using ip command or /sys.
    
    Returns:
        True if WiFi interface is up and has an IP, False otherwise
    """
    # Try using full path to ip command
    for ip_cmd in ['/usr/sbin/ip', '/sbin/ip', 'ip']:
        try:
            result = subprocess.run(
                [ip_cmd, 'addr', 'show', 'wlan0'],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            if result.returncode == 0:
                output = result.stdout
                # Check if interface is UP and has an inet address
                if 'state UP' in output and 'inet ' in output:
                    if DEBUG_NETWORK:
                        logger.debug("[NETWORK] wlan0 is UP with IP address")
                    return True
                
                if DEBUG_NETWORK:
                    logger.debug("[NETWORK] wlan0 not UP or no IP")
                return False
        except FileNotFoundError:
            continue
        except Exception as e:
            if DEBUG_NETWORK:
                logger.debug(f"[NETWORK] Error checking with {ip_cmd}: {e}")
            continue
    
    # Fallback: Check /sys/class/net/wlan0/operstate
    try:
        with open('/sys/class/net/wlan0/operstate', 'r') as f:
            state = f.read().strip()
            if state == 'up':
                if DEBUG_NETWORK:
                    logger.debug("[NETWORK] wlan0 is up (via /sys)")
                return True
    except Exception:
        pass
    
    if DEBUG_NETWORK:
        logger.debug("[NETWORK] Could not determine WiFi status")
    return False


def is_internet_available(timeout: float = 3.0) -> bool:
    """Check for internet connectivity by connecting to reliable hosts.
    
    Args:
        timeout: Connection timeout in seconds (default: 3.0)
    
    Returns:
        True if internet is available, False otherwise
    """
    # Try multiple reliable hosts for redundancy
    hosts = [
        ("8.8.8.8", 53),      # Google DNS
        ("1.1.1.1", 53),      # Cloudflare DNS
        ("208.67.222.222", 53) # OpenDNS
    ]
    
    for host, port in hosts:
        try:
            socket.create_connection((host, port), timeout=timeout)
            if DEBUG_NETWORK:
                logger.debug(f"[NETWORK] Internet available (connected to {host})")
            return True
        except OSError:
            continue
    
    if DEBUG_NETWORK:
        logger.debug("[NETWORK] No internet connectivity detected")
    return False


def get_wifi_ssid() -> Optional[str]:
    """Get the SSID of the currently connected WiFi network.
    
    Returns:
        SSID string if connected, None otherwise
    """
    # Try multiple paths for iwgetid
    for cmd in ['/usr/sbin/iwgetid', '/sbin/iwgetid', 'iwgetid']:
        try:
            result = subprocess.run(
                [cmd, '-r'],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            if result.returncode == 0:
                ssid = result.stdout.strip()
                return ssid if ssid else None
            
            return None
        except FileNotFoundError:
            continue
        except Exception as e:
            if DEBUG_NETWORK:
                logger.debug(f"[NETWORK] Error with {cmd}: {e}")
            continue
    
    # Could not get SSID
    return None


def get_ip_address() -> Optional[str]:
    """Get the current IP address of the WiFi interface.
    
    Returns:
        IP address string if available, None otherwise
    """
    # Try multiple paths for hostname command
    for cmd in ['/usr/bin/hostname', '/bin/hostname', 'hostname']:
        try:
            result = subprocess.run(
                [cmd, '-I'],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            if result.returncode == 0:
                # Get first IP address (usually wlan0)
                ips = result.stdout.strip().split()
                return ips[0] if ips else None
            
            return None
        except FileNotFoundError:
            continue
        except Exception as e:
            if DEBUG_NETWORK:
                logger.debug(f"[NETWORK] Error with {cmd}: {e}")
            continue
    
    # Fallback: Try to get IP from /sys or socket
    try:
        # Try using socket to get IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        pass
    
    return None
