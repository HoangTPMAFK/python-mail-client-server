const $ = (sel) => document.querySelector(sel);
const show = (el) => el.classList.remove('hidden');
const hide = (el) => el.classList.add('hidden');

const viewLogin = $('#view-login');
const viewApp = $('#view-app');
const userBadge = $('#userBadge');

const navInbox = $('#nav-inbox');
const navCompose = $('#nav-compose');
const panelInbox = $('#panel-inbox');
const panelCompose = $('#panel-compose');

$('#btn-login').addEventListener('click', async () => {
  const u = $('#login-username').value.trim();
  const p = $('#login-password').value;
  const res = await eel.py_login(u, p)();
  if (res.ok) {
    userBadge.textContent = `Hi, ${res.user}`;
    hide(viewLogin); show(viewApp);
    setActivePanel('inbox');
    loadInbox();
  } else {
    $('#login-error').textContent = res.error || 'Login failed';
  }
});

function setActivePanel(name){
  if (name === 'inbox'){
    navInbox.classList.add('active');
    navCompose.classList.remove('active');
    show(panelInbox); hide(panelCompose);
  } else {
    navCompose.classList.add('active');
    navInbox.classList.remove('active');
    show(panelCompose); hide(panelInbox);
  }
}

navInbox.addEventListener('click', () => { setActivePanel('inbox'); loadInbox(); });
navCompose.addEventListener('click', () => setActivePanel('compose'));

async function loadInbox(){
  const res = await eel.py_list()();
  const body = $('#inbox-body');
  body.innerHTML = '';
  if (res.ok){
    for (const it of res.items){
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${it.from_user}</td><td>${it.title}</td>`;
      tr.addEventListener('click', () => openMail(it.id));
      body.appendChild(tr);
    }
  }
}

async function openMail(id){
  const res = await eel.py_get(id)();
  if (!res.ok) return;
  const m = res.message;
  $('#d-title').textContent = m.title;
  $('#d-from').textContent = m.from_user;
  $('#d-ip').textContent = m.from_ip;
  $('#d-time').textContent = m.time;
  $('#d-content').textContent = m.content;
  $('#dlg-detail').showModal();
}

$('#dlg-close').addEventListener('click', () => $('#dlg-detail').close());

$('#btn-send').addEventListener('click', async () => {
  const to = $('#cmp-to').value.trim();
  const title = $('#cmp-title').value.trim();
  const content = $('#cmp-content').value;
  const status = $('#send-status');
  status.textContent = 'Sending...';
  const res = await eel.py_send(to, title, content)();
  status.textContent = res.ok ? `Sent (id ${res.id})` : (res.error || 'Send failed');
  if (res.ok){
    $('#cmp-title').value = '';
    $('#cmp-content').value = '';
    setActivePanel('inbox');
    loadInbox();
  }
});

let autoRefresh = null;

function startAutoRefresh() {
  if (autoRefresh) clearInterval(autoRefresh);
  autoRefresh = setInterval(() => {
    const inboxVisible = !panelInbox.classList.contains('hidden');
    if (inboxVisible) loadInbox();
  }, 5000);
}

startAutoRefresh();

// === Signup ===
$('#link-signup').addEventListener('click', () => {
  hide($('#view-login'));
  show($('#view-signup'));
});

$('#link-back-login').addEventListener('click', () => {
  hide($('#view-signup'));
  show($('#view-login'));
});

$('#btn-signup').addEventListener('click', async () => {
  const u = $('#signup-username').value.trim();
  const p = $('#signup-password').value.trim();
  const res = await eel.py_signup(u, p)();
  const status = $('#signup-status');
  if (res.ok) {
    status.style.color = '#4ade80';
    status.textContent = res.msg;
    setTimeout(() => {
      hide($('#view-signup'));
      show($('#view-login'));
    }, 1500);
  } else {
    status.style.color = '#ef4444';
    status.textContent = res.error || 'Đăng ký thất bại';
  }
});
