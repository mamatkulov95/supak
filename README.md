# Panjangnim Bot — O'rnatish yo'riqnomasi

## Kerak bo'ladiganlar
- Python 3.10+
- Telegram akkaunt

---

## 1-qadam: Bot token olish

1. Telegramda [@BotFather](https://t.me/BotFather) ga yozing
2. `/newbot` buyrug'ini yuboring
3. Botga ism bering (masalan: `Panjangnim Hisobi`)
4. Username bering (masalan: `panjangnim_bot`)
5. BotFather bergan **tokenni** nusxa oling

---

## 2-qadam: O'z Telegram ID ni bilish

1. Telegramda [@userinfobot](https://t.me/userinfobot) ga yozing
2. `/start` yuboring — u sizga **ID raqamingizni** ko'rsatadi
3. Bu raqamni eslab qoling

---

## 3-qadam: Loyihani sozlash

```bash
# Fayllarni kompyuterga yuklab oling
# Keyin terminalda:

cd panjangnim_bot
pip install -r requirements.txt

# .env.example faylidan .env fayl yarating:
cp .env.example .env
```

`.env` faylini oching va to'ldiring:
```
BOT_TOKEN=7123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
ADMIN_ID=123456789
```

---

## 4-qadam: Botni ishga tushirish

```bash
python bot.py
```

Shu bo'ldi! Telegram da botingizga `/start` yuboring.

---

## Bepul serverga joylash (Railway.app)

1. [railway.app](https://railway.app) ga kiring (GitHub bilan tizimga kiring)
2. **New Project** → **Deploy from GitHub repo**
3. Fayllarni GitHub ga yuklang
4. Railway da **Variables** bo'limiga `BOT_TOKEN` va `ADMIN_ID` ni qo'shing
5. Avtomatik ishga tushadi ✅

---

## Bot imkoniyatlari

| Funksiya | Tavsif |
|---|---|
| 📋 Kunlik hisobot | Sana tanlash → ishchilarni belgilash → ish haqi kiritish |
| 👷 Xodimlarni boshqarish | Qo'shish, ismini o'zgartirish, o'chirish |
| 📊 Hisobotlar | Davr tanlash → 2 ta rasm hisobot |

### Hisobot 1 — Kunlik jadval
- Xodimlar × Sanalar jadval
- Har bir kun va xodim uchun summa
- Jami kunlar va xodimlar bo'yicha

### Hisobot 2 — Umumiy jami
- Har bir xodim necha kun ishlagan
- O'rtacha kunlik ish haqi
- Jami ishlagan summasi
- Hammasi bo'yicha grand total
