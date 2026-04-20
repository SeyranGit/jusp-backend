__all__ = ['init_logger']

import typing
import logging.handlers

from app import settings


def loggers(*modnames: str) -> typing.Callable[[logging.LogRecord], bool]:
  def filter(record: logging.LogRecord) -> bool:
    if record.name in modnames:
      return True
    return False
  return filter


def create_log_file_handler(path: str, format: str, filter: typing.Callable) -> logging.FileHandler:
  handler = logging.handlers.RotatingFileHandler(
    path,
    maxBytes=settings.LOGFILE_SIZE,
    backupCount=settings.LOG_BACKUP_COUNT,
    encoding='UTF-8'
  )
  handler.addFilter(filter)
  handler.setFormatter(logging.Formatter(format))
  return handler


def init_logger() -> logging.RootLogger:
  root_logger = logging.getLogger()
  root_logger.setLevel(settings.LOGLEVEL)
  for logger_name, paths in settings.LOGGING.items():
    for path, active in paths:
      if active:
        root_logger.addHandler(
          create_log_file_handler(
            path, settings.LOGFORMAT, loggers(logger_name)
          )
        )
  return typing.cast(logging.RootLogger, root_logger)
