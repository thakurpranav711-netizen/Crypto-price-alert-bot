"""
Compares live prices against configured targets and decides which alerts to fire.
"""

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Alert:
    """Represents a single alert that should be sent."""
    coin_id: str
    name: str
    current_price: float
    alert_type: str            # "HIGH", "LOW", or "PCT_CHANGE"
    target_value: float        # threshold that was crossed
    pct_change: Optional[float] = None   # % change since last check
    change_24h: Optional[float] = None   # 24h change from CoinGecko


class AlertManager:
    """
    Tracks previous prices and last-alert timestamps.
    Returns a list of Alert objects each cycle.
    """

    def __init__(self, coins_config: list, cooldown: int = 300, logger=None):
        """
        coins_config: list of dicts from alerts.yaml
        cooldown: seconds to suppress duplicate alerts per coin+type
        """
        self.coins = {c["coin_id"]: c for c in coins_config}
        self.cooldown = cooldown
        self.logger = logger

        # coin_id -> last known price (for % change between checks)
        self.previous_prices: Dict[str, float] = {}

        # (coin_id, alert_type) -> last alert unix timestamp
        self.last_alert_time: Dict[tuple, float] = {}

    def evaluate(self, live_prices: Dict[str, dict]) -> List[Alert]:
        """
        Compare every tracked coin's live price against its targets.
        Returns a list of Alert objects that should be sent.
        """
        alerts: List[Alert] = []
        now = time.time()

        for coin_id, coin_cfg in self.coins.items():
            price_data = live_prices.get(coin_id)
            if price_data is None:
                continue

            current_price = price_data["price"]
            change_24h = price_data.get("change_24h")
            name = coin_cfg["name"]
            high = coin_cfg.get("high_target")
            low = coin_cfg.get("low_target")
            pct_threshold = coin_cfg.get("pct_change_alert")

            # ── Percentage change since last check ──
            pct_change = None
            prev = self.previous_prices.get(coin_id)
            if prev is not None and prev != 0:
                pct_change = round(((current_price - prev) / prev) * 100, 2)

            # ── HIGH target ──
            if high is not None and current_price >= high:
                if self._can_alert(coin_id, "HIGH", now):
                    alerts.append(Alert(
                        coin_id=coin_id,
                        name=name,
                        current_price=current_price,
                        alert_type="HIGH",
                        target_value=high,
                        pct_change=pct_change,
                        change_24h=change_24h,
                    ))
                    self.last_alert_time[(coin_id, "HIGH")] = now

            # ── LOW target ──
            if low is not None and current_price <= low:
                if self._can_alert(coin_id, "LOW", now):
                    alerts.append(Alert(
                        coin_id=coin_id,
                        name=name,
                        current_price=current_price,
                        alert_type="LOW",
                        target_value=low,
                        pct_change=pct_change,
                        change_24h=change_24h,
                    ))
                    self.last_alert_time[(coin_id, "LOW")] = now

            # ── Percentage swing alert ──
            if (pct_threshold is not None
                    and pct_change is not None
                    and abs(pct_change) >= pct_threshold):
                if self._can_alert(coin_id, "PCT_CHANGE", now):
                    alerts.append(Alert(
                        coin_id=coin_id,
                        name=name,
                        current_price=current_price,
                        alert_type="PCT_CHANGE",
                        target_value=pct_threshold,
                        pct_change=pct_change,
                        change_24h=change_24h,
                    ))
                    self.last_alert_time[(coin_id, "PCT_CHANGE")] = now

            # Update previous price for next cycle
            self.previous_prices[coin_id] = current_price

        return alerts

    # ──────────────────────────────────────────────
    def _can_alert(self, coin_id: str, alert_type: str, now: float) -> bool:
        """Check cooldown so we don't spam the same alert."""
        key = (coin_id, alert_type)
        last = self.last_alert_time.get(key, 0)
        return (now - last) >= self.cooldown