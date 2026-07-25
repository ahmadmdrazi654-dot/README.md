"""
CoinEX vs DEX Arbitrage Gap Alert Bot (GitHub Actions version)
================================================================
Ye version SINGLE SCAN karke exit ho jaata hai - GitHub Actions
scheduled workflow (cron) ke saath use karne ke liye design kiya gaya hai.
Har workflow run ek scan cycle karta hai.

Telegram Bot Token aur Chat ID environment variables se aate hain
(GitHub repo Secrets mein set karna hoga - README.md dekho).
"""

import os
import sys
import time
import logging
import requests
import ccxt

# ============== CONFIG ==============
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

GAP_THRESHOLD_PERCENT = float(os.environ.get("GAP_THRESHOLD_PERCENT", "2.0"))
MIN_VOLUME_USD = float(os.environ.get("MIN_VOLUME_USD", "10000"))
COINGECKO_CALL_DELAY = float(os.environ.get("COINGECKO_CALL_DELAY", "1.5"))

DEX_MARKET_KEYWORDS = [
    "uniswap", "pancakeswap", "sushiswap", "quickswap",
    "trader_joe", "curve", "balancer", "raydium", "orca", "pulsex"
]
# =====================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger("arb-bot")

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
_coingecko_id_map = {}


def send_telegram_alert(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
    try:
        resp = requests.post(url, data=payload, timeout=10)
        if resp.status_code != 200:
            log.warning(f"Telegram send failed: {resp.text}")
    except Exception as e:
        log.warning(f"Telegram send error: {e}")


def load_coingecko_symbol_map():
    global _coingecko_id_map
    log.info("Loading CoinGecko coin list for symbol mapping...")
    resp = requests.get(f"{COINGECKO_BASE}/coins/list", timeout=30)
    resp.raise_for_status()
    coins = resp.json()
    for c in coins:
        sym = c["symbol"].upper()
        if sym not in _coingecko_id_map:
            _coingecko_id_map[sym] = c["id"]
    log.info(f"Loaded {len(_coingecko_id_map)} symbol mappings.")


def get_dex_price(symbol: str):
    cg_id = _coingecko_id_map.get(symbol.upper())
    if not cg_id:
        return None, None
    try:
        resp = requests.get(
            f"{COINGECKO_BASE}/coins/{cg_id}/tickers",
            params={"include_exchange_logo": "false"},
            timeout=15
        )
        time.sleep(COINGECKO_CALL_DELAY)
        if resp.status_code != 200:
            return None, None
        tickers = resp.json().get("tickers", [])
        for t in tickers:
            market_id = (t.get("market", {}) or {}).get("identifier", "").lower()
            if any(dex in market_id for dex in DEX_MARKET_KEYWORDS):
                price = t.get("converted_last", {}).get("usd")
                if price:
                    return float(price), market_id
        return None, None
    except Exception as e:
        log.debug(f"DEX price fetch failed for {symbol}: {e}")
        return None, None


def scan_coinex_vs_dex(max_tokens=None):
    exchange = ccxt.coinex()
    log.info("Fetching all CoinEX tickers...")
    exchange.load_markets()
    tickers = exchange.fetch_tickers()

    usdt_pairs = {
        sym: t for sym, t in tickers.items()
        if sym.endswith("/USDT") and t.get("last")
    }
    # Sort by volume descending so highest-liquidity tokens checked first
    # (useful if you cap max_tokens to stay inside the Action's time limit)
    sorted_pairs = sorted(
        usdt_pairs.items(),
        key=lambda kv: kv[1].get("quoteVolume") or 0,
        reverse=True
    )
    if max_tokens:
        sorted_pairs = sorted_pairs[:max_tokens]

    log.info(f"Scanning {len(sorted_pairs)} USDT pairs on CoinEX.")

    checked = 0
    alerted = 0

    for symbol, ticker in sorted_pairs:
        base = symbol.split("/")[0]
        cex_price = ticker.get("last")
        volume_usd = ticker.get("quoteVolume") or 0

        if not cex_price or volume_usd < MIN_VOLUME_USD:
            continue

        dex_price, dex_name = get_dex_price(base)
        checked += 1

        if not dex_price or dex_price <= 0:
            continue

        gap_percent = abs(cex_price - dex_price) / dex_price * 100

        if gap_percent >= GAP_THRESHOLD_PERCENT:
            direction = "CoinEX SASTA hai" if cex_price < dex_price else "CoinEX MEHNGA hai"
            msg = (
                f"🚨 *Arbitrage Alert: {base}/USDT*\n\n"
                f"CoinEX Price: `${cex_price:.6f}`\n"
                f"DEX Price ({dex_name}): `${dex_price:.6f}`\n"
                f"Gap: *{gap_percent:.2f}%* ({direction})\n"
                f"24h Volume: ${volume_usd:,.0f}"
            )
            send_telegram_alert(msg)
            alerted += 1
            log.info(f"ALERT sent: {base} gap={gap_percent:.2f}%")

    log.info(f"Scan complete. Checked {checked} tokens, {alerted} alerts sent.")


def main():
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.error("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID env vars set nahi hain. GitHub Secrets check karo.")
        sys.exit(1)

    # GitHub Actions ka free runner ~6 hours max chalta hai per job, aur
    # CoinGecko free rate-limit ki wajah se saare tokens scan karne mein time lagta hai.
    # Time budget ke andar rehne ke liye top N tokens (by volume) scan karte hain.
    # Zyada tokens cover karne ke liye MAX_TOKENS_PER_RUN badha sakte ho.
    max_tokens = int(os.environ.get("MAX_TOKENS_PER_RUN", "150"))

    load_coingecko_symbol_map()
    scan_coinex_vs_dex(max_tokens=max_tokens)


if __name__ == "__main__":
    main()
