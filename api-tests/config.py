"""Environment-driven configuration for the API automation suite.

Never hardcode credentials here - all secrets are supplied via environment
variables or a local (git-ignored) .env file.
"""
import os

from dotenv import load_dotenv

load_dotenv()  # loads .env if present; real environment variables always win


class Settings:
    base_url: str = os.environ.get("INVENTREE_BASE_URL", "http://localhost:8080")
    admin_user: str = os.environ.get("INVENTREE_ADMIN_USER", "admin")
    admin_password: str = os.environ.get("INVENTREE_ADMIN_PASSWORD", "")
    readonly_user: str = os.environ.get("INVENTREE_READONLY_USER", "")
    readonly_password: str = os.environ.get("INVENTREE_READONLY_PASSWORD", "")

    @property
    def api_url(self) -> str:
        return f"{self.base_url.rstrip('/')}/api"


settings = Settings()
