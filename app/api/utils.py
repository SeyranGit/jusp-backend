__all__ = [
  'create_response',
  'get_state',
  'validate_username',
  'validate_email'
]

from typing import Callable
from typing import Optional
from typing import Any

from fastapi import Request
from fastapi import status
from fastapi.responses import JSONResponse


def create_response(
    ok: bool,
    status_code: int = status.HTTP_200_OK, **kwargs: Any
) -> JSONResponse:
  return JSONResponse(status_code=status_code, content={'ok': ok, **kwargs})


def get_state(name: str) -> Callable[[Request], Any]:
  def getter(request: Request) -> Any:
    return getattr(request.state, name)
  return getter


def validate_username(value: str, raise_: bool = True) -> Optional[str]:
  # TODO: Переписать
  invalid_characters = (
    '\r', '\n', '\t',
    ' ', '.', '^',
    '*', '?', '%',
    '#', '&', '$',
    '@', '!', '~',
    '<', '>', '/',
    '\\', '|', '{',
    '}', '[', ']',
    '(', ')', "'",
    '"', ':', ';'
  )
  for char in invalid_characters:
    if char in value:
      if raise_:
        raise ValueError('Username contains invalid characters.')
      return None
  return value


def validate_email(string: str, raise_: bool = True) -> Optional[str]:
  result = string.split('@')
  if len(result) == 2:
    inner_result = result[1].split('.')
    if len(inner_result) == 2:
      return string
  if raise_:
    raise ValueError
  return None
