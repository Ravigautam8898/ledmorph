// Event Management System
// Handles both regular events (holidays/festivals) and special events (birthdays/anniversaries)
// Each date can have multiple events stored as arrays

let regularEventsData = {}; // { "24-12": ["Christmas", "Holiday"] }
let specialEventsData = {}; // { "24-12": [{ type: "birthday", name: "John" }, { type: "anniversary", name: "Jane and Bob" }] }

// Date validation function
function validateEventDate(dateStr) {
  dateStr = dateStr.trim();
  
  const ddmmyyyyPattern = /^(\d{1,2})-(\d{1,2})-(\d{4})$/;
  const ddmmPattern = /^(\d{1,2})-(\d{1,2})$/;
  const yyyymmddPattern = /^(\d{4})-(\d{1,2})-(\d{1,2})$/;
  
  let match;
  
  if ((match = ddmmyyyyPattern.exec(dateStr))) {
    const day = parseInt(match[1]);
    const month = parseInt(match[2]);
    const year = parseInt(match[3]);
    
    if (month < 1 || month > 12) return { valid: false, error: 'Month must be between 1-12' };
    if (day < 1 || day > 31) return { valid: false, error: 'Day must be between 1-31' };
    if (year < 1900 || year > 2100) return { valid: false, error: 'Year must be between 1900-2100' };
    
    return { valid: true, formatted: `${day.toString().padStart(2, '0')}-${month.toString().padStart(2, '0')}-${year}` };
  }
  else if ((match = ddmmPattern.exec(dateStr))) {
    const day = parseInt(match[1]);
    const month = parseInt(match[2]);
    
    if (month < 1 || month > 12) return { valid: false, error: 'Month must be between 1-12' };
    if (day < 1 || day > 31) return { valid: false, error: 'Day must be between 1-31' };
    
    return { valid: true, formatted: `${day.toString().padStart(2, '0')}-${month.toString().padStart(2, '0')}` };
  }
  else if ((match = yyyymmddPattern.exec(dateStr))) {
    const year = parseInt(match[1]);
    const month = parseInt(match[2]);
    const day = parseInt(match[3]);
    
    if (month < 1 || month > 12) return { valid: false, error: 'Month must be between 1-12' };
    if (day < 1 || day > 31) return { valid: false, error: 'Day must be between 1-31' };
    if (year < 1900 || year > 2100) return { valid: false, error: 'Year must be between 1900-2100' };
    
    return { valid: true, formatted: `${year}-${month.toString().padStart(2, '0')}-${day.toString().padStart(2, '0')}` };
  }
  
  return { valid: false, error: 'Invalid format. Use DD-MM, DD-MM-YYYY, or YYYY-MM-DD' };
}

// Add regular event
function addRegularEvent() {
  const dateInput = document.getElementById('regular_event_date');
  const nameInput = document.getElementById('regular_event_name');
  const statusEl = document.getElementById('regular_event_status');
  
  const dateStr = dateInput.value.trim();
  const name = nameInput.value.trim();
  
  if (!dateStr) {
    statusEl.textContent = '❌ Please enter a date';
    statusEl.style.color = '#ff5050';
    return;
  }
  
  if (!name) {
    statusEl.textContent = '❌ Please enter an event name';
    statusEl.style.color = '#ff5050';
    return;
  }
  
  const validation = validateEventDate(dateStr);
  if (!validation.valid) {
    statusEl.textContent = `❌ ${validation.error}`;
    statusEl.style.color = '#ff5050';
    return;
  }
  
  // Support multiple events per date - store as array
  if (!regularEventsData[validation.formatted]) {
    regularEventsData[validation.formatted] = [];
  }
  
  // Check if this exact event already exists
  if (regularEventsData[validation.formatted].includes(name)) {
    statusEl.textContent = `⚠️ This event already exists for ${validation.formatted}`;
    statusEl.style.color = '#ffaa00';
    return;
  }
  
  // Add event to array
  regularEventsData[validation.formatted].push(name);
  
  dateInput.value = '';
  nameInput.value = '';
  
  statusEl.textContent = `✅ Event added: ${name} on ${validation.formatted}`;
  statusEl.style.color = '#00ff64';
  
  renderRegularEventList();
  updateCSVFromEvents();
  
  setTimeout(() => { statusEl.textContent = ''; }, 3000);
}

// Add special event
function addSpecialEvent() {
  const dateInput = document.getElementById('special_event_date');
  const typeSelect = document.getElementById('special_event_type');
  const nameInput = document.getElementById('special_event_name');
  const statusEl = document.getElementById('special_event_status');
  
  const dateStr = dateInput.value.trim();
  const type = typeSelect.value;
  const name = nameInput.value.trim();
  
  if (!dateStr) {
    statusEl.textContent = '❌ Please enter a date';
    statusEl.style.color = '#ff5050';
    return;
  }
  
  if (!name) {
    statusEl.textContent = '❌ Please enter a name';
    statusEl.style.color = '#ff5050';
    return;
  }
  
  const validation = validateEventDate(dateStr);
  if (!validation.valid) {
    statusEl.textContent = `❌ ${validation.error}`;
    statusEl.style.color = '#ff5050';
    return;
  }
  
  if (specialEventsData[validation.formatted]) {
    statusEl.textContent = `⚠️ Event already exists for ${validation.formatted}`;
    statusEl.style.color = '#ffaa00';
    return;
  }
  
  specialEventsData[validation.formatted] = { type, name };
  
  dateInput.value = '';
  nameInput.value = '';
  
  const typeLabel = type === 'birthday' ? 'Birthday' : 'Anniversary';
  statusEl.textContent = `✅ ${typeLabel} added for ${name} on ${validation.formatted}`;
  statusEl.style.color = '#00ff64';
  
  renderSpecialEventList();
  updateCSVFromEvents();
  
  setTimeout(() => { statusEl.textContent = ''; }, 3000);
}

// Delete regular event
function deleteRegularEvent(date, index) {
  const events = Array.isArray(regularEventsData[date]) ? regularEventsData[date] : [regularEventsData[date]];
  const eventName = events[index];
  
  if (confirm(`Delete event "${eventName}" on ${date}?`)) {
    if (events.length === 1) {
      // Last event for this date, delete the entire date entry
      delete regularEventsData[date];
    } else {
      // Remove specific event from array
      events.splice(index, 1);
      regularEventsData[date] = events;
    }
    
    renderRegularEventList();
    updateCSVFromEvents();
    
    // Show success message
    const statusEl = document.getElementById('regular_event_status');
    if (statusEl) {
      statusEl.textContent = '✅ Event deleted';
      statusEl.style.color = '#00ff64';
      setTimeout(() => { statusEl.textContent = ''; }, 3000);
    }
  }
}

// Edit regular event
function editRegularEvent(date, index) {
  const events = Array.isArray(regularEventsData[date]) ? regularEventsData[date] : [regularEventsData[date]];
  const oldName = events[index];
  const newName = prompt(`Edit event name for ${date}:`, oldName);
  
  if (newName && newName.trim()) {
    events[index] = newName.trim();
    regularEventsData[date] = events;
    renderRegularEventList();
    updateCSVFromEvents();
  }
}

// Delete special event
function deleteSpecialEvent(date) {
  const event = specialEventsData[date];
  const typeLabel = event.type === 'birthday' ? 'Birthday' : 'Anniversary';
  if (confirm(`Delete ${typeLabel} for "${event.name}" on ${date}?`)) {
    delete specialEventsData[date];
    renderSpecialEventList();
    updateCSVFromEvents();
  }
}

// Edit special event
function editSpecialEvent(date) {
  const event = specialEventsData[date];
  const newName = prompt(`Edit name for ${date}:`, event.name);
  if (newName && newName.trim()) {
    specialEventsData[date].name = newName.trim();
    renderSpecialEventList();
    updateCSVFromEvents();
  }
}

// Render regular event list
function renderRegularEventList() {
  const listEl = document.getElementById('regular_event_list');
  const sortedDates = Object.keys(regularEventsData).sort(sortDates);
  
  if (sortedDates.length === 0) {
    listEl.innerHTML = '<p style="color: var(--text); padding: 1rem; text-align: center;">No regular events added yet.</p>';
    return;
  }
  
  let html = '<div style="display: flex; flex-direction: column; gap: 0.5rem;">';
  sortedDates.forEach(date => {
    const events = Array.isArray(regularEventsData[date]) ? regularEventsData[date] : [regularEventsData[date]];
    events.forEach((name, index) => {
      html += `
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; background: rgba(100,200,255,0.1); border-radius: 6px; border-left: 3px solid #64c8ff;">
          <div>
            <strong style="color: #64c8ff;">${date}</strong>
            <span style="color: var(--text); margin-left: 1rem;">${name}</span>
          </div>
          <div style="display: flex; gap: 0.5rem;">
            <button type="button" onclick="editRegularEvent('${date}', ${index})" style="padding: 0.25rem 0.75rem; font-size: 0.85rem; background: rgba(100,150,255,0.2); border: 1px solid rgba(100,150,255,0.5);">✏️ Edit</button>
            <button type="button" onclick="deleteRegularEvent('${date}', ${index})" style="padding: 0.25rem 0.75rem; font-size: 0.85rem; background: rgba(255,100,100,0.2); border: 1px solid rgba(255,100,100,0.5);">🗑️ Delete</button>
          </div>
        </div>
      `;
    });
  });
  html += '</div>';
  listEl.innerHTML = html;
}

// Render special event list
function renderSpecialEventList() {
  const listEl = document.getElementById('special_event_list');
  const sortedDates = Object.keys(specialEventsData).sort(sortDates);
  
  if (sortedDates.length === 0) {
    listEl.innerHTML = '<p style="color: var(--text); padding: 1rem; text-align: center;">No special events added yet.</p>';
    return;
  }
  
  let html = '<div style="display: flex; flex-direction: column; gap: 0.5rem;">';
  sortedDates.forEach(date => {
    const event = specialEventsData[date];
    const icon = event.type === 'birthday' ? '🎂' : '💑';
    const typeLabel = event.type === 'birthday' ? 'Birthday' : 'Anniversary';
    const color = event.type === 'birthday' ? '#ff64c8' : '#c864ff';
    
    html += `
      <div style="display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; background: rgba(255,100,200,0.1); border-radius: 6px; border-left: 3px solid ${color};">
        <div>
          <strong style="color: ${color};">${date}</strong>
          <span style="color: var(--text); margin-left: 1rem;">${icon} ${typeLabel}: ${event.name}</span>
        </div>
        <div style="display: flex; gap: 0.5rem;">
          <button type="button" onclick="editSpecialEvent('${date}')" style="padding: 0.25rem 0.75rem; font-size: 0.85rem; background: rgba(100,150,255,0.2); border: 1px solid rgba(100,150,255,0.5);">✏️ Edit</button>
          <button type="button" onclick="deleteSpecialEvent('${date}')" style="padding: 0.25rem 0.75rem; font-size: 0.85rem; background: rgba(255,100,100,0.2); border: 1px solid rgba(255,100,100,0.5);">🗑️ Delete</button>
        </div>
      </div>
    `;
  });
  html += '</div>';
  listEl.innerHTML = html;
}

// Sort dates helper
function sortDates(a, b) {
  const parseDate = (d) => {
    if (d.includes('-') && d.split('-').length === 3) {
      const parts = d.split('-');
      if (parts[0].length === 4) {
        return new Date(parseInt(parts[0]), parseInt(parts[1]) - 1, parseInt(parts[2]));
      } else {
        return new Date(parseInt(parts[2]), parseInt(parts[1]) - 1, parseInt(parts[0]));
      }
    } else {
      const parts = d.split('-');
      return new Date(new Date().getFullYear(), parseInt(parts[1]) - 1, parseInt(parts[0]));
    }
  };
  return parseDate(a) - parseDate(b);
}

// Update CSV from events
function updateCSVFromEvents() {
  const lines = [];
  
  // Add regular events (handle both arrays and single values)
  Object.keys(regularEventsData).sort().forEach(date => {
    const events = Array.isArray(regularEventsData[date]) ? regularEventsData[date] : [regularEventsData[date]];
    events.forEach(name => {
      lines.push(`${date},${name}`);
    });
  });
  
  // Add special events with type prefix
  Object.keys(specialEventsData).sort().forEach(date => {
    const event = specialEventsData[date];
    const prefix = event.type.toUpperCase();
    lines.push(`${date},${prefix}:${event.name}`);
  });
  
  document.getElementById('festivals_csv').value = lines.join('\n');
}

// Load events from CSV
function loadEventsFromCSV(csvText) {
  regularEventsData = {};
  specialEventsData = {};
  
  if (!csvText) {
    renderRegularEventList();
    renderSpecialEventList();
    return;
  }
  
  const lines = csvText.split('\n');
  lines.forEach(line => {
    line = line.trim();
    if (!line) return;
    
    const parts = line.split(',');
    if (parts.length < 2) return;
    
    const date = parts[0].trim();
    const value = parts.slice(1).join(',').trim();
    
    // Check if it's a special event
    if (value.startsWith('BIRTHDAY:')) {
      const name = value.substring(9).trim();
      specialEventsData[date] = { type: 'birthday', name };
    } else if (value.startsWith('ANNIVERSARY:')) {
      const name = value.substring(12).trim();
      specialEventsData[date] = { type: 'anniversary', name };
    } else {
      // Regular event - support multiple events per date
      if (!regularEventsData[date]) {
        regularEventsData[date] = [];
      }
      regularEventsData[date].push(value);
    }
  });
  
  renderRegularEventList();
  renderSpecialEventList();
}

// Import from CSV
function importFromCSV() {
  const csvText = document.getElementById('festivals_csv').value;
  const statusEl = document.getElementById('csv_status');
  
  if (!csvText.trim()) {
    statusEl.textContent = '❌ CSV field is empty';
    statusEl.style.color = '#ff5050';
    return;
  }
  
  const lines = csvText.split('\n');
  let imported = 0;
  let errors = [];
  
  regularEventsData = {};
  specialEventsData = {};
  
  lines.forEach((line, index) => {
    line = line.trim();
    if (!line) return;
    
    const parts = line.split(',');
    if (parts.length < 2) {
      errors.push(`Line ${index + 1}: Missing comma separator`);
      return;
    }
    
    const dateStr = parts[0].trim();
    const value = parts.slice(1).join(',').trim();
    
    const validation = validateEventDate(dateStr);
    if (!validation.valid) {
      errors.push(`Line ${index + 1}: ${validation.error} (${dateStr})`);
      return;
    }
    
    // Check if it's a special event
    if (value.startsWith('BIRTHDAY:')) {
      const name = value.substring(9).trim();
      if (!name) {
        errors.push(`Line ${index + 1}: Birthday name is empty`);
        return;
      }
      specialEventsData[validation.formatted] = { type: 'birthday', name };
      imported++;
    } else if (value.startsWith('ANNIVERSARY:')) {
      const name = value.substring(12).trim();
      if (!name) {
        errors.push(`Line ${index + 1}: Anniversary name is empty`);
        return;
      }
      specialEventsData[validation.formatted] = { type: 'anniversary', name };
      imported++;
    } else {
      // Regular event - support multiple events per date
      if (!regularEventsData[validation.formatted]) {
        regularEventsData[validation.formatted] = [];
      }
      regularEventsData[validation.formatted].push(value);
      imported++;
    }
  });
  
  if (errors.length > 0) {
    statusEl.innerHTML = `⚠️ Imported ${imported} events with ${errors.length} errors:<br>${errors.slice(0, 5).join('<br>')}${errors.length > 5 ? '<br>...' : ''}`;
    statusEl.style.color = '#ffaa00';
  } else {
    statusEl.textContent = `✅ Successfully imported ${imported} events`;
    statusEl.style.color = '#00ff64';
  }
  
  renderRegularEventList();
  renderSpecialEventList();
  
  setTimeout(() => { statusEl.textContent = ''; }, 5000);
}

// Export to CSV
function exportToCSV() {
  updateCSVFromEvents();
  
  const statusEl = document.getElementById('csv_status');
  const totalEvents = Object.keys(regularEventsData).length + Object.keys(specialEventsData).length;
  statusEl.textContent = `✅ Exported ${totalEvents} events to CSV field`;
  statusEl.style.color = '#00ff64';
  
  setTimeout(() => { statusEl.textContent = ''; }, 3000);
}

// Make functions globally accessible
window.addRegularEvent = addRegularEvent;
window.addSpecialEvent = addSpecialEvent;
window.deleteRegularEvent = deleteRegularEvent;
window.editRegularEvent = editRegularEvent;
window.deleteSpecialEvent = deleteSpecialEvent;
window.editSpecialEvent = editSpecialEvent;
window.importFromCSV = importFromCSV;
window.exportToCSV = exportToCSV;
window.loadEventsFromCSV = loadEventsFromCSV;
window.updateCSVFromEvents = updateCSVFromEvents;
