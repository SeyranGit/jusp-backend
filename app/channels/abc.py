__all__ = ["Poller"]

from abc import ABC
from abc import abstractmethod


class Poller(ABC):
  @abstractmethod
  def is_active(self) -> bool:
    raise NotImplementedError

  @abstractmethod
  async def stop_polling(self) -> None:
    raise NotImplementedError

  @abstractmethod
  async def run_polling(self) -> None:
    raise NotImplementedError
