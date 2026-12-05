// Tarix sahifasi: shu foydalanuvchining faoliyatlar bo'yicha jami va kunlar bo'yicha sessiyalari.

let sessions = null;   // /api/my/sessions javobi (yangisi birinchi)
let liveDays = null;   // /api/my/summary javobi: jonli rejim kunlari (yangisi birinchi)

function dayLabel(dateString) {
  // Vaqt Toshkent bo'yicha yoziladi, shuning uchun "bugun/kecha" ham Toshkent vaqtida hisoblanadi
  const toDate = (d) => d.toLocaleDateString("sv-SE", { timeZone: "Asia/Tashkent" });  // YYYY-MM-DD
  if (dateString === toDate(new Date())) return t("today");
  if (dateString === toDate(new Date(Date.now() - 24 * 60 * 60 * 1000))) return t("yesterday");
  return dateString;
}

function renderSummary() {
  const grid = $("summary");
  grid.textContent = "";
  for (const activity of ACTIVITIES) {
    const mine = sessions.filter((s) => s.label === activity);
    const windows = mine.reduce((sum, s) => sum + s.windows, 0);

    const card = el("div", "stat-card");
    const title = el("div", "stat-title");
    title.appendChild(el("span", "tile-icon", ACTIVITY_ICONS[activity]));
    title.appendChild(el("span", "", t("act_" + activity)));
    card.appendChild(title);
    card.appendChild(el("div", "muted", t("stat_sessions", { n: mine.length })));
    card.appendChild(el("div", "muted", t("stat_windows", { n: windows })));
    grid.appendChild(card);
  }
}

function formatDuration(seconds) {
  const minutes = Math.floor(seconds / 60);
  const rest = seconds % 60;
  if (minutes === 0) return t("dur_sec", { s: rest });
  return rest === 0 ? t("dur_min", { m: minutes }) : t("dur_min_sec", { m: minutes, s: rest });
}

function renderLiveSummary() {
  const box = $("live-summary");
  box.textContent = "";
  if (!liveDays || liveDays.length === 0) {
    box.appendChild(el("p", "muted", t("live_summary_empty")));
    return;
  }
  for (const day of liveDays) {
    box.appendChild(el("h3", "", dayLabel(day.day)));
    const list = el("ul", "session-list");
    for (const activity of ACTIVITIES) {
      const seconds = day.seconds[activity];
      if (!seconds) continue;
      const item = el("li");
      item.appendChild(el("span", "", ACTIVITY_ICONS[activity] + " " + t("act_" + activity)));
      item.appendChild(el("span", "session-count", formatDuration(seconds)));
      list.appendChild(item);
    }
    box.appendChild(list);
    if (day.steps > 0) {
      let line = t("live_steps", { n: day.steps });
      if (day.distance_m > 0) line += "  ·  " + t("live_distance", { m: day.distance_m });
      box.appendChild(el("p", "summary-line", line));
    }
  }
}

function renderSessions() {
  const box = $("sessions");
  box.textContent = "";
  if (sessions.length === 0) {
    box.appendChild(el("p", "muted", t("no_records")));
    return;
  }

  // Kun bo'yicha guruhlash. started: "2026-11-20T14:05:09+05:00"
  const byDay = {};
  for (const s of sessions) {
    const day = s.started.slice(0, 10);
    (byDay[day] = byDay[day] || []).push(s);
  }

  for (const day of Object.keys(byDay).sort().reverse()) {
    box.appendChild(el("h3", "", dayLabel(day)));
    const list = el("ul", "session-list");
    for (const s of byDay[day]) {
      const item = el("li");
      item.appendChild(el("span", "session-time", s.started.slice(11, 16)));
      item.appendChild(el("span", "", ACTIVITY_ICONS[s.label] + " " + t("act_" + s.label)));
      item.appendChild(el("span", "session-count", t("n_windows", { n: s.windows })));
      list.appendChild(item);
    }
    box.appendChild(list);
  }
}

function render() {
  if (sessions === null) return;
  renderSummary();
  renderLiveSummary();
  renderSessions();
}

async function load() {
  const result = await api("/api/my/sessions");
  if (redirectIfUnauthorized(result)) return;
  if (!result.ok) {
    $("sessions").textContent = t(errorKey(result));
    return;
  }
  sessions = result.data.sessions;
  const live = await api("/api/my/summary");
  liveDays = live.ok ? live.data.days : [];
  render();
}

window.onLangChange = render;

initPage(true);
if (!getToken()) location.href = "/login";
else load();
