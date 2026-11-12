"""Authenticated HTTP client for the Habit Tracker API."""

import requests

from telegram_bot.storage.token_store import TokenStore


class HabitApiClient:
    """Issue, persist, renew, and use Telegram users' API tokens."""

    def __init__(
        self,
        api_url: str,
        bot_shared_secret: str,
        timezone: str,
        token_store: TokenStore,
    ):
        self.api_url = api_url.rstrip("/")
        self.bot_shared_secret = bot_shared_secret
        self.timezone = timezone
        self.token_store = token_store

    def issue_access_token(self, telegram_id: int) -> str:
        response = requests.post(
            f"{self.api_url}/auth/telegram",
            json={
                "telegram_id": telegram_id,
                "timezone": self.timezone,
            },
            headers={"X-Bot-Secret": self.bot_shared_secret},
            timeout=10,
        )
        response.raise_for_status()
        token_data = response.json()
        access_token = token_data["access_token"]
        self.token_store.save_token(
            telegram_id,
            access_token,
            token_data["expires_in"],
        )
        return access_token

    def get_access_token(self, telegram_id: int) -> str:
        saved_token = self.token_store.get_valid_token(telegram_id)
        if saved_token is not None:
            return saved_token
        return self.issue_access_token(telegram_id)

    def request(
        self,
        method: str,
        path: str,
        telegram_id: int,
        **kwargs,
    ):
        response = requests.request(
            method,
            f"{self.api_url}{path}",
            headers={
                "Authorization": f"Bearer {self.get_access_token(telegram_id)}"
            },
            timeout=10,
            **kwargs,
        )
        if response.status_code == 401:
            self.token_store.delete_token(telegram_id)
            response = requests.request(
                method,
                f"{self.api_url}{path}",
                headers={
                    "Authorization": (
                        f"Bearer {self.get_access_token(telegram_id)}"
                    )
                },
                timeout=10,
                **kwargs,
            )
        response.raise_for_status()
        return response.json() if response.content else None
