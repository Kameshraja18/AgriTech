document.addEventListener('DOMContentLoaded', () => {
  const chatWindow = document.getElementById('chat-window');
  const chatForm = document.getElementById('chat-form');
  const chatInput = document.getElementById('chat-input');
  const sendBtn = document.getElementById('send-button');
  const voiceBtn = document.getElementById('voice-button');
  const statusPill = document.getElementById('ai-status');
  const clearBtn = document.getElementById('clear-chat');

  const settingsBtn = document.getElementById('chat-settings');
  const settingsDialog = document.getElementById('settings-dialog');
  const settingsForm = document.getElementById('settings-form');
  const locationInput = document.getElementById('location-input');
  const seasonInput = document.getElementById('season-input');
  const contextChip = document.getElementById('context-chip');

  // Optional additional settings fields (may not exist in older HTML)
  const languageInput = document.getElementById('language-input');
  const styleInput = document.getElementById('style-input');
  const persistInput = document.getElementById('persist-input');

  const refreshSuggestionsBtn = document.getElementById('refresh-suggestions');
  const toggleSuggestionsBtn = document.getElementById('toggle-suggestions');
  const shortcutBtn = document.getElementById('shortcut-help');
  const shortcutPopover = document.getElementById('shortcut-popover');
  const charCount = document.getElementById('char-count');
  const toast = document.getElementById('toast');

  const clearConfirm = document.getElementById('clear-confirm');

  const PROXY_URL = '/api/chat';
  const SETTINGS_KEY = 'farmSageChatSettings:v1';
  const SUGGESTIONS_HIDDEN_KEY = 'farmSageChatSuggestionsHidden:v1';
  const HISTORY_KEY = 'farmSageChatHistory:v1';
  const MAX_LEN = 1000;

  let settings = { location: '', season: '', language: '', style: 'balanced', persist: true };
  let suggestionsHidden = false;
  let lastStatus = { provider: null, latencyMs: null };
  let lastDividerDate = null;
  let lastUserPrompt = '';

  // --- Status pill helpers ---
  function setStatus(text, state, title) {
    if (!statusPill) return;
    statusPill.textContent = text;
    statusPill.classList.remove('is-online', 'is-busy', 'is-offline');
    if (state) statusPill.classList.add(state);
    if (title) statusPill.title = title;
  }

  async function refreshStatus() {
    if (!statusPill) return;
    const started = performance.now();
    try {
      setStatus('Checking…', 'is-busy');
      const res = await fetch('/api/tools/health', { cache: 'no-store' });
      lastStatus.latencyMs = Math.max(0, Math.round(performance.now() - started));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      lastStatus.provider = data?.effective_llm || null;

      if (data && data.ai_client) {
        const latency = lastStatus.latencyMs != null ? ` • ${lastStatus.latencyMs}ms` : '';
        setStatus(`AI Online${latency}`, 'is-online', `Provider: ${lastStatus.provider || 'configured'}`);
      } else {
        setStatus('AI Offline', 'is-offline', 'Configure GEMINI_API_KEY or OPENROUTER_API_KEY');
      }
    } catch (e) {
      lastStatus.latencyMs = null;
      setStatus('Offline', 'is-offline', 'Unable to reach server');
    }
  }

  // --- Toast ---
  let toastTimer = null;
  function showToast(message, type = 'info', ms = 2400) {
    if (!toast) return;
    toast.classList.remove('is-visible');
    toast.dataset.type = type;
    toast.textContent = message;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.add('is-visible');
    }, 10);
    toastTimer = setTimeout(() => {
      toast.classList.remove('is-visible');
    }, ms);
  }

  // --- Settings persistence ---
  function loadSettings() {
    try {
      const raw = localStorage.getItem(SETTINGS_KEY);
      if (!raw) return;
      const obj = JSON.parse(raw);
      settings = {
        location: (obj?.location || '').toString().trim(),
        season: (obj?.season || '').toString().trim(),
        language: (obj?.language || '').toString().trim(),
        style: (obj?.style || 'balanced').toString().trim() || 'balanced',
        persist: obj?.persist !== false
      };
    } catch {
      // ignore
    }
  }

  function saveSettings(next) {
    settings = {
      location: (next?.location || '').toString().trim(),
      season: (next?.season || '').toString().trim(),
      language: (next?.language || '').toString().trim(),
      style: (next?.style || 'balanced').toString().trim() || 'balanced',
      persist: next?.persist !== false
    };
    try {
      localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
    } catch {
      // ignore
    }
  }

  function inferSeason() {
    const m = new Date().getMonth() + 1;
    // Approx for India
    if (m >= 6 && m <= 9) return 'monsoon';
    if (m >= 10 && m <= 12) return 'rabi';
    if (m >= 1 && m <= 3) return 'winter';
    if (m >= 4 && m <= 5) return 'summer';
    return '';
  }

  function getEffectiveSeason() {
    return settings.season || inferSeason();
  }

  function seasonLabel(season) {
    if (!season) return '';
    return season.charAt(0).toUpperCase() + season.slice(1);
  }

  function updateContextUI() {
    const season = getEffectiveSeason();
    if (contextChip) {
      if (settings.location) {
        contextChip.textContent = season ? `${settings.location} • ${seasonLabel(season)}` : settings.location;
      } else {
        contextChip.textContent = 'Set your location';
      }
    }

    if (chatInput) {
      if (settings.location) {
        const s = season ? seasonLabel(season).toLowerCase() : 'this season';
        chatInput.placeholder = `e.g., What crops should I plant in ${s} in ${settings.location}?`;
      } else {
        chatInput.placeholder = 'e.g., What crops should I plant in winter in Tamil Nadu?';
      }
    }
  }

  // --- Suggestions ---
  function loadSuggestionsHidden() {
    try {
      suggestionsHidden = localStorage.getItem(SUGGESTIONS_HIDDEN_KEY) === '1';
    } catch {
      suggestionsHidden = false;
    }
  }

  function saveSuggestionsHidden() {
    try {
      localStorage.setItem(SUGGESTIONS_HIDDEN_KEY, suggestionsHidden ? '1' : '0');
    } catch {
      // ignore
    }
  }

  function generateSuggestions() {
    const loc = settings.location || 'my area';
    const season = getEffectiveSeason();
    const s = season ? seasonLabel(season).toLowerCase() : 'this season';
    return [
      `What crops should I plant in ${s} in ${loc}?`,
      `Fertilizer plan for paddy in ${loc}`,
      `Organic pest control for vegetables`,
      `Irrigation schedule tips for ${s}`
    ];
  }

  function renderSuggestions() {
    const wrap = chatWindow?.querySelector('.welcome-message .suggestions');
    if (!wrap) return;
    wrap.style.display = suggestionsHidden ? 'none' : '';

    if (toggleSuggestionsBtn) {
      toggleSuggestionsBtn.setAttribute('aria-label', suggestionsHidden ? 'Show suggestions' : 'Hide suggestions');
      toggleSuggestionsBtn.title = suggestionsHidden ? 'Show suggestions' : 'Hide suggestions';
      toggleSuggestionsBtn.innerHTML = suggestionsHidden
        ? '<i class="fas fa-eye"></i><span class="btn-label">Show</span>'
        : '<i class="fas fa-eye-slash"></i><span class="btn-label">Hide</span>';
    }

    if (suggestionsHidden) return;
    const items = generateSuggestions();
    wrap.innerHTML = '';
    for (const text of items) {
      const el = document.createElement('div');
      el.className = 'suggestion';
      el.textContent = text;
      wrap.appendChild(el);
    }
  }

  // --- HTML escaping + simple markdown-ish formatting ---
  function escapeHtml(text) {
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#x27;');
  }

  function linkify(txt) {
    return txt.replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
  }

  function format(txt) {
    // txt is already escaped; keep transforms conservative
    return linkify(
      txt
        .replace(/\n/g, '<br>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code>$1</code>')
    );
  }

  async function copyToClipboard(text) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        showToast('Copied to clipboard', 'success');
        return;
      }
    } catch {
      // fallback below
    }
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      showToast('Copied to clipboard', 'success');
    } catch {
      showToast('Copy failed', 'error');
    }
  }

  function ensureDayDivider() {
    if (!chatWindow) return;
    const now = new Date();
    const key = now.toISOString().slice(0, 10);
    if (lastDividerDate === key) return;
    lastDividerDate = key;

    const divider = document.createElement('div');
    divider.className = 'day-divider';
    divider.textContent = 'Today';
    chatWindow.appendChild(divider);
  }

  function storeHistoryEvent(evt) {
    if (!settings.persist) return;
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(arr)) return;
      arr.push(evt);
      // cap to avoid unbounded growth
      const capped = arr.slice(-200);
      localStorage.setItem(HISTORY_KEY, JSON.stringify(capped));
    } catch {
      // ignore
    }
  }

  function restoreHistory() {
    if (!settings.persist || !chatWindow) return;
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      if (!raw) return;
      const arr = JSON.parse(raw);
      if (!Array.isArray(arr) || arr.length === 0) return;

      // Only restore if chat is empty besides welcome
      const hasMessages = chatWindow.querySelector('.message');
      if (hasMessages) return;

      for (const evt of arr) {
        if (!evt || !evt.role || !evt.text) continue;
        displayMessage(evt.text, evt.role, { prompt: evt.prompt || '' });
      }
      showToast('Restored previous chat', 'info', 1600);
    } catch {
      // ignore
    }
  }

  function displayMessage(messageContent, sender, meta = {}) {
    if (!chatWindow) return null;
    ensureDayDivider();
    const messageElement = document.createElement('div');
    messageElement.className = `message ${sender}`;
    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const name = sender === 'user' ? 'You' : 'Farm Sage';

    // Header
    const headerDiv = document.createElement('div');
    headerDiv.className = 'message-header';
    const icon = document.createElement('i');
    icon.className = `fas fa-${sender === 'user' ? 'user' : 'robot'}`;
    headerDiv.appendChild(icon);
    headerDiv.appendChild(document.createTextNode(` ${name}`));

    // Text
    const textDiv = document.createElement('div');
    textDiv.className = 'message-text';
    textDiv.innerHTML = format(escapeHtml(messageContent));

    // Timestamp
    const timeDiv = document.createElement('div');
    timeDiv.className = 'timestamp';
    timeDiv.textContent = time;

    messageElement.appendChild(headerDiv);
    messageElement.appendChild(textDiv);
    messageElement.appendChild(timeDiv);

    if (sender === 'bot') {
      const prompt = meta?.prompt ? meta.prompt.toString() : '';
      if (prompt) messageElement.dataset.prompt = prompt;

      const actions = document.createElement('div');
      actions.className = 'message-actions';

      const copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'btn-icon';
      copyBtn.title = 'Copy';
      copyBtn.setAttribute('aria-label', 'Copy response');
      copyBtn.innerHTML = '<i class="fas fa-copy"></i>';
      copyBtn.addEventListener('click', () => copyToClipboard(messageContent));

      const regenBtn = document.createElement('button');
      regenBtn.type = 'button';
      regenBtn.className = 'btn-icon';
      regenBtn.title = 'Regenerate';
      regenBtn.setAttribute('aria-label', 'Regenerate response');
      regenBtn.innerHTML = '<i class="fas fa-rotate"></i>';
      regenBtn.addEventListener('click', async () => {
        const p = messageElement.dataset.prompt;
        if (!p) {
          showToast('Nothing to regenerate', 'info');
          return;
        }
        regenBtn.disabled = true;
        copyBtn.disabled = true;
        showToast('Regenerating…', 'info', 1200);
        setStatus('Thinking…', 'is-busy');
        const started = performance.now();
        const reply = await sendViaProxy(p);
        const took = Math.round(performance.now() - started);
        if (!reply) {
          showToast('Regenerate failed. Try again.', 'error');
        } else {
          messageContent = reply;
          textDiv.innerHTML = format(escapeHtml(reply));
          timeDiv.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
          showToast(`Updated • ${took}ms`, 'success');
        }
        regenBtn.disabled = false;
        copyBtn.disabled = false;
        refreshStatus();
      });

      actions.appendChild(copyBtn);
      actions.appendChild(regenBtn);
      messageElement.appendChild(actions);
    }

    chatWindow.appendChild(messageElement);
    chatWindow.scrollTop = chatWindow.scrollHeight;

    storeHistoryEvent({
      role: sender,
      text: messageContent,
      ts: Date.now(),
      prompt: meta?.prompt || ''
    });
    return messageElement;
  }

  function showSkeleton(prompt) {
    if (!chatWindow) return null;
    ensureDayDivider();
    const el = document.createElement('div');
    el.className = 'message bot is-skeleton';
    el.dataset.prompt = prompt || '';
    el.innerHTML = `
      <div class="message-header"><i class="fas fa-robot"></i> Farm Sage</div>
      <div class="message-text">
        <div class="skeleton-line"></div>
        <div class="skeleton-line"></div>
        <div class="skeleton-line short"></div>
      </div>
      <div class="timestamp">…</div>
    `;
    chatWindow.appendChild(el);
    chatWindow.scrollTop = chatWindow.scrollHeight;
    return el;
  }

  function showErrorBubble(prompt) {
    const msg = "I couldn't reach the AI service. Check your connection or try again.";
    const el = displayMessage(msg, 'bot', { prompt });
    if (!el) return;
    el.classList.add('is-error');
    const actions = el.querySelector('.message-actions');
    if (!actions) return;

    const retryBtn = document.createElement('button');
    retryBtn.type = 'button';
    retryBtn.className = 'btn-icon';
    retryBtn.title = 'Retry';
    retryBtn.setAttribute('aria-label', 'Retry');
    retryBtn.innerHTML = '<i class="fas fa-rotate-right"></i>';
    retryBtn.addEventListener('click', async () => {
      retryBtn.disabled = true;
      showToast('Retrying…', 'info', 1200);
      const r = await sendViaProxy(prompt);
      if (!r) {
        showToast('Retry failed. Try again.', 'error');
      } else {
        const textDiv = el.querySelector('.message-text');
        const timeDiv = el.querySelector('.timestamp');
        if (textDiv) textDiv.innerHTML = format(escapeHtml(r));
        if (timeDiv) timeDiv.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        el.classList.remove('is-error');
        showToast('Recovered', 'success');
      }
      retryBtn.disabled = false;
      refreshStatus();
    });
    actions.appendChild(retryBtn);
  }

  function showTyping() {
    const typing = document.createElement('div');
    typing.className = 'typing-indicator';
    typing.innerHTML = `
      <div>Farm Sage is typing</div>
      <div class="dots" aria-hidden="true">
        <span class="dot"></span>
        <span class="dot"></span>
        <span class="dot"></span>
      </div>
    `;
    chatWindow.appendChild(typing);
    chatWindow.scrollTop = chatWindow.scrollHeight;
    return typing;
  }

  function toggleInput(disable) {
    if (sendBtn) sendBtn.disabled = disable;
    if (chatInput) chatInput.disabled = disable;
    if (!disable && chatInput) chatInput.focus();
  }

  function updateCharCount() {
    if (!charCount || !chatInput) return;
    const n = chatInput.value.length;
    charCount.textContent = `${n} / ${MAX_LEN}`;
    charCount.dataset.state = n > MAX_LEN ? 'over' : n > MAX_LEN * 0.9 ? 'near' : 'ok';
  }

  // Prefer server proxy when available
  async function sendViaProxy(input) {
    try {
      const controller = new AbortController();
      const t = setTimeout(() => controller.abort(), 45000);
      const payload = {
        message: input,
        context: {
          location: settings.location || '',
          season: getEffectiveSeason() || '',
          language: settings.language || '',
          style: settings.style || 'balanced'
        }
      };
      const res = await fetch(PROXY_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal
      });
      clearTimeout(t);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      return data.reply || null;
    } catch {
      return null;
    }
  }

  function clearConversationUI() {
    if (!chatWindow) return;
    // Preserve the welcome block; only remove messages/typing
    for (const el of Array.from(chatWindow.querySelectorAll('.message, .typing-indicator'))) {
      el.remove();
    }
    lastDividerDate = null;
    if (settings.persist) {
      try { localStorage.removeItem(HISTORY_KEY); } catch { /* ignore */ }
    }
    renderSuggestions();
    greet();
  }

  function greet() {
    const existing = chatWindow.querySelector('.message.bot');
    if (existing) return;
    const loc = settings.location;
    const season = getEffectiveSeason();
    const s = season ? seasonLabel(season) : '';
    const msg = loc
      ? `Hi! I'm Farm Sage. You're in ${loc}${s ? ` (${s})` : ''}. Tell me your crop (or what you want to grow), and I’ll suggest practical next steps.`
      : "Hi! I'm Farm Sage. Share your location and current season, and I’ll suggest practical next steps.";
    setTimeout(() => displayMessage(msg, 'bot'), 350);
  }

  // --- Events ---
  document.addEventListener('click', (e) => {
    const target = e.target;
    if (!(target instanceof Element)) return;

    // Suggestion click
    const sug = target.classList.contains('suggestion') ? target : target.closest('.suggestion');
    if (sug && chatForm && chatInput && !chatInput.disabled) {
      chatInput.value = sug.textContent || '';
      updateCharCount();
      autoGrow();
      chatForm.dispatchEvent(new Event('submit'));
      return;
    }

    // Close popover on outside click
    if (shortcutPopover && shortcutPopover.classList.contains('is-open')) {
      const inPopover = target.closest('#shortcut-popover') || target.closest('#shortcut-help');
      if (!inPopover) {
        shortcutPopover.classList.remove('is-open');
        shortcutPopover.setAttribute('aria-hidden', 'true');
      }
    }
  });

  if (shortcutBtn && shortcutPopover) {
    shortcutBtn.addEventListener('click', () => {
      const open = shortcutPopover.classList.toggle('is-open');
      shortcutPopover.setAttribute('aria-hidden', open ? 'false' : 'true');
      if (open) showToast('Tip: Esc closes this', 'info', 1400);
    });
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && shortcutPopover?.classList.contains('is-open')) {
      shortcutPopover.classList.remove('is-open');
      shortcutPopover.setAttribute('aria-hidden', 'true');
    }
  });

  if (refreshSuggestionsBtn) {
    refreshSuggestionsBtn.addEventListener('click', () => {
      renderSuggestions();
      showToast('Suggestions refreshed', 'success');
    });
  }

  if (toggleSuggestionsBtn) {
    toggleSuggestionsBtn.addEventListener('click', () => {
      suggestionsHidden = !suggestionsHidden;
      saveSuggestionsHidden();
      renderSuggestions();
      showToast(suggestionsHidden ? 'Suggestions hidden' : 'Suggestions shown', 'info');
    });
  }

  if (settingsBtn && settingsDialog) {
    settingsBtn.addEventListener('click', () => {
      if (locationInput) locationInput.value = settings.location;
      if (seasonInput) seasonInput.value = settings.season;
      if (languageInput) languageInput.value = settings.language;
      if (styleInput) styleInput.value = settings.style || 'balanced';
      if (persistInput) persistInput.checked = settings.persist !== false;
      settingsDialog.showModal();
    });
  }

  if (settingsDialog) {
    settingsDialog.addEventListener('close', () => {
      if (settingsDialog.returnValue !== 'save') return;
      const next = {
        location: (locationInput?.value || '').trim(),
        season: (seasonInput?.value || '').trim(),
        language: (languageInput?.value || '').trim(),
        style: (styleInput?.value || 'balanced').trim(),
        persist: persistInput ? !!persistInput.checked : true
      };
      saveSettings(next);
      updateContextUI();
      renderSuggestions();
      showToast('Settings saved', 'success');
    });
  }

  if (clearBtn && clearConfirm) {
    clearBtn.addEventListener('click', () => {
      clearConfirm.showModal();
    });
    clearConfirm.addEventListener('close', () => {
      if (clearConfirm.returnValue === 'confirm') {
        clearConversationUI();
        showToast('Chat cleared', 'success');
      }
    });
  } else if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      clearConversationUI();
    });
  }

  chatForm?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = (chatInput?.value || '').trim();
    if (!input) return;

    if (input.length > MAX_LEN) {
      showToast(`Message too long (max ${MAX_LEN})`, 'error');
      return;
    }

    lastUserPrompt = input;
    displayMessage(input, 'user');
    if (chatInput) chatInput.value = '';
    updateCharCount();
    autoGrow();

    const typing = showTyping();
    const skeleton = showSkeleton(input);
    toggleInput(true);

    try {
      setStatus('Thinking…', 'is-busy');
      const started = performance.now();
      let reply = await sendViaProxy(input);
      const took = Math.round(performance.now() - started);
      if (!reply) {
        showToast('AI unavailable. Tap retry.', 'error');
        skeleton?.remove();
        typing?.remove();
        showErrorBubble(input);
        return;
      }
      skeleton?.remove();
      displayMessage(reply, 'bot', { prompt: input });
      showToast(`Replied • ${took}ms`, 'success', 1600);
    } catch (error) {
      console.error('Chat error:', error);
      skeleton?.remove();
      typing?.remove();
      showErrorBubble(input);
      showToast('Send failed. Tap retry.', 'error');
    } finally {
      typing?.remove();
      toggleInput(false);
      refreshStatus();
    }
  });

  // Textarea auto-grow + enter-to-send
  function autoGrow() {
    if (!chatInput) return;
    chatInput.style.height = 'auto';
    chatInput.style.height = Math.min(chatInput.scrollHeight, 140) + 'px';
  }

  chatInput?.addEventListener('input', () => {
    autoGrow();
    updateCharCount();
  });

  chatInput?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      chatForm?.dispatchEvent(new Event('submit'));
    }
  });

  // --- Voice input (Web Speech API) ---
  let recognition = null;
  let recognizing = false;

  function getSpeechLang() {
    const lang = (window.i18n && window.i18n.getLang && window.i18n.getLang()) || 'en';
    if (lang === 'hi') return 'hi-IN';
    if (lang === 'kho') return 'hi-IN';
    return 'en-IN';
  }

  function ensureRecognition() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return null;
    if (!recognition) {
      recognition = new SR();
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;
      recognition.onerror = (evt) => {
        console.warn('Speech error:', evt.error);
        stopVoiceUI();
      };
      recognition.onend = () => {
        stopVoiceUI();
      };
      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        if (chatInput) {
          chatInput.value = (chatInput.value ? chatInput.value + ' ' : '') + transcript;
          updateCharCount();
          autoGrow();
        }
        chatForm?.dispatchEvent(new Event('submit'));
      };
    }
    recognition.lang = getSpeechLang();
    return recognition;
  }

  function startVoiceUI() {
    recognizing = true;
    voiceBtn?.classList.add('recording');
    if (voiceBtn) {
      voiceBtn.title = (window.i18n && window.i18n.t) ? window.i18n.t('chat.micStop') : 'Stop voice';
    }
  }

  function stopVoiceUI() {
    recognizing = false;
    voiceBtn?.classList.remove('recording');
    if (voiceBtn) {
      voiceBtn.title = (window.i18n && window.i18n.t) ? window.i18n.t('chat.micStart') : 'Start voice';
    }
  }

  if (voiceBtn) {
    const rec = ensureRecognition();
    if (!rec) {
      voiceBtn.style.display = 'none';
    } else {
      stopVoiceUI();
      voiceBtn.addEventListener('click', () => {
        const r = ensureRecognition();
        if (!r) return;
        try {
          if (!recognizing) {
            r.start();
            startVoiceUI();
          } else {
            r.stop();
            stopVoiceUI();
          }
        } catch (err) {
          console.warn('Speech start/stop error', err);
          stopVoiceUI();
        }
      });
    }
  }

  // --- Init ---
  loadSettings();
  loadSuggestionsHidden();
  updateContextUI();
  renderSuggestions();
  updateCharCount();
  autoGrow();
  refreshStatus();
  restoreHistory();
  greet();
  chatInput?.focus();
});