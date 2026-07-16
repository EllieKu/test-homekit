"""應用程式設定,全部必填,由 backend/.env 或環境變數提供(前綴 HOMEKIT_)。
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env 固定放在 backend/ 下,不受啟動時工作目錄影響
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HOMEKIT_", env_file=_ENV_FILE, extra="ignore")

    database_url: str
    mqtt_host: str
    mqtt_port: int = Field(ge=1, le=65535)
    mqtt_topic_prefix: str
    mqtt_reconnect_interval: float = Field(gt=0)
    miio_poll_interval: float = Field(gt=0)
    cors_origins: list[str]


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        raise RuntimeError(
            f"設定載入失敗,請確認 {_ENV_FILE} 存在且變數完整(範本:backend/.env.example)"
        ) from exc
