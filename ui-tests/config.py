import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    base_url: str = os.environ.get("INVENTREE_BASE_URL", "http://localhost:8080")
    admin_user: str = os.environ.get("INVENTREE_ADMIN_USER", "admin")
    admin_password: str = os.environ.get("INVENTREE_ADMIN_PASSWORD", "")


settings = Settings()
