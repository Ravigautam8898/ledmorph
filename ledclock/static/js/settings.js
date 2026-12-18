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

// Speed labels for morph animation slider
// Range: 1 (0.080s = very slow, ~0.6s per digit) to 10 (0.008s = very fast)
const MORPH_SPEED_NAMES = {
  1: '🐢 Very Slow', 2: 'Slow', 3: 'Slow', 4: 'Medium', 5: 'Medium',
  6: 'Medium', 7: 'Fast', 8: 'Fast', 9: 'Very Fast', 10: '🚀 Very Fast'
};

// Toast notification helper
function showToast(message, type = 'success', duration = 5000) {
  const container = document.getElementById('toast-container');
  if (!container) return;
  
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
  toast.innerHTML = `${icons[type] || ''} ${message}`;
  container.appendChild(toast);
  
  setTimeout(() => {
    if (toast.parentNode) toast.remove();
  }, duration);
}

// Set loading state on save button
function setSaveLoading(loading) {
  const btn = document.getElementById('save-settings-btn');
  if (!btn) return;
  btn.classList.toggle('loading', loading);
  btn.disabled = loading;
  const label = btn.querySelector('.btn-label');
  if (label) label.textContent = loading ? 'Saving...' : 'Save Settings';
}

// Load settings from server
async function loadSettings() {
  const statusEl = document.getElementById('settings-load-status');
  
  let data;
  try {
    const res = await fetch('/api/settings');
    if (!res.ok) {
      throw new Error(`Server returned ${res.status}`);
    }
    data = await res.json();
  } catch (err) {
    console.error('Failed to load settings:', err);
    if (statusEl) {
      statusEl.innerHTML = `
        ❌ Failed to load settings. 
        <button onclick="location.reload()" style="margin-left:0.5rem;padding:0.3rem 0.8rem;font-size:0.85rem;">
          🔄 Retry
        </button>
      `;
      statusEl.style.color = '#ff5050';
    }
    return;
  }
  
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
  
  const brightnessSensitivity = data.auto_brightness_brightness_sensitivity !== undefined ? data.auto_brightness_brightness_sensitivity : 1.0;
  document.getElementById('auto_brightness_brightness_sensitivity').value = brightnessSensitivity;
  document.getElementById('auto_brightness_brightness_sensitivity-value').textContent = brightnessSensitivity.toFixed(2);
  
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
  
  // Load notif color (new)
  const notifColor = rgbToHex(data.notif_color_r !== undefined ? data.notif_color_r : 255,
                               data.notif_color_g !== undefined ? data.notif_color_g : 255,
                               data.notif_color_b !== undefined ? data.notif_color_b : 255);
  const notifColorInput = document.getElementById('notif_color');
  if (notifColorInput) {
    notifColorInput.value = notifColor;
    updateColorPreview('notif_color', notifColor);
  }
  document.getElementById('show_seconds').checked = data.show_seconds;
  document.getElementById('time_font_family').value = data.time_font_family || 'morphing';
  document.getElementById('time_font_size').value = data.time_font_size || 'large';
  document.getElementById('morph_stroke_width').value = data.morph_stroke_width;
  
  // Load morph animation settings
  if (data.morph_speed !== undefined) {
    const morphSpeed = data.morph_speed;
    const input = document.getElementById('morph_speed');
    const label = document.getElementById('morph_speed-value');
    // Map speed value (0.008-0.080) to slider (1-10): 0.008→10(fast), 0.080→1(slow)
    const sliderVal = Math.round(11 - morphSpeed / 0.008);
    input.value = Math.max(1, Math.min(10, sliderVal));
    label.textContent = MORPH_SPEED_NAMES[Math.round(input.value)] || 'Medium';
  }
  document.getElementById('morph_flash_enabled').checked = data.morph_flash_enabled !== undefined ? data.morph_flash_enabled : true;
  
  if (data.date_font) {
    document.getElementById('date_font').value = data.date_font;
  }
  document.getElementById('show_date').checked = data.show_date !== undefined ? data.show_date : true;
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
  
  // Load humidity display toggles
  document.getElementById('show_humidity_icon').checked = data.show_humidity_icon !== undefined ? data.show_humidity_icon : false;
  document.getElementById('show_humidity').checked = data.show_humidity !== undefined ? data.show_humidity : true;
  document.getElementById('temp_humidity_rotation').checked = data.temp_humidity_rotation !== undefined ? data.temp_humidity_rotation : true;
  
  // Load temp/humidity animation settings
  if (data.temp_humidity_duration !== undefined) {
    document.getElementById('temp_humidity_duration').value = data.temp_humidity_duration;
  }
  if (data.temp_humidity_animation !== undefined) {
    document.getElementById('temp_humidity_animation').value = data.temp_humidity_animation;
  }
  
  // Load date scroll direction
  if (data.date_scroll_direction !== undefined) {
    document.getElementById('date_scroll_direction').value = data.date_scroll_direction;
  }

  // Load temperature unit
  document.getElementById('temperature_unit').value = data.temperature_unit || 'C';

  // Load smart weather duration (per-line header rotation)
  if (data.smart_weather_duration !== undefined) {
    document.getElementById('smart_weather_duration').value = data.smart_weather_duration;
  }
  // Weather header toggle
  document.getElementById('weather_enabled').checked = data.weather_enabled || false;
  
  // Load time color mode (radio buttons)
  if (data.time_ambient_mode) {
    document.getElementById('time_mode_ambient').checked = true;
  } else if (data.time_color_animating) {
    document.getElementById('time_mode_rainbow').checked = true;
  } else {
    document.getElementById('time_mode_solid').checked = true;
  }
  
  // Load date color mode (radio buttons)
  const dateMode = data.date_color_mode || (data.date_color_animating ? 'rainbow' : data.date_ambient_mode ? 'ambient' : 'match_time');
  const dateRadio = document.querySelector('input[name="date_color_mode"][value="' + dateMode + '"]');
  if (dateRadio) dateRadio.checked = true;
  
  // Load notif color mode (radio buttons)
  const notifMode = data.notif_color_mode || 'match_time_dimmed';
  const notifRadio = document.querySelector('input[name="notif_color_mode"][value="' + notifMode + '"]');
  if (notifRadio) notifRadio.checked = true;
  
  // Load colors
  const timeColor = rgbToHex(data.time_color_r, data.time_color_g, data.time_color_b);
  const dateColor = rgbToHex(data.date_color_r, data.date_color_g, data.date_color_b);
  document.getElementById('time_color').value = timeColor;
  document.getElementById('date_color').value = dateColor;
  updateColorPreview('time_color', timeColor);
  updateColorPreview('date_color', dateColor);
  
  // Update color UI (exclusivity for all modes)
  updateColorUI();
  
  // Load weather service settings
  const weatherService = data.weather_service || 'manual';
  document.getElementById('weather_service').value = weatherService;
  document.getElementById('weather_api_key').value = data.weather_api_key || '';
  document.getElementById('weather_latitude').value = data.weather_latitude || 19.039583;
  document.getElementById('weather_longitude').value = data.weather_longitude || 73.185222;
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
  
  // Load sleep mode settings
  document.getElementById('sleep_mode_enabled').checked = data.sleep_mode_enabled || false;
  document.getElementById('sleep_mode_auto_lux').checked = data.sleep_mode_auto_lux || false;
  const luxThreshold = data.sleep_mode_lux_threshold !== undefined ? data.sleep_mode_lux_threshold : 0.5;
  document.getElementById('sleep_mode_lux_threshold').value = luxThreshold;
  document.getElementById('sleep_mode_lux_threshold-value').textContent = luxThreshold.toFixed(1) + ' lux';
  
  // Load sleep brightness settings
  const sleepBrightness = data.sleep_mode_brightness !== undefined ? data.sleep_mode_brightness : 5;
  document.getElementById('sleep_mode_brightness').value = sleepBrightness;
  document.getElementById('sleep_mode_brightness-value').textContent = sleepBrightness;
  
  const transitionSpeed = data.sleep_mode_transition_speed !== undefined ? data.sleep_mode_transition_speed : 3;
  document.getElementById('sleep_mode_transition_speed').value = transitionSpeed;
  document.getElementById('sleep_mode_transition_speed-value').textContent = transitionSpeed;
  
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

// Show/hide morph controls & size selector based on font family
function updateFontControls() {
  const family = document.getElementById('time_font_family').value;
  const morphControls = document.getElementById('morph-controls');
  const sizeSelect = document.getElementById('time_font_size');
  const showSecondsCheckbox = document.getElementById('show_seconds');

  const sizeWrap = sizeSelect ? sizeSelect.closest('.font-size-wrap') : null;
  if (family === 'morphing') {
    morphControls.style.display = 'block';
    if (sizeWrap) sizeWrap.style.display = 'none';
    if (sizeSelect) sizeSelect.style.display = 'none';
    showSecondsCheckbox.disabled = true;
    showSecondsCheckbox.checked = true;
  } else {
    morphControls.style.display = 'none';
    if (sizeWrap) sizeWrap.style.display = '';
    if (sizeSelect) sizeSelect.style.display = '';
    showSecondsCheckbox.disabled = false;
  }
}

// Alias for backward compat
function updateMorphStrokeVisibility() {
  updateFontControls();
}

// Enable/disable auto-brightness controls
function updateAutoBrightnessControls() {
  const autoBrightnessEnabled = document.getElementById('auto_brightness').checked;
  const autoBrightnessControls = [
    'auto_brightness_min',
    'auto_brightness_max',
    'auto_brightness_comfort_gain',
    'auto_brightness_brightness_sensitivity',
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

// Dim/enable a color field and picker based on whether the given mode is selected
function _setFieldExclusivity(modeRadioName, solidValue, fieldId, inputId) {
  const checked = document.querySelector('input[name="' + modeRadioName + '"]:checked');
  const isSolid = checked && checked.value === solidValue;
  const field = document.getElementById(fieldId);
  const input = document.getElementById(inputId);
  if (field) {
    field.style.opacity = isSolid ? '1' : '0.5';
    field.style.pointerEvents = isSolid ? 'auto' : 'none';
  }
  if (input) input.disabled = !isSolid;
}

// Update all color field exclusivity (show/hide pickers based on radio selection)
function updateColorUI() {
  _setFieldExclusivity('time_color_mode', 'solid', 'time_color_field', 'time_color');
  _setFieldExclusivity('date_color_mode', 'solid', 'date_color_field', 'date_color');
  _setFieldExclusivity('notif_color_mode', 'solid', 'notif_color_field', 'notif_color');
  // Notification dimming slider: show only when match_time_dimmed is selected
  const notifMode = document.querySelector('input[name="notif_color_mode"]:checked');
  const dimField = document.getElementById('notif_dim_field');
  if (dimField) {
    const isDimmed = notifMode && notifMode.value === 'match_time_dimmed';
    dimField.style.display = isDimmed ? 'flex' : 'none';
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
    'auto_brightness_brightness_sensitivity',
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
  const notifColorEl = document.getElementById('notif_color');
  if (notifColorEl) {
    notifColorEl.addEventListener('input', (e) => {
      updateColorPreview('notif_color', e.target.value);
    });
  }

  // Morph speed slider label
  const morphSpeedInput = document.getElementById('morph_speed');
  const morphSpeedLabel = document.getElementById('morph_speed-value');
  if (morphSpeedInput && morphSpeedLabel) {
    morphSpeedInput.addEventListener('input', () => {
      const val = Math.round(morphSpeedInput.value);
      morphSpeedLabel.textContent = MORPH_SPEED_NAMES[val] || 'Medium';
    });
  }

  // Font family selection
  document.getElementById('time_font_family').addEventListener('change', updateFontControls);
  
  // Auto-brightness controls
  document.getElementById('auto_brightness').addEventListener('change', updateAutoBrightnessControls);
  
  // All color mode radio buttons (time, date, notif)
  document.querySelectorAll('input[name="time_color_mode"], input[name="date_color_mode"], input[name="notif_color_mode"]').forEach(radio => {
    radio.addEventListener('change', updateColorUI);
  });
}

// Debounce guard — prevent concurrent save requests
let _isSavingSettings = false;

// Save settings to server
async function saveSettings(evt) {
  evt.preventDefault();
  if (_isSavingSettings) return;
  _isSavingSettings = true;
  setSaveLoading(true);
  
  // Update CSV from events before saving
  if (typeof updateCSVFromEvents === 'function') {
    updateCSVFromEvents();
  }
  
  const timeColor = hexToRgb(document.getElementById('time_color').value);
  const dateColor = hexToRgb(document.getElementById('date_color').value);
  const timeColorMode = document.querySelector('input[name="time_color_mode"]:checked').value;
  const dateColorMode = document.querySelector('input[name="date_color_mode"]:checked').value;
  const notifColorMode = document.querySelector('input[name="notif_color_mode"]:checked').value;
  
  const notifColorEl = document.getElementById('notif_color');
  const notifColor = notifColorEl ? hexToRgb(notifColorEl.value) : { r: 255, g: 255, b: 255 };
  
  const payload = {
    use_24h: document.getElementById('use_24h').checked,
    brightness: parseInt(document.getElementById('brightness').value, 10),
    auto_brightness: document.getElementById('auto_brightness').checked,
    auto_brightness_min: parseInt(document.getElementById('auto_brightness_min').value, 10),
    auto_brightness_max: parseInt(document.getElementById('auto_brightness_max').value, 10),
    auto_brightness_comfort_gain: parseFloat(document.getElementById('auto_brightness_comfort_gain').value),
    auto_brightness_brightness_sensitivity: parseFloat(document.getElementById('auto_brightness_brightness_sensitivity').value),
    global_scroll_speed: parseFloat(document.getElementById('global_scroll_speed').value),
    space_width_adjust: parseInt(document.getElementById('space_width_adjust').value, 10),
    show_seconds: document.getElementById('show_seconds').checked,
    time_font_family: document.getElementById('time_font_family').value,
    time_font_size: document.getElementById('time_font_size').value,
    // Resolve the actual font name on the client so the server has it immediately
    time_font: (function() {
      const f = document.getElementById('time_font_family').value;
      if (f === 'morphing') return 'morphing';
      // Map (family, size) → font name — keep in sync with FONT_FAMILIES in font_loader.py
      const map = {
        'standard': { 'large': '10x20', 'medium': '8x13' },
        'compact':  { 'large': '9x18',  'medium': '7x13' },
        'bold':     { 'large': '9x18B', 'medium': '7x13B' },
        'italic':   { 'large': '8x13O', 'medium': '7x13O' },
      };
      const s = document.getElementById('time_font_size').value;
      return (map[f] && map[f][s]) || '10x20';
    })(),
    morph_stroke_width: parseInt(document.getElementById('morph_stroke_width').value, 10),
    // Slider 1→0.080s (very slow, ~0.6s per digit), 10→0.008s (very fast)
    morph_speed: parseFloat(((11 - document.getElementById('morph_speed').value) * 0.008).toFixed(3)),
    morph_flash_enabled: document.getElementById('morph_flash_enabled').checked,
    show_date: document.getElementById('show_date').checked,
    date_font: document.getElementById('date_font').value,
    date_format: document.getElementById('date_format').value,
    temp_humidity_font: document.getElementById('temp_humidity_font').value,
    temperature_unit: document.getElementById('temperature_unit').value,
    smart_weather_duration: parseFloat(document.getElementById('smart_weather_duration').value),
    show_temp_icon: document.getElementById('show_temp_icon').checked,
    show_humidity_icon: document.getElementById('show_humidity_icon').checked,
    show_humidity: document.getElementById('show_humidity').checked,
    temp_humidity_rotation: document.getElementById('temp_humidity_rotation').checked,
    temp_humidity_duration: parseFloat(document.getElementById('temp_humidity_duration').value),
    temp_humidity_animation: document.getElementById('temp_humidity_animation').value,
    date_scroll_direction: document.getElementById('date_scroll_direction').value,
    festivals_csv: document.getElementById('festivals_csv').value,
    show_regular_events: document.getElementById('show_regular_events').checked,
    show_special_events: document.getElementById('show_special_events').checked,
    time_ambient_mode: timeColorMode === 'ambient',
    date_color_mode: dateColorMode,
    date_ambient_mode: dateColorMode === 'ambient',
    date_color_animating: dateColorMode === 'rainbow',
    time_color_animating: timeColorMode === 'rainbow',
    notif_color_mode: notifColorMode,
    time_color_r: timeColor.r,
    time_color_g: timeColor.g,
    time_color_b: timeColor.b,
    date_color_r: dateColor.r,
    date_color_g: dateColor.g,
    date_color_b: dateColor.b,
    notif_color_r: notifColor.r,
    notif_color_g: notifColor.g,
    notif_color_b: notifColor.b,

    // Notification dimming
    notif_dim_percent: parseInt(document.getElementById('notif_dim_percent').value || '10', 10),

    // Weather service settings
    weather_service: document.getElementById('weather_service').value,
    weather_api_key: document.getElementById('weather_api_key').value,
    weather_latitude: parseFloat(document.getElementById('weather_latitude').value),
    weather_longitude: parseFloat(document.getElementById('weather_longitude').value),
    weather_update_interval: parseInt(document.getElementById('weather_update_interval').value, 10),
    weather_enabled: document.getElementById('weather_enabled') ? document.getElementById('weather_enabled').checked : false,
    
    // Beep settings
    beep_enabled: document.getElementById('beep_enabled').checked,
    beep_hourly: document.getElementById('beep_hourly').checked,
    beep_minute: document.getElementById('beep_minute').checked,
    beep_second: document.getElementById('beep_second').checked,
    
    // Sleep mode settings
    sleep_mode_enabled: document.getElementById('sleep_mode_enabled').checked,
    sleep_mode_auto_lux: document.getElementById('sleep_mode_auto_lux').checked,
    sleep_mode_lux_threshold: parseFloat(document.getElementById('sleep_mode_lux_threshold').value),
    sleep_mode_brightness: parseInt(document.getElementById('sleep_mode_brightness').value, 10),
    sleep_mode_transition_speed: parseInt(document.getElementById('sleep_mode_transition_speed').value, 10),
  };
  
  try {
    const res = await fetch('/api/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    
    if (res.ok) {
      // Count total events
      let eventCount = 0;
      if (typeof regularEventsData !== 'undefined') {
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
      
      const msg = eventCount > 0
        ? `Settings saved! ${eventCount} event${eventCount !== 1 ? 's' : ''} saved.`
        : 'Settings saved!';
      showToast(msg, 'success', 4000);
      document.dispatchEvent(new CustomEvent('settings:saved'));
    } else {
      showToast('Failed to save settings. Server returned ' + res.status, 'error', 6000);
    }
  } catch (err) {
    showToast('Network error: unable to save settings. ' + err.message, 'error', 6000);
  } finally {
    _isSavingSettings = false;
    setSaveLoading(false);
  }
}

// Reset to default settings
async function resetDefaults() {
  const res = await fetch('/api/settings/reset', { method: 'POST' });
  if (res.ok) {
    document.getElementById('status').textContent = 'Defaults restored!';
    await loadSettings();
    document.dispatchEvent(new CustomEvent('settings:saved'));
  } else {
    document.getElementById('status').textContent = 'Failed to restore defaults.';
  }
}

// Restart only the ledclock service (does NOT reboot the Pi)
async function restartClock() {
  if (!confirm('Are you sure you want to restart the clock service? The clock will briefly restart while WiFi stays connected.')) {
    return;
  }

  const statusEl = document.getElementById('status');
  statusEl.textContent = 'Restarting clock service...';

  try {
    const res = await fetch('/api/restart-clock', { method: 'POST' });
    if (res.ok) {
      statusEl.textContent = '✅ Clock service restart initiated. Page will reload shortly.';
      setTimeout(() => location.reload(), 5000);
    } else {
      const data = await res.json().catch(() => ({}));
      statusEl.textContent = '❌ Failed to restart clock: ' + (data.error || res.status);
    }
  } catch (error) {
    statusEl.textContent = 'Error: Unable to connect to the server.';
  }
}

// Reboot the entire Pi system
async function rebootPi() {
  if (!confirm('⚠️ Are you sure you want to reboot the entire Pi? All services including WiFi will restart.')) {
    return;
  }

  const statusEl = document.getElementById('status');
  statusEl.textContent = 'Rebooting Pi... Please wait. The page will reload automatically after reboot.';

  try {
    const res = await fetch('/api/reboot-pi', { method: 'POST' });
    if (res.ok) {
      statusEl.textContent = 'Pi reboot initiated. System will restart shortly.';
    } else {
      statusEl.textContent = 'Failed to initiate Pi reboot.';
    }
  } catch (error) {
    statusEl.textContent = 'Error: Unable to connect to the server.';
  }
}

// Hide welcome screen — called after settings load (success or fail)
function hideWelcomeScreen() {
  const welcomeScreen = document.getElementById('welcome-screen');
  const mainContent = document.getElementById('main-content');
  
  if (welcomeScreen && mainContent) {
    welcomeScreen.style.opacity = '0';
    setTimeout(() => {
      welcomeScreen.style.display = 'none';
      mainContent.style.display = 'block';
      document.dispatchEvent(new CustomEvent('app:ready'));
    }, 500);
  }
}

// Weather service functions
function updateWeatherServiceUI() {
  const weatherEnabled = document.getElementById('weather_enabled').checked;
  const service = document.getElementById('weather_service').value;
  const openweathermapSettings = document.getElementById('openweathermap_settings');
  const smartWeatherDurationField = document.getElementById('smart_weather_duration_field');
  
  // Provider settings are ALWAYS visible so users can configure the API key
  // before enabling weather display. Only the smart-weather duration is hidden
  // when weather display is off.
  smartWeatherDurationField.style.display = weatherEnabled ? 'flex' : 'none';
  
  // Show/hide OpenWeatherMap-specific settings based on selected service
  if (service === 'openweathermap') {
    openweathermapSettings.style.display = 'block';
  } else {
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
  let displayTemp = null;
  if (data.temperature_value !== null && data.temperature_value !== undefined) {
    displayTemp = data.temperature_unit === 'F'
      ? (data.temperature_value * 9 / 5) + 32
      : data.temperature_value;
  }
  document.getElementById('current_temp').textContent = 
    displayTemp !== null ? `${displayTemp.toFixed(1)}°${data.temperature_unit}` : '--';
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
  document.getElementById('reboot-pi').addEventListener('click', rebootPi);
  
  // Weather service event listeners
  document.getElementById('weather_enabled').addEventListener('change', updateWeatherServiceUI);
  document.getElementById('weather_service').addEventListener('change', updateWeatherServiceUI);
  document.getElementById('get_location_btn').addEventListener('click', getGPSLocation);
  document.getElementById('refresh_weather_btn').addEventListener('click', refreshWeather);
  document.getElementById('weather_update_interval').addEventListener('input', (e) => {
    updateRangeValue('weather_update_interval', e.target.value, ' minutes');
  });
  
  // Sleep mode sliders
  document.getElementById('sleep_mode_lux_threshold').addEventListener('input', (e) => {
    const value = parseFloat(e.target.value);
    document.getElementById('sleep_mode_lux_threshold-value').textContent = value.toFixed(1) + ' lux';
  });
  document.getElementById('sleep_mode_brightness').addEventListener('input', (e) => {
    document.getElementById('sleep_mode_brightness-value').textContent = e.target.value;
  });
  document.getElementById('sleep_mode_transition_speed').addEventListener('input', (e) => {
    document.getElementById('sleep_mode_transition_speed-value').textContent = e.target.value;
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
  // Wait for settings to load, then hide welcome screen
  loadSettings().then(hideWelcomeScreen).catch(hideWelcomeScreen);
});
