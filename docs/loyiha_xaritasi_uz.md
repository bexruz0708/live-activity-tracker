# Loyiha xaritasi (o'zingiz uchun, viva'ga tayyorgarlik)

Bu fayl tushuntirish uchun. Har bir fayl nima uchun borligini va bir so'rov loyiha ichidan qanday o'tishini ko'rsatadi.

## 1. Katta rasm

```
Telefon (brauzer)  ──HTTPS──►  app.py  ──►  backend/routes/*  ──►  backend/database.py  ──►  data.db
   static/ dagi                (ulaydi)     (so'rovni qabul         (hamma SQL shu yerda)
   HTML + CSS + JS                           qiladi, javob beradi)
```

Frontend va backend bir-biriga **faqat JSON orqali** gaplashadi (`/api/...`). Frontend backend ichini bilmaydi, backend esa frontend qanday ko'rinishini bilmaydi. Shuning uchun ikkalasini alohida tushuntirsa bo'ladi.

## 2. Papkalar: nima uchun bor

| Papka / fayl | Vazifasi | Nega alohida |
|---|---|---|
| `app.py` | Ishga tushirish nuqtasi | Handbook README'da `python app.py` deyilgan. Ichida mantiq yo'q, faqat qismlarni ulaydi. |
| `backend/` | Server tomoni | Hamma Python kodi bir joyda. |
| `static/` | Brauzerga beriladigan fayllar | Server ularni o'zgartirmasdan uzatadi. |
| `tests/` | Avtomatik testlar | Handbook kamida 3 ta test so'raydi. |
| `models/` | `model_v1.joblib`, `model_v1.json` | `train.py` shu yerga saqlaydi (keyingi qadam). |
| `notebooks/` | Colab ishlari | Tajriba uchun, serverga kirmaydi. |
| `docs/` | Experiment log, hisobot shablonlari, shu fayl | Baholovchilar shularni qidiradi. |

### `backend/` ichida

| Fayl | Bitta gapda | Veb kodiga bog'liqmi |
|---|---|---|
| `config.py` | Sozlamalar va chegaralar (oyna uzunligi, token muddati...) | Yo'q |
| `security.py` | Parolni hash qilish, token yaratish | Yo'q |
| `validation.py` | Sensor oynasini tekshirish | Yo'q |
| `database.py` | Jadvallar va **hamma** SQL | Yo'q |
| `schemas.py` | Kelayotgan JSON qanday ko'rinishda bo'lishi kerak | Pydantic |
| `deps.py` | "Bu so'rovni kim yubordi?" (token → foydalanuvchi) | FastAPI |
| `routes/pages.py` | HTML sahifalarni beradi | FastAPI |
| `routes/auth.py` | Ro'yxatdan o'tish, kirish, chiqish | FastAPI |
| `routes/activity.py` | Oynani saqlash, statistika, tarix | FastAPI |

Qoida: **mantiq** (`security`, `validation`, `database`) veb kodisiz yozilgan, shuning uchun serverni ishga tushirmasdan test qilinadi. **Route** fayllari esa yupqa: so'rovni oladi, mantiqni chaqiradi, javobni qaytaradi.

### `static/` ichida

| Fayl | Vazifasi |
|---|---|
| `login.html`, `record.html`, `history.html` | Faqat tuzilma (matn va tugmalar joyi) |
| `css/style.css` | Hamma ko'rinish (ranglar tepada o'zgaruvchilarda) |
| `js/i18n.js` | Uch tildagi tarjimalar |
| `js/common.js` | Hamma sahifaga umumiy: serverga so'rov, kirish holati, tepadagi panel |
| `js/login.js`, `record.js`, `history.js` | Har sahifaning o'z mantiqi |

## 3. Misol: Start bosilganda nima bo'ladi

1. `record.js`: iPhone bo'lsa sensor ruxsatini so'raydi, so'ng 5 soniya sanaydi (telefonni joylashtirish uchun).
2. Brauzer `devicemotion` hodisalarini yig'adi: `[vaqt, x, y, z]`.
3. Har 2 soniyada `POST /api/windows` yuboriladi. Sarlavhada token bor: `Authorization: Bearer ...`.
4. Server: `deps.current_user` tokenni tekshiradi (yo'q yoki eskirgan bo'lsa 401). `schemas.WindowIn` shaklni tekshiradi (noto'g'ri bo'lsa 422).
5. `validation.check_window` mantiqiy tekshiradi (qiymat oralig'i, oyna uzunligi, chastota). Xato bo'lsa `400` va **kod** (`bad_duration`) qaytadi.
6. `database.insert_window` saqlaydi: xom oyna + faoliyat + ichki `user_id` + hisoblangan chastota.
7. `record.js` javobni ko'radi, sanagichni yangilaydi. Xato kodi kelsa, uni tanlangan tilga o'giradi (`err_bad_duration`).

## 4. Qarorlar va sabablari (viva'da shuni aytasiz)

- **Xom oyna saqlanadi, feature emas.** Feature'ni keyin o'zgartirsak, odamlardan qayta yozishni so'ramaymiz.
- **Chastotani server hisoblaydi.** Telefonlar turli chastotada o'lchaydi; mijozning gapiga ishonmaymiz.
- **Xatolar kod bilan qaytadi, matn bilan emas.** Server tilga bog'liq emas, tarjimani sahifa qiladi.
- **Parol hash qilinadi** (PBKDF2, tasodifiy tuz bilan). Baza oqib ketsa ham parol ko'rinmaydi. **Token ham** bazada hash holida.
- **Modelga username emas, tasodifiy `u_XXXX` ID tushadi.** Handbook: "random user ID, never a name".
- **Username katta-kichik harfga qaramaydi:** `Ali` band bo'lsa `ali` ham band (bazada `UNIQUE`).
- **Server foydalanuvchini tokendan o'zi aniqlaydi.** Oyna ichidagi "user_id" ga ishonmaymiz, shuning uchun birov boshqaning nomidan yoza olmaydi.
- **`textContent`, `innerHTML` emas.** Foydalanuvchi kiritgan matn sahifaga kod sifatida emas, oddiy matn sifatida qo'yiladi (XSS himoyasi).

## 5. Ochiq aytadigan kamchiliklar

- Kirish urinishlariga limit yo'q (parolni ko'p marta taxmin qilish mumkin).
- Parolni tiklash yo'q.
- Token 30 kundan keyin eskiradi, lekin hamma qurilmadan birdaniga chiqarish tugmasi yo'q.
- Telefon sensori faqat HTTPS sahifada ishlaydi, shuning uchun telefondan sinash tunnel talab qiladi.

## 6. Viva savollari (o'zingizga bering)

1. Nega parol bazada ochiq saqlanmaydi? Hash va "tuz" nima?
2. Nega serverga `user_id` ni mijoz yubormaydi?
3. Nega xato matn emas, kod qaytadi?
4. `app.py` ichida nega mantiq yo'q?
5. `validation.py` nima uchun FastAPI'ga bog'liq emas?
6. Nega bazaga xom oyna yozdik?
7. Foydalanuvchi tilni o'zgartirsa, yozish paytidagi holat matni nega o'zgaradi? (`statusText` funksiya sifatida saqlanadi.)
8. Nega modelga username emas, `u_XXXX` beriladi?

## 7. Hali qilinmagan (keyingi qadamlar)

Feature'lar (`features.py`), Colab tajribalari, `train.py`, `model_v1.joblib/json`, bashorat endpoint'i va prediction log, monitoring sahifasi, Dockerfile, deploy.


## ML qismi va jonli rejim (qo'shimcha)

| Fayl | Nima qiladi |
|---|---|
| `ml/features.py` | Xom oynadan 31 ta feature (50 Hz ga keltiriladi, telefon qanday ushlanishiga bog'liq emas). |
| `ml/split.py` | Odamlarni train/test ga bir marta ajratadi va saqlaydi. |
| `ml/modeling.py` | Solishtiriladigan modellar: dummy, smart baseline, kNN, tree, Gaussian NB. |
| `ml/evaluation.py` | Odamlar bo'yicha CV, macro F1, eng yomon 20 xato. |
| `ml/registry.py` | model_vN fayllari va qaysi biri jonli ekani (`models/current.json`). |
| `train.py` | Hammasini bir komandada: CV -> eng yaxshi -> Pipeline -> saqlash -> jurnal. `--release` testni bir marta hisoblaydi. |
| `export_data.py` | Colab uchun CSV. |
| `static/live.html`, `js/live.js`, `js/sensor.js` | Jonli sahifa: har 2 soniyada /api/predict, natija va "To'g'ri/Aslida" tugmalari. |
| `backend/routes/predict.py`, `backend/model_service.py` | Server tomoni: model, bashorat jurnali, tuzatishlar. |

Imtihonda ayting: nega odamlar bo'yicha bo'lamiz (tasodifiy bo'linish yolg'on yaxshi natija beradi), nega test faqat bir marta, nega bitta Pipeline (training-serving skew), nega yangi model o'zi jonliga chiqmaydi.
