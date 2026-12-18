"""Greeting and event message generation."""


def get_greeting(hour: int) -> str:
    """Get time-based greeting."""
    if 5 <= hour < 12:
        return "Good Morning"
    elif 12 <= hour < 17:
        return "Good Afternoon"
    elif 17 <= hour < 20:
        return "Good Evening"
    elif 20 <= hour < 23:
        return "Good Night"
    else:
        return "Good Night"


def parse_event(event_value: str) -> tuple:
    """Parse event value to determine type and generate personalized messages.

    Args:
        event_value: String value from festivals dict (e.g., "Christmas", "BIRTHDAY:Rahul", "ANNIVERSARY:Ravi and Jyoti")

    Returns:
        tuple: (announcement_message, greeting_message, is_special)
        - announcement_message: The "Today is..." message
        - greeting_message: The "Happy..." message (None for regular events)
        - is_special: True for birthdays/anniversaries, False for regular events

    Examples:
        "Christmas" -> ("Today is Christmas", None, False)
        "BIRTHDAY:Rahul" -> ("Today is Rahul's Birthday", "Happy Birthday Rahul", True)
        "ANNIVERSARY:Ravi and Jyoti" -> ("Today is Ravi and Jyoti's Anniversary", "Happy Anniversary Ravi and Jyoti", True)
    """
    if event_value.startswith('BIRTHDAY:'):
        name = event_value[9:].strip()
        return (
            f"Today is {name}'s Birthday",
            f"Happy Birthday {name}",
            True,
        )
    elif event_value.startswith('ANNIVERSARY:'):
        names = event_value[12:].strip()
        return (
            f"Today is {names}'s Anniversary",
            f"Happy Anniversary {names}",
            True,
        )
    else:
        return (
            f"Today is {event_value}",
            None,
            False,
        )
