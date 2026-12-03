// Kirish / ro'yxatdan o'tish sahifasi.

let mode = "login";      // "login" yoki "register"
let messageKey = null;   // ko'rsatilayotgan xato; til almashsa qayta tarjima qilinadi

function showMessage(key) {
  messageKey = key;
  $("message").textContent = key ? t(key) : "";
}

function setMode(newMode) {
  mode = newMode;
  const isRegister = mode === "register";
  $("tab-login").classList.toggle("active", !isRegister);
  $("tab-register").classList.toggle("active", isRegister);
  $("form-title").dataset.i18n = isRegister ? "register_title" : "login_title";
  $("submit").dataset.i18n = isRegister ? "btn_register" : "btn_login";
  $("hints").hidden = !isRegister;
  $("password").autocomplete = isRegister ? "new-password" : "current-password";
  applyI18n();
  showMessage(null);
}

async function submitForm(event) {
  event.preventDefault();
  const username = $("username").value.trim();
  const password = $("password").value;

  // Brauzerda oldindan tekshiramiz (server baribir qayta tekshiradi)
  if (!/^[A-Za-z0-9_]{3,20}$/.test(username)) { showMessage("err_username_format"); return; }
  if (password.length < 6) { showMessage("err_password_short"); return; }

  $("submit").disabled = true;
  const result = await api(mode === "login" ? "/api/login" : "/api/register", {
    method: "POST",
    body: JSON.stringify({ username: username, password: password }),
  });
  $("submit").disabled = false;

  if (result.ok) {
    saveLogin(result.data.token, result.data.username);
    location.href = "/record";
  } else {
    showMessage(errorKey(result));
  }
}

window.onLangChange = () => showMessage(messageKey);

initPage(false);
if (getToken()) location.href = "/record";  // allaqachon kirgan bo'lsa, kirish sahifasi kerak emas

$("tab-login").onclick = () => setMode("login");
$("tab-register").onclick = () => setMode("register");
$("form").onsubmit = submitForm;
setMode("login");
