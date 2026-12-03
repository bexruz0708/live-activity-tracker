// Hamma sahifalarga umumiy: serverga so'rov, kirish holati, tepadagi panel.
// i18n.js bundan oldin yuklangan bo'lishi kerak.

const ACTIVITIES = ["sitting", "standing", "walking", "stairs_up", "stairs_down"];
const ACTIVITY_ICONS = { sitting: "💺", standing: "🧍", walking: "🚶", stairs_up: "🔼", stairs_down: "🔽" };

// DOM yordamchilari
const $ = (id) => document.getElementById(id);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;  // textContent: matn HTML sifatida talqin qilinmaydi (xavfsiz)
  return node;
}

// ---------- kirish holati (brauzerda saqlanadi) ----------

function storeGet(key) {
  try { return localStorage.getItem(key); } catch (e) { return null; }
}
function storeSet(key, value) {
  try { localStorage.setItem(key, value); } catch (e) {}
}
function storeRemove(key) {
  try { localStorage.removeItem(key); } catch (e) {}
}

const getToken = () => storeGet("token");
const getUsername = () => storeGet("username");

function saveLogin(token, username) {
  storeSet("token", token);
  storeSet("username", username);
}
function clearLogin() {
  storeRemove("token");
  storeRemove("username");
}

// ---------- serverga so'rov ----------

// Natija: { ok, status, data }. Tarmoq uzilsa status 0. Token bo'lsa avtomatik qo'shiladi.
async function api(path, options) {
  const opts = options || {};
  const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
  const token = getToken();
  if (token) headers["Authorization"] = "Bearer " + token;
  try {
    const response = await fetch(path, Object.assign({}, opts, { headers: headers }));
    let data = null;
    try { data = await response.json(); } catch (e) {}
    return { ok: response.ok, status: response.status, data: data };
  } catch (e) {
    return { ok: false, status: 0, data: null };
  }
}

// Server xato kodini ("username_taken") qaytaradi; bu funksiya tarjima kalitini ("err_username_taken") beradi
function errorKey(result) {
  if (result.status === 0) return "err_connection";
  const code = result.data && result.data.detail;
  if (typeof code === "string" && I18N.en["err_" + code]) return "err_" + code;
  if (result.status === 422) return "err_invalid_input";
  return "err_generic";
}

// Token eskirgan bo'lsa: kirish ma'lumotini o'chirib, login sahifasiga o'tkazadi. true = o'tkazildi.
function redirectIfUnauthorized(result) {
  if (result.status !== 401) return false;
  clearLogin();
  location.href = "/login";
  return true;
}

// ---------- sessiya va telefon modeli (record va live sahifalari) ----------

function newSessionId() {
  return crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now();
}

// Chrome (Android) user-agent'da modelni yashiradi ("K"). Aniq modelni userAgentData beradi; bo'lmasa bo'sh qaytadi
// va server user-agent'dan taxmin qiladi (devices.py).
async function getPhoneModel() {
  try {
    if (navigator.userAgentData && navigator.userAgentData.getHighEntropyValues) {
      const hints = await navigator.userAgentData.getHighEntropyValues(["model"]);
      return hints.model || "";
    }
  } catch (e) {}
  return "";
}

// ---------- tepadagi panel (hamma sahifada bir xil) ----------

function renderHeader(showNav) {
  const header = $("header");
  header.className = "header";
  header.textContent = "";

  const inner = el("div", "header-inner");
  inner.appendChild(el("span", "brand", "Activity Tracker"));

  if (showNav) {
    const nav = el("nav", "nav");
    [["/record", "nav_record"], ["/live", "nav_live"], ["/history", "nav_history"]].forEach(([href, key]) => {
      const link = el("a");
      link.href = href;
      link.dataset.i18n = key;
      if (location.pathname === href) link.className = "active";
      nav.appendChild(link);
    });
    inner.appendChild(nav);
  }

  const tools = el("div", "header-tools");

  const select = el("select");
  select.id = "lang";
  select.setAttribute("aria-label", "Language");
  [["uz", "O'zbekcha"], ["ru", "Русский"], ["en", "English"]].forEach(([code, name]) => {
    const option = el("option", "", name);
    option.value = code;
    select.appendChild(option);
  });
  select.value = LANG;
  select.onchange = () => {
    setLang(select.value);
    renderGreeting();
    if (typeof window.onLangChange === "function") window.onLangChange();
  };
  tools.appendChild(select);

  if (showNav) {
    const greeting = el("span");
    greeting.id = "greeting";
    tools.appendChild(greeting);

    const logout = el("button", "linklike");
    logout.type = "button";
    logout.dataset.i18n = "nav_logout";
    logout.onclick = async () => {
      await api("/api/logout", { method: "POST" });
      clearLogin();
      location.href = "/login";
    };
    tools.appendChild(logout);
  }

  inner.appendChild(tools);
  header.appendChild(inner);
}

function renderGreeting() {
  const greeting = $("greeting");
  if (greeting) greeting.textContent = t("hello", { name: getUsername() || "" });
}

// Har sahifa o'z skriptining boshida chaqiradi.
//   showNav: tepada Yozish/Tarix menyusi va "Chiqish" ko'rinsinmi (login sahifasida yo'q)
function initPage(showNav) {
  LANG = detectLang();
  renderHeader(showNav);
  applyI18n();
  renderGreeting();
}
