// Tarjimalar (uz / ru / en) va tilni boshqarish. Yangi matn qo'shish: uchala tilga ham bir xil kalit yozing.
// HTML'da:  <span data-i18n="kalit"></span>      JS'da:  t("kalit", { n: 5 })   ({n} o'rniga 5 qo'yiladi)

const I18N = {
  uz: {
    dataset_mine: "Sizning yozuvlaringiz: {list}",
    err_no_movement: "Telefon deyarli qimirlamayapti. Bu faoliyat uchun harakat kerak: yuring yoki zinadan yuring, keyin Start bosing.",
    err_too_much_movement: "Telefon juda qattiq qimirlayapti. O'tirish yoki turish uchun telefonni tinch ushlang.",
    live_summary_title: "Jonli rejim xulosasi",
    live_summary_note: "Jonli sahifadagi bashoratlardan hisoblanadi. Qadam va masofa taxminiy (≈).",
    live_summary_empty: "Hali jonli rejim ma'lumoti yo'q. Jonli sahifada Start bosing.",
    dur_sec: "{s} son",
    dur_min: "{m} daq",
    dur_min_sec: "{m} daq {s} son",
    live_steps: "≈ {n} qadam",
    live_distance: "≈ {m} m",
    nav_live: "Jonli",
    live_title: "Jonli aniqlash",
    live_intro: "Start bosing va telefonni odatdagidek ushlang. Model har 2 soniyada nima qilayotganingizni aytadi.",
    live_idle: "Hali natija yo'q",
    live_confidence: "Ishonch: {p}%",
    live_model: "Model: {v}",
    live_running: "Aniqlanmoqda...",
    live_stopped: "To'xtatildi.",
    feedback_title: "Natija to'g'rimi?",
    feedback_hint: "Javobingiz modelni keyinchalik baholash uchun saqlanadi (oxirgi ~10 soniya).",
    btn_correct: "✓ To'g'ri",
    feedback_actually: "Aslida:",
    feedback_saved: "Saqlandi: {n} ta bashorat belgilandi.",
    err_model_not_ready: "Model hali tayyor emas. Avval ma'lumot yig'ib, python train.py ni ishga tushiring.",
    nav_record: "Yozish",
    nav_history: "Tarix",
    nav_logout: "Chiqish",
    hello: "Salom, {name}",

    login_title: "Hisobingizga kiring",
    register_title: "Hisob yarating",
    tab_login: "Kirish",
    tab_register: "Ro'yxatdan o'tish",
    label_username: "Foydalanuvchi nomi (username)",
    label_password: "Parol",
    hint_username: "3-20 belgi: lotin harflari, raqam yoki _. Haqiqiy ismingizni yozmang.",
    hint_password: "Kamida 6 belgi. Boshqa joyda ishlatadigan parolingizni yozmang.",
    btn_login: "Kirish",
    btn_register: "Hisob yaratish",
    privacy_note: "Nima saqlanadi: username, parol (faqat shifrlangan holda), sensor qiymatlari (tezlanish), tanlangan faoliyat va telefon turi. Ism, telefon raqam, email va joylashuv saqlanmaydi. Maqsad: faoliyatni taniydigan model o'qitish.",

    err_username_taken: "Bu username band. Boshqasini tanlang.",
    err_bad_credentials: "Username yoki parol noto'g'ri.",
    err_unauthorized: "Qaytadan kiring.",
    err_invalid_input: "Ma'lumot noto'g'ri kiritilgan.",
    err_generic: "Xatolik yuz berdi.",
    err_connection: "Serverga ulanib bo'lmadi.",
    err_bad_sample_shape: "Sensor ma'lumoti formati noto'g'ri.",
    err_value_out_of_range: "Sensor qiymati ruxsat etilgan oraliqdan tashqarida.",
    err_bad_timestamps: "Sensor vaqtlari noto'g'ri tartibda.",
    err_bad_duration: "Oyna uzunligi 1 dan 5 soniyagacha bo'lishi kerak.",
    err_rate_too_low: "Sensor juda siyrak ma'lumot beryapti (sekundiga 5 martadan kam).",
    err_username_format: "Username 3-20 belgi bo'lishi kerak: lotin harflari, raqam yoki _.",
    err_password_short: "Parol kamida 6 belgi bo'lishi kerak.",

    act_sitting: "O'tirish",
    act_standing: "Turish",
    act_walking: "Yurish",
    act_stairs_up: "Zinadan yuqoriga",
    act_stairs_down: "Zinadan pastga",

    record_title: "Faoliyatni yozish",
    record_intro: "Faoliyatni tanlang, Start bosing va shu faoliyat paytida telefonni qo'lingizda ushlab turing.",
    btn_start: "Start",
    btn_stop: "Stop",
    st_idle: "Tayyor. Start tugmasini bosing.",
    st_countdown: "Telefonni joylashtiring. Yozish {n} soniyadan keyin boshlanadi.",
    st_recording: "Yozilmoqda... yuborilgan oynalar: {n}",
    st_stopped: "To'xtatildi. Jami yuborilgan oynalar: {n}",
    st_no_sensor: "Sensor ma'lumoti deyarli kelmayapti. Sahifa HTTPS orqali ochilganini va ruxsat berilganini tekshiring.",
    st_perm_denied: "Sensor ruxsati berilmadi.",
    st_rejected: "Server rad etdi: {msg}",
    dataset_title: "Yig'ilgan ma'lumot (hamma foydalanuvchilar)",
    dataset_people: "Qatnashgan odamlar: {n}",

    history_title: "Mening yozuvlarim",
    stat_sessions: "Sessiyalar: {n}",
    stat_windows: "Oynalar: {n}",
    sessions_title: "Sessiyalar",
    today: "Bugun",
    yesterday: "Kecha",
    n_windows: "{n} oyna",
    no_records: "Hali yozuv yo'q. Yozish sahifasidan boshlang."
  },

  ru: {
    dataset_mine: "Ваши записи: {list}",
    err_no_movement: "Телефон почти не двигается. Для этой активности нужно движение: идите или поднимайтесь по лестнице.",
    err_too_much_movement: "Телефон слишком сильно двигается. Для сидения или стояния держите телефон спокойно.",
    live_summary_title: "Итоги живого режима",
    live_summary_note: "Считается по предсказаниям на странице «Онлайн». Шаги и расстояние приблизительные (≈).",
    live_summary_empty: "Данных живого режима пока нет. Нажмите «Старт» на странице «Онлайн».",
    dur_sec: "{s} с",
    dur_min: "{m} мин",
    dur_min_sec: "{m} мин {s} с",
    live_steps: "≈ {n} шагов",
    live_distance: "≈ {m} м",
    nav_live: "Онлайн",
    live_title: "Определение в реальном времени",
    live_intro: "Нажмите «Старт» и держите телефон как обычно. Модель каждые 2 секунды говорит, что вы делаете.",
    live_idle: "Результата пока нет",
    live_confidence: "Уверенность: {p}%",
    live_model: "Модель: {v}",
    live_running: "Определяем...",
    live_stopped: "Остановлено.",
    feedback_title: "Результат верный?",
    feedback_hint: "Ваш ответ сохраняется для последующей оценки модели (последние ~10 секунд).",
    btn_correct: "✓ Верно",
    feedback_actually: "На самом деле:",
    feedback_saved: "Сохранено: отмечено предсказаний — {n}.",
    err_model_not_ready: "Модель ещё не готова. Сначала соберите данные и запустите python train.py.",
    nav_record: "Запись",
    nav_history: "История",
    nav_logout: "Выйти",
    hello: "Привет, {name}",

    login_title: "Войдите в аккаунт",
    register_title: "Создайте аккаунт",
    tab_login: "Вход",
    tab_register: "Регистрация",
    label_username: "Имя пользователя (username)",
    label_password: "Пароль",
    hint_username: "3–20 символов: латинские буквы, цифры или _. Не указывайте настоящее имя.",
    hint_password: "Не менее 6 символов. Не используйте пароль от других сервисов.",
    btn_login: "Войти",
    btn_register: "Создать аккаунт",
    privacy_note: "Что сохраняется: username, пароль (только в зашифрованном виде), значения сенсора (ускорение), выбранная активность и модель телефона. Имя, номер телефона, email и местоположение не сохраняются. Цель: обучить модель, распознающую активность.",

    err_username_taken: "Это имя уже занято. Выберите другое.",
    err_bad_credentials: "Неверное имя пользователя или пароль.",
    err_unauthorized: "Войдите снова.",
    err_invalid_input: "Данные введены неверно.",
    err_generic: "Произошла ошибка.",
    err_connection: "Не удалось подключиться к серверу.",
    err_bad_sample_shape: "Неверный формат данных сенсора.",
    err_value_out_of_range: "Значение сенсора вне допустимого диапазона.",
    err_bad_timestamps: "Время измерений идёт в неверном порядке.",
    err_bad_duration: "Длина окна должна быть от 1 до 5 секунд.",
    err_rate_too_low: "Сенсор выдаёт слишком редкие данные (меньше 5 раз в секунду).",
    err_username_format: "Username: 3–20 символов, латинские буквы, цифры или _.",
    err_password_short: "Пароль должен быть не короче 6 символов.",

    act_sitting: "Сидение",
    act_standing: "Стояние",
    act_walking: "Ходьба",
    act_stairs_up: "Вверх по лестнице",
    act_stairs_down: "Вниз по лестнице",

    record_title: "Запись активности",
    record_intro: "Выберите активность, нажмите «Старт» и держите телефон в руке, пока её выполняете.",
    btn_start: "Старт",
    btn_stop: "Стоп",
    st_idle: "Готово. Нажмите «Старт».",
    st_countdown: "Расположите телефон. Запись начнётся через {n} с.",
    st_recording: "Идёт запись... отправлено окон: {n}",
    st_stopped: "Остановлено. Всего отправлено окон: {n}",
    st_no_sensor: "Данные сенсора почти не поступают. Проверьте, что страница открыта по HTTPS и доступ разрешён.",
    st_perm_denied: "Доступ к сенсору не разрешён.",
    st_rejected: "Сервер отклонил: {msg}",
    dataset_title: "Собранные данные (все пользователи)",
    dataset_people: "Участвовало людей: {n}",

    history_title: "Мои записи",
    stat_sessions: "Сессий: {n}",
    stat_windows: "Окон: {n}",
    sessions_title: "Сессии",
    today: "Сегодня",
    yesterday: "Вчера",
    n_windows: "окон: {n}",
    no_records: "Записей пока нет. Начните на странице записи."
  },

  en: {
    dataset_mine: "Your recordings: {list}",
    err_no_movement: "The phone is barely moving. This activity needs movement: walk or take the stairs, then press Start.",
    err_too_much_movement: "The phone is moving too much. Hold it still for sitting or standing.",
    live_summary_title: "Live summary",
    live_summary_note: "Calculated from predictions on the Live page. Steps and distance are estimates (≈).",
    live_summary_empty: "No live data yet. Press Start on the Live page.",
    dur_sec: "{s} s",
    dur_min: "{m} min",
    dur_min_sec: "{m} min {s} s",
    live_steps: "≈ {n} steps",
    live_distance: "≈ {m} m",
    nav_live: "Live",
    live_title: "Live recognition",
    live_intro: "Press Start and hold your phone as usual. Every 2 seconds the model says what you are doing.",
    live_idle: "No result yet",
    live_confidence: "Confidence: {p}%",
    live_model: "Model: {v}",
    live_running: "Recognising...",
    live_stopped: "Stopped.",
    feedback_title: "Is this right?",
    feedback_hint: "Your answer is stored to evaluate the model later (last ~10 seconds).",
    btn_correct: "✓ Correct",
    feedback_actually: "Actually:",
    feedback_saved: "Saved: {n} predictions labelled.",
    err_model_not_ready: "The model is not ready yet. Collect data and run python train.py first.",
    nav_record: "Record",
    nav_history: "History",
    nav_logout: "Log out",
    hello: "Hi, {name}",

    login_title: "Log in to your account",
    register_title: "Create your account",
    tab_login: "Log in",
    tab_register: "Sign up",
    label_username: "Username",
    label_password: "Password",
    hint_username: "3–20 characters: Latin letters, digits or _. Don't use your real name.",
    hint_password: "At least 6 characters. Don't reuse a password from another service.",
    btn_login: "Log in",
    btn_register: "Create account",
    privacy_note: "What is stored: username, password (hashed only), sensor values (acceleration), the chosen activity and phone type. No name, phone number, email or location is stored. Purpose: training a model that recognises activity.",

    err_username_taken: "This username is taken. Pick another one.",
    err_bad_credentials: "Wrong username or password.",
    err_unauthorized: "Please log in again.",
    err_invalid_input: "Invalid input.",
    err_generic: "Something went wrong.",
    err_connection: "Could not reach the server.",
    err_bad_sample_shape: "Bad sensor data format.",
    err_value_out_of_range: "Sensor value is out of the allowed range.",
    err_bad_timestamps: "Sensor timestamps are out of order.",
    err_bad_duration: "Window length must be between 1 and 5 seconds.",
    err_rate_too_low: "The sensor is too slow (under 5 readings per second).",
    err_username_format: "Username must be 3–20 characters: Latin letters, digits or _.",
    err_password_short: "Password must be at least 6 characters.",

    act_sitting: "Sitting",
    act_standing: "Standing",
    act_walking: "Walking",
    act_stairs_up: "Stairs up",
    act_stairs_down: "Stairs down",

    record_title: "Record an activity",
    record_intro: "Pick an activity, press Start and hold the phone in your hand while you do it.",
    btn_start: "Start",
    btn_stop: "Stop",
    st_idle: "Ready. Press Start.",
    st_countdown: "Get your phone in position. Recording starts in {n} s.",
    st_recording: "Recording... windows sent: {n}",
    st_stopped: "Stopped. Total windows sent: {n}",
    st_no_sensor: "Almost no sensor data. Check that the page is opened over HTTPS and permission is granted.",
    st_perm_denied: "Sensor permission was denied.",
    st_rejected: "Server rejected: {msg}",
    dataset_title: "Data collected (all users)",
    dataset_people: "People who took part: {n}",

    history_title: "My recordings",
    stat_sessions: "Sessions: {n}",
    stat_windows: "Windows: {n}",
    sessions_title: "Sessions",
    today: "Today",
    yesterday: "Yesterday",
    n_windows: "{n} windows",
    no_records: "No recordings yet. Start on the Record page."
  }
};

let LANG = "uz";

// Til tanlovi: avval saqlangani, bo'lmasa brauzer tili, bo'lmasa o'zbekcha
function detectLang() {
  let saved = null;
  try { saved = localStorage.getItem("lang"); } catch (e) {}
  if (saved && I18N[saved]) return saved;
  const fromBrowser = (navigator.language || "").slice(0, 2).toLowerCase();
  return I18N[fromBrowser] ? fromBrowser : "uz";
}

// Kalit bo'yicha matn. Tilda yo'q bo'lsa inglizcha, u ham yo'q bo'lsa kalitning o'zi.
function t(key, params) {
  let text = (I18N[LANG] && I18N[LANG][key]) || I18N.en[key] || key;
  if (params) {
    for (const name in params) text = text.split("{" + name + "}").join(String(params[name]));
  }
  return text;
}

// Sahifadagi data-i18n belgili hamma elementni joriy tilga o'giradi
function applyI18n() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
}

function setLang(code) {
  if (!I18N[code]) return;
  LANG = code;
  try { localStorage.setItem("lang", code); } catch (e) {}
  applyI18n();
}
