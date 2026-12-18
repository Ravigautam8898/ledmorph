// Color utility functions
function rgbToHex(r, g, b) {
  return "#" + [r, g, b].map(x => {
    const hex = x.toString(16);
    return hex.length === 1 ? "0" + hex : hex;
  }).join('');
}

function hexToRgb(hex) {
  const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
  return result ? {
    r: parseInt(result[1], 16),
    g: parseInt(result[2], 16),
    b: parseInt(result[3], 16)
  } : null;
}

// Load settings from server
async function loadSettings() {
  const res = await fetch('/api/settings');
  const data = await res.json();
  
  document.getElementById('use_24h').checked = data.use_24h;
  document.getElementById('brightness').value = data.brightness;
  document.getElementById('brightness-value').textContent = data.brightness;
  
  // Load auto-brightness settings
  document.getElementById('auto_brightness').checked = data.auto_brightness || false;
  document.getElementById('auto_brightness_min').value = data.auto_brightness_min || 10;
  document.getElementById('auto_brightness_min-value').textContent = data.auto_brightness_min || 10;
  document.getElementById('auto_brightness_max').value = data.auto_brightness_max || 100;
  document.getElementById('auto_brightness_max-value').textContent = data.auto_brightness_max || 100;

  const comfortGain = data.auto_brightness_comfort_gain !== undefined ? data.auto_brightness_comfort_gain : 1.0;
  document.getElementById('auto_brightness_comfort_gain').value = comfortGain;
  document.getElementById('auto_brightness_comfort_gain-value').textContent = comfortGain.toFixed(2);
  
  // Global scroll speed (date, notifications, header/info)
  const globalScroll = data.global_scroll_speed !== undefined ? data.global_scroll_speed : 0.5;
  const globalScrollInput = document.getElementById('global_scroll_speed');
  const globalScrollLabel = document.getElementById('global_scroll_speed-value');
  if (globalScrollInput && globalScrollLabel) {
    globalScrollInput.value = globalScroll;
    globalScrollLabel.textContent = globalScroll;
  }
  document.getElementById('space_width_adjust').value = data.space_width_adjust;
  document.getElementById('space_width_adjust-value').textContent = data.space_width_adjust;

  // Load notification dimming (percent dimmer than time)
  const dimPercent = data.notif_dim_percent !== undefined ? data.notif_dim_percent : 10;
  document.getElementById('notif_dim_percent').value = dimPercent;
  document.getElementById('notif_dim_percent-value').textContent = dimPercent + '%';
  document.getElementById('show_seconds').checked = data.show_seconds;
  document.getElementById('time_font').value = data.time_font;
  document.getElementById('morph_stroke_width').value = data.morph_stroke_width;
  if (data.date_font) {
    document.getElementById('date_font').value = data.date_font;
  }
  document.getElementById('date_format').value = data.date_format;

  // Load events from CSV
  if (data.festivals_csv) {
    document.getElementById('festivals_csv').value = data.festivals_csv;
    loadEventsFromCSV(data.festivals_csv);
  } else {
    loadEventsFromCSV(''); // Show empty state
  }
  
  // Load event display toggles
  document.getElementById('show_regular_events').checked = data.show_regular_events !== undefined ? data.show_regular_events : true;
  document.getElementById('show_special_events').checked = data.show_special_events !== undefined ? data.show_special_events : true;
  
  // Header font & icon
  if (data.temp_humidity_font) {
    document.getElementById('temp_humidity_font').value = data.temp_humidity_font;
  }
  document.getElementById('show_temp_icon').checked = data.show_temp_icon !== undefined ? data.show_temp_icon : true;

  // Load temperature unit
  document.getElementById('temperature_unit').value = data.temperature_unit || 'C';

  // Load smart weather duration (per-line header rotation)
  if (data.smart_weather_duration !== undefined) {
    document.getElementById('smart_weather_duration').value = data.smart_weather_duration;
  }
  // Weather header toggle
  document.getElementById('weather_enabled').checked = data.weather_enabled || false;
  
  // Load ambient mode
  document.getElementById('time_ambient_mode').checked = data.time_ambient_mode || false;
  
  // Load colors
  const timeColor = rgbToHex(data.time_color_r, data.time_color_g, data.time_color_b);
  const dateColor = rgbToHex(data.date_color_r, data.date_color_g, data.date_color_b);
  document.getElementById('time_color').value = timeColor;
  document.getElementById('date_color').value = dateColor;
  updateColorPreview('time_color', timeColor);
  updateColorPreview('date_color', dateColor);
  
  // Update ambient mode UI
  updateAmbientModeUI();
  
  // Load weather service settings
  const weatherService = data.weather_service || 'manual';
  document.getElementById('weather_service').value = weatherService;
  document.getElementById('weather_api_key').value = data.weather_api_key || '';
  document.getElementById('weather_latitude').value = data.weather_latitude || 19.039583;
  document.getElementById('weather_longitude').value = data.weather_longitude || 73.185222;
  document.getElementById('weather_units').value = data.weather_units || 'metric';
  document.getElementById('weather_update_interval').value = data.weather_update_interval || 10;
  updateRangeValue('weather_update_interval', data.weather_update_interval || 10, ' minutes');
  
  // Update weather service UI visibility
  updateWeatherServiceUI();
  
  // Update current weather display
  updateCurrentWeatherDisplay(data);
  
  // Load beep settings
  document.getElementById('beep_enabled').checked = data.beep_enabled || false;
  document.getElementById('beep_hourly').checked = data.beep_hourly !== undefined ? data.beep_hourly : true;
  document.getElementById('beep_minute').checked = data.beep_minute || false;
  document.getElementById('beep_second').checked = data.beep_second || false;
  
  // Update UI controls
  updateMorphStrokeVisibility();
  updateAutoBrightnessControls();
}

// Update color preview
function updateColorPreview(id, color) {
  const preview = document.getElementById(id + '_preview');
  preview.style.background = color;
  const rgb = hexToRgb(color);
  const brightness = (rgb.r * 299 + rgb.g * 587 + rgb.b * 114) / 1000;
  preview.style.color = brightness > 128 ? '#000' : '#fff';
}

// Show/hide morph stroke width selector
function updateMorphStrokeVisibility() {
  const timeFont = document.getElementById('time_font').value;
  const morphStroke = document.getElementById('morph_stroke_width');
  const showSecondsCheckbox = document.getElementById('show_seconds');

  if (timeFont === 'morphing') {
    morphStroke.style.display = 'block';
    showSecondsCheckbox.disabled = true;
    showSecondsCheckbox.checked = true;
  } else {
    morphStroke.style.display = 'none';
    showSecondsCheckbox.disabled = false;
  }
}

// Enable/disable auto-brightness controls
function updateAutoBrightnessControls() {
  const autoBrightnessEnabled = document.getElementById('auto_brightness').checked;
  const autoBrightnessControls = [
    'auto_brightness_min',
    'auto_brightness_max',
    'auto_brightness_comfort_gain',
  ];
  const manualBrightness = document.getElementById('brightness');
  
  autoBrightnessControls.forEach(id => {
    const element = document.getElementById(id);
    if (element) {
      element.disabled = !autoBrightnessEnabled;
    }
  });
  
  // Disable manual brightness when auto-brightness is enabled
  if (manualBrightness) {
    manualBrightness.disabled = autoBrightnessEnabled;
  }
}

// Show/hide time color picker based on ambient mode
function updateAmbientModeUI() {
  const ambientModeEnabled = document.getElementById('time_ambient_mode').checked;
  const timeColorField = document.getElementById('time_color_field');
  
  if (ambientModeEnabled) {
    timeColorField.style.opacity = '0.5';
    timeColorField.style.pointerEvents = 'none';
    document.getElementById('time_color').disabled = true;
  } else {
    timeColorField.style.opacity = '1';
    timeColorField.style.pointerEvents = 'auto';
    document.getElementById('time_color').disabled = false;
  }
}

// Bind live label updates for range inputs
function bindLiveLabels() {
  const fields = [
    'brightness',
    'global_scroll_speed',
    'space_width_adjust',
    'auto_brightness_min',
    'auto_brightness_max',
    'notif_dim_percent',
    'auto_brightness_comfort_gain',
  ];
  for (const id of fields) {
    const input = document.getElementById(id);
    const label = document.getElementById(id + '-value');
    if (input && label) {
      input.addEventListener('input', () => {
        if (id === 'notif_dim_percent') {
          label.textContent = input.value + '%';
        } else {
          label.textContent = input.value;
        }
      });
    }
  }
  
  // Color pickers
  document.getElementById('time_color').addEventListener('input', (e) => {
    updateColorPreview('time_color', e.target.value);
  });
  document.getElementById('date_color').addEventListener('input', (e) => {
    updateColorPreview('date_color', e.target.value);
  });

  // Font selection
  document.getElementById('time_font').addEventListener('change', updateMorphStrokeVisibility);
  
  // Auto-brightness controls
  document.getElementById('auto_brightness').addEventListener('change', updateAutoBrightnessControls);
  
  // Ambient mode toggle
  document.getElementById('time_ambient_mode').addEventListener('change', updateAmbientModeUI);
}

// Save settings to server
async function saveSettings(evt) {
  evt.preventDefault();
  
  // Update CSV from events before saving
  if (typeof updateCSVFromEvents === 'function') {
    updateCSVFromEvents();
  }
  
  const timeColor = hexToRgb(document.getElementById('time_color').value);
  const dateColor = hexToRgb(document.getElementById('date_color').value);
  
  const payload = {
    use_24h: document.getElementById('use_24h').checked,
    brightness: parseInt(document.getElementById('brightness').value, 10),
    auto_brightness: document.getElementById('auto_brightness').checked,
    auto_brightness_min: parseInt(document.getElementById('auto_brightness_min').value, 10),
    auto_brightness_max: parseInt(document.getElementById('auto_brightness_max').value, 10),
    auto_brightness_comfort_gain: parseFloat(document.getElementById('auto_brightness_comfort_gain').value),
    global_scroll_speed: parseFloat(document.getElementById('global_scroll_speed').value),
    space_width_adjust: parseInt(document.getElementById('space_width_adjust').value, 10),
    show_seconds: document.getElementById('show_seconds').checked,
    time_font: document.getElementById('time_font').value,
    morph_stroke_width: parseInt(document.getElementById('morph_stroke_width').value, 10),
    date_font: document.getElementById('date_font').value,
    date_format: document.getElementById('date_format').value,
    temp_humidity_font: document.getElementById('temp_humidity_font').value,
    temperature_unit: document.getElementById('temperature_unit').value,
    smart_weather_duration: parseFloat(document.getElementById('smart_weather_duration').value),
    show_temp_icon: document.getElementById('show_temp_icon').checked,
    show_humidity_icon: document.getElementById('show_temp_icon').checked,
    festivals_csv: document.getElementById('festivals_csv').value,
    show_regular_events: document.getElementById('show_regular_events').checked,
    show_special_events: document.getElementById('show_special_events').checked,
    time_ambient_mode: document.getElementById('time_ambient_mode').checked,
    time_color_r: timeColor.r,
    time_color_g: timeColor.g,
    time_color_b: timeColor.b,
    date_color_r: dateColor.r,
    date_color_g: dateColor.g,
    date_color_b: dateColor.b,

    // Notification dimming
    notif_dim_percent: parseInt(document.getElementById('notif_dim_percent').value || '10', 10),

    // Weather service settings
    weather_service: document.getElementById('weather_service').value,
    weather_api_key: document.getElementById('weather_api_key').value,
    weather_latitude: parseFloat(document.getElementById('weather_latitude').value),
    weather_longitude: parseFloat(document.getElementById('weather_longitude').value),
    weather_units: document.getElementById('weather_units').value,
    weather_update_interval: parseInt(document.getElementById('weather_update_interval').value, 10),
    weather_enabled: document.getElementById('weather_enabled') ? document.getElementById('weather_enabled').checked : false,
    
    // Beep settings
    beep_enabled: document.getElementById('beep_enabled').checked,
    beep_hourly: document.getElementById('beep_hourly').checked,
    beep_minute: document.getElementById('beep_minute').checked,
    beep_second: document.getElementById('beep_second').checked,
  };
  
  const res = await fetch('/api/settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  
  if (res.ok) {
    // Count total events (including multiple events per date)
    let eventCount = 0;
    if (typeof regularEventsData !== 'undefined') {
      // Count all events in arrays
      Object.values(regularEventsData).forEach(events => {
        if (Array.isArray(events)) {
          eventCount += events.length;
        } else {
          eventCount += 1;
        }
      });
    }
    if (typeof specialEventsData !== 'undefined') {
      eventCount += Object.keys(specialEventsData).length;
    }
    
    // Show success message with event count if events were saved
    if (eventCount > 0) {
      document.getElementById('status').textContent = `Settings saved successfully! ${eventCount} event${eventCount !== 1 ? 's' : ''} saved.`;
    } else {
      document.getElementById('status').textContent = 'Settings saved successfully!';
    }
    
    // Clear status after 5 seconds
    setTimeout(() => {
      document.getElementById('status').textContent = '';
    }, 5000);
  } else {
    document.getElementById('status').textContent = 'Failed to save settings.';
    setTimeout(() => {
      document.getElementById('status').textContent = '';
    }, 5000);
  }
}

// Reset to default settings
async function resetDefaults() {
  const res = await fetch('/api/settings/reset', { method: 'POST' });
  if (res.ok) {
    document.getElementById('status').textContent = 'Defaults restored!';
    await loadSettings();
  } else {
    document.getElementById('status').textContent = 'Failed to restore defaults.';
  }
}

// Restart the clock system
async function restartClock() {
  if (!confirm('Are you sure you want to restart the clock? This will reboot the entire system.')) {
    return;
  }
  
  document.getElementById('status').textContent = 'Restarting clock... Please wait.';
  
  try {
    const res = await fetch('/api/reboot-pi', { method: 'POST' });
    if (res.ok) {
      document.getElementById('status').textContent = 'Clock restart initiated. System will restart shortly.';
    } else {
      document.getElementById('status').textContent = 'Failed to initiate clock restart.';
    }
  } catch (error) {
    document.getElementById('status').textContent = 'Error: Unable to connect to the server.';
  }
}

// Hide welcome screen after delay
function hideWelcomeScreen() {
  setTimeout(() => {
    const welcomeScreen = document.getElementById('welcome-screen');
    const mainContent = document.getElementById('main-content');
    
    if (welcomeScreen && mainContent) {
      welcomeScreen.style.opacity = '0';
      setTimeout(() => {
        welcomeScreen.style.display = 'none';
        mainContent.style.display = 'block';
      }, 500);
    }
  }, 3000);
}

// Weather service functions
function updateWeatherServiceUI() {
  const weatherEnabled = document.getElementById('weather_enabled').checked;
  const service = document.getElementById('weather_service').value;
  const openweathermapSettings = document.getElementById('openweathermap_settings');
  const weatherServiceField = document.getElementById('weather_service').parentElement.parentElement;
  const smartWeatherDurationField = document.getElementById('smart_weather_duration_field');
  
  // Show/hide weather provider section based on weather_enabled toggle
  if (weatherEnabled) {
    weatherServiceField.style.display = 'grid';
    smartWeatherDurationField.style.display = 'block';
    
    // Show/hide appropriate settings based on selected service
    if (service === 'openweathermap') {
      openweathermapSettings.style.display = 'block';
    } else {
      openweathermapSettings.style.display = 'none';
    }
  } else {
    // Hide all weather-related settings when weather is disabled
    weatherServiceField.style.display = 'none';
    smartWeatherDurationField.style.display = 'none';
    openweathermapSettings.style.display = 'none';
  }
}

function updateRangeValue(id, value, suffix = '') {
  const label = document.getElementById(id + '-value');
  if (label) {
    label.textContent = value + suffix;
  }
}

function updateCurrentWeatherDisplay(data) {
  document.getElementById('current_temp').textContent = 
    data.temperature_value ? `${data.temperature_value.toFixed(1)}°${data.temperature_unit}` : '--';
  document.getElementById('current_humidity').textContent = 
    data.humidity_value ? `${data.humidity_value.toFixed(0)}%` : '--';
  document.getElementById('current_condition').textContent = 
    data.weather_text || '--';
  
  if (data.weather_last_update && data.weather_last_update > 0) {
    const lastUpdate = new Date(data.weather_last_update * 1000);
    document.getElementById('last_weather_update').textContent = lastUpdate.toLocaleString();
  } else {
    document.getElementById('last_weather_update').textContent = 'Never';
  }
}

async function getGPSLocation() {
  const btn = document.getElementById('get_location_btn');
  btn.disabled = true;
  btn.textContent = '📍 Getting location...';
  
  if (!navigator.geolocation) {
    alert('Geolocation is not supported by your browser');
    btn.disabled = false;
    btn.textContent = '📍 Get My Location (GPS)';
    return;
  }
  
  navigator.geolocation.getCurrentPosition(
    (position) => {
      const lat = position.coords.latitude;
      const lon = position.coords.longitude;
      
      document.getElementById('weather_latitude').value = lat.toFixed(6);
      document.getElementById('weather_longitude').value = lon.toFixed(6);
      
      btn.disabled = false;
      btn.textContent = '✅ Location Set!';
      setTimeout(() => {
        btn.textContent = '📍 Get My Location (GPS)';
      }, 2000);
    },
    (error) => {
      let errorMsg = 'Unable to get location';
      switch(error.code) {
        case error.PERMISSION_DENIED:
          errorMsg = 'Location permission denied';
          break;
        case error.POSITION_UNAVAILABLE:
          errorMsg = 'Location unavailable';
          break;
        case error.TIMEOUT:
          errorMsg = 'Location request timed out';
          break;
      }
      alert(errorMsg);
      btn.disabled = false;
      btn.textContent = '📍 Get My Location (GPS)';
    },
    {
      enableHighAccuracy: true,
      timeout: 10000,
      maximumAge: 0
    }
  );
}

async function refreshWeather() {
  const btn = document.getElementById('refresh_weather_btn');
  btn.disabled = true;
  btn.textContent = '🔄 Refreshing...';
  
  try {
    const res = await fetch('/api/weather/refresh', { method: 'POST' });
    if (res.ok) {
      // Wait a moment for the weather to update
      setTimeout(async () => {
        const settingsRes = await fetch('/api/settings');
        const data = await settingsRes.json();
        updateCurrentWeatherDisplay(data);
        btn.textContent = '✅ Refreshed!';
        setTimeout(() => {
          btn.disabled = false;
          btn.textContent = '🔄 Refresh Weather Now';
        }, 2000);
      }, 2000);
    } else {
      btn.textContent = '❌ Failed';
      setTimeout(() => {
        btn.disabled = false;
        btn.textContent = '🔄 Refresh Weather Now';
      }, 2000);
    }
  } catch (error) {
    btn.textContent = '❌ Error';
    setTimeout(() => {
      btn.disabled = false;
      btn.textContent = '🔄 Refresh Weather Now';
    }, 2000);
  }
}


// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('settings-form').addEventListener('submit', saveSettings);
  document.getElementById('reset-defaults').addEventListener('click', resetDefaults);
  document.getElementById('restart-clock').addEventListener('click', restartClock);
  
  // Weather service event listeners
  document.getElementById('weather_enabled').addEventListener('change', updateWeatherServiceUI);
  document.getElementById('weather_service').addEventListener('change', updateWeatherServiceUI);
  document.getElementById('get_location_btn').addEventListener('click', getGPSLocation);
  document.getElementById('refresh_weather_btn').addEventListener('click', refreshWeather);
  document.getElementById('weather_update_interval').addEventListener('input', (e) => {
    updateRangeValue('weather_update_interval', e.target.value, ' minutes');
  });
  
  // Event management listeners (from events.js)
  document.getElementById('add_regular_event_btn').addEventListener('click', addRegularEvent);
  document.getElementById('add_special_event_btn').addEventListener('click', addSpecialEvent);
  document.getElementById('import_csv_btn').addEventListener('click', importFromCSV);
  document.getElementById('export_csv_btn').addEventListener('click', exportToCSV);
  
  // Allow Enter key to add events
  document.getElementById('regular_event_date').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addRegularEvent();
    }
  });
  document.getElementById('regular_event_name').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addRegularEvent();
    }
  });
  document.getElementById('special_event_date').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addSpecialEvent();
    }
  });
  document.getElementById('special_event_name').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addSpecialEvent();
    }
  });
  
  bindLiveLabels();
  loadSettings();
  hideWelcomeScreen();
});
