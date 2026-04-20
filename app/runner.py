__all__ = ['run']

import sys
import typing
import signal
import asyncio
import traceback

if sys.platform.startswith('win'):
  win_policy = asyncio.WindowsSelectorEventLoopPolicy()
  asyncio.set_event_loop_policy(win_policy)

from sqlalchemy.ext.asyncio import AsyncEngine
from app.log import init_logger


logger = init_logger()


from app.report import report
from app.db.utils import db_init
from app.db.utils import Cleaner
from app.cm import ChannelManager
from app.api.runner import run as api_run


def add_callback(coro: typing.Coroutine) -> None:
  def callback(
      *args: typing.Any,
      **kwargs: typing.Any
  ) -> None:
    asyncio.create_task(coro, name="shutdown")
  signal.signal(signal.SIGINT, callback)
  signal.signal(signal.SIGTERM, callback)


async def exc_wrapper(coro: typing.Coroutine) -> None:
  try:
    await coro
  except Exception:
    logger.error(traceback.format_exc())


async def shutdown(engine: AsyncEngine, imanager: ChannelManager, cleaner: Cleaner) -> None:  
  cleaner.stop()
  await exc_wrapper(imanager.close())
  await exc_wrapper(engine.dispose())
  logger.info("Successful engine.dispose")


async def sleep() -> None:
  await asyncio.sleep(3)


@report(sleep)
async def __run() -> None:
  engine, db_session_maker = await db_init(drop_all=False)
  cleaner = Cleaner(db_session_maker)
  imanager = ChannelManager(db_session_maker)
  add_callback(shutdown(engine, imanager, cleaner))
  cleaner.run()
  await imanager.enable_active_integrations()
  await api_run(db_session_maker, imanager, cleaner)

  for task in asyncio.all_tasks():
    if task.get_name() == "shutdown":
      await task


def run() -> None:
  logger.info('Start asyncio loop')
  try:
    asyncio.run(__run())
    logger.info("Finish")
  finally:
    logger.info("Finish")
