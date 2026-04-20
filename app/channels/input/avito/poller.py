__all__ = ['AvitoInputPoller']

import asyncio
import logging

from typing import Optional
from typing import Coroutine
from typing import Callable
from typing import Generator
from typing import AsyncGenerator
from typing import Any
from typing import Literal

from app import settings
from app.utils import xsleep
from app.report import report
from app.report import ReporterCreatorType
from app.exceptions import InactivePollerError
from app.db.models import Channel
from app.channels.abc import Poller

from app.llm.client import LLMClient
from app.llm.client import AnswerScheme
from app.llm.api.schemes.request import MessageScheme

from .client import AvitoAPIClient
from .schemes.chats import ChatModel
from .schemes.context import MessageModel


logger = logging.getLogger(settings.INTEGRATIONS_LOGGER)


class AvitoInputPoller(Poller):
  __slots__ = (
    "llm_client",
    "client",
    "channel",
    "polling_interval",
    "exception_callback",
    "_main_task",
    "_active_chats",
    "_answer_tasks",
    "_gen_tasks"
  )

  def __init__(
      self,
      channel: Channel,
      tokens_updater: Optional[Callable[[str, str], Any]] = None,
      exception_callback: Optional[Callable[[], Coroutine]] = None
  ) -> None:
    if (not channel.assistant.prompt
        and not isinstance(channel.assistant.prompt, str)):
      raise RuntimeError("Integration.prompt must not be an empty string.")
    self.polling_interval = settings.DEFAULT_POLLING_INTERVAL
    self.exception_callback = exception_callback
    self.channel = channel
    self.llm_client = LLMClient(channel.assistant.target_data)
    self.client = AvitoAPIClient(
      settings.AVITO["CLIENT_ID"],
      settings.AVITO["CLIENT_SECRET"],
      channel.system_data["access_token"],
      channel.system_data["refresh_token"],
      channel.user_data["id"],
      tokens_updater
    )
    self._main_task: Optional[asyncio.Task] = None
    self._active_chats: set[str] = set()
    self._answer_tasks: dict[str, asyncio.Task] = {}
    self._gen_tasks: set[asyncio.Task] = set()

  def __await__(self) -> Generator:
    if self._main_task:
      return self._main_task.__await__()
    raise InactivePollerError("__await__")

  def is_active(self) -> bool:
    return self._main_task is not None

  def get_role(self, direction: str) -> Literal["user", "assistant"]:
    if direction not in {"in", "out"}:
      raise ValueError("Значение direction должно быть либо 'in' либо 'out'")
    return "user" if direction == "in" else "assistant"

  def compress_context(self, context: list[MessageModel]) -> list[MessageScheme]:
    # TODO: Реализовать поведение при message.type == 'image'
    return [
      MessageScheme(
        role=self.get_role(message.direction),
        content=message.content.text
      )
      for message in reversed(context)
      if message.type == "text" and message.content.text
    ]

  @report()
  async def check(self) -> None:
    await self.client.get_self_account_info()

  async def _answer(self, chat_id: str) -> None:
    gen_task = asyncio.create_task(
      self.llm_client.generate_answer(
        self.channel.model,
        self.channel.assistant.prompt,
        self.compress_context(
          await self.get_context(chat_id)
        )
      )
    )
    await xsleep(
      self.channel.assistant.read_delay,
      self.channel.assistant.answer_delay,
      self.client.read_chat(chat_id)
    )
    answer: AnswerScheme = await gen_task
    print("Is over:", answer.is_over)
    print("Target data:", answer.target_data)
    for message in answer.messages:
      await self.client.send_message(chat_id, message)

  async def answer(self, chat_id: str) -> None:
    try:
      await self._answer(chat_id)
    finally:
      if chat_id in self._active_chats:
        self._active_chats.remove(chat_id)

  async def paginate(
      self,
      size: int,
      max_limit: int,
      callback: Callable[[int, int], Coroutine[Any, Any, bool]]
  ) -> None:
    offset = 0
    while offset < size:
      limit = min(max_limit, size - offset)
      should_continue = await callback(limit, offset)
      if not should_continue:
        break
      offset += limit

  async def get_context(self, chat_id: str) -> list[MessageModel]:
    context = []
    async def callback(limit: int, offset: int) -> bool:
      temp_context = await self.client.get_messages(chat_id, limit, offset)
      if temp_context.messages:
        context.extend(temp_context.messages)
        return True
      return False
    await self.paginate(self.channel.assistant.context_size, settings.AVITO_API_CONTEXT_LIMIT, callback)
    return context

  async def _chats(self) -> AsyncGenerator[ChatModel]:
    if not self.is_active():
      raise InactivePollerError("_chats")
    chats: list[ChatModel] = []
    async def callback(limit: int, offset: int) -> bool:
      response = await self.client.get_chats(
        chat_types=self.channel.chat_types,
        unread_only=True, limit=limit, offset=offset
      )
      if response.chats:
        chats.extend(response.chats)
        return True
      return False
    while self.is_active():
      chats.clear()
      await self.paginate(1000, 100, callback)
      for chat in chats:
        if chat.id not in self._active_chats:
          yield chat
      await asyncio.sleep(self.polling_interval)

  async def _polling(self) -> None:
    try:
      chats = self._chats()
      answer = report()(self.answer)
      async for chat in chats:
        if chat.last_message.direction == "out":
          continue
        self._active_chats.add(chat.id)
        self._answer_tasks[chat.id] = asyncio.create_task(answer(chat.id))
    finally:
      if self.exception_callback:
        await self.exception_callback()
      await self.close()

  async def close(self) -> None:
    for tasks in (self._answer_tasks.values(), self._gen_tasks):
      for task in tasks:
        task.cancel()
    await self.client.close()
    self._active_chats.clear()

  async def stop_polling(self) -> None:
    if self._main_task:
      self._main_task.cancel()
      self._main_task = None
    await self.close()

  async def run_polling(self, reporter: Optional[ReporterCreatorType] = None) -> None:
    if self._main_task:
      await self.stop_polling()
      message = "Polling is already running."
      logger.error(f"{message} Poller: {self}")
      raise RuntimeError(message)
    polling = self._polling
    if reporter:
      polling = reporter(polling)
    self._main_task = asyncio.create_task(polling())
