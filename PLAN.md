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

Stars payments: automatic. Optional settings STARS_WEEK (default 150) and STARS_MONTH (default 450) set the prices in Stars. Withdraw: bot profile > Stars > Withdraw (1,000 Stars minimum, 21-day hold, paid in TON through Fragment).

# v5
The Mini App is one app with four tabs: What I have, Menu, Shopping, Profile. Choosing even one ingredient lists every dish that uses it; opening a dish shows what you still need to buy. The web link works only for subscribers inside Telegram. Stars payment was removed.

# v6: new recipes and halal
Added 57 recipes (smoothies, sauces, granola, creams, ice cream, sorbets). See HALAL_CHANGES.txt for everything that was replaced (pork, wine, wine vinegar, Dijon mustard, Worcestershire, vanilla extract, some shellfish). Sauces and toppings are shown per 100 g and are not put into weekly menus; smoothies, granola and ice cream can appear as snacks. Hidden until verified: see CHECK.txt.

# v7
- Uzbek recipe text is translated automatically the first time an Uzbek user opens a recipe (needs GEMINI_API_KEY or ANTHROPIC_API_KEY in Render); results are stored in the database. Titles are translated in the background at startup.
- Prices: /admin > Paste prices. Fill the list from the Korzinka Go app or site and send it back as one message.
- Card payments: users get an exact amount (e.g. 29,042), duplicate receipt images are rejected, /admin > Pending receipts, reminder after 3 hours.

# Translation troubleshooting
Send /testtranslate to the bot (admin only) or /admin > Test translation. It reports whether the key is visible, which Gemini model works, and the exact error if not. The bot now finds a working Gemini model by itself if the default name is outdated.
