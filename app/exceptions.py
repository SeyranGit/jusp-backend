__all__ = ["InactivePollerError"]


class InactivePollerError(Exception):
  def __init__(self, method: str) -> None:
    super().__init__(
      f"The puller is not running. Before calling method "
      f"'{method}', call AvitoInputPoller.run_poller()"
    )
