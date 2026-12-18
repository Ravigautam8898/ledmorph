"""WiFi Manager for scanning and connecting to networks."""

import logging
import subprocess
import json
import os
import time
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

# Use absolute paths so the service works even with a minimal PATH.
NMCLI_CMD = "/usr/bin/nmcli"
SUDO_CMD = "/usr/bin/sudo"
IP_CMD = "/usr/bin/ip"


class WiFiManager:
    """Manages WiFi scanning, credentials, and connections."""
    
    def __init__(self, credentials_file: str = None):
        """Initialize WiFi manager.
        
        Args:
            credentials_file: Path to credentials storage file
        """
        if credentials_file is None:
            # Default to secrets directory
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            credentials_file = os.path.join(base_dir, 'secrets', 'wifi_credentials.json')
        
        self.credentials_file = credentials_file
        self._ensure_credentials_file()
        try:
            os.chmod(self.credentials_file, 0o600)
        except OSError:
            pass
        
        logger.info(f"[WIFI] WiFi Manager initialized, credentials: {credentials_file}")
    
    def _ensure_credentials_file(self) -> None:
        """Ensure credentials file exists."""
        os.makedirs(os.path.dirname(self.credentials_file), exist_ok=True)
        
        if not os.path.exists(self.credentials_file):
            with open(self.credentials_file, 'w') as f:
                json.dump({'networks': []}, f)
            try:
                os.chmod(self.credentials_file, 0o600)
            except OSError:
                pass
    
    def scan_networks(self) -> List[Dict[str, any]]:
        """Scan for available WiFi networks.
        
        Returns:
            List of dictionaries with network information:
            [
                {
                    'ssid': 'NetworkName',
                    'signal': 75,  # Signal strength percentage
                    'security': 'WPA2',
                    'frequency': '2.4GHz'
                },
                ...
            ]
        """
        try:
            logger.debug("[WIFI] Scanning for networks...")
            
            # Try using nmcli first
            networks = self._scan_with_nmcli()
            if networks:
                return networks
            
            # Fallback to iwlist
            networks = self._scan_with_iwlist()
            return networks
            
        except Exception as e:
            logger.error(f"[WIFI] Error scanning networks: {e}", exc_info=True)
            return []
    
    def _scan_with_nmcli(self) -> List[Dict[str, any]]:
        """Scan networks using nmcli."""
        try:
            result = subprocess.run(
                [NMCLI_CMD, '-t', '-f', 'SSID,SIGNAL,SECURITY', 'device', 'wifi', 'list'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return []
            
            networks = []
            seen_ssids = set()
            
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue
                
                parts = line.split(':')
                if len(parts) >= 2:
                    ssid = parts[0].strip()
                    signal = parts[1].strip()
                    security = parts[2].strip() if len(parts) > 2 else ''
                    
                    # Skip empty SSIDs and duplicates
                    if not ssid or ssid in seen_ssids:
                        continue
                    
                    seen_ssids.add(ssid)
                    
                    try:
                        signal_int = int(signal)
                    except ValueError:
                        signal_int = 0
                    
                    networks.append({
                        'ssid': ssid,
                        'signal': signal_int,
                        'security': security if security else 'Open',
                        'frequency': '2.4GHz'  # nmcli doesn't easily provide this
                    })
            
            # Sort by signal strength
            networks.sort(key=lambda x: x['signal'], reverse=True)
            
            logger.debug(f"[WIFI] Found {len(networks)} networks via nmcli")
            return networks
            
        except Exception as e:
            logger.debug(f"[WIFI] nmcli scan failed: {e}")
            return []
    
    def _scan_with_iwlist(self) -> List[Dict[str, any]]:
        """Scan networks using iwlist (fallback)."""
        try:
            # Single scan call returns the scan results
            result = subprocess.run(
                [SUDO_CMD, '/usr/sbin/iwlist', 'wlan0', 'scan'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return []
            
            networks = []
            current_network = {}
            
            for line in result.stdout.split('\n'):
                line = line.strip()
                
                if 'ESSID:' in line:
                    ssid = line.split('ESSID:')[1].strip('"')
                    if ssid:
                        current_network['ssid'] = ssid
                
                elif 'Quality=' in line:
                    # Extract signal quality
                    quality_part = line.split('Quality=')[1].split()[0]
                    if '/' in quality_part:
                        current, maximum = quality_part.split('/')
                        signal = int((int(current) / int(maximum)) * 100)
                        current_network['signal'] = signal
                
                elif 'Encryption key:' in line:
                    if 'off' in line.lower():
                        current_network['security'] = 'Open'
                    else:
                        current_network['security'] = 'WPA/WPA2'
                
                elif 'Frequency:' in line:
                    freq = line.split('Frequency:')[1].split()[0]
                    if freq.startswith('2.'):
                        current_network['frequency'] = '2.4GHz'
                    elif freq.startswith('5.'):
                        current_network['frequency'] = '5GHz'
                
                elif line.startswith('Cell ') and current_network:
                    # New cell, save previous
                    if 'ssid' in current_network:
                        networks.append(current_network)
                    current_network = {}
            
            # Add last network
            if current_network and 'ssid' in current_network:
                networks.append(current_network)
            
            # Sort by signal strength
            networks.sort(key=lambda x: x.get('signal', 0), reverse=True)
            
            logger.debug(f"[WIFI] Found {len(networks)} networks via iwlist")
            return networks
            
        except Exception as e:
            logger.debug(f"[WIFI] iwlist scan failed: {e}")
            return []
    
    def save_credentials(self, ssid: str, password: str) -> bool:
        """Save WiFi credentials.
        
        Args:
            ssid: Network SSID
            password: Network password
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            # Load existing credentials
            with open(self.credentials_file, 'r') as f:
                data = json.load(f)
            
            networks = data.get('networks', [])
            
            # Remove existing entry for this SSID
            networks = [n for n in networks if n.get('ssid') != ssid]
            
            # Add new entry
            networks.append({
                'ssid': ssid,
                'password': self._encode_password(password),
                'saved_at': time.time()
            })
            
            # Save
            data['networks'] = networks
            with open(self.credentials_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"[WIFI] Saved credentials for '{ssid}'")
            return True
            
        except Exception as e:
            logger.error(f"[WIFI] Error saving credentials: {e}", exc_info=True)
            return False
    
    def get_credentials(self, ssid: str) -> Optional[str]:
        """Get saved password for a network.
        
        Args:
            ssid: Network SSID
            
        Returns:
            Password if found, None otherwise
        """
        try:
            with open(self.credentials_file, 'r') as f:
                data = json.load(f)
            
            networks = data.get('networks', [])
            
            for network in networks:
                if network.get('ssid') == ssid:
                    encoded_password = network.get('password', '')
                    return self._decode_password(encoded_password)
            
            return None
            
        except Exception as e:
            logger.error(f"[WIFI] Error getting credentials: {e}")
            return None
    
    def get_saved_networks(self) -> List[Dict[str, any]]:
        """Get list of saved networks.
        
        Returns:
            List of saved network information (without passwords)
        """
        try:
            with open(self.credentials_file, 'r') as f:
                data = json.load(f)
            
            networks = data.get('networks', [])
            
            # Return without passwords
            return [
                {
                    'ssid': n.get('ssid'),
                    'saved_at': n.get('saved_at')
                }
                for n in networks
            ]
            
        except Exception as e:
            logger.error(f"[WIFI] Error getting saved networks: {e}")
            return []
    
    def forget_network(self, ssid: str) -> bool:
        """Remove saved credentials for a network.
        
        Args:
            ssid: Network SSID
            
        Returns:
            True if removed successfully, False otherwise
        """
        try:
            with open(self.credentials_file, 'r') as f:
                data = json.load(f)
            
            networks = data.get('networks', [])
            networks = [n for n in networks if n.get('ssid') != ssid]
            
            data['networks'] = networks
            with open(self.credentials_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"[WIFI] Forgot network '{ssid}'")
            return True
            
        except Exception as e:
            logger.error(f"[WIFI] Error forgetting network: {e}")
            return False
    
    def connect_to_network(self, ssid: str, password: str = None) -> Tuple[bool, str]:
        """Connect to a WiFi network.
        
        Args:
            ssid: Network SSID
            password: Network password (optional if saved)
            
        Returns:
            Tuple of (success, message)
        """
        try:
            # Get password from saved credentials if not provided
            if password is None:
                password = self.get_credentials(ssid)
                if password is None:
                    return False, "No password provided or saved"
            
            logger.info(f"[WIFI] Connecting to '{ssid}'...")
            
            # Try nmcli first
            success, message = self._connect_with_nmcli(ssid, password)
            if success:
                return True, message
            
            # Fallback to wpa_supplicant
            success, message = self._connect_with_wpa_supplicant(ssid, password)
            return success, message
            
        except Exception as e:
            error_msg = f"Error connecting: {str(e)}"
            logger.error(f"[WIFI] {error_msg}", exc_info=True)
            return False, error_msg
    
    def _connect_with_nmcli(self, ssid: str, password: str) -> Tuple[bool, str]:
        """Connect using nmcli."""
        try:
            # Try to connect
            result = subprocess.run(
                [NMCLI_CMD, 'device', 'wifi', 'connect', ssid, 'password', password],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                logger.info(f"[WIFI] Connected to '{ssid}' via nmcli")
                return True, "Connected successfully"
            else:
                error = result.stderr.strip() if result.stderr else "Connection failed"
                logger.warning(f"[WIFI] nmcli connection failed: {error}")
                return False, error
                
        except Exception as e:
            logger.debug(f"[WIFI] nmcli connection error: {e}")
            return False, str(e)
    
    def _connect_with_wpa_supplicant(self, ssid: str, password: str) -> Tuple[bool, str]:
        """Connect using wpa_supplicant (fallback)."""
        try:
            # Create wpa_supplicant config
            config_file = '/tmp/wpa_supplicant_morph.conf'
            
            config = f"""ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
update_config=1
country=US

network={{
    ssid="{ssid}"
    psk="{password}"
    key_mgmt=WPA-PSK
}}
"""
            
            with open(config_file, 'w') as f:
                f.write(config)
            
            # Kill existing wpa_supplicant
            subprocess.run([SUDO_CMD, '/usr/bin/killall', 'wpa_supplicant'],
                         capture_output=True, timeout=5)
            time.sleep(1)
            
            # Start wpa_supplicant
            subprocess.Popen(
                [SUDO_CMD, '/usr/sbin/wpa_supplicant', '-B', '-i', 'wlan0', '-c', config_file],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Wait for connection
            time.sleep(5)
            
            # Request DHCP
            subprocess.run([SUDO_CMD, '/usr/sbin/dhclient', 'wlan0'],
                         capture_output=True, timeout=10)
            
            # Check if connected
            time.sleep(2)
            result = subprocess.run([IP_CMD, 'addr', 'show', 'wlan0'],
                                  capture_output=True, text=True, timeout=5)
            
            if 'inet ' in result.stdout:
                logger.info(f"[WIFI] Connected to '{ssid}' via wpa_supplicant")
                return True, "Connected successfully"
            else:
                return False, "Failed to obtain IP address"
                
        except Exception as e:
            logger.debug(f"[WIFI] wpa_supplicant connection error: {e}")
            return False, str(e)
    
    def _encode_password(self, password: str) -> str:
        """Simple password encoding (XOR with key).
        
        Note: This is basic obfuscation, not strong encryption.
        """
        key = "MORPH_LED_CLOCK_2024"
        encoded = []
        for i, char in enumerate(password):
            key_char = key[i % len(key)]
            encoded_char = chr(ord(char) ^ ord(key_char))
            encoded.append(encoded_char)
        return ''.join(encoded).encode('utf-8').hex()
    
    def _decode_password(self, encoded: str) -> str:
        """Decode password."""
        try:
            decoded_bytes = bytes.fromhex(encoded)
            decoded_str = decoded_bytes.decode('utf-8')
            
            key = "MORPH_LED_CLOCK_2024"
            password = []
            for i, char in enumerate(decoded_str):
                key_char = key[i % len(key)]
                password_char = chr(ord(char) ^ ord(key_char))
                password.append(password_char)
            return ''.join(password)
        except Exception:
            return encoded  # Return as-is if decoding fails
