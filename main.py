#!/usr/bin/env python3
"""
Crypto Price Alert Bot — Entry Point
Run:  python main.py
"""

from src.bot import CryptoAlertBot


def main():
    bot = CryptoAlertBot()
    bot.run()


if __name__ == "__main__":
    main()