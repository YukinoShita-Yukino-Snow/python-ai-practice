(() => {
  'use strict';
  const config = { apiBase: '/api', requestTimeout: 55000, ...window.HANZI_CONFIG };
  const $ = (id) => document.getElementById(id);
  const ui = { messages: $('messages'), input: $('message-input'), send: $('send-button'),
    sessions: $('session-list'), name: $('session-name'), newGame: $('new-game'),
    status: $('composer-status'), error: $('error-banner'), dialog: $('delete-dialog') };
  const ACTIVE_KEY = 'hanzi-server:active';
  const PENDING_KEY = 'hanzi-server:pending';
  let sessions = [], active = null, busy = true, pending = null, deletingId = null, health = null;
  let toastTimer, panelTrigger = null;
  const uuid = () => window.crypto?.randomUUID?.() || 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const n = Math.floor(Math.random() * 16);
    return (c === 'x' ? n : (n & 3) | 8).toString(16);
  });
  function read(key, store = localStorage) { try { return store.getItem(key); } catch { return null; } }
  function save(key, value, store = localStorage) {
    try { if (value === null) store.removeItem(key); else store.setItem(key, value); } catch { /* 服务端仍会保存游戏。 */ }
  }
  function rememberPending(action) {
    pending = action;
    save(PENDING_KEY, action ? JSON.stringify(action) : null, sessionStorage);
  }
  function toast(text) {
    $('toast').textContent = text;
    $('toast').hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { $('toast').hidden = true; }, 4000);
  }
  async function api(path, options = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), config.requestTimeout);
    try {
      const response = await fetch(`${config.apiBase}${path}`, {
        ...options, headers: { 'Content-Type': 'application/json', ...options.headers },
        credentials: 'same-origin', signal: controller.signal,
      });
      const data = response.status === 204 ? null : await response.json().catch(() => null);
      if (!response.ok) {
        const error = new Error(typeof data?.detail === 'string' ? data.detail : `请求失败（HTTP ${response.status}），请稍后重试。`);
        error.status = response.status;
        throw error;
      }
      if (response.status !== 204 && !data) throw new Error('服务响应格式无效，请检查后端。');
      return data;
    } catch (error) {
      if (error.name === 'AbortError') throw new Error('等待回复超时，可点击重试；同一请求不会重复计分。');
      if (error instanceof TypeError) throw new Error('无法连接后端，请确认 Python 服务已启动。');
      throw error;
    } finally { clearTimeout(timer); }
  }
  function showError(error) {
    $('error-text').textContent = error.message;
    ui.error.hidden = false;
    $('retry-send').textContent = pending ? '重试' : '重新连接';
  }
  function clearError() { ui.error.hidden = true; }
  function setActive(session) {
    active = session;
    save(ACTIVE_KEY, session?.id || null);
    if (session) {
      sessions = [session, ...sessions.filter((item) => item.id !== session.id)];
      sessions.sort((a, b) => b.updated_at.localeCompare(a.updated_at));
    }
  }
  function renderSessions() {
    ui.sessions.replaceChildren();
    if (!sessions.length) {
      const empty = document.createElement('p');
      empty.className = 'history-empty';
      empty.textContent = busy ? '正在读取记录…' : '你的第一场挑战，等你开启';
      ui.sessions.append(empty);
    }
    sessions.forEach((session) => {
      const row = document.createElement('div');
      row.className = 'session-row';
      const open = document.createElement('button');
      open.className = 'session-button';
      open.setAttribute('aria-current', String(session.id === active?.id));
      open.title = session.name;
      const icon = document.createElement('span');
      icon.textContent = '🪄';
      icon.setAttribute('aria-hidden', 'true');
      const name = document.createElement('span');
      name.textContent = session.name;
      open.append(icon, name);
      open.disabled = busy;
      open.addEventListener('click', () => openSession(session.id));
      const remove = document.createElement('button');
      remove.className = 'delete-session';
      remove.textContent = '×';
      remove.disabled = busy;
      remove.setAttribute('aria-label', `删除会话 ${session.name}`);
      remove.addEventListener('click', () => {
        deletingId = session.id;
        ui.dialog.returnValue = 'cancel';
        ui.dialog.showModal();
      });
      row.append(open, remove);
      ui.sessions.append(row);
    });
  }
  function appendMessage(message) {
    const row = document.createElement('div');
    row.className = `message ${message.role}`;
    const avatar = document.createElement('span');
    avatar.className = 'avatar';
    avatar.textContent = message.role === 'user' ? '🤓' : '🪄';
    avatar.setAttribute('aria-hidden', 'true');
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    const label = document.createElement('span');
    label.className = 'sr-only';
    label.textContent = message.role === 'user' ? '我：' : '谜盒助手：';
    bubble.append(label, document.createTextNode(message.content));
    row.append(avatar, bubble);
    ui.messages.append(row);
  }
  function updateInput() {
    ui.input.disabled = busy || !active || Boolean(pending);
    ui.send.disabled = ui.input.disabled || !ui.input.value.trim();
    ui.newGame.disabled = busy;
    $('difficulty').disabled = busy;
    document.querySelectorAll('[data-message]').forEach((button) => {
      button.disabled = busy || !active || Boolean(pending) || (active.solved && button.dataset.message !== '下一题');
    });
    ui.input.style.height = 'auto';
    ui.input.style.height = `${Math.min(ui.input.scrollHeight, 140)}px`;
  }
  function render() {
    renderSessions();
    ui.name.textContent = active?.name || '未开始';
    $('mode-label').textContent = active ? (active.source === 'deepseek' ? 'DeepSeek 出题' : '经典题库') : (health?.ai_enabled ? 'DeepSeek 已配置' : '经典题库');
    ui.status.textContent = busy ? '谜盒正在准备中…' : active ? (active.solved ? '可继续追问解析，也可以出一道字谜考我' : '猜答案、聊思路，或提一道你自己的字谜') : '点击「新建游戏」，开启你的汉字挑战';
    $('game-stats').textContent = active ? `答对 ${active.stats.correct} / ${active.stats.asked} 题` : '';
    $('service-notice').textContent = active?.warning || '';
    $('service-notice').hidden = !active?.warning;
    ui.messages.replaceChildren();
    if (active) active.messages.forEach(appendMessage);
    else {
      const empty = document.createElement('div');
      empty.className = 'empty-state';
      const glyph = document.createElement('span');
      glyph.className = 'empty-glyph';
      glyph.textContent = '谜';
      const title = document.createElement('h3');
      title.textContent = '每个汉字，都藏着一个谜。';
      const detail = document.createElement('p');
      detail.textContent = '选一个难度，新建游戏，看看你能猜中几个。';
      const start = document.createElement('button');
      start.className = 'empty-start';
      start.textContent = '开启汉字挑战 →';
      start.disabled = busy;
      start.addEventListener('click', newGame);
      empty.append(glyph, title, detail, start);
      ui.messages.append(empty);
    }
    if (busy && pending) {
      if (pending.kind === 'chat' && active?.id === pending.session_id) appendMessage({ role: 'user', content: pending.message });
      const row = document.createElement('div');
      row.className = 'message assistant typing';
      row.setAttribute('aria-label', '谜盒助手正在思考');
      row.innerHTML = '<span class="avatar" aria-hidden="true">🪄</span><div class="message-bubble" aria-hidden="true"><i></i><i></i><i></i></div>';
      ui.messages.append(row);
    }
    updateInput();
    ui.messages.scrollTop = ui.messages.scrollHeight;
  }
  async function openSession(id) {
    if (busy) return;
    if (pending) return toast('请先重试未完成的请求，或关闭错误提示后再切换。');
    busy = true;
    clearError();
    render();
    try {
      const data = await api(`/sessions/${id}`);
      setActive(data.session);
      ui.input.value = '';
      closePanels();
    } catch (error) {
      if (error.status === 404) {
        sessions = sessions.filter((session) => session.id !== id);
        if (active?.id === id) setActive(null);
      }
      showError(error);
    } finally { busy = false; render(); }
  }
  async function perform(action) {
    if (busy) return;
    busy = true;
    rememberPending(action);
    clearError();
    render();
    try {
      const { kind, ...body } = action;
      const result = await api(kind === 'create' ? '/sessions' : '/chat', { method: 'POST', body: JSON.stringify(body) });
      rememberPending(null);
      setActive(result.session);
      ui.input.value = '';
      closePanels();
    } catch (error) {
      if (error.status === 404) {
        sessions = sessions.filter((s) => s.id !== action.session_id);
        if (active?.id === action.session_id) setActive(null);
        rememberPending(null);
      }
      showError(error);
    } finally {
      busy = false;
      render();
      if (!ui.input.disabled) ui.input.focus();
    }
  }
  function newGame() {
    if (busy) return;
    if (pending) return toast('请先重试未完成的请求，或关闭错误提示后再新建。');
    perform({ kind: 'create', request_id: uuid(), difficulty: $('difficulty').value });
  }
  function send(text) {
    if (busy || pending || !active || !text.trim()) return;
    perform({ kind: 'chat', session_id: active.id, request_id: uuid(), message: text.trim(), revision: active.revision });
  }
  ui.newGame.addEventListener('click', newGame);
  ui.input.addEventListener('input', updateInput);
  ui.input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
      event.preventDefault();
      $('message-form').requestSubmit();
    }
  });
  $('message-form').addEventListener('submit', (event) => { event.preventDefault(); send(ui.input.value); });
  document.querySelectorAll('[data-message]').forEach((button) => button.addEventListener('click', () => send(button.dataset.message)));
  $('retry-send').addEventListener('click', () => { if (pending) perform(pending); else initialize(); });
  $('dismiss-error').addEventListener('click', async () => {
    if (busy) return;
    const action = pending;
    rememberPending(null);
    clearError();
    // 请求可能已在服务端提交；先同步权威记录，再允许下一条消息。
    if (action?.kind === 'chat' && active) await openSession(active.id);
    else if (action?.kind === 'create') await initialize();
    if (action?.kind === 'chat') ui.input.value = action.message;
    updateInput();
    if (!ui.input.disabled) ui.input.focus();
  });
  ui.dialog.addEventListener('close', async () => {
    const id = deletingId;
    deletingId = null;
    if (ui.dialog.returnValue !== 'delete' || !id || busy) return;
    if (pending) return toast('请先处理未完成的请求。');
    busy = true;
    render();
    try {
      try { await api(`/sessions/${id}`, { method: 'DELETE' }); }
      catch (error) { if (error.status !== 404) throw error; }
      sessions = sessions.filter((session) => session.id !== id);
      if (active?.id === id) {
        setActive(null);
        if (sessions[0]) setActive((await api(`/sessions/${sessions[0].id}`)).session);
      }
      clearError();
      toast('游戏记录已删除');
    } catch (error) { showError(error); }
    finally { busy = false; render(); }
  });
  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    $('theme-toggle').setAttribute('aria-label', theme === 'dark' ? '切换到浅色主题' : '切换到深色主题');
    $('theme-toggle').title = $('theme-toggle').getAttribute('aria-label');
  }
  $('theme-toggle').addEventListener('click', () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    setTheme(theme);
    save('hanzi-secret-box:theme', theme);
  });
  function closePanels() {
    document.querySelectorAll('.is-open').forEach((panel) => panel.classList.remove('is-open'));
    $('panel-backdrop').hidden = true;
    $('open-history').setAttribute('aria-expanded', 'false');
    $('open-info').setAttribute('aria-expanded', 'false');
    if (panelTrigger && getComputedStyle(panelTrigger).display !== 'none') panelTrigger.focus();
    panelTrigger = null;
  }
  function openPanel(id, trigger) {
    closePanels();
    panelTrigger = trigger;
    $(id).classList.add('is-open');
    trigger.setAttribute('aria-expanded', 'true');
    $('panel-backdrop').hidden = false;
    $(id).querySelector('[data-close-panel]').focus();
  }
  $('open-history').addEventListener('click', (event) => openPanel('history-panel', event.currentTarget));
  $('open-info').addEventListener('click', (event) => openPanel('info-panel', event.currentTarget));
  document.querySelectorAll('[data-close-panel]').forEach((button) => button.addEventListener('click', closePanels));
  $('panel-backdrop').addEventListener('click', closePanels);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') closePanels();
    const panel = document.querySelector('.is-open');
    if (event.key !== 'Tab' || !panel) return;
    const buttons = [...panel.querySelectorAll('button:not(:disabled), select:not(:disabled)')];
    const first = buttons[0], last = buttons[buttons.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  window.addEventListener('resize', () => {
    if (panelTrigger && getComputedStyle(panelTrigger).display === 'none') closePanels();
  });
  async function initialize() {
    if (busy && health) return;
    busy = true;
    clearError();
    render();
    try {
      // 先建立浏览器 Cookie，再请求记录，避免首次并发请求生成不同身份。
      health = await api('/health');
      sessions = (await api('/sessions')).sessions;
      const remembered = read(ACTIVE_KEY);
      const id = sessions.find((session) => session.id === remembered)?.id || sessions[0]?.id;
      setActive(id ? (await api(`/sessions/${id}`)).session : null);
    } catch (error) { showError(error); }
    finally { busy = false; render(); }
  }
  setTheme(read('hanzi-secret-box:theme') === 'light' ? 'light' : 'dark');
  try {
    const saved = JSON.parse(read(PENDING_KEY, sessionStorage) || 'null');
    if (saved && ['chat', 'create'].includes(saved.kind) && typeof saved.request_id === 'string') pending = saved;
  } catch { save(PENDING_KEY, null, sessionStorage); }
  initialize().then(async () => {
    if (!pending || !ui.error.hidden) return;
    // 页面刷新后用同一个请求编号恢复未完成的操作，后端保证不重复写入。
    await perform(pending);
  });
})();
