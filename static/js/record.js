// Yozish sahifasi: faoliyat tanlanadi, Start bosilgach sensor ma'lumoti har 2 soniyada serverga yuboriladi.
//
// Sensor bilan ishlash sensor.js da. Holatlar (phase):  idle (kutish)  ->  countdown (5 soniya, telefonni joylashtirish)  ->  recording (yozish)  ->  idle

let phase = "idle";
let sessionId = "";
let sentWindows = 0;
let statusText = () => t("st_idle");   // holat matni funksiya: til almashganda qayta hisoblanadi
let dataset = null;           // /api/stats javobi

// ---------- ekranni chizish ----------

function setStatus(textFn) {
  statusText = textFn;
  $("status-text").textContent = textFn();
}

function renderControls() {
  const active = phase !== "idle";
  $("btn").textContent = t(active ? "btn_stop" : "btn_start");
  $("btn").classList.toggle("stop", active);
  $("status-dot").classList.toggle("live", phase === "recording");
  document.querySelectorAll('input[name="activity"]').forEach((radio) => { radio.disabled = active; });
}

function buildTiles() {
  const box = $("tiles");
  ACTIVITIES.forEach((activity, index) => {
    const label = el("label", "tile");

    const radio = el("input");
    radio.type = "radio";
    radio.name = "activity";
    radio.value = activity;
    radio.checked = index === 0;

    const body = el("span", "tile-body");
    body.appendChild(el("span", "tile-icon", ACTIVITY_ICONS[activity]));
    const name = el("span");
    name.dataset.i18n = "act_" + activity;
    body.appendChild(name);

    label.appendChild(radio);
    label.appendChild(body);
    box.appendChild(label);
  });
}

let mine = {};       // shu foydalanuvchining har faoliyat bo'yicha oynalari

function renderDataset() {
  if (!dataset) return;
  const box = $("dataset");
  box.textContent = "";

  const counts = ACTIVITIES.map((a) => (dataset.by_label[a] ? dataset.by_label[a].windows : 0));
  const biggest = Math.max(1, ...counts);

  ACTIVITIES.forEach((activity, i) => {
    const row = el("div", "bar-row");
    row.appendChild(el("span", "", t("act_" + activity)));

    const track = el("div", "bar-track");
    const fill = el("div", "bar-fill");
    fill.style.width = Math.round((counts[i] / biggest) * 100) + "%";
    track.appendChild(fill);
    row.appendChild(track);

    row.appendChild(el("span", "bar-value", counts[i]));
    box.appendChild(row);
  });

  $("dataset-people").textContent = t("dataset_people", { n: dataset.users });

  // Shu foydalanuvchining o'zi yozgani (yuqoridagi sonlar HAMMA foydalanuvchilar yig'indisi)
  const mineText = ACTIVITIES.map((a) => ACTIVITY_ICONS[a] + " " + (mine[a] || 0)).join("  ·  ");
  $("dataset-mine").textContent = t("dataset_mine", { list: mineText });
}

async function loadDataset() {
  const [stats, sessions] = await Promise.all([api("/api/stats"), api("/api/my/sessions")]);
  if (sessions.ok) {
    mine = {};
    for (const s of sessions.data.sessions) mine[s.label] = (mine[s.label] || 0) + s.windows;
  }
  if (stats.ok) {
    dataset = stats.data;
    renderDataset();
  }
}

// ---------- yozish jarayoni ----------

async function sendWindow(samples) {
  const result = await api("/api/windows", {
    method: "POST",
    body: JSON.stringify({
      session_id: sessionId,
      label: document.querySelector('input[name="activity"]:checked').value,
      samples: samples,
      user_agent: navigator.userAgent,
      phone_model: await getPhoneModel(),
    }),
  });

  if (result.ok) {
    sentWindows++;
    setStatus(() => t("st_recording", { n: sentWindows }));
  } else {
    if (redirectIfUnauthorized(result)) return;
    const key = errorKey(result);
    setStatus(() => t("st_rejected", { msg: t(key) }));
  }
}

async function start() {
  sentWindows = 0;
  sessionId = newSessionId();
  phase = "countdown";
  renderControls();
  const started = await sensorStart({
    onCountdown: (n) => setStatus(() => t("st_countdown", { n: n })),
    onRecording: () => { phase = "recording"; setStatus(() => t("st_recording", { n: sentWindows })); renderControls(); },
    onWindow: sendWindow,
    onTooFew: () => setStatus(() => t("st_no_sensor")),
    onDenied: () => setStatus(() => t("st_perm_denied")),
  });
  if (!started) { phase = "idle"; renderControls(); }
}

function stop() {
  sensorStop();
  phase = "idle";
  renderControls();
  setStatus(() => t("st_stopped", { n: sentWindows }));
  loadDataset();
}

// ---------- ishga tushirish ----------

window.onLangChange = () => {
  renderControls();
  renderDataset();
  $("status-text").textContent = statusText();
};

initPage(true);
if (!getToken()) {
  location.href = "/login";
} else {
  // Token eskirgan bo'lsa, yozishni boshlashdan oldin login sahifasiga qaytaramiz
  api("/api/me").then(redirectIfUnauthorized);
}

buildTiles();
applyI18n();          // endi qo'shilgan faoliyat nomlarini ham tarjima qiladi
renderControls();
setStatus(statusText);
$("btn").onclick = () => (phase === "idle" ? start() : stop());
loadDataset();
