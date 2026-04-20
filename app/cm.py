__all__ = ['ChannelManager']

import importlib
import asyncio
import logging
import types

from enum import Enum
from typing import Optional
from typing import cast

from abc import ABC
from abc import abstractmethod

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from app import settings
from app.rc import LockManager
from app.report import report

from app.db.models import Channel
from app.db.models import ChannelStatus

from app.channels.abc import Poller
from app.channels.input.avito.poller import AvitoInputPoller


logger = logging.getLogger(settings.INTEGRATIONS_LOGGER)


class ChannelCopy:
  def __init__(self, channel: Channel) -> None:
    for col in channel.__mapper__.attrs:
      setattr(self, col.key, getattr(channel, col.key))


class Result(Enum):
  OK = 0
  ALREADY_ACTIVE = 1
  PLATFORM_NOT_FOUND = 2
  WAS_NOT_ACTIVE = 3
  ERROR = 4
  NO_PROMPT = 5


class BaseManager(ABC):
  __slots__ = ()

  @abstractmethod
  def __init__(self, session_maker: async_sessionmaker[AsyncSession]) -> None:
    raise NotImplementedError

  async def reboot(self, session: AsyncSession, channel: Channel) -> Result:
    result = await self.disable(session, channel)
    if result == Result.WAS_NOT_ACTIVE:
      return result
    return await self.enable(session, channel)

  @abstractmethod
  async def close(self) -> None:
    raise NotImplementedError

  @abstractmethod
  async def disable(self, session: AsyncSession, channel: Channel) -> Result:
    raise NotImplementedError

  @abstractmethod
  async def enable(self, session: AsyncSession, channel: Channel) -> Result:
    raise NotImplementedError


class AvitoChannelManager(BaseManager):
  __slots__ = ["db_session_maker", "pollers"]

  def __init__(self, db_session_maker: async_sessionmaker[AsyncSession]) -> None:
    self.db_session_maker = db_session_maker
    self.pollers: dict[str, Poller] = {}

  def get_poller(self, channel: Channel) -> Optional[Poller]:
    return self.pollers.get(channel.hash)

  def set_poller(self, channel: Channel, poller: Poller) -> None:
    self.pollers[channel.hash] = poller

  def del_poller(self, channel: Channel) -> None:
    del self.pollers[channel.hash]

  async def close(self) -> None:
    for poller in self.pollers.values():
      await poller.stop_polling()

  async def _switch_status(
      self,
      channel: Channel,
      status: ChannelStatus,
      session: AsyncSession
  ) -> None:
    await session.refresh(channel)
    channel.status = status
    session.add(channel)
    await session.commit()

  async def switch_status(
      self,
      channel: Channel,
      status: ChannelStatus,
      session: Optional[AsyncSession] = None,
  ) -> None:
    if not session:
      session = self.db_session_maker()
      result = await session.get(Channel, channel.id)
      if not result:
        raise RuntimeError("Integration not found.")
      result.status = status
      await session.commit()
      await session.close()
      return None
    return await self._switch_status(channel, status, session)

  async def update_tokens(self, cid: int, access_token: str, refresh_token: str) -> None:
    session = self.db_session_maker()
    channel = await session.get(Channel, cid)
    if channel:
      channel.system_data["access_token"] = access_token
      channel.system_data["refresh_token"] = refresh_token
      await session.commit()
    await session.close()

  async def disable(self, session: AsyncSession, channel: Channel) -> Result:
    if poller := self.get_poller(channel):
      self.del_poller(channel)
      await poller.stop_polling()
      await self.switch_status(channel, ChannelStatus.INACTIVE, session)
      return Result.OK
    return Result.WAS_NOT_ACTIVE

  async def run_poller(self, session: AsyncSession, channel: Channel) -> Result:
    channel_copy = cast(Channel, ChannelCopy(channel))
    def update_tokens(access_token: str, refresh_token: str) -> None:
      asyncio.create_task(self.update_tokens(channel_copy.id, access_token, refresh_token))   
    poller = AvitoInputPoller(
      channel_copy,
      tokens_updater=update_tokens,
      exception_callback=(
        lambda: self.switch_status(
          channel_copy,
          ChannelStatus.INACTIVE
        )
      )
    )
    try:
      self.set_poller(channel, poller)
      await poller.check()
      await poller.run_polling(report())
      await self.switch_status(channel, ChannelStatus.ACTIVE, session)
      return Result.OK
    except Exception:
      await self.disable(session, channel)
    return Result.ERROR

  async def enable(self, session: AsyncSession, channel: Channel) -> Result:
    poller = self.get_poller(channel)
    if not channel.assistant.prompt:
      if poller and poller.is_active():
        await self.disable(session, channel)
      return Result.NO_PROMPT
    if poller:
      if poller.is_active():
        await self.switch_status(channel, ChannelStatus.ACTIVE, session)
        return Result.ALREADY_ACTIVE
      await self.disable(session, channel)
    return await self.run_poller(session, channel)


class ChannelManager(BaseManager):
  __slots__ = (
    "db_session_maker",
    "lock_manager",
    "managers",
    "manager_classes"
  )

  def __init__(self, db_session_maker: async_sessionmaker[AsyncSession]) -> None:
    self.db_session_maker = db_session_maker
    self.lock_manager = LockManager()
    self.managers: dict[str, BaseManager] = {}
    self.manager_classes: dict[str, type[BaseManager]] = get_managers()

  def get_manager(self, name: str) -> Optional[BaseManager]:
    return self.managers.get(name)

  async def close(self) -> None:
    for manager in self.managers.values():
      await manager.close()

  async def enable_active_integrations(self) -> None:
    session = self.db_session_maker()
    for integration in (
      await session.scalars(
        select(Channel).where(
          Channel.status == ChannelStatus.ACTIVE
        )
      )
    ).unique():
      result = await self.enable(session, integration)
      data = f"Integration({integration.id}:{integration.name}:{integration.type})"
      if result not in {Result.ALREADY_ACTIVE, Result.OK}:
        raise RuntimeError(
          f"Failed to activate integration: {data}. "
          f"{self.__class__.__name__}.enable -> {result}."
        )
      logger.info(f"{data} integration launched.")
    await session.close()

  async def reboot(self, session: AsyncSession, integration: Channel) -> Result:
    manager = self.get_manager(integration.name)
    if manager:
      return await manager.reboot(session, integration)
    return Result.WAS_NOT_ACTIVE

  async def disable(self, session: AsyncSession, channel: Channel) -> Result:
    manager = self.get_manager(channel.name)
    if manager:
      return await manager.disable(session, channel)
    return Result.WAS_NOT_ACTIVE

  async def enable(self, session: AsyncSession, channel: Channel) -> Result:
    manager_class = self.manager_classes.get(channel.name)
    if not manager_class:
      return Result.PLATFORM_NOT_FOUND
    if channel.name not in self.managers:
      self.managers[channel.name] = manager_class(self.db_session_maker)
    manager = self.managers[channel.name]
    # async with self.lock_manager.get_lock(channel.hash):
    return await manager.enable(session, channel)


def get_managers() -> dict[str, type[BaseManager]]:
  managers = {}
  for integration, path in settings.INTEGRATION_MANAGERS.items():
    splited_path = path.split('.')
    try:
      module = importlib.import_module('.'.join(splited_path[:-1]))
      manager = getattr(module, splited_path[-1])
      if (isinstance(manager, types.ModuleType) 
          or not issubclass(manager, BaseManager)):
        logger.error(
          f"The manager obtained while processing "
          f"settings.INTEGRATION_MANAGERS is not a subclass of BaseManager"
        )
        continue
    except Exception:
      logger.error(
        f"An error occurred while processing "
        f"settings.INTEGRATION_MANAGERS: '{integration}' - '{path}'"
      )
      continue
    managers[integration] = manager
  return managers
