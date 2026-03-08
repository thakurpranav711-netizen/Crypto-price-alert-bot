"""
Core bot loop — orchestrates fetching, evaluating, and notifying.
"""

import time
import yaml
import os
from dotenv import load_dotenv

from src.price_fetcher import PriceFetcher
from src.alert_manager import AlertManager
from src.telegram_notifier import TelegramNotifier
from src.utils import setup_logger, now_str


class CryptoAlertBot:
    """Main bot class. Call .run() to start the infinite loop."""

    def __init__(self):
        # ── Load environment variables ──
        load_dotenv()
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.coingecko_api_key = os.getenv("COINGECKO_API_KEY")

        if not self.bot_token or not self.chat_id:
            raise EnvironmentError(
                "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env"
            )

        if not self.coingecko_api_key:
            raise EnvironmentError(
                "COINGECKO_API_KEY must be set in .env — "
                "get a free key at https://www.coingecko.com/en/api"
            )

        # ── Load config files ──
        base = os.path.dirname(os.path.dirname(__file__))

        with open(os.path.join(base, "config", "config.yaml"), "r") as f:
            self.config = yaml.safe_load(f)

        with open(os.path.join(base, "config", "alerts.yaml"), "r") as f:
            alerts_cfg = yaml.safe_load(f)

        self.coins_config = alerts_cfg["coins"]
        self.check_interval = self.config.get("check_interval", 60)
        self.vs_currency = self.config.get("vs_currency", "usd")
        log_level = self.config.get("log_level", "INFO")
        cooldown = self.config.get("alert_cooldown", 300)
        include_24h = self.config.get("include_24h_change", True)

        # ── Initialize components ──
        self.logger = setup_logger(level=log_level)

        self.fetcher = PriceFetcher(
            api_key=self.coingecko_api_key,
            vs_currency=self.vs_currency,
            include_24h_change=include_24h,
            logger=self.logger,
        )

        self.alert_mgr = AlertManager(
            coins_config=self.coins_config,
            cooldown=cooldown,
            logger=self.logger,
        )

        self.notifier = TelegramNotifier(
            bot_token=self.bot_token,
            chat_id=self.chat_id,
            vs_currency=self.vs_currency,
            logger=self.logger,
        )

        self.coin_ids = [c["coin_id"] for c in self.coins_config]
        self.coin_names = [c["name"] for c in self.coins_config]

    # ──────────────────────────────────────────────
    def run(self):
        """Start the continuous monitoring loop."""
        self.logger.info("=" * 50)
        self.logger.info("Crypto Price Alert Bot starting up …")
        self.logger.info(f"Tracking {len(self.coin_ids)} coin(s): {self.coin_ids}")
        self.logger.info(f"Check interval: {self.check_interval}s")
        self.logger.info("=" * 50)

        self.notifier.send_startup_message(self.coin_names)

        while True:
            try:
                self._tick()
            except KeyboardInterrupt:
                self.logger.info("Bot stopped by user (KeyboardInterrupt).")
                break
            except Exception as exc:
                self.logger.exception(f"Unexpected error in main loop: {exc}")

            time.sleep(self.check_interval)

    # ──────────────────────────────────────────────
    def _tick(self):
        """One cycle: fetch → evaluate → alert."""
        self.logger.info(f"Fetching prices … ({now_str()})")

        live_prices = self.fetcher.fetch(self.coin_ids)
        if live_prices is None:
            self.logger.warning("Price fetch returned None — skipping this cycle.")
            return

        for cid, data in live_prices.items():
            self.logger.info(
                f"  {cid}: ${data['price']:,.2f}"
                + (f"  (24h: {data['change_24h']}%)"
                   if data.get("change_24h") is not None else "")
            )

        alerts = self.alert_mgr.evaluate(live_prices)

        if not alerts:
            self.logger.info("No alerts triggered this cycle.")
            return

        for alert in alerts:
            self.logger.warning(
                f"ALERT [{alert.alert_type}] {alert.name} "
                f"@ ${alert.current_price:,.2f}"
            )
            self.notifier.send_alert(alert)