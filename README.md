# 🪙 Crypto Price Alert Bot

A Python bot that tracks cryptocurrency prices in real-time using the
**CoinGecko API** and sends instant **Telegram alerts** when your
configured price targets are hit.

---

## Features

| Feature | Details |
|---|---|
| Multi-coin tracking | Bitcoin, Ethereum, Solana — or any CoinGecko-listed coin |
| High & Low targets | Get alerted on breakouts **and** dips |
| % Swing detection | Alert when price moves ±N% between checks |
| Cooldown system | No duplicate spam — configurable suppression window |
| 24h change data | Included in every alert message |
| Separate messages | Each coin fires its own Telegram notification |
| File-based config | Easy YAML files — no code changes needed |

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/your-user/crypto-price-alert-bot.git
cd crypto-price-alert-bot
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt