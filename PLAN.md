# Launch plan
**Product:** personal weekly menu (calories, budget, pantry, shopping list) from your recipes, in Telegram, UZ and RU.
**Price (my suggestion, test it):** 29,000 so'm a week, 89,000 so'm a month. Free: 1 day of menu.

1. Week 1: verify CHECK.txt, fill prices from Korzinka, run translate.py, proofread.
2. Week 2: 10-20 testers (gym members are a good start). Ask what they cooked and what confused them.
3. Weeks 3-4: launch with Instagram reels ("a week of meals for X so'm"), a QR code at the gym, trainer referral 20%.
4. Month 2+: add Payme/Click automatic payment if manual approval becomes a burden.

**Track:** free users → paid (aim 5%), renewals, most-opened recipes. Update prices weekly.
**Before selling:** make sure you hold the rights to the recipe text and photos.

# Setup
Env: BOT_TOKEN, ADMIN_ID, CARD, DATABASE_URL (Neon; without it a local bot.db is used), optional WEEK_PRICE, MONTH_PRICE.
`pip install -r requirements.txt && python bot.py`
Prices: send /prices to the bot, fill price_per_kg (so'm), send the file back. Eggs etc. are per kg too.

# v3 settings
BASE_URL = your Render link (https://xxx.onrender.com) turns on the Mini App.
PROVIDER_TOKEN = optional, from BotFather → Payments (Payme/Click) for automatic payment. Empty = screenshot approval.
Prices: /prices gives a template. Fill one file per store, rename it to the store (korzinka.csv, makro.csv), send it to the bot. The cheapest store wins per product.

# v4
New settings: ANTHROPIC_API_KEY (only for the AI Uzbek translation: /admin > Translate recipes to Uzbek). Uzbek text is saved in your database, so it survives redeploys.
Commands: /menu /today /water /progress /search /favorites /protein /random /compare /top /profile /promo /support /subscribe /invite /app. Admin: /admin /newpromo CODE DAYS MAX /say ID text /grant /revoke.

# Pantry web page
Your Render link (the plain address, no /app) now opens the "what do you have at home" page. Share it on Instagram and at the gym. It works only for active subscribers opened from Telegram (🥕 tab in the app); everyone else sees a page that sends them to the bot.

Free translation: get a free key at aistudio.google.com, add it in Render as GEMINI_API_KEY, then /admin > Translate recipes. If every recipe fails, set GEMINI_MODEL to a model name listed in AI Studio.
