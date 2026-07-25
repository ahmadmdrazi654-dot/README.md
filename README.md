# CoinEX vs DEX Arbitrage Alert Bot

CoinEX ke saare tokens ka price DEX price se compare karta hai aur 2%+ gap hone
par Telegram alert bhejta hai. **GitHub Actions** ke through chalta hai — koi
apna server/phone chalu nahi rakhna padta.

## Setup (Mobile se bhi ho sakta hai — GitHub app ya browser se)

### Step 1: Naya GitHub repo banao
1. GitHub app ya browser mein github.com pe jao
2. **New Repository** banao (private ya public, dono chalega)
3. Is folder ke saare files (`coinex_dex_arbitrage_bot.py`, `requirements.txt`,
   `.github/workflows/arbitrage.yml`) us repo mein upload karo
   - Mobile browser se: repo kholo → "Add file" → "Upload files" → sab files daal do
   - `.github/workflows/arbitrage.yml` ka path bilkul waisa hi rehna chahiye
     (folder structure maintain karo)

### Step 2: Telegram Bot banao (agar nahi bana hai)
1. Telegram pe **@BotFather** ko message karo
2. `/newbot` bhejo, naam do, ek **Bot Token** milega (jaise `123456:ABC-DEF...`)
3. Apne bot ko ek message bhejo (kuch bhi likh do)
4. Is URL ko browser mein kholo (TOKEN apna daalo):
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
5. Response mein `"chat":{"id": 123456789}` milega — ye tumhara **Chat ID** hai

### Step 3: GitHub Secrets add karo
1. Apne repo mein jao → **Settings** → **Secrets and variables** → **Actions**
2. **New repository secret** click karo, do secrets banao:
   - Name: `TELEGRAM_BOT_TOKEN` → Value: apna bot token
   - Name: `TELEGRAM_CHAT_ID` → Value: apna chat id

### Step 4: Workflow enable karo
1. Repo mein **Actions** tab pe jao
2. "CoinEX vs DEX Arbitrage Scan" workflow dikhega — usko enable karo
3. Test karne ke liye **Run workflow** button se manually ek baar chala sakte ho

Bas! Ab har ~15 minute mein GitHub automatically script chalayega aur
2%+ gap milne par Telegram pe alert aayega.

## Settings badalna ho to
`.github/workflows/arbitrage.yml` file mein ye values edit kar sakte ho:
- `GAP_THRESHOLD_PERCENT` — kitna % gap chahiye alert ke liye (default 2.0)
- `MIN_VOLUME_USD` — kitne se kam volume wale tokens ignore karein (default 10000)
- `MAX_TOKENS_PER_RUN` — ek run mein kitne top tokens check karein (default 150,
  GitHub Actions ke free time-limit ke andar rehne ke liye)
- cron schedule (`*/15 * * * *`) — interval badalne ke liye

## Note
- GitHub Actions **free tier** mein public repos ke liye unlimited minutes hain,
  private repos ke liye ~2000 min/month free hai — ye bot us budget mein aaram
  se chal jayega.
- CoinGecko free API rate-limited hai, isliye ek run mein saare 500+ CoinEX
  tokens nahi check hote — top 150 (by volume) check hote hain by default.
  Zyada coverage chahiye to `MAX_TOKENS_PER_RUN` badha do, par phir run ka
  time bhi badhega.
