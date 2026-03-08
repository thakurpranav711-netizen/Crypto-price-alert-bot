"""
Formats alert messages and sends them to Telegram via the Bot API.
"""

import requests
from src.alert_manager import Alert
from src.utils import now_str, format_currency

TELEGRAM_SEND_URL = "https://api.telegram.org/bot{token}/sendMessage"


# ── Emoji mapping ──
EMOJI = {
    "HIGH": "🚀",
    "LOW": "🔻",
    "PCT_CHANGE": "📊",
}


class TelegramNotifier:
    """Sends formatted alert messages to a Telegram chat."""

    def __init__(self, bot_token: str, chat_id: str, vs_currency: str = "usd",
                 logger=None):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.vs_currency = vs_currency.upper()
        self.send_url = TELEGRAM_SEND_URL.format(token=bot_token)
        self.logger = logger

    # ──────────────────────────────────────────────
    def send_alert(self, alert: Alert) -> bool:
        """Build a rich message for one alert and send it. Returns True on success."""
        message = self._build_message(alert)
        return self._send(message)

    # ──────────────────────────────────────────────
    def send_startup_message(self, coin_names: list) -> bool:
        """Send a one-time message when the bot starts."""
        lines = [
            "✅ *Crypto Alert Bot Started*",
            "",
            f"⏱ Tracking *{len(coin_names)}* coin(s):",
        ]
        for name in coin_names:
            lines.append(f"  • {name}")
        lines.append("")
        lines.append(f"🕐 {now_str()}")
        return self._send("\n".join(lines))

    # ──────────────────────────────────────────────
    def _build_message(self, alert: Alert) -> str:
        emoji = EMOJI.get(alert.alert_type, "🔔")
        symbol = "$" if self.vs_currency == "USD" else ""

        if alert.alert_type == "HIGH":
            header = f"{emoji} *HIGH ALERT — {alert.name}*"
            target_label = "High Target"
        elif alert.alert_type == "LOW":
            header = f"{emoji} *LOW ALERT — {alert.name}*"
            target_label = "Low Target"
        else:
            direction = "up" if (alert.pct_change and alert.pct_change > 0) else "down"
            header = f"{emoji} *PRICE SWING — {alert.name}* ({direction})"
            target_label = "Swing Threshold"

        lines = [
            header,
            "",
            f"💰 *Current Price:* {format_currency(alert.current_price, symbol)}",
            f"🎯 *{target_label}:* {format_currency(alert.target_value, symbol)}"
            if alert.alert_type != "PCT_CHANGE"
            else f"🎯 *{target_label}:* ±{alert.target_value}%",
        ]

        if alert.pct_change is not None:
            arrow = "▲" if alert.pct_change >= 0 else "▼"
            lines.append(f"📈 *Change (last check):* {arrow} {alert.pct_change}%")

        if alert.change_24h is not None:
            arrow = "▲" if alert.change_24h >= 0 else "▼"
            lines.append(f"📉 *24h Change:* {arrow} {alert.change_24h}%")

        lines.append("")
        lines.append(f"🕐 {now_str()}")

        return "\n".join(lines)

    # ──────────────────────────────────────────────
    def _send(self, text: str) -> bool:
        """POST to Telegram sendMessage API."""
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        try:
            resp = requests.post(self.send_url, json=payload, timeout=10)
            resp.raise_for_status()
            if self.logger:
                self.logger.debug("Telegram message sent successfully.")
            return True
        except requests.exceptions.RequestException as exc:
            if self.logger:
                self.logger.error(f"Telegram send failed: {exc}")
            return False