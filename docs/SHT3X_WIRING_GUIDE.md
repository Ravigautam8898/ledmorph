# SHT3X Sensor Wiring Guide

## Quick Reference

### Pin Connections

```
SHT3X Sensor          Raspberry Pi Zero 2W
┌─────────────┐       ┌──────────────────┐
│             │       │                  │
│  VCC/VIN ●──┼───────┤ Pin 1 (3.3V)     │
│             │       │                  │
│  GND     ●──┼───────┤ Pin 6 (GND)      │
│             │       │                  │
│  SDA     ●──┼───────┤ Pin 3 (GPIO2)    │
│             │       │                  │
│  SCL     ●──┼───────┤ Pin 5 (GPIO3)    │
│             │       │                  │
│  ADDR    ●──┼───────┤ GND (for 0x44)   │
│             │       │                  │
└─────────────┘       └──────────────────┘
```

---

## Detailed Wiring Instructions

### Step 1: Identify Your SHT3X Module

Most SHT3X modules have 4 or 5 pins:
- **VCC** or **VIN**: Power input (3.3V)
- **GND**: Ground
- **SDA**: I²C data line
- **SCL**: I²C clock line
- **ADDR** (optional): Address select pin

### Step 2: Connect Power

| SHT3X Pin | Connect To | Raspberry Pi Pin |
|-----------|------------|------------------|
| VCC/VIN | 3.3V | Pin 1 or Pin 17 |
| GND | Ground | Pin 6, 9, 14, 20, 25, 30, 34, or 39 |

⚠️ **WARNING**: Do NOT connect to 5V! The SHT3X is a 3.3V device.

### Step 3: Connect I²C Bus

| SHT3X Pin | Connect To | Raspberry Pi Pin | GPIO |
|-----------|------------|------------------|------|
| SDA | I²C Data | Pin 3 | GPIO2 |
| SCL | I²C Clock | Pin 5 | GPIO3 |

### Step 4: Set I²C Address (Optional)

The ADDR pin determines the I²C address:

| ADDR Pin Connection | I²C Address | Notes |
|---------------------|-------------|-------|
| GND or Float | 0x44 | Default (recommended) |
| VCC (3.3V) | 0x45 | Alternate address |

**Recommendation**: Leave ADDR unconnected or connect to GND for address 0x44.

---

## Raspberry Pi Pin Layout Reference

```
Raspberry Pi Zero 2W GPIO Header (Top View)
┌────────────────────────────────��────────┐
│  3.3V  ●  ● 5V                          │ Pin 1-2
│  GPIO2 ●  ● 5V                          │ Pin 3-4  ← SDA here
│  GPIO3 ●  ● GND                         │ Pin 5-6  ← SCL here, GND here
│  GPIO4 ●  ● GPIO14                      │ Pin 7-8
│  GND   ●  ● GPIO15                      │ Pin 9-10
│  ...                                    │
└─────────────────────────────────────────┘
```

---

## I²C Bus Sharing

The SHT3X shares the I²C bus with other sensors:

```
Raspberry Pi GPIO2/GPIO3 (I²C Bus)
        │
        ├─── BH1750 (0x23) - Light Sensor
        │
        ├─── SHT3X (0x44) - Indoor Temp/Humidity
        │
        └─── DS3231 (0x68) - Real-Time Clock
```

All devices can coexist on the same bus without conflicts.

---

## Verification Steps

### 1. Enable I²C on Raspberry Pi

```bash
sudo raspi-config
# Navigate to: Interface Options → I2C → Enable
```

### 2. Install I²C Tools

```bash
sudo apt-get update
sudo apt-get install -y i2c-tools
```

### 3. Detect the Sensor

```bash
sudo i2cdetect -y 1
```

Expected output (with all sensors connected):
```
     0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
00:          -- -- -- -- -- -- -- -- -- -- -- -- -- 
10: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- 
20: -- -- -- 23 -- -- -- -- -- -- -- -- -- -- -- -- 
30: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- 
40: -- -- -- -- 44 -- -- -- -- -- -- -- -- -- -- -- 
50: -- -- -- -- -- -- -- 57 -- -- -- -- -- -- -- -- 
60: -- -- -- -- -- -- -- -- 68 -- -- -- -- -- -- -- 
70: -- -- -- -- -- -- -- --
```

- **23** = BH1750 (Light Sensor)
- **44** = SHT3X (Indoor Temp/Humidity) ← Should appear here
- **57** = EEPROM (if present on HAT)
- **68** = DS3231 (RTC)

### 4. Install Python Library

```bash
pip3 install adafruit-circuitpython-sht31d
```

### 5. Test the Sensor

Create a test file `test_sht3x.py`:

```python
import board
import adafruit_sht31d

# Initialize I2C and sensor
i2c = board.I2C()
sensor = adafruit_sht31d.SHT31D(i2c)

# Read and display values
print(f"Temperature: {sensor.temperature:.1f}°C")
print(f"Humidity: {sensor.relative_humidity:.1f}%")
```

Run the test:
```bash
python3 test_sht3x.py
```

Expected output:
```
Temperature: 22.3°C
Humidity: 48.5%
```

---

## Troubleshooting

### Sensor Not Detected (No 0x44 in i2cdetect)

1. **Check Power**:
   - Verify 3.3V is present on VCC pin
   - Check GND connection

2. **Check I²C Connections**:
   - Verify SDA → GPIO2 (Pin 3)
   - Verify SCL → GPIO3 (Pin 5)
   - Check for loose wires

3. **Check I²C is Enabled**:
   ```bash
   sudo raspi-config
   # Interface Options → I2C → Enable
   sudo reboot
   ```

4. **Try Alternate Address**:
   - Connect ADDR pin to 3.3V
   - Look for 0x45 instead of 0x44

### Reading Errors

1. **Check for Condensation**:
   - SHT3X can be affected by condensation
   - Use built-in heater to clear:
   ```python
   sensor.heater = True  # Enable heater
   time.sleep(5)
   sensor.heater = False  # Disable heater
   ```

2. **Reset the Sensor**:
   - Power cycle the Raspberry Pi
   - Or reinitialize in code

### Incorrect Readings

1. **Allow Stabilization Time**:
   - Wait 2-3 seconds after power-on
   - First reading may be inaccurate

2. **Check Sensor Placement**:
   - Keep away from heat sources
   - Ensure good air circulation
   - Don't place in direct sunlight

---

## Physical Installation Tips

### Mounting Location

✅ **Good Locations**:
- Away from LED matrix (heat source)
- Good air circulation
- Representative of room conditions

❌ **Bad Locations**:
- Directly behind LED matrix
- Near Raspberry Pi CPU (heat)
- In enclosed spaces
- Direct sunlight

### Cable Length

- **Maximum recommended**: 1 meter for I²C
- Use twisted pair for SDA/SCL if cable is long
- Keep cables away from power lines

### Sensor Orientation

- Can be mounted in any orientation
- Ensure sensor vents are not blocked
- Allow air to circulate around sensor

---

## Wiring Checklist

Before powering on:

- [ ] VCC connected to 3.3V (NOT 5V)
- [ ] GND connected to ground
- [ ] SDA connected to GPIO2 (Pin 3)
- [ ] SCL connected to GPIO3 (Pin 5)
- [ ] ADDR connected to GND or left floating
- [ ] No short circuits between pins
- [ ] All connections are secure
- [ ] I²C is enabled in raspi-config

---

## Safety Notes

⚠️ **Important**:
- Always power off before connecting/disconnecting
- Double-check 3.3V connection (NOT 5V)
- Avoid static discharge to sensor
- Handle sensor by edges, not by sensor element

---

## Additional Resources

- **Datasheet**: [Sensirion SHT3x Datasheet](https://www.sensirion.com/en/environmental-sensors/humidity-sensors/digital-humidity-sensors-for-various-applications/)
- **Adafruit Library**: [CircuitPython SHT31D](https://github.com/adafruit/Adafruit_CircuitPython_SHT31D)
- **I²C Specification**: [I²C Bus Specification](https://www.nxp.com/docs/en/user-guide/UM10204.pdf)

---

## Support

If you encounter issues:
1. Check all connections against this guide
2. Verify sensor appears in `i2cdetect`
3. Test with the simple Python script above
4. Check system logs: `dmesg | grep i2c`
