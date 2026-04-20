__all__ = ['router']

from aiogram import Router
from aiogram.types import Message


router = Router()


@router.message()
async def message_handler(message: Message, poller) -> None:
  await message.answer(await poller.generate_answer(message.text))
