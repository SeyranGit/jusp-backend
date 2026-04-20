__all__ = ['db_init', "delete", 'Cleaner']

import asyncio
import logging

from typing import Any
from typing import Optional
from typing import Callable

from datetime import datetime

from sqlalchemy import delete as sql_delete
from sqlalchemy import and_

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio import async_sessionmaker

from app import settings
from app.db.models import Base
from app.utils import time_is_up


type SessionMaker = Callable[[], AsyncSession]


async def db_init(
    drop_all: bool = False
) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
  engine = create_async_engine(
    f"postgresql+psycopg://{settings.DB_USER}:{settings.DB_PASSWORD}"
    f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}",
    echo=False,
    pool_size=50,
    pool_pre_ping=True, # Проверять соединения перед использованием.
    pool_timeout=30,
    max_overflow=5
  )
  async with engine.begin() as connection:
    if drop_all:
      await connection.run_sync(Base.metadata.drop_all)
    await connection.run_sync(Base.metadata.create_all)
  logging.info("База данных инициализирована") # TODO:log
  return engine, async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False
  )


async def delete(model: Optional[Base], session: AsyncSession) -> None:
  if model:
    await session.delete(model)
    await session.commit()


class Cleaner:
  def __init__(self, session_maker: SessionMaker) -> None:
    self.is_running = False
    self.session_maker = session_maker
    self.task: Optional[asyncio.Task] = None
    self.data: list[tuple[type[Base], datetime, dict[str, Any]]] = []

  def add(
      self,
      model: type[Base],
      expires_at: datetime,
      **conditions: Any
  ) -> None:
    self.data.append((model, expires_at, conditions))

  async def _clean(self) -> None:
    while self.is_running:
      deletions = 0
      async with self.session_maker() as session:
        for model, expires_at, conditions in self.data:
          if time_is_up(expires_at):
            wheres = [
              getattr(model, key) == value
              for key, value in conditions.items()
            ]
            await session.execute(sql_delete(model).where(and_(*wheres)))
            deletions += 1
        if deletions > 0:
          await session.commit()
      await asyncio.sleep(60)

  def stop(self) -> None:
    self.is_running = False

  def run(self) -> asyncio.Task:
    if self.is_running:
      raise RuntimeError()
    self.is_running = True
    self.task = asyncio.create_task(self._clean())
    return self.task
