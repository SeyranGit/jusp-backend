__all__ = ['LockManager', 'sync']

import asyncio

from typing import Coroutine
from typing import Callable
from typing import Optional
from typing import Hashable
from typing import Any

from inspect import signature
from inspect import Signature

from functools import wraps
from weakref import WeakValueDictionary


class LockManager:
  __slots__ = ('_locks',)

  def __init__(self) -> None:
    self._locks: WeakValueDictionary[Hashable, asyncio.Lock] = WeakValueDictionary()

  def get_lock(self, obj: Hashable) -> asyncio.Lock:
    if (lock := self._locks.get(obj)) is None:
      lock = asyncio.Lock()
      self._locks[obj] = lock
    return lock


# TODO: При асинхронных запросах происходит утечка памяти
type Coro[RT] = Coroutine[Any, Any, RT]
global_locks: WeakValueDictionary[Any, asyncio.Lock] = WeakValueDictionary()


def get_locks(global_: bool = False) -> WeakValueDictionary:
  if global_:
    return global_locks
  return WeakValueDictionary()


async def create_lock() -> asyncio.Lock:
  lock = asyncio.Lock()
  await lock.acquire()
  return lock


async def wait(lock: Optional[asyncio.Lock]) -> None:
  if lock and lock.locked():
    await lock.acquire()
    lock.release()


def get_arg(sig: Signature, arg_name: str, *args: Any, **kwargs: Any) -> Any:
  bound_args = sig.bind(*args, **kwargs)
  bound_args.apply_defaults()
  return bound_args.arguments.get(arg_name)


def sync[RT, **P](
    arg_name: str,
    fields: list[str] = [],
    global_sync: bool = False
) -> Callable[[Callable[P, Coro[RT]]], Callable[P, Coro[RT]]]:
  def deco(func: Callable[P, Coro[RT]]) -> Callable[P, Coro[RT]]:
    sig = signature(func)
    locks: WeakValueDictionary[Any, asyncio.Lock] = get_locks(global_sync)

    def gaal(your_lock: asyncio.Lock, value: Any) -> Optional[asyncio.Lock]:
      lock = locks.get(value)
      locks[value] = your_lock
      return lock

    @wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> RT:
      data = get_arg(sig, arg_name, *args, **kwargs)
      my_lock = await create_lock()
      if not fields:
        await wait(gaal(my_lock, data))
      else:
        for field in fields:
          await wait(gaal(my_lock, getattr(data, field)))
      try:
        result = await func(*args, **kwargs)
      finally:
        my_lock.release()
      return result
    return wrapper
  return deco
