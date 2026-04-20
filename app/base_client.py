__all__ = [
  'BaseAPIClient',
  'APIClientError',
  'validate',
  'Headers'
]

import json

from typing import Optional
from typing import Self
from typing import Union
from typing import Coroutine
from typing import Callable
from typing import Any

from pydantic import BaseModel
from functools import wraps

from abc import ABC
from aiohttp import ClientSession
from types import TracebackType


type Headers = dict[str, str]
type ValidatorType[MT] = Callable[..., Coroutine[Any, Any, MT]]
type MethodType = Callable[..., Coroutine]
type ErrorHandlerType = Optional[Callable[[APIClientError], Coroutine[Any, Any, None]]]


def get_kwarg(argname: str, kwargs: dict) -> Any:
  return kwargs.pop(argname, None)


def validate[MT: BaseModel](
    pydantic_model: type[MT],
    callback: Optional[Callable] = None,
    bound: bool = False
) -> Callable[[MethodType], ValidatorType[MT]]:
  def get_validator(fn: Callable[..., Coroutine]) -> ValidatorType[MT]:
    @wraps(fn)
    async def validator(*args: Any, **kwargs: Any) -> MT:
      validator = get_kwarg("__validator", kwargs)
      response = await fn(*args, **kwargs)
      if isinstance(response, dict):
        model = pydantic_model(**response)
        if validator:
          validator(model)
        if callback:
          if bound and args:
            callback(args[0], model)
          else:
            callback(model)
        return model
      raise APIClientError(200, 'Invalid content', response)
    return validator
  return get_validator


class APIClientError(Exception):
  def __init__(
      self,
      status: int,
      message: str,
      value: Optional[Any] = None
  ) -> None:
    self.status = status
    self.message = message
    self.value = value
    super().__init__(f"API Error {status}: {message}")


class BaseAPIClient(ABC):
  __slots__ = ["base_url", "session"]

  def __init__(self, base_url: str) -> None:
    self.base_url = base_url
    self.session: Optional[ClientSession] = None

  def _create_session(self) -> None:
    if not self.session:
      self.session = ClientSession()

  def get_headers(self, headers: Headers, endpoint: str) -> Headers:
    return headers

  def _to_json(self, value: str) -> Union[dict, None]:
    try:
      return json.loads(value)
    except json.JSONDecodeError:
      return None

  async def request(
      self,
      method: str,
      endpoint: str,
      json: Optional[dict[str, Any]] = None,
      data: Optional[dict[str, Any]] = None,
      headers: Optional[Headers] = None
  ) -> Any:
    url = f'{self.base_url}/{endpoint}'
    headers = self.get_headers(headers or {}, endpoint)
    self._create_session()
    async with self.session.request( # type: ignore
      method,
      url,
      json=json,
      data=data,
      headers=headers
    ) as response:
      if not response.ok:
        value = await response.text()
        raise APIClientError(response.status, value, self._to_json(value))
      return await response.json()

  async def post(
      self,
      endpoint: str,
      json: Optional[dict[str, Any]] = None,
      data: Optional[dict[str, Any]] = None,
      headers: Optional[Headers] = None
  ) -> Any:
    return await self.request("POST", endpoint, json, data, headers)

  async def get(
      self,
      endpoint: str,
      json: Optional[dict[str, Any]] = None,
      data: Optional[dict[str, Any]] = None,
      headers: Optional[Headers] = None
  ) -> Any:
    return await self.request("GET", endpoint, json, data, headers=headers)

  async def __aenter__(self) -> Self:
    self._create_session()
    return self

  async def __aexit__(
      self,
      exc_type: Optional[BaseException],
      exc_val: Optional[BaseException],
      exc_tb: TracebackType 
  ) -> Optional[bool]:
    await self.close()
    return False

  async def close(self) -> None:
    if self.session:
      await self.session.close()
      self.session = None
