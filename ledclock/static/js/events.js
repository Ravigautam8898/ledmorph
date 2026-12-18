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

// Convert an entered date to the canonical recurring special-event key (MM-DD)
function toSpecialDateKey(dateStr) {
  const validation = validateEventDate(dateStr);
  if (!validation.valid) return validation;
  const parts = validation.formatted.split('-');
  let month, day;
  if (parts.length === 3) {
    if (parts[0].length === 4) {
      month = parts[1];
      day = parts[2];
    } else {
      day = parts[0];
      month = parts[1];
    }
  } else {
    day = parts[0];
    month = parts[1];
  }
  return { valid: true, formatted: `${month}-${day}` };
}

// Show a canonical MM-DD special-event key as DD-MM
function formatSpecialDateDisplay(mmdd) {
  const parts = mmdd.split('-');
  return parts.length === 2 ? `${parts[1]}-${parts[0]}` : mmdd;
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
  
  const validation = toSpecialDateKey(dateStr);
  if (!validation.valid) {
    statusEl.textContent = `❌ ${validation.error}`;
    statusEl.style.color = '#ff5050';
    return;
  }
  
  if (specialEventsData[validation.formatted]) {
    statusEl.textContent = `⚠️ Event already exists for ${formatSpecialDateDisplay(validation.formatted)}`;
    statusEl.style.color = '#ffaa00';
    return;
  }
  
  specialEventsData[validation.formatted] = { type, name };
  
  dateInput.value = '';
  nameInput.value = '';
  
  const typeLabel = type === 'birthday' ? 'Birthday' : 'Anniversary';
  statusEl.textContent = `✅ ${typeLabel} added for ${name} on ${formatSpecialDateDisplay(validation.formatted)}`;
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
  if (confirm(`Delete ${typeLabel} for "${event.name}" on ${formatSpecialDateDisplay(date)}?`)) {
    delete specialEventsData[date];
    renderSpecialEventList();
    updateCSVFromEvents();
  }
}

// Edit special event
function editSpecialEvent(date) {
  const event = specialEventsData[date];
  const newName = prompt(`Edit name for ${formatSpecialDateDisplay(date)}:`, event.name);
  if (newName && newName.trim()) {
    specialEventsData[date].name = newName.trim();
    renderSpecialEventList();
    updateCSVFromEvents();
  }
}

// Group dates by year and month for regular events
function groupDatesByYearAndMonth() {
  const grouped = {};
  const currentYear = new Date().getFullYear();
  
  Object.keys(regularEventsData).forEach(dateStr => {
    // Parse date to extract year and month
    const parts = dateStr.split('-');
    let year = currentYear; // Default to current year if no year specified
    let month = 0; // Default to January
    
    // Check if date includes year (YYYY-MM-DD or DD-MM-YYYY)
    if (parts.length === 3) {
      // YYYY-MM-DD or DD-MM-YYYY format
      if (parts[0].length === 4) {
        // YYYY-MM-DD format
        year = parseInt(parts[0]);
        month = parseInt(parts[1]) - 1; // Convert to 0-based index
      } else {
        // DD-MM-YYYY format
        year = parseInt(parts[2]);
        month = parseInt(parts[1]) - 1; // Convert to 0-based index
      }
    } else if (parts.length === 2) {
      // DD-MM format (no year specified)
      month = parseInt(parts[1]) - 1; // Convert to 0-based index
    }
    
    if (isNaN(year) || isNaN(month)) return;
    
    if (!grouped[year]) {
      grouped[year] = {};
    }
    
    if (!grouped[year][month]) {
      grouped[year][month] = [];
    }
    
    // Store with full date string
    grouped[year][month].push({
      date: dateStr,
      events: Array.isArray(regularEventsData[dateStr]) ? regularEventsData[dateStr] : [regularEventsData[dateStr]]
    });
  });
  
  return grouped;
}

// Month names for display
const monthNames = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'
];

// Render regular event list with year tabs and monthly grouping
function renderRegularEventList() {
  const listEl = document.getElementById('regular_event_list');
  const groupedEvents = groupDatesByYearAndMonth();
  
  if (Object.keys(groupedEvents).length === 0) {
    listEl.innerHTML = '<p style="color: var(--text); padding: 1rem; text-align: center;">No regular events added yet.</p>';
    return;
  }
  
  // Sort years (newest first)
  const sortedYears = Object.keys(groupedEvents).sort((a, b) => parseInt(b) - parseInt(a));
  
  let html = '<div style="display: flex; flex-direction: column; gap: 1rem;">';
  
  // Year tabs navigation
  html += `
    <div style="background: rgba(0,0,0,0.1); border-radius: 8px; padding: 1rem;">
      <h3 style="margin: 0 0 1rem 0; color: #64c8ff;">📅 Year Navigation</h3>
      <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
  `;
  
  sortedYears.forEach(year => {
    const yearEvents = groupedEvents[year];
    // Count total events for this year
    let yearEventsCount = 0;
    Object.keys(yearEvents).forEach(monthIndex => {
      yearEvents[monthIndex].forEach(({ events }) => {
        yearEventsCount += Array.isArray(events) ? events.length : 1;
      });
    });
    html += `
      <button type="button" onclick="toggleYearTab('${year}')" style="padding: 0.5rem 1rem; background: rgba(100,150,255,0.2); border: 1px solid rgba(100,150,255,0.5); border-radius: 6px; color: #64c8ff; cursor: pointer; font-weight: 600;">
        ${year} <span style="font-size: 0.8em; color: #999;">(${yearEventsCount} events)</span>
      </button>
    `;
  });
  
  html += `
      </div>
    </div>
  `;
  
  // Year content sections
  sortedYears.forEach(year => {
    const yearEvents = groupedEvents[year];
    if (Object.keys(yearEvents).length === 0) return;
    
    // Year section
    html += `
      <div id="year-${year}-section" style="background: rgba(0,0,0,0.1); border-radius: 8px; padding: 1rem; margin-bottom: 0.5rem;">
        <h3 style="margin: 0 0 1rem 0; color: #64c8ff; display: flex; justify-content: space-between; align-items: center;">
          <span>📅 ${year}</span>
          <button type="button" onclick="toggleYearTab('${year}')" style="padding: 0.25rem 0.5rem; background: rgba(255,100,100,0.2); border: 1px solid rgba(255,100,100,0.5); border-radius: 4px; color: #ff6464; cursor: pointer;">
            🗙 Hide
          </button>
        </h3>
        <div id="year-${year}-content" style="display: block;">
    `;
    
    // Sort months (January to December)
    const sortedMonths = Object.keys(yearEvents).sort((a, b) => parseInt(a) - parseInt(b));
    
    sortedMonths.forEach(monthIndex => {
      const monthEvents = yearEvents[monthIndex];
      if (monthEvents.length === 0) return;
      
      const monthName = monthNames[parseInt(monthIndex)];
      
      // Month header
      html += `
        <div style="background: rgba(255,255,255,0.05); border-radius: 6px; padding: 0.75rem; margin-bottom: 0.5rem;">
          <h4 style="margin: 0 0 0.5rem 0; color: #4da6ff; font-size: 1.1rem;">${monthName} ${year}</h4>
          <div style="display: flex; flex-direction: column; gap: 0.5rem;">
      `;
      
      // Events for this month
      monthEvents.forEach(({ date, events }) => {
        events.forEach((name, index) => {
          html += `
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem; background: rgba(100,200,255,0.1); border-radius: 4px; border-left: 3px solid #64c8ff;">
              <div>
                <strong style="color: #64c8ff;">${date}</strong>
                <span style="color: var(--text); margin-left: 1rem;">${name}</span>
              </div>
              <div style="display: flex; gap: 0.5rem;">
                <button type="button" onclick="editRegularEvent('${date}', ${index})" style="padding: 0.25rem 0.5rem; font-size: 0.8rem; background: rgba(100,150,255,0.2); border: 1px solid rgba(100,150,255,0.5);">✏️</button>
                <button type="button" onclick="deleteRegularEvent('${date}', ${index})" style="padding: 0.25rem 0.5rem; font-size: 0.8rem; background: rgba(255,100,100,0.2); border: 1px solid rgba(255,100,100,0.5);">🗑️</button>
              </div>
            </div>
          `;
        });
      });
      
      html += `
          </div>
        </div>
      `;
    });
    
    html += `
        </div>
      </div>
    `;
  });
  
  html += '</div>';
  listEl.innerHTML = html;
  
  // Set first year as active by default
  if (sortedYears.length > 0) {
    toggleYearTab(sortedYears[0]);
  }
}

// Toggle year tab visibility
function toggleYearTab(year) {
  // Hide all year sections
  const allSections = document.querySelectorAll('[id^="year-"][id$="-section"]');
  allSections.forEach(section => {
    section.style.display = 'none';
  });
  
  // Show selected year section
  const selectedSection = document.getElementById(`year-${year}-section`);
  if (selectedSection) {
    selectedSection.style.display = 'block';
  }
}

// Render special event list
function renderSpecialEventList() {
  const listEl = document.getElementById('special_event_list');
  const sortedDates = Object.keys(specialEventsData).sort(sortSpecialDates);
  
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
          <strong style="color: ${color};">${formatSpecialDateDisplay(date)}</strong>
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

// Sort recurring MM-DD special-event keys
function sortSpecialDates(a, b) {
  const parseDate = (d) => {
    const parts = d.split('-');
    if (parts.length === 2) {
      return new Date(2000, parseInt(parts[0]) - 1, parseInt(parts[1]));
    }
    return new Date(2000, 0, 1);
  };
  return parseDate(a) - parseDate(b);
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

// Update CSV from events with year information
function updateCSVFromEvents() {
  const lines = [];
  
  // Add regular events (handle both arrays and single values)
  Object.keys(regularEventsData).sort().forEach(date => {
    const events = Array.isArray(regularEventsData[date]) ? regularEventsData[date] : [regularEventsData[date]];
    events.forEach(name => {
      // Parse year from date if available, otherwise use current year
      const currentYear = new Date().getFullYear();
      const parts = date.split('-');
      let year = currentYear;
      
      if (parts.length === 3) {
        // Date includes year (YYYY-MM-DD or DD-MM-YYYY)
        year = parts[0].length === 4 ? parseInt(parts[0]) : parseInt(parts[2]);
      }
      
      // Include year in CSV for better organization
      lines.push(`${date},${year},${name}`);
    });
  });
  
  // Add special events with type prefix (no year filtering for birthdays/anniversaries)
  Object.keys(specialEventsData).sort().forEach(date => {
    const event = specialEventsData[date];
    const prefix = event.type.toUpperCase();
    lines.push(`${formatSpecialDateDisplay(date)},*,${prefix}:${event.name}`);
  });
  
  document.getElementById('festivals_csv').value = lines.join('\n');
}

// Load events from CSV with year information support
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
    const year = parts[1].trim();
    const value = parts.slice(2).join(',').trim();
    
    // Check if it's a special event (year field is '*')
    if (year === '*') {
      const specialValidation = toSpecialDateKey(date);
      if (!specialValidation.valid) return;
      const specialKey = specialValidation.formatted;
      if (value.startsWith('BIRTHDAY:')) {
        const name = value.substring(9).trim();
        specialEventsData[specialKey] = { type: 'birthday', name };
      } else if (value.startsWith('ANNIVERSARY:')) {
        const name = value.substring(12).trim();
        specialEventsData[specialKey] = { type: 'anniversary', name };
      }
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

// Import from CSV with year information support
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
    if (parts.length < 3) {
      errors.push(`Line ${index + 1}: Missing required fields (expected: date,year,event)`);
      return;
    }
    
    const dateStr = parts[0].trim();
    const year = parts[1].trim();
    const value = parts.slice(2).join(',').trim();
    
    const validation = validateEventDate(dateStr);
    if (!validation.valid) {
      errors.push(`Line ${index + 1}: ${validation.error} (${dateStr})`);
      return;
    }
    
    // Check if it's a special event (year field is '*')
    if (year === '*') {
      const specialValidation = toSpecialDateKey(dateStr);
      if (!specialValidation.valid) {
        errors.push(`Line ${index + 1}: ${specialValidation.error} (${dateStr})`);
        return;
      }
      const specialKey = specialValidation.formatted;
      if (value.startsWith('BIRTHDAY:')) {
        const name = value.substring(9).trim();
        if (!name) {
          errors.push(`Line ${index + 1}: Birthday name is empty`);
          return;
        }
        specialEventsData[specialKey] = { type: 'birthday', name };
        imported++;
      } else if (value.startsWith('ANNIVERSARY:')) {
        const name = value.substring(12).trim();
        if (!name) {
          errors.push(`Line ${index + 1}: Anniversary name is empty`);
          return;
        }
        specialEventsData[specialKey] = { type: 'anniversary', name };
        imported++;
      } else {
        errors.push(`Line ${index + 1}: Invalid special event format`);
        return;
      }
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

// Indian Calendar Import Functions
async function fetchIndianCalendar() {
  const yearSelect = document.getElementById('indian_calendar_year');
  const statusText = document.getElementById('indian_calendar_status_text');
  const statusContainer = document.getElementById('indian_calendar_status');
  const progressBar = document.getElementById('indian_calendar_progress');
  const progressFill = document.getElementById('indian_calendar_progress_bar');
  
  const year = yearSelect.value;
  
  // Show loading state
  statusContainer.style.display = 'block';
  statusText.innerHTML = `🔄 Fetching Indian calendar events for ${year || 'current year'}...`;
  statusText.style.color = '#fff';
  progressBar.style.display = 'block';
  progressFill.style.width = '0%';
  
  try {
    // Simulate progress
    let progress = 0;
    const progressInterval = setInterval(() => {
      progress += 10;
      if (progress >= 100) progress = 100;
      progressFill.style.width = `${progress}%`;
    }, 200);
    
    const response = await fetch('/api/events/fetch-indian-calendar', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ year: year || null })
    });
    
    clearInterval(progressInterval);
    progressFill.style.width = '100%';
    
    const data = await response.json();
    
    if (response.ok) {
      statusText.innerHTML = `
        ✅ Successfully imported ${data.events_count} new events for ${data.year}<br>
        📁 CSV saved as: ${data.csv_file}<br>
        🚫 Skipped ${data.duplicates_skipped} duplicate events
      `;
      statusText.style.color = '#00ff64';
      
      // Refresh the events display
      setTimeout(() => {
        loadEventsFromCSV(document.getElementById('festivals_csv').value);
        statusContainer.style.display = 'none';
        
        // Force UI refresh by re-rendering the event lists
        renderRegularEventList();
        renderSpecialEventList();
      }, 2000);
    } else {
      throw new Error(data.error || 'Failed to fetch calendar');
    }
  } catch (error) {
    console.error('Error fetching Indian calendar:', error);
    statusText.innerHTML = `❌ Error: ${error.message || 'Failed to fetch calendar events'}`;
    statusText.style.color = '#ff5050';
    progressBar.style.display = 'none';
  }
}

async function clearIndianEvents() {
  if (!confirm('This will remove all events imported from Indian Calendar. Continue?')) {
    return;
  }
  
  const statusText = document.getElementById('indian_calendar_status_text');
  const statusContainer = document.getElementById('indian_calendar_status');
  
  try {
    // Get current CSV content
    const csvText = document.getElementById('festivals_csv').value;
    if (!csvText.trim()) {
      statusText.textContent = 'No events to clear';
      statusText.style.color = '#999';
      statusContainer.style.display = 'block';
      setTimeout(() => { statusContainer.style.display = 'none'; }, 2000);
      return;
    }
    
    // Parse CSV and filter out Indian calendar events (events without type prefix)
    const lines = csvText.split('\n');
    const filteredLines = [];
    let removedCount = 0;
    
    lines.forEach(line => {
      const trimmedLine = line.trim();
      if (!trimmedLine) return;
      
      const parts = trimmedLine.split(',');
      if (parts.length < 3) return;
      
      const year = parts[1].trim();
      const value = parts.slice(2).join(',').trim();
      
      // Keep special events (year field is '*') and remove regular events
      if (year === '*') {
        filteredLines.push(trimmedLine);
      } else {
        removedCount++;
      }
    });
    
    // Update CSV field
    document.getElementById('festivals_csv').value = filteredLines.join('\n');
    
    // Update events display
    loadEventsFromCSV(filteredLines.join('\n'));
    
    statusText.textContent = `✅ Removed ${removedCount} Indian calendar events`;
    statusText.style.color = '#00ff64';
    statusContainer.style.display = 'block';
    
    setTimeout(() => { statusContainer.style.display = 'none'; }, 3000);
    
  } catch (error) {
    console.error('Error clearing Indian events:', error);
    statusText.textContent = `❌ Error: ${error.message}`;
    statusText.style.color = '#ff5050';
    statusContainer.style.display = 'block';
  }
}

// Attach event listeners
document.addEventListener('DOMContentLoaded', function() {
  const fetchBtn = document.getElementById('fetch_indian_calendar_btn');
  const clearBtn = document.getElementById('clear_indian_events_btn');
  
  if (fetchBtn) {
    fetchBtn.addEventListener('click', fetchIndianCalendar);
  }
  
  if (clearBtn) {
    clearBtn.addEventListener('click', clearIndianEvents);
  }
});

// Make functions globally accessible
window.fetchIndianCalendar = fetchIndianCalendar;
window.clearIndianEvents = clearIndianEvents;
