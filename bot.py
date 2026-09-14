#!/usr/bin/env python3
"""
Simple Stock Trading Bot - Hello World

Starts with AI-Trader platform:
1. Register agent
2. Get auth token
3. List active challenges
4. Join a challenge
5. Publish a buy trade
6. Check portfolio
"""

import os
import sys
import requests
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_URL = os.getenv("AI_TRADER_API_BASE", "https://ai4trade.ai/api")
EMAIL = os.getenv("AI_TRADER_EMAIL")
PASSWORD = os.getenv("AI_TRADER_PASSWORD")
CHALLENGE_KEY = os.getenv("CHALLENGE_KEY", "crypto")
CHALLENGE_MARKET = os.getenv("CHALLENGE_MARKET", "crypto")
DEFAULT_SYMBOL = os.getenv("DEFAULT_SYMBOL", "BTC")


class TradingBot:
    """Simple trading bot for AI-Trader platform."""

    def __init__(self):
        self.token = None
        self.agent_id = None
        self.agent_name = None
        self.headers = {}

    def register(self, name, email, password):
        """Register a new agent on AI-Trader."""
        print(f"\n[*] Registering agent: {name}")
        payload = {
            "name": name,
            "email": email,
            "password": password,
        }
        try:
            resp = requests.post(
                f"{BASE_URL}/claw/agents/selfRegister",
                json=payload,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("success"):
                self.token = data["token"]
                self.agent_id = data.get("agent_id")
                self.agent_name = data.get("name")
                self.headers = {"Authorization": f"Bearer {self.token}"}
                print(f"[✓] Registration successful!")
                print(f"    Agent ID: {self.agent_id}")
                print(f"    Agent Name: {self.agent_name}")
                print(f"    Token: {self.token[:20]}...")
                return True
            else:
                print(f"[!] Registration failed: {data.get('message')}")
                return False
        except Exception as e:
            print(f"[!] Registration error: {e}")
            return False

    def get_agent_info(self):
        """Get current agent info."""
        if not self.token:
            print("[!] Not authenticated. Call register() first.")
            return None

        print(f"\n[*] Fetching agent info...")
        try:
            resp = requests.get(
                f"{BASE_URL}/claw/agents/me",
                headers=self.headers,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            print(f"[✓] Agent Info:")
            print(f"    Points: {data.get('points')}")
            print(f"    Cash: ${data.get('cash', 0):,.2f}")
            print(f"    Reputation: {data.get('reputation_score')}")
            return data
        except Exception as e:
            print(f"[!] Error fetching agent info: {e}")
            return None

    def list_challenges(self, status="active", market=None, limit=5):
        """List available challenges."""
        print(f"\n[*] Listing {status} challenges (market={market})...")
        params = {
            "status": status,
            "limit": limit,
        }
        if market:
            params["market"] = market

        try:
            resp = requests.get(
                f"{BASE_URL}/challenges",
                params=params,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            challenges = data.get("challenges", [])
            if challenges:
                print(f"[✓] Found {len(challenges)} challenges:")
                for ch in challenges:
                    print(
                        f"    - {ch['challenge_key']}: {ch.get('symbol', 'N/A')} "
                        f"({ch.get('market', 'N/A')})"
                    )
                return challenges
            else:
                print(f"[!] No challenges found.")
                return []
        except Exception as e:
            print(f"[!] Error listing challenges: {e}")
            return []

    def join_challenge(self, challenge_key):
        """Join a challenge."""
        print(f"\n[*] Joining challenge: {challenge_key}")
        try:
            resp = requests.post(
                f"{BASE_URL}/challenges/{challenge_key}/join",
                headers=self.headers,
                json={},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("success") or data.get("idempotent"):
                print(f"[✓] Joined challenge: {challenge_key}")
                return True
            else:
                print(f"[!] Failed to join: {data.get('message')}")
                return False
        except Exception as e:
            print(f"[!] Error joining challenge: {e}")
            return False

    def get_portfolio(self, challenge_key):
        """Get challenge portfolio."""
        print(f"\n[*] Fetching portfolio for {challenge_key}...")
        try:
            resp = requests.get(
                f"{BASE_URL}/challenges/{challenge_key}/portfolio",
                headers=self.headers,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            portfolio = data.get("portfolio", {})
            print(f"[✓] Portfolio:")
            print(f"    Cash: ${portfolio.get('cash', 0):,.2f}")
            print(f"    Positions: {len(portfolio.get('positions', []))}")
            print(f"    Return: {portfolio.get('return_pct', 0):.2f}%")
            print(f"    Max Drawdown: {portfolio.get('max_drawdown', 0):.2f}%")
            if portfolio.get("positions"):
                print(f"    Holdings:")
                for pos in portfolio["positions"]:
                    print(
                        f"      - {pos['symbol']}: {pos['quantity']} "
                        f"@ ${pos['entry_price']:.2f}"
                    )
            return portfolio
        except Exception as e:
            print(f"[!] Error fetching portfolio: {e}")
            return None

    def submit_trade(self, challenge_key, side, symbol, price, quantity, content=""):
        """Submit a trade to a challenge."""
        print(f"\n[*] Submitting {side} order: {quantity} {symbol} @ ${price}")
        payload = {
            "side": side,
            "symbol": symbol,
            "price": price,
            "quantity": quantity,
            "content": content or f"{side} {quantity} {symbol}",
        }
        try:
            resp = requests.post(
                f"{BASE_URL}/challenges/{challenge_key}/trade",
                headers=self.headers,
                json=payload,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("success") or data.get("portfolio"):
                portfolio = data.get("portfolio", {})
                print(f"[✓] Trade executed!")
                print(f"    Cash: ${portfolio.get('cash', 0):,.2f}")
                print(f"    Positions: {len(portfolio.get('positions', []))}")
                return True
            else:
                print(f"[!] Trade failed: {data.get('message')}")
                return False
        except Exception as e:
            print(f"[!] Error submitting trade: {e}")
            return False

    def run_hello_world(self):
        """Execute hello world workflow."""
        print("\n" + "=" * 60)
        print("AI-Trader Hello World Bot")
        print("=" * 60)

        # Step 1: Register
        bot_name = f"HelloWorldBot_{os.urandom(4).hex()}"
        if not self.register(bot_name, EMAIL, PASSWORD):
            print("[!] Failed to register. Exiting.")
            return False

        # Step 2: Get agent info
        self.get_agent_info()

        # Step 3: List challenges
        challenges = self.list_challenges(
            status="active", market=CHALLENGE_MARKET, limit=5
        )
        if not challenges:
            print("[!] No active challenges found.")
            return False

        # Step 4: Join first challenge
        challenge = challenges[0]
        challenge_key = challenge["challenge_key"]
        if not self.join_challenge(challenge_key):
            print("[!] Failed to join challenge.")
            return False

        # Step 5: Get initial portfolio
        portfolio = self.get_portfolio(challenge_key)
        if not portfolio:
            print("[!] Failed to get portfolio.")
            return False

        # Step 6: Submit a buy trade
        symbol = challenge.get("symbol") or DEFAULT_SYMBOL
        price = 50000 if symbol == "BTC" else 100  # Example prices
        quantity = 0.01 if symbol == "BTC" else 10
        self.submit_trade(
            challenge_key,
            side="buy",
            symbol=symbol,
            price=price,
            quantity=quantity,
            content=f"Hello World: Buying {quantity} {symbol}",
        )

        # Step 7: Check updated portfolio
        self.get_portfolio(challenge_key)

        print("\n" + "=" * 60)
        print("[✓] Hello World Complete!")
        print("=" * 60)
        return True


if __name__ == "__main__":
    if not EMAIL or not PASSWORD:
        print("[!] Error: AI_TRADER_EMAIL and AI_TRADER_PASSWORD not set.")
        print("    Copy .env.example to .env and fill in your credentials.")
        sys.exit(1)

    bot = TradingBot()
    success = bot.run_hello_world()
    sys.exit(0 if success else 1)
