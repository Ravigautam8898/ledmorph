"""Notification system for LED Matrix status messages.

This package provides a comprehensive notification management system with:
- Priority-based notification queue
- Interruption and resumption support
- Color-coded message types
- Smart scrolling for long text
- Setting change notifications
- Rotating status messages
"""

from .manager import NotificationManager
from .types import NotificationType

__all__ = ['NotificationManager', 'NotificationType']
