"""Persistent storage for Telegram users' encrypted API tokens."""

from pathlib import Path
import sqlite3
import time

from cryptography.fernet import Fernet, InvalidToken


class TokenStore:
    """Keep API access tokens in the bot's private SQLite database."""

    def __init__(self, database_path: str, encryption_key: str):
        self.database_path = Path(database_path)
        self.cipher = Fernet(encryption_key.encode("ascii"))
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_database()

    def initialize_database(self) -> None:
        with self.connect() as database:
            database.execute(
                """
                CREATE TABLE IF NOT EXISTS access_tokens (
                    telegram_id INTEGER PRIMARY KEY,
                    access_token TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                )
                """
            )

    def connect(self) -> sqlite3.Connection:
        database = sqlite3.connect(self.database_path, timeout=10)
        database.execute("PRAGMA journal_mode=WAL")
        database.execute("PRAGMA busy_timeout=10000")
        return database

    def get_valid_token(
        self, telegram_id: int, renewal_window_seconds: int = 600
    ) -> str | None:
        with self.connect() as database:
            result = database.execute(
                """
                SELECT access_token, expires_at
                FROM access_tokens
                WHERE telegram_id = ?
                """,
                (telegram_id,),
            ).fetchone()

        if result is None:
            return None

        encrypted_token, expires_at = result
        if expires_at <= int(time.time()) + renewal_window_seconds:
            return None

        try:
            return self.cipher.decrypt(
                encrypted_token.encode("ascii")
            ).decode("utf-8")
        except InvalidToken:
            self.delete_token(telegram_id)
            return None

    def save_token(
        self, telegram_id: int, access_token: str, expires_in: int
    ) -> None:
        current_time = int(time.time())
        expires_at = current_time + expires_in
        encrypted_token = self.cipher.encrypt(
            access_token.encode("utf-8")
        ).decode("ascii")
        with self.connect() as database:
            database.execute(
                """
                INSERT INTO access_tokens (
                    telegram_id, access_token, expires_at, updated_at
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    access_token = excluded.access_token,
                    expires_at = excluded.expires_at,
                    updated_at = excluded.updated_at
                """,
                (telegram_id, encrypted_token, expires_at, current_time),
            )

    def delete_token(self, telegram_id: int) -> None:
        with self.connect() as database:
            database.execute(
                "DELETE FROM access_tokens WHERE telegram_id = ?",
                (telegram_id,),
            )
