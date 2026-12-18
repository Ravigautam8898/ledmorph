"""Notification types and their associated colors."""

from enum import Enum


class NotificationType(Enum):
    """Types of notifications with associated colors."""
    INFO = (100, 200, 255)      # Cyan - General information
    SUCCESS = (0, 255, 100)      # Green - Success messages
    WARNING = (255, 200, 0)      # Yellow - Warnings
    ERROR = (255, 50, 50)        # Red - Errors
    BRIGHTNESS = (255, 180, 0)   # Orange - Brightness changes
    SETTING = (150, 150, 255)    # Light blue - Setting changes
