"""設備 ORM model。"""
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String(100))
    # 設備類型:fan / light ...(見 schemas/capabilities.py)
    type: Mapped[str] = mapped_column(String(50), index=True)
    # 通訊協議:xiaomi-miio ...(見 adapters/registry.py)
    protocol: Mapped[str] = mapped_column(String(50), index=True)
    # 各協議自訂的連線設定:MQTT 存 topic 相關;miIO 存 ip/token
    connection_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
