let me = null;
let activePeer = "ALL";
let activeSuite = "AES-GCM";
let ws = null;
let conversations = [];
let searchTimer = null;

const authView = document.getElementById("auth-view");
const appView = document.getElementById("app-view");
const authErr = document.getElementById("auth-err");
const feed = document.getElementById("feed");
const wsPill = document.getElementById("ws-pill");
const suitePill = document.getElementById("suite-pill");

function esc(v) {
  return String(v).replace(/[&<>"']/g, c => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function renderSuite() {
  suitePill.textContent = activeSuite;
  suitePill.className = "pill " + (activeSuite === "AES-GCM" ? "ok" : "warn");
}

async function submitAuth(endpoint) {
  authErr.textContent = "";
  const username = document.getElementById("auth-user").value.trim();
  const password = document.getElementById("auth-pass").value;
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    body: JSON.stringify({ username, password })
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    authErr.textContent = data.error || "Échec authentification";
    return;
  }
  await enterApp(data.username, data.suite);
}

document.getElementById("auth-form").addEventListener("submit", e => {
  e.preventDefault();
  submitAuth("/api/login");
});
document.getElementById("btn-register").addEventListener("click", () => submitAuth("/api/register"));

document.getElementById("btn-logout").addEventListener("click", async () => {
  await fetch("/api/logout", { method: "POST", credentials: "same-origin" });
  if (ws) ws.close();
  location.reload();
});

document.getElementById("btn-switch-suite").addEventListener("click", async () => {
  const next = activeSuite === "AES-GCM" ? "DES-LAB" : "AES-GCM";
  const res = await fetch("/api/crypto/mode", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    body: JSON.stringify({ suite: next })
  });
  if (!res.ok) return;
  const data = await res.json();
  activeSuite = data.suite;
  renderSuite();
});

document.getElementById("btn-lab").addEventListener("click", () => {
  document.getElementById("lab-drawer").classList.toggle("hidden");
});
document.getElementById("btn-lab-close").addEventListener("click", () => {
  document.getElementById("lab-drawer").classList.add("hidden");
});

document.getElementById("btn-bf-run").addEventListener("click", async () => {
  const res = await fetch("/api/crypto/bitflip-test", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    body: JSON.stringify({
      plaintext: document.getElementById("bf-text").value,
      suite: document.getElementById("bf-suite").value,
      byte_index: Number(document.getElementById("bf-idx").value || 0),
      bit_mask: 1
    })
  });
  document.getElementById("bf-out").textContent = JSON.stringify(await res.json(), null, 2);
});

async function loadConversations() {
  const res = await fetch("/api/conversations", { credentials: "same-origin" });
  if (!res.ok) return;
  const data = await res.json();
  conversations = data.conversations || [];
  renderConversations();
}

function renderConversations() {
  const list = document.getElementById("conv-list");
  const rows = [{ peer: "ALL", label: "Salon Général", preview: "", suite: "" }, ...conversations];
  list.innerHTML = "";
  rows.forEach(r => {
    const el = document.createElement("div");
    el.className = "conv" + (r.peer === activePeer ? " active" : "");
    el.innerHTML = `<div class="conv-top"><span>${esc(r.label)}</span><span>${esc(r.suite || "")}</span></div><div class="conv-sub">${esc(r.preview || "")}</div>`;
    el.onclick = () => selectPeer(r.peer, r.label);
    list.appendChild(el);
  });
}

async function selectPeer(peer, label) {
  activePeer = peer;
  document.getElementById("peer-title").textContent = peer === "ALL" ? "Salon Général" : label;
  document.getElementById("peer-sub").textContent = peer === "ALL" ? "Salon commun" : `DM • ${label}`;
  renderConversations();
  await loadMessages();
}

async function loadMessages() {
  const res = await fetch(`/api/messages?with=${encodeURIComponent(activePeer)}`, { credentials: "same-origin" });
  if (!res.ok) return;
  const data = await res.json();
  feed.innerHTML = "";
  (data.messages || []).forEach(m => addMessage(m.sender, m.suite, m.created_at, m.content));
}

function addMessage(sender, suite, time, content) {
  const el = document.createElement("div");
  const isMine = (sender || "").trim().toLowerCase() === (me || "").trim().toLowerCase();
  el.className = "msg" + (isMine ? " mine" : "");
  const cls = suite === "DES-LAB" ? "warn" : "ok";
  el.innerHTML = `<div class="msg-head"><span><strong>${esc(sender)}</strong> · ${esc(time)}</span><span class="pill ${cls}" style="padding:1px 6px;font-size:10px;">${esc(suite)}</span></div><div>${esc(content)}</div>`;
  feed.appendChild(el);
  feed.scrollTop = feed.scrollHeight;
}

function addSys(text) {
  const el = document.createElement("div");
  el.className = "msg sys";
  el.textContent = text;
  feed.appendChild(el);
  feed.scrollTop = feed.scrollHeight;
}

document.getElementById("user-search").addEventListener("input", e => {
  clearTimeout(searchTimer);
  const q = e.target.value.trim();
  const box = document.getElementById("search-list");
  if (!q) { box.innerHTML = ""; return; }
  searchTimer = setTimeout(async () => {
    const res = await fetch(`/api/users?q=${encodeURIComponent(q)}`, { credentials: "same-origin" });
    if (!res.ok) return;
    const data = await res.json();
    box.innerHTML = "";
    (data.users || []).forEach(u => {
      const item = document.createElement("div");
      item.className = "search-item";
      item.innerHTML = `<span>${esc(u)}</span><span>DM</span>`;
      item.onclick = () => { box.innerHTML = ""; e.target.value = ""; selectPeer(u, u); };
      box.appendChild(item);
    });
  }, 160);
});

function sendMessage() {
  const input = document.getElementById("msg-input");
  const content = input.value.trim();
  if (!content || !ws || ws.readyState !== WebSocket.OPEN) return;
  ws.send(JSON.stringify({ type: "msg", recipient: activePeer, content }));
  input.value = "";
}
document.getElementById("btn-send").addEventListener("click", sendMessage);
document.getElementById("msg-input").addEventListener("keydown", e => { if (e.key === "Enter") sendMessage(); });

function connectWs() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${proto}//${location.host}/ws`);
  ws.onopen = () => { wsPill.textContent = "WS : connecté"; wsPill.className = "pill ok"; };
  ws.onclose = () => { wsPill.textContent = "WS : hors ligne"; wsPill.className = "pill"; };
  ws.onmessage = async ev => {
    const d = JSON.parse(ev.data);
    if (d.type === "suite") {
      activeSuite = d.suite;
      renderSuite();
      return;
    }
    if (d.type === "sys") {
      if (activePeer === "ALL") addSys(d.text);
      return;
    }
    if (d.type === "msg") {
      const match =
        (activePeer === "ALL" && d.recipient === "ALL") ||
        (activePeer !== "ALL" && d.recipient !== "ALL" &&
          ((d.sender === me && d.recipient === activePeer) || (d.sender === activePeer && d.recipient === me)));
      if (match) addMessage(d.sender, d.suite, d.time, d.content);
      await loadConversations();
    }
  };
}

async function enterApp(username, suite) {
  me = username;
  if (suite === "AES-GCM" || suite === "DES-LAB") activeSuite = suite;
  authView.classList.add("hidden");
  appView.classList.remove("hidden");
  document.getElementById("me-label").textContent = username;
  renderSuite();
  await loadConversations();
  await loadMessages();
  connectWs();
}

(async () => {
  const res = await fetch("/api/me", { credentials: "same-origin" });
  if (res.ok) {
    const d = await res.json();
    await enterApp(d.username, d.suite);
  }
})();