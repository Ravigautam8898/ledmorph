# Buzzer Transistor Driver Circuit

This guide was corrected on 2026-12-18. The older version placed the 1kΩ resistor on the emitter and had ambiguous collector/buzzer connections. Use the low-side NPN switch below.

## Why use a transistor?

- The Raspberry Pi GPIO pin outputs 3.3V.
- The passive buzzer is rated for 5V.
- A GPIO pin can only supply a small current directly. An NPN transistor lets the GPIO switch a 5V buzzer circuit.

## Recommended parts

- **2N2222 NPN transistor** (alternatives: BC547, 2N3904, BC337, S8050)
- **1kΩ resistor** for the transistor base (Brown-Black-Red)
- **10kΩ resistor** from base to emitter (optional, keeps the buzzer quiet during boot)
- **Passive buzzer, 5V, 2-pin**
- **1N4148 diode** (optional; use across the buzzer for magnetic/inductive buzzers)
- Jumper wires and a breadboard or soldered connections

## Correct circuit (low-side switch)

```
                    +5V (Pi Pin 2 or 4)
                     │
                     │
                    ┌┴┐
                    │ │  Buzzer (+)  (passive buzzer, 5V)
                    └┬┘
                     │
                     ├───────────► Cathode of optional 1N4148
                     │             (Anode to Collector, Cathode to +5V)
                     │
                  ───┴───  Collector (C)
                  │      │
                  │      │  2N2222 NPN transistor
                  │      │
                  └──┬───┘
                     │
    GPIO 16 ──[1kΩ]──┤ Base (B)
    (Pin 36)         │
                     ├──[10kΩ optional]── GND
                     │
                  Emitter (E)
                     │
                    GND (Pi Pin 6 or another GND)
```

### Connection table

| From | To | Notes |
|---|---|---|
| GPIO 16 (Pin 36) | 1kΩ resistor | PWM signal from the Pi |
| 1kΩ resistor other end | Transistor Base (B) | Mandatory base current limit |
| Transistor Emitter (E) | GND (Pin 6) | Common ground with the Pi |
| Transistor Collector (C) | Buzzer negative (-) | Transistor switches the buzzer path to ground |
| Buzzer positive (+) | +5V (Pin 2 or 4) | 5V supply for the buzzer |
| Base (B) | Emitter/GND through optional 10kΩ | Optional pull-down |
| Optional 1N4148 | Across buzzer | Anode to Collector, cathode to +5V (band/cathode toward +5V) |

**Important:** Do **not** connect the buzzer directly across +5V and GND without the transistor. Do **not** put the 1kΩ resistor only on the emitter; it belongs in series with the base.

## 2N2222 pinout (flat side facing you)

```
     ┌─────┐
     │  ●  │  ← Flat side
     └─┬─┬─┘
       │ │ │
       E B C
       │ │ │
    Emitter Base Collector
```

Check the datasheet for your exact part if it has a different pin order.

## Step-by-step wiring

1. Connect the transistor emitter (E) directly to Pi GND.
2. Connect GPIO 16 (Pin 36) through the 1kΩ resistor to the transistor base (B).
3. Connect the optional 10kΩ resistor from base (B) to GND.
4. Connect the transistor collector (C) to the buzzer negative (-).
5. Connect the buzzer positive (+) to Pi +5V (Pin 2 or 4).
6. If using a magnetic/inductive buzzer, connect the 1N4148 diode across the buzzer: cathode (band) to +5V and anode to the collector.
7. Check for shorts and correct transistor orientation before powering on.

## How it works

- GPIO 16 HIGH (3.3V) sends current through the 1kΩ resistor into the base.
- The NPN transistor turns ON and connects the buzzer negative through collector → emitter → GND.
- Current flows from +5V → buzzer (+) → buzzer (-) → collector → emitter → GND, and the buzzer sounds.
- GPIO 16 LOW turns the transistor OFF and stops the current.
- PWM from the Pi sets the tone frequency. The clock's buzzer uses 600 Hz for seconds, 1200 Hz for minutes, and 2500 Hz for the hourly beep.

## Test on the Pi

```bash
ssh pi@192.168.0.107
cd /home/pi/LEDCLOCK
.venv/bin/python - <<'PY'
from ledclock.features.buzzer import Buzzer

buzzer = Buzzer(pin=16, use_dummy=False)
buzzer.beep(frequency=1000, duration=0.5)
buzzer.cleanup()
print("Test finished")
PY
```

If the clock service is running, stop it first if needed to avoid GPIO/PWM conflicts:

```bash
sudo systemctl stop ledclock.service
# run the test, then:
sudo systemctl start ledclock.service
```

## Troubleshooting

### No sound
- Check +5V at the buzzer positive pin.
- Check buzzer polarity: + to +5V, - to collector.
- Check the transistor pinout (E-B-C) and orientation.
- Check the 1kΩ base resistor and GPIO 16 connection.
- Check that all grounds are connected together.

### Quiet or weak sound
- Check that the buzzer is connected to +5V, not only 3.3V.
- Check the resistor value (1kΩ base resistor).
- Check solder/breadboard joints.

### Continuous beeping
- Check for a short across transistor pins.
- Force GPIO 16 low and inspect wiring.
- If needed, restart the clock service after fixing the wiring.

### Transistor or buzzer gets hot
- Disconnect power immediately.
- Check for a short circuit or missing base resistor.
- Check transistor orientation and wiring.

## Safety notes

- Always use a resistor in series with the base.
- Keep +5V and GND wiring secure.
- Do not connect 5V directly to a GPIO pin (GPIO is 3.3V only).
- Use a 5V supply suitable for the Pi and buzzer load.
- Keep metal parts insulated from the Pi board.

## Where to buy (India)

Online: Amazon.in, Robu.in, ElectronicComp.com, Ktron.in.

Local examples: SP Road (Bangalore), Lamington Road (Mumbai), Nehru Place (Delhi), Ritchie Street (Chennai).

Typical prices: 2N2222 ₹2–5, 1kΩ resistor ₹0.50–1, passive 5V buzzer ₹10–30, breadboard ₹50–100, jumper wires ₹50–100.
