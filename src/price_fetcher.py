"""
Fetches real-time cryptocurrency prices from the CoinGecko API.
"""

import requests
from typing import Dict, List, Optional

COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"


class PriceFetcher:
    """
    Calls CoinGecko /simple/price for a batch of coin IDs in a single request.
    """

    def __init__(self, api_key: str, vs_currency: str = "usd",
                 include_24h_change: bool = True, logger=None):
        self.api_key = api_key
        self.vs_currency = vs_currency.lower()
        self.include_24h_change = include_24h_change
        self.logger = logger

        # ── API key goes in the request headers ──
        self.headers = {
            "accept": "application/json",
            "x-cg-demo-api-key": self.api_key,
        }

    def fetch(self, coin_ids: List[str]) -> Optional[Dict[str, dict]]:
        """
        Fetch prices for all given coin_ids in one HTTP call.
        Returns None on failure so the caller can skip the cycle gracefully.
        """
        url = f"{COINGECKO_BASE_URL}/simple/price"

        params = {
            "ids": ",".join(coin_ids),
            "vs_currencies": self.vs_currency,
        }
        if self.include_24h_change:
            params["include_24hr_change"] = "true"

        try:
            response = requests.get(
                url,
                params=params,
                headers=self.headers,
                timeout=15
            )
            response.raise_for_status()
            data = response.json()

            result: Dict[str, dict] = {}
            for coin_id in coin_ids:
                coin_data = data.get(coin_id)
                if coin_data is None:
                    if self.logger:
                        self.logger.warning(
                            f"No data returned for '{coin_id}' — check coin ID."
                        )
                    continue

                price = coin_data.get(self.vs_currency)
                change_key = f"{self.vs_currency}_24h_change"
                change_24h = coin_data.get(change_key)

                result[coin_id] = {
                    "price": price,
                    "change_24h": round(change_24h, 2) if change_24h is not None else None,
                }

            return result

        except requests.exceptions.RequestException as exc:
            if self.logger:
                self.logger.error(f"CoinGecko API request failed: {exc}")
            return None