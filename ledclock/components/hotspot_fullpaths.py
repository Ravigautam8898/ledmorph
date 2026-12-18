"""WiFi Hotspot Manager for LED Clock - With Full Command Paths

This version uses full paths to commands to work with systemd services.
"""

import logging
import subprocess
import time
import os

logger = logging.getLogger(__name__)


def _find_command(cmd):
    """Find full path to a command."""
    # Common paths for system commands
    paths = [
        f'/usr/sbin/{cmd}',
        f'/sbin/{cmd}',
        f'/usr/bin/{cmd}',
        f'/bin/{cmd}',
    ]
    
    for path in paths:
        if os.path.exists(path):
            return path
    
    # Fallback to just the command name
    return cmd


def _get_sudo():
    """Get sudo command prefix if needed."""
    # If running as root, no need for sudo
    if os.geteuid() == 0:
        return []
    return ['sudo']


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
        
        self._is_active = False
        self._hostapd_process = None
        self._dnsmasq_process = None
        
        # Configuration file paths
        self.hostapd_conf = "/tmp/hostapd_morph.conf"
        self.dnsmasq_conf = "/tmp/dnsmasq_morph.conf"
        
        # Find command paths
        self.cmd_rfkill = _find_command('rfkill')
        self.cmd_iw = _find_command('iw')
        self.cmd_ip = _find_command('ip')
        self.cmd_killall = _find_command('killall')
        self.cmd_systemctl = _find_command('systemctl')
        self.cmd_hostapd = _find_command('hostapd')
        self.cmd_dnsmasq = _find_command('dnsmasq')
        
        logger.info(f"[HOTSPOT] Initialized with SSID: {ssid} (running as {'root' if os.geteuid() == 0 else 'user'})")
        logger.debug(f"[HOTSPOT] Command paths: ip={self.cmd_ip}, rfkill={self.cmd_rfkill}, iw={self.cmd_iw}")
    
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
            sudo = _get_sudo()
            
            # Stop wpa_supplicant service
            subprocess.run(sudo + [self.cmd_systemctl, 'stop', 'wpa_supplicant'],
                         capture_output=True, timeout=5)
            
            # Kill any remaining wpa_supplicant processes
            subprocess.run(sudo + [self.cmd_killall, '-9', 'wpa_supplicant'], 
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
            sudo = _get_sudo()
            
            # Unblock WiFi if blocked
            subprocess.run(sudo + [self.cmd_rfkill, 'unblock', 'wifi'],
                         capture_output=True, timeout=5)
            
            # Set regulatory domain
            subprocess.run(sudo + [self.cmd_iw, 'reg', 'set', 'US'],
                         capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Bring interface down
            subprocess.run(sudo + [self.cmd_ip, 'link', 'set', self.interface, 'down'],
                         check=True, capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Set IP address
            subprocess.run(sudo + [self.cmd_ip, 'addr', 'flush', 'dev', self.interface],
                         check=True, capture_output=True, timeout=5)
            subprocess.run(sudo + [self.cmd_ip, 'addr', 'add', f'{self.ip_address}/24', 
                          'dev', self.interface],
                         check=True, capture_output=True, timeout=5)
            
            # Bring interface up
            subprocess.run(sudo + [self.cmd_ip, 'link', 'set', self.interface, 'up'],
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
            sudo = _get_sudo()
            
            # Kill any existing dnsmasq
            subprocess.run(sudo + [self.cmd_killall, 'dnsmasq'], 
                         capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Start dnsmasq in daemon mode
            subprocess.Popen(
                sudo + [self.cmd_dnsmasq, '-C', self.dnsmasq_conf],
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
            sudo = _get_sudo()
            
            # Kill any existing hostapd
            subprocess.run(sudo + [self.cmd_killall, 'hostapd'], 
                         capture_output=True, timeout=5)
            time.sleep(0.5)
            
            # Start hostapd in background
            self._hostapd_process = subprocess.Popen(
                sudo + [self.cmd_hostapd, self.hostapd_conf],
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
            sudo = _get_sudo()
            
            # Stop hostapd
            if self._hostapd_process:
                try:
                    self._hostapd_process.terminate()
                    self._hostapd_process.wait(timeout=5)
                except Exception:
                    pass
                self._hostapd_process = None
            
            # Kill any remaining processes
            subprocess.run(sudo + [self.cmd_killall, 'hostapd'], 
                         capture_output=True, timeout=5)
            subprocess.run(sudo + [self.cmd_killall, 'dnsmasq'], 
                         capture_output=True, timeout=5)
            
            # Reset interface
            try:
                subprocess.run(sudo + [self.cmd_ip, 'addr', 'flush', 'dev', self.interface],
                             capture_output=True, timeout=5)
                subprocess.run(sudo + [self.cmd_ip, 'link', 'set', self.interface, 'down'],
                             capture_output=True, timeout=5)
                subprocess.run(sudo + [self.cmd_ip, 'link', 'set', self.interface, 'up'],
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
