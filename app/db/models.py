__all__ = [
  "Base",
  "Token",
  "Client",
  "Integration",
  "TokenType",
  "ChannelType",
  "ChannelStatus"
]

from app import settings

from typing import Optional
from typing import Any

from enum import Enum
from datetime import datetime
from datetime import timezone

from sqlalchemy import String
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import JSON
from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship
from sqlalchemy.ext.mutable import MutableDict


class ChannelType(Enum):
  INPUT = 'input'
  OUTPUT = 'output'


class ChannelStatus(Enum):
  ACTIVE = 'active'
  INACTIVE = 'inactive'


class Base(DeclarativeBase): ...


class AvitoOAuthState(Base):
  __tablename__ = "avito_oauth_state"

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  assistant_id: Mapped[int] = mapped_column(nullable=False)
  state: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
  expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
  redirect_url: Mapped[str] = mapped_column(nullable=True)
  delay: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

  client_id: Mapped[int] = mapped_column(ForeignKey("client.id"), nullable=False)
  client: Mapped['Client'] = relationship('Client', back_populates='avito_oauth_states')

  def is_expired(self) -> bool:
    return datetime.now(tz=timezone.utc) >= self.expires_at


class Channel(Base):
  __tablename__ = "channel"

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  hash: Mapped[str] = mapped_column(nullable=False)
  name: Mapped[str] = mapped_column(nullable=False)
  status: Mapped[ChannelStatus] = mapped_column(nullable=False, default=ChannelStatus.INACTIVE)
  type: Mapped[ChannelType] = mapped_column(nullable=False)
  model: Mapped[str] = mapped_column(nullable=False, default=settings.LLM_DEFAULT_MODEL)
  uniqueness: Mapped[str] = mapped_column(nullable=False, unique=True)

  user_data: Mapped[dict] = mapped_column(MutableDict.as_mutable(JSON), nullable=False)
  system_data: Mapped[dict] = mapped_column(MutableDict.as_mutable(JSON), nullable=False)

  chat_types: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

  assistant_id: Mapped[int] = mapped_column(ForeignKey("assistant.id"), nullable=False)
  assistant: Mapped['Assistant'] = relationship("Assistant", back_populates="channels", lazy='joined')


class Assistant(Base):
  __tablename__ = "assistant"

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  hash: Mapped[str] = mapped_column(nullable=False)
  name: Mapped[str] = mapped_column(nullable=False)

  context_size: Mapped[int] = mapped_column(nullable=False, default=settings.DEFAULT_CONTEXT_SIZE)
  read_delay: Mapped[int] = mapped_column(nullable=False, default=settings.DEFAULT_READ_DELAY)
  answer_delay: Mapped[int] = mapped_column(nullable=False, default=settings.DEFAULT_ANSWER_DELAY)
  prompt: Mapped[Optional[str]] = mapped_column(nullable=True)
  raw_prompt: Mapped[MutableDict[str, Any]] = mapped_column(MutableDict.as_mutable(JSON), default=MutableDict, nullable=True)

  target_data: Mapped[Optional[list[dict]]] = mapped_column(JSON, nullable=True)

  client_id: Mapped[int] = mapped_column(ForeignKey("client.id"), nullable=False)
  client: Mapped['Client'] = relationship("Client", back_populates="assistants")
  channels: Mapped[list[Channel]] = relationship(
    "Channel",
    back_populates="assistant",
    cascade="all, delete-orphan",
    lazy='joined'
  )


class RefreshToken(Base):
  __tablename__ = 'refresh_token'

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  refresh_token_hash: Mapped[str] = mapped_column(unique=True, nullable=False)
  expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
  client_id: Mapped[int] = mapped_column(ForeignKey('client.id'), nullable=False)
  client: Mapped['Client'] = relationship('Client', back_populates='tokens')

  def is_expired(self) -> bool:
    return datetime.now(tz=timezone.utc) >= self.expires_at


class Client(Base):
  __tablename__ = 'client'
  __table_args__ = (
    Index("idx_client_email", "email", unique=True),
    Index("idx_username", "username", unique=True),
    Index("idx_verification_code", "verification_code", unique=True)
  )

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  username: Mapped[str] = mapped_column(nullable=False, unique=True)
  email: Mapped[str] = mapped_column(nullable=False, unique=True)
  password_hash: Mapped[str] = mapped_column(nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.now(tz=timezone.utc))
  auth_delay: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
  is_verified: Mapped[bool] = mapped_column(nullable=False)
  verification_code: Mapped[Optional[str]] = mapped_column(nullable=True)
  verification_expires: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

  tokens: Mapped[list[RefreshToken]] = relationship(
    'RefreshToken',
    back_populates='client',
    cascade='all, delete-orphan'
  )
  avito_oauth_states: Mapped[list[AvitoOAuthState]] = relationship(
    'AvitoOAuthState',
    back_populates='client',
    cascade='all, delete-orphan'
  )
  assistants: Mapped[list[Assistant]] = relationship(
    "Assistant",
    back_populates='client',
    cascade='all, delete-orphan',
    lazy='joined'
  )

  def is_expired_vc(self) -> bool:
    if self.verification_expires:
      return datetime.now(tz=timezone.utc) >= self.verification_expires
    # TODO: return
    return True
