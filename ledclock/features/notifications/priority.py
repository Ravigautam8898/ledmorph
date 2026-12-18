"""Priority system for notification interruption logic."""

from .types import NotificationType


def should_interrupt(new_priority: int, current_priority: int) -> bool:
    """
    Determine if a new notification should interrupt the current one.
    
    Args:
        new_priority: Priority of the new notification (1=highest, 10=lowest)
        current_priority: Priority of the current notification
        
    Returns:
        True if should interrupt, False otherwise
    """
    # Interrupt if new priority is significantly higher (lower number = higher priority)
    # Only interrupt if new priority is at least 3 levels higher
    return new_priority < current_priority - 2


def get_notification_priority(message: str, notification_type: NotificationType) -> int:
    """
    Get the priority of a notification based on its type and content.
    
    Priority Levels:
    - 1-2: Critical (errors, warnings, network status, welcome)
    - 3-4: Important (settings updates, events, birthdays)
    - 5-6: Normal (general info)
    - 7-10: Low priority (auto-brightness changes)
    
    Args:
        message: The notification message
        notification_type: Type of notification
        
    Returns:
        Priority level (1=highest, 10=lowest)
    """
    if not message:
        return 10  # Lowest priority if nothing showing
    
    msg_lower = message.lower()
    
    # Critical priority (1-2)
    if notification_type == NotificationType.ERROR:
        return 1
    if notification_type == NotificationType.WARNING:
        return 2
    if "welcome" in msg_lower or "wifi:" in msg_lower or "http://" in msg_lower:
        return 2
    if "no wifi" in msg_lower or "no internet" in msg_lower or "connected" in msg_lower:
        return 2
    
    # Important priority (3-4)
    if notification_type == NotificationType.SUCCESS:
        return 3
    if "birthday" in msg_lower or "anniversary" in msg_lower:
        return 3
    if notification_type == NotificationType.SETTING:
        return 4
    
    # Low priority (7-10)
    if notification_type == NotificationType.BRIGHTNESS:
        return 8
    if "auto bri" in msg_lower:
        return 9
    
    # Normal priority (5-6)
    return 5
