__all__ = [
  'TokenMiddleware',
  'BaseMiddleware'
]

import jwt

from typing import Callable
from typing import Awaitable
from typing import Optional
from typing import Union

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import status
from fastapi.responses import JSONResponse

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import DispatchFunction

from app.cm import ChannelManager
from app.rc import LockManager
from app.report import report
from app.db.utils import Cleaner
from app.db.models import Client

from app.api.utils import create_response
from app.api.v1.tokens import Payload
from app.api.v1.tokens import decode_access_token
from app.api.v1.details import UNEXPECTED_TOKEN_ERROR


type CallNext = Callable[[Request], Awaitable[Response]]


def create_401(detail: str) -> JSONResponse:
  return JSONResponse(
    status_code=status.HTTP_401_UNAUTHORIZED,
    content={'detail': detail}
  )


def decode(token: str) -> Union[JSONResponse, Payload]:
  try:
    return decode_access_token(token)
  except jwt.ExpiredSignatureError:
    return create_401("Token has expired.")
  except jwt.InvalidTokenError:
    return create_401("Invalid access token.")


def get_token(request: Request) -> Union[JSONResponse, Payload]:
  auth_header = request.headers.get('authorization')
  if isinstance(auth_header, str):
    try:
      token_type, token = auth_header.split()
      if token_type.lower() != 'bearer':
        return create_401("Invalid authorization type. Expected 'Bearer'.") 
    except ValueError:
      return create_401("Invalid Authorization header format.")
    return decode(token)
  return create_401("Authorization header missing")


class TokenMiddleware(BaseHTTPMiddleware):
  def __init__(
      self, 
      app: FastAPI,
      paths: set[str],
      dispatch: Optional[DispatchFunction] = None
  ) -> None:
    super().__init__(app, dispatch)
    self.paths = paths
  
  async def get_client(self, request: Request, payload: Payload) -> Optional[Client]:
    if not isinstance(request.state.session, AsyncSession):
      raise TypeError("request.state.session is not an instance of AsyncSession.")
    return (
      await (
        request.state.session.scalar(
          select(Client).where(
            (Client.id == payload.client_id) & 
            (Client.username == payload.username)
          )
        )
      )
    )

  async def dispatch(self, request: Request, call_next: CallNext) -> Response:
    if request.url.path in self.paths:
      result = get_token(request)
      if isinstance(result, JSONResponse):
        return result
      client = await self.get_client(request, result)
      if not client or not client.is_verified:
        return create_response(
          ok=False,
          status_code=status.HTTP_401_UNAUTHORIZED,
          detail=UNEXPECTED_TOKEN_ERROR
        )
      request.state.payload = result
      request.state.client = client
    return await call_next(request)


class Cache:
  def __init__(self) -> None:
    self.dict: dict = {}
    self.list: list = []
    self._dict: dict[str, dict] = {}

  def get_dict(self, name: str) -> dict:
    if name in self._dict:
      return self._dict[name]
    return {}

  def goc_dict(self, name: str) -> dict:
    if name not in self._dict:
      self._dict[name] = {}
    return self._dict[name]


class BaseMiddleware(BaseHTTPMiddleware):
  def __init__(
      self,
      app: FastAPI,
      session_maker: async_sessionmaker[AsyncSession],
      imanager: ChannelManager,
      cleaner: Cleaner,
      dispatch: Optional[DispatchFunction] = None
  ) -> None:
    super().__init__(app, dispatch)
    self.session_maker = session_maker
    self.imanager = imanager
    self.cache = Cache()
    self.lock_manager = LockManager()
    self.cleaner = cleaner

  async def dispatch(self, request: Request, call_next: CallNext) -> Response:
    request.state.imanager = self.imanager
    request.state.cache = self.cache
    request.state.lock_manager = self.lock_manager
    request.state.cleaner = self.cleaner
    async with self.session_maker() as session:
      request.state.session = session
      try:
        result = await call_next(request)
        if session.dirty or session.new or session.deleted:
          await session.commit()
      finally:
        await session.rollback()
      return result


class ExceptionMiddleware(BaseHTTPMiddleware):
  @report()
  async def dispatch(
      self,
      request: Request,
      call_next: CallNext
  ) -> Response:
    return await call_next(request)
