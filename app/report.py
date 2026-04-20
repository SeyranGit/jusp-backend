__all__ = ["send", "report", "ReporterCreatorType"]

import asyncio
import traceback
import functools
import aiogram
import logging

from typing import Any
from typing import Callable
from typing import Coroutine
from typing import Optional
from typing import NoReturn

from app import settings


logger = logging.getLogger(settings.ROOT_LOGGER)
client = aiogram.Bot(settings.TELEGRAM_EXCEPTION_BOT_TOKEN)


async def send(traceback_string: str, filename: str) -> None:
  logger.info("Sending of exception report has started.")
  document = aiogram.types.BufferedInputFile(traceback_string.encode(), filename)
  await client.send_document(
    chat_id=settings.TELEGRAM_CHAT_ID,
    message_thread_id=settings.TELEGRAM_CHAT_THREAD_ID,
    document=document
  )


type CallbackType = Optional[Callable[..., Coroutine]]
type ReporterCreatorType = Callable[[Callable], Callable]


async def call_raise(callback: Coroutine, exc: BaseException) -> NoReturn:
  await callback
  raise exc


def report(callback: CallbackType = None, bound: bool = False) -> ReporterCreatorType:
  def report_deco(func: Callable) -> Callable:
    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any: 
      try:
        result = await func(*args, **kwargs)
        return result
      except Exception as exc:
        exception = exc
        traceback_string = traceback.format_exc()
        asyncio.create_task(send(traceback_string, f"{exc.__class__.__name__}.txt"))
      if callback:
        if bound:
          await call_raise(callback(args[0]), exception)
        await call_raise(callback(), exception)
      raise exception
    return wrapper
  return report_deco
