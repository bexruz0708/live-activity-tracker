# Doimiy baza (Postgres) ulash

**Nega kerak:** Renderning bepul rejasida fayl tizimi vaqtinchalik. Sayt uxlab uyg'onsa yoki qayta deploy bo'lsa, `data.db` o'chadi: akkauntlar va yig'ilgan ma'lumot yo'qoladi. Postgres alohida bepul xizmat bo'lib, sayt o'chsa ham ma'lumot joyida turadi.

**Qanday ishlaydi:** kodda `DATABASE_URL` muhit o'zgaruvchisi bo'lsa, `backend/database.py` Postgres'ga ulanadi. Bo'lmasa avvalgidek SQLite ishlatiladi. Hamma SQL bitta faylda (`database.py`), qolgan kod o'zgarmagan.

## 1. Neon'da bepul baza ochish (3 daqiqa)
1. https://neon.tech ga kiring va GitHub bilan ro'yxatdan o'ting.
2. **Create project**: nomi `live-activity-tracker`, region **Europe (Frankfurt)**, Postgres versiyasi standart.
3. Loyiha ochilgach **Connection string** (ulanish havolasi) ni oling. U shunday ko'rinadi:
   `postgresql://neondb_owner:XXXX@ep-xxxx.eu-central-1.aws.neon.tech/neondb?sslmode=require`
   "Show password" ni yoqib, **to'liq** nusxalang.

## 2. Render'ga ulash
1. Render, sizning web service, **Environment**, **Add Environment Variable**.
2. Key: `DATABASE_URL`. Value: Neon havolasi (to'liq).
3. **Save, rebuild, and deploy**. Sayt qayta ishga tushganda jadvallar Neon'da o'zi yaratiladi.
4. Tekshirish: saytda ro'yxatdan o'ting, 15+ daqiqa kutib sayt uxlab qolsin, keyin qayta kiring. Akkaunt joyida turishi kerak.

## 3. Ma'lumotni kompyuterda o'qitish uchun ishlatish
Lokal `.env` fayliga (loyiha papkasida, git'ga tushmaydi) shu qatorni qo'shing:
```
DATABASE_URL=postgresql://...
```
So'ng `python export_data.py` va `python train.py` Neon'dagi ma'lumotni o'qiydi. Testlar (`python -m pytest`) Postgres'ga **tegmaydi**.

Lokal saytni SQLite bilan ishlatmoqchi bo'lsangiz, `.env` dan bu qatorni vaqtincha o'chiring.

## Xavfsizlik
- `DATABASE_URL` da parol bor. Uni chatda, GitHub'da, skrinshotda ko'rsatmang.
- `.env` `.gitignore` da, shuning uchun git'ga tushmaydi.
