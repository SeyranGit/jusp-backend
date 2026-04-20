__all__ = ['TelegramBotInputPoller']

import asyncio
from typing import Optional
from aiogram import (
  Bot,
  Dispatcher
)
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from app.channels.input.telegram.handlers.start import router as start_router
from app.channels.input.telegram.handlers.messages import router as message_router


class TelegramBotInputPoller:
  def __init__(self, token: str) -> None:
    self.task: Optional[asyncio.Task] = None
    self.dp = Dispatcher()
    self.bot = Bot(
      token, 
      default=DefaultBotProperties(
        parse_mode=ParseMode.MARKDOWN
      )
    )

  def configure_dispatcher(self) -> None:
    self.dp.workflow_data['poller'] = self
    self.dp.include_router(start_router)
    self.dp.include_router(message_router)

  async def generate_answer(self) -> str:
    return 'Hello, world!'

  async def stop_polling(self) -> None:
    self.dp.shutdown()
    await self.bot.session.close()
    if self.task:
      self.task.cancel()

  async def _run_polling(self) -> None:
    self.configure_dispatcher()
    await self.bot.delete_webhook(drop_pending_updates=True)
    await self.dp.start_polling(self.bot, polling_timeout=50)

  async def run_polling(self) -> None:
    self.task = asyncio.create_task(self._run_polling())
