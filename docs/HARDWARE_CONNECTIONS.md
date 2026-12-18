# Hardware Connections – Raspberry Pi Zero 2 W

This document describes all hardware wiring used in this project.
Update this file whenever connections change.

---

## 1. Controller Board
- Device: Raspberry Pi Zero 2 W
- Voltage levels:
  - GPIO: 3.3 V
  - 5 V used only where explicitly stated

---

## 2. LED Matrix Panel (HUB75 – 64×64)

### Signal Group: HUB75 Interface

| HUB75 Signal | Raspberry Pi GPIO | Notes |
|-------------|-------------------|------|
| R1 | GPIO11 | Upper half red |
| G1 | GPIO27 | Upper half green |
| B1 | GPIO07 | Upper half blue |
| R2 | GPIO08 | Lower half red |
| G2 | GPIO09 | Lower half green |
| B2 | GPIO10 | Lower half blue |
| A  | GPIO22 | Row select |
| B  | GPIO23 | Row select |
| C  | GPIO24 | Row select |
| D  | GPIO25 | Row select |
| E  | GPIO15 | Row select (64×64 only) |
| CLK | GPIO17 | Clock |
| LAT | GPIO04 | Latch |
| OE  | GPIO18 | Output enable |
| GND | GND | Common ground |

---

## 3. Light Sensor – BH1750

### Interface: I²C

| BH1750 Pin | Raspberry Pi Pin | Notes |
|-----------|------------------|------|
| VCC | 3.3 V | Do NOT use 5 V |
| GND | GND | Common ground |
| SDA | GPIO2 (SDA) | I²C data |
| SCL | GPIO3 (SCL) | I²C clock |
| ADDR | GND | I²C address = 0x23 |

---

## 4. Passive Buzzer

### Interface: PWM (GPIO)

#### Direct Connection (Low Volume)
| Buzzer Pin | Raspberry Pi Pin | Notes |
|-----------|------------------|------|
| + (Positive) | GPIO 16 (Pin 36) | PWM signal |
| - (Negative) | GND | Common ground |

#### Transistor Circuit (Full Volume) - **RECOMMENDED**
| Component | Connection | Notes |
|-----------|------------|-------|
| GPIO 16 (Pin 36) | Transistor Base | PWM signal |
| Transistor Emitter | 1kΩ Resistor → GND | Current limiting |
| Transistor Collector | Buzzer (+) | Switched power |
| +5V (Pin 2 or 4) | Buzzer (+) | Power supply |
| Buzzer (-) | GND | Common ground |

**Buzzer Specifications:**
- Type: Passive buzzer (5V, 2-pin)
- Control: PWM via GPIO 16
- Frequencies: 500Hz (second), 1000Hz (minute), 2000Hz (hour)
- Transistor: 2N2222 NPN (or BC547, 2N3904, BC337, S8050)
- Resistor: 1kΩ (Brown-Black-Red)
- **See [BUZZER_TRANSISTOR_CIRCUIT.md](BUZZER_TRANSISTOR_CIRCUIT.md) for detailed wiring guide**

---

## 5. Real-Time Clock (RTC) – DS3231

### Interface: I²C

| DS3231 Pin | Raspberry Pi Pin | Notes |
|-----------|------------------|------|
| VCC | 3.3 V or 5 V | Most modules work with both |
| GND | GND | Common ground |
| SDA | GPIO2 (SDA) | I²C data (shared with BH1750, SHT3X) |
| SCL | GPIO3 (SCL) | I²C clock (shared with BH1750, SHT3X) |

**RTC Features:**
- I²C Address: 0x68
- Battery backup for timekeeping when power off
- Built-in temperature sensor
- Automatic time sync when internet available
- Provides time when WiFi/internet unavailable

---

## 6. Indoor Temperature & Humidity Sensor – SHT3X

### Interface: I²C

| SHT3X Pin | Raspberry Pi Pin | Notes |
|-----------|------------------|------|
| VCC/VIN | 3.3 V (Pin 1 or 17) | Do NOT use 5 V |
| GND | GND | Common ground |
| SDA | GPIO2 (SDA) | I²C data (shared bus) |
| SCL | GPIO3 (SCL) | I²C clock (shared bus) |
| ADDR | GND or Float | 0x44 (GND/Float) or 0x45 (VCC) |

**SHT3X Features:**
- I²C Address: 0x44 (default) or 0x45 (alternate)
- Temperature Range: -40°C to +125°C
- Humidity Range: 0% to 100% RH
- Accuracy: ±0.3°C, ±2% RH
- Built-in heater for condensation removal
- Compatible models: SHT30, SHT31, SHT35

**Installation:**
```bash
pip3 install adafruit-circuitpython-sht31d
```

---

## 7. I²C Bus Summary

| Device | Address | Notes |
|------|--------|------|
| BH1750 | 0x23 | Light sensor (ADDR pin to GND) |
| SHT3X | 0x44 | Indoor temp/humidity (default) |
| DS3231 | 0x68 | RTC with battery backup |

**Note**: All three devices share the same I²C bus (GPIO2/GPIO3).

---

## 8. GPIO Usage Summary

| GPIO Pin | Function | Device |
|---------|----------|--------|
| GPIO 2 | I²C SDA | BH1750 Light Sensor |
| GPIO 3 | I²C SCL | BH1750 Light Sensor |
| GPIO 4 | LAT | LED Matrix |
| GPIO 7 | B1 | LED Matrix |
| GPIO 8 | R2 | LED Matrix |
| GPIO 9 | G2 | LED Matrix |
| GPIO 10 | B2 | LED Matrix |
| GPIO 11 | R1 | LED Matrix |
| GPIO 15 | E | LED Matrix |
| GPIO 16 | **PWM** | **Passive Buzzer** |
| GPIO 17 | CLK | LED Matrix |
| GPIO 18 | OE | LED Matrix |
| GPIO 22 | A | LED Matrix |
| GPIO 23 | B | LED Matrix |
| GPIO 24 | C | LED Matrix |
| GPIO 25 | D | LED Matrix |
| GPIO 27 | G1 | LED Matrix |

**Available GPIOs:** 5, 6, 12, 13, 14, 19, 20, 21, 26

---

## 9. Notes & Warnings
- All GPIO pins are **3.3 V tolerant only**
- HUB75 panel power must be supplied separately (5 V, high current)
- Raspberry Pi GND and panel GND **must be common**
- I²C bus supports multiple devices (BH1750, SHT3X, DS3231 all share GPIO2/GPIO3)
- Update this document whenever wiring is changed

---

## 10. Change Log
| Date | Change |
|-----|-------|
| 2025-12-21 | Initial wiring documented |
| 2025-01-XX | Added passive buzzer on GPIO 16 |
| 2025-01-XX | Added SHT3X indoor temp/humidity sensor |
| 2026-12-18 | Docs updated for v1.1.0; title made consistent with Pi Zero 2 W |
