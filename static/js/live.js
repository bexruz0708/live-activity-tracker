// Jonli sahifa: har 2 soniyada oyna /api/predict ga yuboriladi, javob kartada ko'rsatiladi.
// Foydalanuvchi "To'g'ri" yoki haqiqiy faoliyatni bossa, oxirgi bashoratlar shu label bilan belgilanadi
// (/api/predictions/label). Bu keyinchalik modelning haqiqiy sifatini baholash uchun kerak.

const KEEP_LAST = 5;           // oxirgi nechta bashoratga label yoziladi (~10 soniya)

let running = false;
let sessionId = "";
let recentIds = [];            // oxirgi bashoratlar id'lari
let last = null;               // oxirgi javob
let modelInfo = null;
let statusText = () => t("st_idle");
let feedbackText = () => "";

function setStatus(fn) { statusText = fn; $("status-text").textContent = fn(); }
function setFeedback(fn) { feedbackText = fn; $("feedback-msg").textContent = fn(); }

function renderControls() {
  $("btn").textContent = t(running ? "btn_stop" : "btn_start");
  $("btn").classList.toggle("stop", running);
  $("status-dot").classList.toggle("live", running && !!last);
}

function renderResult() {
  if (!last) {
    $("result-icon").textContent = "❔";
    $("result-name").textContent = t("live_idle");
    $("meter-fill").style.width = "0%";
    $("result-conf").textContent = "";
    $("probs").textContent = "";
    return;
  }
  $("result-icon").textContent = ACTIVITY_ICONS[last.activity];
  $("result-name").textContent = t("act_" + last.activity);
  $("meter-fill").style.width = Math.round(last.confidence * 100) + "%";
  $("result-conf").textContent = t("live_confidence", { p: Math.round(last.confidence * 100) });

  const box = $("probs");
  box.textContent = "";
  ACTIVITIES.forEach((a) => {
    const p = last.probabilities[a] || 0;
    const row = el("div", "bar-row");
    row.appendChild(el("span", "", t("act_" + a)));
    const track = el("div", "bar-track");
    const fill = el("div", "bar-fill");
    fill.style.width = Math.round(p * 100) + "%";
    track.appendChild(fill);
    row.appendChild(track);
    row.appendChild(el("span", "bar-value", Math.round(p * 100) + "%"));
    box.appendChild(row);
  });
}

function renderModel() {
  $("model-line").textContent = modelInfo && modelInfo.ready ? t("live_model", { v: modelInfo.version }) : "";
}

function buildChips() {
  const box = $("chips");
  ACTIVITIES.forEach((a) => {
    const chip = el("button", "chip");
    chip.type = "button";
    chip.dataset.activity = a;
    chip.onclick = () => sendFeedback(a);
    box.appendChild(chip);
  });
  renderChips();
}

function renderChips() {
  document.querySelectorAll(".chip").forEach((c) => {
    c.textContent = ACTIVITY_ICONS[c.dataset.activity] + " " + t("act_" + c.dataset.activity);
  });
}

async function sendFeedback(label) {
  if (!recentIds.length) return;
  const result = await api("/api/predictions/label", {
    method: "POST",
    body: JSON.stringify({ ids: recentIds, label: label }),
  });
  if (result.ok) setFeedback(() => t("feedback_saved", { n: result.data.updated }));
  else if (!redirectIfUnauthorized(result)) { const k = errorKey(result); setFeedback(() => t(k)); }
}

async function predictWindow(samples) {
  const result = await api("/api/predict", {
    method: "POST",
    body: JSON.stringify({
      session_id: sessionId,
      samples: samples,
      user_agent: navigator.userAgent,
      phone_model: await getPhoneModel(),
    }),
  });
  if (!result.ok) {
    if (redirectIfUnauthorized(result)) return;
    const k = errorKey(result);
    setStatus(() => t("st_rejected", { msg: t(k) }));
    return;
  }
  last = result.data;
  recentIds.push(last.id);
  recentIds = recentIds.slice(-KEEP_LAST);
  $("feedback").hidden = false;
  setStatus(() => t("live_running"));
  renderResult();
  renderControls();
}

async function start() {
  sessionId = newSessionId();
  running = true;
  recentIds = [];
  last = null;
  setFeedback(() => "");
  renderResult();
  renderControls();
  const started = await sensorStart({
    onCountdown: (n) => setStatus(() => t("st_countdown", { n: n })),
    onRecording: () => setStatus(() => t("live_running")),
    onWindow: predictWindow,
    onTooFew: () => setStatus(() => t("st_no_sensor")),
    onDenied: () => setStatus(() => t("st_perm_denied")),
  });
  if (!started) { running = false; renderControls(); }
}

function stop() {
  sensorStop();
  running = false;
  setStatus(() => t("live_stopped"));
  renderControls();
}

window.onLangChange = () => {
  renderControls(); renderResult(); renderModel(); renderChips();
  $("status-text").textContent = statusText();
  $("feedback-msg").textContent = feedbackText();
};

initPage(true);
if (!getToken()) {
  location.href = "/login";
} else {
  api("/api/me").then(redirectIfUnauthorized);
}
buildChips();
applyI18n();
renderControls();
renderResult();
setStatus(statusText);
$("btn").onclick = () => (running ? stop() : start());
$("btn-correct").onclick = () => last && sendFeedback(last.activity);

api("/api/model").then((r) => {
  if (!r.ok) return;
  modelInfo = r.data;
  renderModel();
  if (!modelInfo.ready) { $("btn").disabled = true; setStatus(() => t("err_model_not_ready")); }
});
