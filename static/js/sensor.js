// Sensor moduli: record.js (yozish) va live.js (jonli aniqlash) ikkalasi shuni ishlatadi.
// U sensor ruxsatini so'raydi, 5 soniya sanaydi, keyin har 2 soniyada bitta "oyna" (o'lchovlar ro'yxati) beradi.
// Oyna formati: [[vaqt_ms, x, y, z], ...]
//
// Ishlatilishi:
//   const ok = await sensorStart({ onCountdown(n){}, onRecording(){}, onWindow(samples){}, onTooFew(){}, onDenied(){} });
//   sensorStop();

const COUNTDOWN_SECONDS = 5;
const WINDOW_MS = 2000;          // bitta oyna = 2 soniyalik sensor ma'lumoti
const MIN_SAMPLES_TO_SEND = 20;  // bundan kam bo'lsa, sensor ishlamayapti deb hisoblaymiz

let sensorBuffer = [];
let sensorTimers = [];
let sensorWakeLock = null;

async function askMotionPermission() {
  // iPhone: ruxsat so'rash shart (va faqat tugma bosilganda). Android: shart emas.
  if (typeof DeviceMotionEvent !== "undefined" && typeof DeviceMotionEvent.requestPermission === "function") {
    return (await DeviceMotionEvent.requestPermission()) === "granted";
  }
  return true;
}

function onMotion(event) {
  // Gravitatsiya bilan tezlanish: hamma telefonlarda bor
  const a = event.accelerationIncludingGravity;
  if (!a || a.x === null) return;
  sensorBuffer.push([event.timeStamp, a.x, a.y, a.z]);
}

async function keepScreenOn() {
  // Ekran o'chsa brauzer sensorni to'xtatadi
  try { sensorWakeLock = await navigator.wakeLock.request("screen"); } catch (e) {}
}

// true = boshlandi, false = ruxsat berilmadi
async function sensorStart(h) {
  // Ruxsat so'rovi tugma bosilgan zahoti bo'lishi kerak (iPhone talabi), shuning uchun eng birinchi qadam
  let allowed = false;
  try { allowed = await askMotionPermission(); } catch (e) {}
  if (!allowed) { h.onDenied(); return false; }

  keepScreenOn();
  let left = COUNTDOWN_SECONDS;
  h.onCountdown(left);
  const countdown = setInterval(() => {
    left--;
    if (left > 0) { h.onCountdown(left); return; }
    clearInterval(countdown);
    sensorBuffer = [];
    window.addEventListener("devicemotion", onMotion);
    h.onRecording();
    sensorTimers.push(setInterval(() => {
      const samples = sensorBuffer;
      sensorBuffer = [];
      if (samples.length < MIN_SAMPLES_TO_SEND) h.onTooFew();
      else h.onWindow(samples);
    }, WINDOW_MS));
  }, 1000);
  sensorTimers.push(countdown);
  return true;
}

function sensorStop() {
  sensorTimers.forEach(clearInterval);
  sensorTimers = [];
  window.removeEventListener("devicemotion", onMotion);
  if (sensorWakeLock) { sensorWakeLock.release().catch(() => {}); sensorWakeLock = null; }
  sensorBuffer = [];
}
