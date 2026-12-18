"""WiFi Hotspot Manager for LED Clock - FIXED VERSION

This version works both when running as root (systemd service) and as regular user.
"""

import logging
import subprocess
import time
import os

logger = logging.getLogger(__name__)
def _make_sudo_prefix():
    """Cache whether we need sudo at module load time."""
    return [] if os.geteuid() == 0 else ['sudo']

_SUDO_PREFIX = _make_sudo_prefix()


class HotspotManager:
    """Manages WiFi hotspot creation and destruction."""
    
    def __init__(self, ssid: str = "MORPH", password: str = "morphclock"):
        """Initialize hotspot manager.
        
        Args:
            ssid: Hotspot network name (default: MORPH)
            password: Hotspot password (default: morphclock)
        """
        self.ssid = ssid
        self.password = password
        self.interface = "wlan0"
        self.ip_address = "192.168.4.1"
        self.dhcp_range = "192.168.4.2,192.168.4.20"
        self._sudo = _SUDO_PREFIX  # Cached at module load
        
        self._is_active = False
        self._hostapd_process = None
        self._dnsmasq_process = None
        
        # Configuration file paths
        self.hostapd_conf = "/tmp/hostapd_morph.conf"
        self.dnsmasq_conf = "/tmp/dnsmasq_morph.conf"
        
        logger.info(f"[HOTSPOT] Initialized with SSID: {ssid} (running as {'root' if not self._sudo else 'user'})")
    
    def is_active(self) -> bool:
        """Check if hotspot is currently active."""
        return self._is_active
    
    def start(self) -> bool:
        """Start the WiFi hotspot.
        
        Returns:
            True if hotspot started successfully, False otherwise
        """
        if self._is_active:
            logger.warning("[HOTSPOT] Hotspot already active")
            return True
        
        try:
            logger.info(f"[HOTSPOT] Starting hotspot '{self.ssid}'...")
            
            # Step 1: Stop any existing WiFi connections
            self._disconnect_wifi()
            
            # Step 2: Configure wlan0 interface
            if not self._configure_interface():
                return False
            
            # Step 3: Create configuration files
            self._create_hostapd_config()
            self._create_dnsmasq_config()
            
            # Step 4: Start dnsmasq (DHCP server)
            if not self._start_dnsmasq():
                self._cleanup()
                return False
            
            # Step 5: Start hostapd (Access Point)
            if not self._start_hostapd():
                self._cleanup()
                return False
            
            self._is_active = True
            logger.info(f"[HOTSPOT] Hotspot '{self.ssid}' started successfully at {self.ip_address}")
            return True
            
        except Exception as e:
            logger.error(f"[HOTSPOT] Error starting hotspot: {e}", exc_info=True)
            self._cleanup()
            return False
    
    def stop(self) -> bool:
        """Stop the WiFi hotspot.
        
        Returns:
            True if hotspot stopped successfully, False otherwise
        """
        if not self._is_active:
            logger.debug("[HOTSPOT] Hotspot not active")
            return True
        
        try:
            logger.info("[HOTSPOT] Stopping hotspot...")
            self._cleanup()
            self._is_active = False
            logger.info("[HOTSPOT] Hotspot stopped successfully")
            return True
            
        except Exception as e:
            logger.error(f"[HOTSPOT] Error stopping hotspot: {e}", exc_info=True)
            return False
    
    def _disconnect_wifi(self) -> None:
        """Disconnect from any WiFi networks."""
        try:
            sudo = self._sudo
            
            # Stop wpa_supplicant service
            subprocess.run(sudo + ['/usr/bin/systemctl', 'stop', 'wpa_supplicant'],
                         capture_output=True, timeout=5)
            
            # Kill any remaining wpa_supplicant processes
            subprocess.run(sudo + ['/usr/bin/killall', '-9', 'wpa_supplicant'], 
                         capture_output=True, timeout=5)
            
            # Disconnect from any networks using nmcli
            subprocess.run(['nmcli', 'device', 'disconnect', 'wlan0'],
                         capture_output=True, timeout=5)
            
            time.sleep(2)
            logger.debug("[HOTSPOT] Disconnected from WiFi networks")
        except Exception as e:
            logger.debug(f"[HOTSPOT] Error disconnecting WiFi: {e}")
    
    def _configure_interface(self) -> bool:
        """Configure wlan0 interface for hotspot mode.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            sudo = self._sudo
            
            # Unblock WiFi if blocked
            subprocess.run(sudo + ['/usr/sbin/rfkill', 'unblock', 'wifi'],
                         capture_output=True, timeout=5)
            
            # Set regulatory domain
            subprocess.run(sudo + ['/usr/sbin/iw', 'reg', 'set', 'US'],
                         capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Bring interface down
            subprocess.run(sudo + ['/usr/sbin/ip', 'link', 'set', self.interface, 'down'],
                         check=True, capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Set IP address
            subprocess.run(sudo + ['/usr/sbin/ip', 'addr', 'flush', 'dev', self.interface],
                         check=True, capture_output=True, timeout=5)
            subprocess.run(sudo + ['/usr/sbin/ip', 'addr', 'add', f'{self.ip_address}/24', 
                          'dev', self.interface],
                         check=True, capture_output=True, timeout=5)
            
            # Bring interface up
            subprocess.run(sudo + ['/usr/sbin/ip', 'link', 'set', self.interface, 'up'],
                         check=True, capture_output=True, timeout=5)
            time.sleep(1.0)  # Give it more time to come up
            
            logger.debug(f"[HOTSPOT] Interface {self.interface} configured with IP {self.ip_address}")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"[HOTSPOT] Error configuring interface: {e}")
            return False
        except Exception as e:
            logger.error(f"[HOTSPOT] Unexpected error configuring interface: {e}")
            return False
    
    def _create_hostapd_config(self) -> None:
        """Create hostapd configuration file."""
        # Optimized config for Raspberry Pi Zero W
        config = f"""interface={self.interface}
driver=nl80211
ssid={self.ssid}
hw_mode=g
channel=6
ieee80211n=1
wmm_enabled=1
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_passphrase={self.password}
wpa_key_mgmt=WPA-PSK
wpa_pairwise=CCMP
rsn_pairwise=CCMP
country_code=US
"""
        with open(self.hostapd_conf, 'w') as f:
            f.write(config)
        
        logger.debug(f"[HOTSPOT] Created hostapd config: {self.hostapd_conf}")
    
    def _create_dnsmasq_config(self) -> None:
        """Create dnsmasq configuration file."""
        config = f"""interface={self.interface}
dhcp-range={self.dhcp_range},255.255.255.0,24h
domain=morph
address=/#/{self.ip_address}
"""
        with open(self.dnsmasq_conf, 'w') as f:
            f.write(config)
        
        logger.debug(f"[HOTSPOT] Created dnsmasq config: {self.dnsmasq_conf}")
    
    def _start_dnsmasq(self) -> bool:
        """Start dnsmasq DHCP server.
        
        Returns:
            True if started successfully, False otherwise
        """
        try:
            sudo = self._sudo
            
            # Kill any existing dnsmasq
            subprocess.run(sudo + ['/usr/bin/killall', 'dnsmasq'], 
                         capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Start dnsmasq in daemon mode
            subprocess.Popen(
                sudo + ['/usr/sbin/dnsmasq', '-C', self.dnsmasq_conf],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            time.sleep(0.5)
            
            logger.debug("[HOTSPOT] dnsmasq started")
            return True
                
        except Exception as e:
            logger.error(f"[HOTSPOT] Error starting dnsmasq: {e}")
            return False
    
    def _start_hostapd(self) -> bool:
        """Start hostapd access point.
        
        Returns:
            True if started successfully, False otherwise
        """
        try:
            sudo = self._sudo
            
            # Kill any existing hostapd
            subprocess.run(sudo + ['/usr/bin/killall', 'hostapd'], 
                         capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Start hostapd in background
            self._hostapd_process = subprocess.Popen(
                sudo + ['/usr/sbin/hostapd', self.hostapd_conf],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Wait a bit and check if it's still running
            time.sleep(2)
            if self._hostapd_process.poll() is not None:
                logger.error("[HOTSPOT] hostapd failed to start")
                return False
            
            logger.debug("[HOTSPOT] hostapd started")
            return True
            
        except Exception as e:
            logger.error(f"[HOTSPOT] Error starting hostapd: {e}")
            return False
    
    def _cleanup(self) -> None:
        """Clean up hotspot processes and configuration."""
        try:
            sudo = self._sudo
            
            # Stop hostapd
            if self._hostapd_process:
                try:
                    self._hostapd_process.terminate()
                    self._hostapd_process.wait(timeout=5)
                except Exception:
                    pass
                self._hostapd_process = None
            
            # Kill any remaining processes
            subprocess.run(sudo + ['/usr/bin/killall', 'hostapd'], 
                         capture_output=True, timeout=5)
            subprocess.run(sudo + ['/usr/bin/killall', 'dnsmasq'], 
                         capture_output=True, timeout=5)
            
            # Reset interface
            try:
                subprocess.run(sudo + ['/usr/sbin/ip', 'addr', 'flush', 'dev', self.interface],
                             capture_output=True, timeout=5)
                subprocess.run(sudo + ['/usr/sbin/ip', 'link', 'set', self.interface, 'down'],
                             capture_output=True, timeout=5)
                subprocess.run(sudo + ['/usr/sbin/ip', 'link', 'set', self.interface, 'up'],
                             capture_output=True, timeout=5)
            except Exception as e:
                logger.debug(f"[HOTSPOT] Error resetting interface: {e}")
            
            # Remove config files
            for conf_file in [self.hostapd_conf, self.dnsmasq_conf]:
                try:
                    if os.path.exists(conf_file):
                        os.remove(conf_file)
                except Exception:
                    pass
            
            logger.debug("[HOTSPOT] Cleanup completed")
            
        except Exception as e:
            logger.error(f"[HOTSPOT] Error during cleanup: {e}")
    
    def get_status(self) -> dict:
        """Get current hotspot status.
        
        Returns:
            Dictionary with status information
        """
        return {
            'active': self._is_active,
            'ssid': self.ssid,
            'ip_address': self.ip_address if self._is_active else None,
            'interface': self.interface
        }
    
    def set_credentials(self, ssid: str, password: str) -> bool:
        """Update hotspot SSID and password.
        
        Args:
            ssid: New SSID
            password: New password (min 8 characters)
            
        Returns:
            True if updated successfully, False otherwise
        """
        if len(password) < 8:
            logger.error("[HOTSPOT] Password must be at least 8 characters")
            return False
        
        was_active = self._is_active
        
        if was_active:
            self.stop()
        
        self.ssid = ssid
        self.password = password
        
        if was_active:
            return self.start()
        
        return True
