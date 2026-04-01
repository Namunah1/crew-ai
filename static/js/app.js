/* RoamWise AI — Frontend Logic (Fixed) */

let sessionId = 'session_' + Math.random().toString(36).slice(2, 10);

// ── Tab switching ──
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById('tab-' + tab.dataset.tab).classList.add('active');
  });
});

// ── On load ──
window.addEventListener('DOMContentLoaded', () => {
  loadProviders();
  loadDestinations();
  checkHealth();
  // Enter key in chat input
  const chatInput = document.getElementById('chat-input');
  if (chatInput) {
    chatInput.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChat(); }
    });
  }
  // Show welcome message
  addMessage("👋 Hi! I'm RoamWise, your AI travel planner.\n\nTry: \"Plan a 5-day trip to Goa from Mumbai\" or just tell me where you want to go!", 'ai');
});

// ── Health / provider badge ──
async function checkHealth() {
  try {
    const res = await fetch('/api/health');
    const data = await res.json();
    const badge = document.getElementById('provider-badge');
    if (badge) {
      if (data.primary_provider) {
        const info = data.providers?.[data.primary_provider] || {};
        badge.textContent = `✅ ${info.emoji || ''} ${data.primary_provider} active`;
        badge.classList.add('ok');
      } else {
        badge.textContent = '⚠️ No provider — add API key to .env';
        badge.classList.remove('ok');
      }
    }
  } catch {}
}

// ── Load providers tab ──
async function loadProviders() {
  try {
    const res = await fetch('/api/providers');
    const data = await res.json();
    const list = document.getElementById('providers-list');
    if (!list) return;
    list.innerHTML = '';
    for (const [id, info] of Object.entries(data.providers)) {
      const item = document.createElement('div');
      item.className = 'provider-item';
      item.innerHTML = `
        <span class="provider-name">${info.emoji} ${info.name}</span>
        <span class="status-dot ${info.configured ? 'active' : ''}" title="${info.configured ? '✅ Configured' : '❌ Not configured — add API key to .env'}"></span>
      `;
      list.appendChild(item);
    }
  } catch {
    const list = document.getElementById('providers-list');
    if (list) list.textContent = 'Could not load provider info.';
  }
}

// ── Load popular destinations ──
async function loadDestinations() {
  try {
    const res = await fetch('/api/destinations/popular');
    const data = await res.json();
    const grid = document.getElementById('destinations-grid');
    if (!grid) return;
    grid.innerHTML = '';
    for (const dest of data.destinations) {
      const card = document.createElement('div');
      card.className = 'dest-card';
      card.innerHTML = `
        <div class="emoji">${dest.emoji}</div>
        <div class="name">${dest.name}</div>
        <div class="type">${dest.type}</div>
        <div class="highlight">${dest.highlight}</div>
      `;
      card.addEventListener('click', () => {
        const destInput = document.getElementById('destination');
        if (destInput) destInput.value = dest.name.split(',')[0];
        document.querySelector('[data-tab="planner"]')?.click();
      });
      grid.appendChild(card);
    }
  } catch {}
}

// ── Quick plan form ──
async function submitPlan() {
  const destination = document.getElementById('destination')?.value.trim();
  if (!destination) { alert('Please enter a destination!'); return; }

  const btn = document.querySelector('.btn-primary');
  if (btn) { btn.disabled = true; btn.textContent = '⏳ Planning...'; }

  const resultBox = document.getElementById('plan-result');
  if (resultBox) { resultBox.classList.remove('hidden'); resultBox.textContent = 'Getting AI recommendations...'; }

  try {
    const payload = {
      destination,
      origin: document.getElementById('origin')?.value.trim() || '',
      dates: document.getElementById('dates')?.value.trim() || '',
      budget: document.getElementById('budget')?.value || 'mid-range',
      travelers: parseInt(document.getElementById('travelers')?.value) || 2,
      preferences: (document.getElementById('preferences')?.value || '').split(',').map(s => s.trim()).filter(Boolean)
    };

    const res = await fetch('/api/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.success && resultBox) {
      resultBox.innerHTML = formatMessage(data.plan) +
        '<div style="margin-top:12px;padding:10px;background:#e0e7ff;border-radius:8px;font-size:0.88rem">💡 <strong>Tip:</strong> Switch to <strong>AI Chat</strong> tab for full interactive planning with follow-up questions!</div>';
    } else if (resultBox) {
      resultBox.textContent = '❌ ' + (data.error || 'Something went wrong.');
    }
  } catch (e) {
    if (resultBox) resultBox.textContent = '❌ Network error: ' + e.message;
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '🚀 Get Quick Plan'; }
  }
}

// ── Chat ──
let isWaiting = false;

async function sendChat() {
  if (isWaiting) return;
  const input = document.getElementById('chat-input');
  if (!input) return;
  const msg = input.value.trim();
  if (!msg) return;

  addMessage(msg, 'user');
  input.value = '';
  isWaiting = true;

  const loadingId = addMessage('✈️ Thinking…', 'loading');

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, message: msg })
    });
    const data = await res.json();
    removeMessage(loadingId);

    if (data.success) {
      addMessage(data.response, 'ai');
      // Update step indicator if present
      updateStepIndicator(data.current_step, data.trip_info);
    } else {
      addMessage('❌ ' + (data.error || 'Something went wrong. Check your API keys in .env'), 'ai');
    }
  } catch (e) {
    removeMessage(loadingId);
    addMessage('❌ Network error: ' + e.message, 'ai');
  } finally {
    isWaiting = false;
    input.focus();
  }
}

function resetChat() {
  // Generate new session to start fresh
  sessionId = 'session_' + Math.random().toString(36).slice(2, 10);
  const container = document.getElementById('chat-messages');
  if (container) container.innerHTML = '';
  addMessage("🔄 New session started! Where would you like to travel?", 'ai');
  updateStepIndicator('', null);
}

function updateStepIndicator(step, tripInfo) {
  const indicator = document.getElementById('step-indicator');
  if (!indicator) return;
  const stepLabels = {
    'entity_identifier': '🔍 Gathering trip details...',
    'transport': '✈️ Transport sorted!',
    'transport_waiting': '✈️ Choosing transport...',
    'accommodation': '🏨 Accommodation sorted!',
    'accommodation_waiting': '🏨 Choosing accommodation...',
    'itinerary': '📋 Itinerary complete!',
    'itinerary_waiting': '📋 Building itinerary...',
    '': ''
  };
  const label = stepLabels[step] || (step ? `Stage: ${step}` : '');
  indicator.textContent = label;
  indicator.style.display = label ? 'block' : 'none';
}

let msgCounter = 0;
function addMessage(text, role) {
  const id = 'msg-' + (++msgCounter);
  const container = document.getElementById('chat-messages');
  if (!container) return id;
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  div.id = id;
  div.innerHTML = `<div class="bubble">${role === 'loading' ? text : formatMessage(text)}</div>`;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return id;
}

function removeMessage(id) {
  document.getElementById(id)?.remove();
}

function formatMessage(text) {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    // Bold **text**
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    // Code `text`
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    // Newlines to <br>
    .replace(/\n/g, '<br>');
}
