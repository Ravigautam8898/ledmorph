"""Centralized logging configuration for LED Clock."""

import logging
import sys

# Debug flag - Set to False to disable DEBUG logs
DEBUG_ENABLED = False

def setup_logging(debug: bool = None):
    """
    Setup logging configuration for the entire application.
    
    Args:
        debug: If True, enable DEBUG logs and detailed INFO logs.
               If False, only show important startup/error messages.
               If None, use the DEBUG_ENABLED constant.
    """
    if debug is None:
        debug = DEBUG_ENABLED
    
    # Set log level based on debug flag
    log_level = logging.DEBUG if debug else logging.WARNING
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        stream=sys.stdout
    )
    
    # Set specific loggers to appropriate levels
    if not debug:
        # In non-debug mode, only show WARNING and ERROR
        logging.getLogger('root').setLevel(logging.WARNING)
        logging.getLogger('ledclock').setLevel(logging.WARNING)
        logging.getLogger('ledclock.core.network').setLevel(logging.WARNING)
        logging.getLogger('ledclock.features.header_rotation_manager').setLevel(logging.WARNING)
        logging.getLogger('ledclock.features.smart_weather_display').setLevel(logging.WARNING)
        logging.getLogger('ledclock.features.notifications').setLevel(logging.WARNING)
        logging.getLogger('ledclock.features.weather').setLevel(logging.WARNING)
        logging.getLogger('werkzeug').setLevel(logging.WARNING)
        
        # Allow only critical startup messages
        logging.getLogger('ledclock.features.weather.manager').setLevel(logging.WARNING)
    else:
        # In debug mode, show everything
        logging.getLogger('root').setLevel(logging.DEBUG)
        logging.getLogger('ledclock').setLevel(logging.DEBUG)
    
    # Log the configuration (only in debug mode)
    if debug:
        logging.info("Logging configured: DEBUG mode ENABLED (all logs)")
    else:
        # Use print for startup message since logging is suppressed
        print("Logging configured: DEBUG mode DISABLED (warnings/errors only)")

def enable_debug():
    """Enable DEBUG logging at runtime."""
    logging.getLogger().setLevel(logging.DEBUG)
    for logger_name in ['root', 'ledclock', 'ledclock.core.network', 
                        'ledclock.features.header_rotation_manager',
                        'ledclock.features.smart_weather_display',
                        'ledclock.features.notifications']:
        logging.getLogger(logger_name).setLevel(logging.DEBUG)
    logging.info("DEBUG logging ENABLED")

def disable_debug():
    """Disable DEBUG logging at runtime."""
    logging.getLogger().setLevel(logging.INFO)
    for logger_name in ['root', 'ledclock', 'ledclock.core.network',
                        'ledclock.features.header_rotation_manager',
                        'ledclock.features.smart_weather_display',
                        'ledclock.features.notifications']:
        logging.getLogger(logger_name).setLevel(logging.INFO)
    logging.info("DEBUG logging DISABLED")
