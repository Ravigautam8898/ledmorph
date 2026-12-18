#!/usr/bin/env python3
"""Reset settings to defaults."""

import json
from pathlib import Path
from dataclasses import asdict

from ledclock.config import ClockSettings

def main():
    config_path = Path(__file__).parent / "config.json"
    defaults = ClockSettings()
    
    print("Resetting settings to defaults...")
    print(f"Config file: {config_path}")
    print(f"\nDefault settings:")
    for key, value in asdict(defaults).items():
        print(f"  {key}: {value}")
    
    # Save defaults to config.json
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(asdict(defaults), f, indent=2, sort_keys=True)
    
    print(f"\n✓ Settings reset successfully!")
    print(f"Config file updated: {config_path}")

if __name__ == "__main__":
    main()
