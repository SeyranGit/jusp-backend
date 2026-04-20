__all__ = ["get_assist_by_hash", "get_channel_by_hash"]

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Assistant
from app.db.models import Channel


async def get_assist_by_hash(
    session: AsyncSession,
    hash: str,
    client_id: int
) -> Optional[Assistant]:
  assistant = await session.scalar(select(Assistant).where(Assistant.hash == hash))
  if assistant and assistant.client_id == client_id:
    return assistant
  return None


async def get_channel_by_hash(
    session: AsyncSession,
    hash: str,
    client_id: int
) -> Optional[Channel]:
  channel = await session.scalar(select(Channel).where(Channel.hash == hash))
  if channel and channel.assistant.client_id == client_id:
    return channel
  return None
