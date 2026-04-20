__all__ = [
  "time_is_up",
  "get_timedelta",
  "get_hash",
  "sleep",
  "xsleep"
]

import asyncio
import hashlib
import time

from typing import Awaitable

from datetime import datetime
from datetime import timedelta
from datetime import timezone


def time_is_up(time: datetime) -> bool:
  return datetime.now(tz=timezone.utc) >= time


def time_difference(past: float) -> float:
  return time.time() - past


def get_timedelta(days: float = 0.0, minutes: float = 0.0, seconds: float = 0.0) -> datetime:
  now = datetime.now(tz=timezone.utc)
  return now + timedelta(days=days, minutes=minutes, seconds=seconds)


def get_hash(token: str) -> str:
  return hashlib.sha256(token.encode('UTF-8')).hexdigest()


async def sleep(delay: float) -> None:
  if delay <= 0:
    return
  await asyncio.sleep(delay)


async def xsleep(before: float, after: float, action: Awaitable) -> None:
  past = time.time()
  await sleep(before)
  await action
  now = time.time()
  await sleep(after - (now - past))
