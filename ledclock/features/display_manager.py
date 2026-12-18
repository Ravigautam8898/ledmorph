"""Display manager for temperature and humidity rendering."""


from ..core.layout import TEMP_HUMID_AREA, clear_rect
from .temperature import (
    get_temperature_color,
    get_temperature_position,
    format_temperature,
    to_display_temperature,
    TemperatureIcon,
)
from .humidity import (
    get_humidity_color,
    get_humidity_position,
    format_humidity,
    HumidityIcon,
)


class TempHumidityDisplayManager:
    """
    Manages rendering of temperature and humidity displays.
    
    Handles drawing, clearing, and tracking of both displays
    to prevent screen blink and ensure smooth transitions.
    """
    
    def __init__(self, matrix, text_renderer):
        """
        Initialize the display manager.
        
        Args:
            matrix: RGB matrix instance
            text_renderer: TextRenderer instance
        """
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.temperature_icon = TemperatureIcon()
        self.humidity_icon = HumidityIcon()

        # Per-font icon vertical offsets relative to the text baseline inside
        # the TEMP_HUMID_AREA header band. Negative values move the icon up,
        # positive values move it down. These do not affect the text baseline.
        self._icon_y_offset = {
            "6x10": -7,
            "5x8": -6,
            "4x6": -5,
        }
        
        # Temperature tracking
        self._previous_temperature_text = None
        self._previous_temperature_bounds = None
        
        # Humidity tracking
        self._previous_humidity_text = None
        self._previous_humidity_bounds = None
    
    def clear_temperature_area(self):
        """Clear the temperature display area within TEMP_HUMID_AREA."""
        clear_rect(self.matrix, TEMP_HUMID_AREA)
        self._previous_temperature_text = None
        self._previous_temperature_bounds = None

    def clear_humidity_area(self):
        """Clear the humidity display area within TEMP_HUMID_AREA."""
        clear_rect(self.matrix, TEMP_HUMID_AREA)
        self._previous_humidity_text = None
        self._previous_humidity_bounds = None
    
    def draw_temperature(self, settings, temperature_font, temperature_font_metrics, y_offset=0):
        """
        Draw temperature display with icon and optional Y offset for animation.
        
        Args:
            settings: ClockSettings instance
            temperature_font: Font object for temperature
            temperature_font_metrics: FontMetrics for temperature font
            y_offset: Y offset for slide animation (0 = normal position)
        """
        if settings.temperature_value is None:
            return
        display_temp = to_display_temperature(
            settings.temperature_value, settings.temperature_unit
        )
        temp_str = format_temperature(display_temp, settings.temperature_unit)
        
        # Clear previous temperature area when value changes or when animating (y_offset != 0)
        if temp_str != self._previous_temperature_text or y_offset != 0:
            self.clear_temperature_area()
        
        temp_width = self.text_renderer.measure_text_width(temp_str, temperature_font)
        
        # Check if icon should be shown based solely on user preference (applies to all fonts)
        show_icon = settings.show_temp_icon

        # Get icon/label dimensions
        icon_width = 0
        icon_gap = 0
        icon_height = temperature_font_metrics.char_height  # Default height

        if show_icon:
            icon_width, icon_height = self.temperature_icon.get_icon_dimensions(settings.temp_humidity_font)
            icon_gap = self.temperature_icon.get_icon_text_gap()
        else:
            # Show text label instead of icon for all fonts when icon is disabled
            label_text = "Temp"
            icon_width = self.text_renderer.measure_text_width(label_text, temperature_font)
            icon_gap = 2  # Gap between label and value

        # Calculate total width (icon/label + gap + text)
        total_width = temp_width
        if show_icon or not settings.show_temp_icon:
            total_width = icon_width + icon_gap + temp_width
        
        # Get temperature position within TEMP_HUMID_AREA
        temp_x, temp_y = get_temperature_position(
            settings.temp_humidity_font,
            total_width,
        )
        
        # Apply Y offset for animation, then nudge baseline up by 2px
        temp_y += y_offset
        temp_y -= 2
        from ..core.layout import TEMP_HUMID_AREA
        
        # Check if content would draw outside the visible area
        # The baseline Y is where text is drawn, but pixels extend above it
        # For fonts, pixels typically extend from (y - char_height) to y
        # We need to ensure the entire content stays within TEMP_HUMID_AREA bounds
        content_top = temp_y - icon_height  # Top of the content
        content_bottom = temp_y  # Bottom (baseline)
        
        # If content is completely outside TEMP_HUMID_AREA, skip drawing
        if content_bottom < TEMP_HUMID_AREA.y0 or content_top > TEMP_HUMID_AREA.y1:
            return
        
        # Clamp to ensure we don't draw outside bounds
        temp_y = max(TEMP_HUMID_AREA.y0, min(temp_y, TEMP_HUMID_AREA.y1))
        
        # Get intelligent color based on display-unit temperature value
        temp_color = get_temperature_color(
            display_temp,
            settings.temperature_unit
        )

        # Compute icon Y position relative to the text baseline so the icon
        # can be nudged up/down without affecting the text.
        icon_y = temp_y + self._icon_y_offset.get(settings.temp_humidity_font, 0)
        
        # Draw the icon or label
        if show_icon:
            self.temperature_icon.draw_icon(
                self.matrix,
                temp_x,
                icon_y,
                settings.temp_humidity_font,
                display_temp,
                settings.temperature_unit,
                temp_color
            )
            text_x = temp_x + icon_width + icon_gap
        else:
            # Draw text label for all fonts when icon is disabled
            label_text = "Temp"
            self.text_renderer.draw_text_compact(label_text, temp_x, temp_y, temp_color, temperature_font)
            text_x = temp_x + icon_width + icon_gap
        
        # Draw the temperature text
        self.text_renderer.draw_text_compact(temp_str, text_x, temp_y, temp_color, temperature_font)
        
        # Store current temperature bounds (without offset for clearing)
        # Use icon height if showing icon, otherwise use font height
        if show_icon:
            display_height = icon_height
        else:
            display_height = temperature_font_metrics.char_height
        
        self._previous_temperature_text = temp_str
        base_y = temp_y - y_offset
        self._previous_temperature_bounds = (temp_x, base_y, total_width, display_height)
    
    def draw_humidity(self, settings, humidity_font, humidity_font_metrics, y_offset=0):
        """
        Draw humidity display with icon and optional Y offset for animation.
        
        Args:
            settings: ClockSettings instance
            humidity_font: Font object for humidity
            humidity_font_metrics: FontMetrics for humidity font
            y_offset: Y offset for slide animation (0 = normal position)
        """
        if settings.humidity_value is None:
            return
        humidity_str = format_humidity(settings.humidity_value)
        
        # Clear previous humidity area when value changes or when animating (y_offset != 0)
        if humidity_str != self._previous_humidity_text or y_offset != 0:
            self.clear_humidity_area()
        
        humidity_width = self.text_renderer.measure_text_width(humidity_str, humidity_font)
        
        # Check if icon should be shown based solely on user preference (applies to all fonts)
        show_icon = settings.show_humidity_icon

        # Get icon/label dimensions
        icon_width = 0
        icon_gap = 0
        icon_height = humidity_font_metrics.char_height  # Default height

        if show_icon:
            icon_width, icon_height = self.humidity_icon.get_icon_dimensions(settings.temp_humidity_font)
            icon_gap = self.humidity_icon.get_icon_text_gap()
        else:
            # Show text label instead of icon for all fonts when icon is disabled
            label_text = "Humid"
            icon_width = self.text_renderer.measure_text_width(label_text, humidity_font)
            icon_gap = 2  # Gap between label and value

        # Calculate total width (icon/label + gap + text)
        total_width = humidity_width
        if show_icon or not settings.show_humidity_icon:
            total_width = icon_width + icon_gap + humidity_width
        
        # Get humidity position within TEMP_HUMID_AREA (same band as temperature)
        humidity_x, humidity_y = get_humidity_position(
            settings.temp_humidity_font,
            total_width,
        )
        
        # Apply Y offset for animation, then nudge baseline up by 2px
        humidity_y += y_offset
        humidity_y -= 2
        from ..core.layout import TEMP_HUMID_AREA
        
        # Check if content would draw outside the visible area
        # The baseline Y is where text is drawn, but pixels extend above it
        # For fonts, pixels typically extend from (y - char_height) to y
        # We need to ensure the entire content stays within TEMP_HUMID_AREA bounds
        content_top = humidity_y - icon_height  # Top of the content
        content_bottom = humidity_y  # Bottom (baseline)
        
        # If content is completely outside TEMP_HUMID_AREA, skip drawing
        if content_bottom < TEMP_HUMID_AREA.y0 or content_top > TEMP_HUMID_AREA.y1:
            return
        
        # Clamp to ensure we don't draw outside bounds
        humidity_y = max(TEMP_HUMID_AREA.y0, min(humidity_y, TEMP_HUMID_AREA.y1))
        
        # Get intelligent color based on humidity value
        humidity_color = get_humidity_color(settings.humidity_value)

        # Compute icon Y position relative to the text baseline so the icon
        # can be nudged up/down without affecting the text.
        icon_y = humidity_y + self._icon_y_offset.get(settings.temp_humidity_font, 0)
        
        # Draw the icon or label
        if show_icon:
            # Convert Color object to tuple for icon
            humidity_color_tuple = (humidity_color.red, humidity_color.green, humidity_color.blue)
            self.humidity_icon.draw_icon(
                self.matrix,
                humidity_x,
                icon_y,
                settings.temp_humidity_font,
                settings.humidity_value,
                humidity_color_tuple
            )
            text_x = humidity_x + icon_width + icon_gap
        else:
            # Draw text label for all fonts when icon is disabled
            label_text = "Humid"
            self.text_renderer.draw_text_compact(label_text, humidity_x, humidity_y, humidity_color, humidity_font)
            text_x = humidity_x + icon_width + icon_gap
        
        # Draw the humidity text
        self.text_renderer.draw_text_compact(humidity_str, text_x, humidity_y, humidity_color, humidity_font)
        
        # Store current humidity bounds (without offset for clearing)
        self._previous_humidity_text = humidity_str
        base_y = humidity_y - y_offset
        self._previous_humidity_bounds = (humidity_x, base_y, total_width, humidity_font_metrics.char_height)
