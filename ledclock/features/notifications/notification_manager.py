"""Notification Manager - Backward Compatibility Wrapper.

This file maintains backward compatibility with existing imports.
The actual implementation has been refactored into separate modules:
- types.py: NotificationType enum
- priority.py: Priority system logic
- messages.py: Setting notification messages
- colors.py: Greeting color gradients
- display.py: Drawing and rendering logic
- manager.py: Main NotificationManager class

All functionality remains the same, just better organized!
"""

# Import everything from the new structure
from .manager import NotificationManager
from .types import NotificationType

# Export for backward compatibility
__all__ = ['NotificationManager', 'NotificationType']
