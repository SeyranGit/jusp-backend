__all__ = [
  'BaseAvitoAPIClient',
  'AvitoAPIClient'
]

import functools

from typing import Any
from typing import Sequence
from typing import Optional
from typing import Callable

from app.base_client import BaseAPIClient
from app.base_client import APIClientError
from app.base_client import Headers
from app.base_client import validate

from .schemes.context import ContextModel
from .schemes.chats import ChatsModel
from .schemes.message import MessageModel
from .schemes.read import ReadResponseModel
from .schemes.account import AccountModel
from .schemes.tokens import TokensModel


class AvitoAPIClient(BaseAPIClient):
  __slots__ = [
    "client_id",
    "client_secret",
    "access_token",
    "refresh_token",
    "user_id",
    "tokens_updater"
  ]

  def __init__(
      self,
      client_id: str,
      client_secret: str,
      access_token: str,
      refresh_token: str,
      user_id: int,
      tokens_updater: Optional[Callable[[str, str], Any]] = None,
      base_url: str = 'https://api.avito.ru'
  ) -> None:
    super().__init__(base_url)
    self.client_id = client_id
    self.client_secret = client_secret
    self.access_token = access_token
    self.refresh_token = refresh_token
    self.user_id = user_id
    self.tokens_updater = tokens_updater

  def get_headers(
      self,
      headers: Headers, 
      endpoint: str
  ) -> Headers:
    if endpoint != 'token' and self.access_token is not None:
      headers['Authorization'] = f'Bearer {self.access_token}'
    return headers

  def update_tokens(self, tokens: TokensModel) -> None:
    self.access_token = tokens.access_token
    self.refresh_token = tokens.refresh_token
    print("In update_tokens")
    print(self.access_token)
    print(self.refresh_token)
    if self.tokens_updater:
      self.tokens_updater(tokens.access_token, tokens.refresh_token)

  async def request(
      self,
      method: str,
      endpoint: str,
      json: Optional[dict[str, Any]] = None,
      data: Optional[dict[str, Any]] = None,
      headers: Optional[Headers] = None
  ) -> Any:
    request = functools.partial(
      super().request,
      method, endpoint, json, data, headers
    )
    try:
      return await request()
    except APIClientError as exc:
      if endpoint == "token":
        raise exc
      if isinstance(exc.value, dict):
        result = exc.value.get('result', {})
        message = result.get('message')
        if (exc.status == 403
            and message
            and message == "access token expired"):
          await self.refresh_tokens()
          return await request()
      raise exc

  @validate(AccountModel)
  async def get_self_account_info(self) -> Any:
    return await self.get("core/v1/accounts/self")

  @validate(TokensModel, callback=update_tokens, bound=True)
  async def refresh_tokens(self) -> Any:
    return await self.post(
      'token', data={
        'client_id': self.client_id,
        'client_secret': self.client_secret,
        'grant_type': 'refresh_token',
        'refresh_token': self.refresh_token
      }
    )

  @validate(MessageModel)
  async def send_message(self, chat_id: str, message: str) -> Any:
    endpoint = f"messenger/v1/accounts/{self.user_id}/chats/{chat_id}/messages"
    return await self.post(
      endpoint,
      json={
        'type': 'text',
        'message': {
          'text': message
        }
      }
    )

  @validate(ContextModel)
  async def get_messages(
      self,
      chat_id: str,
      limit: int = 100,
      offset: int = 0
  ) -> Any:
    return await self.get(
      f'messenger/v3/accounts/{self.user_id}/chats/{chat_id}/messages?'
      f'limit={limit}&offset={offset}'
    )

  @validate(ChatsModel)
  async def get_chats(
      self,
      chat_types: Sequence,
      unread_only: bool = False,
      limit: int = 100,
      offset: int = 0
  ) -> Any:
    return await self.get(
      f'messenger/v2/accounts/{self.user_id}/chats/?'
      f'unread_only={str(unread_only).lower()}&'
      f'chat_types={','.join(chat_types)}&'
      f'limit={limit}&'
      f'offset={offset}'
    )

  @validate(ReadResponseModel)
  async def read_chat(self, chat_id: str) -> Any:
    return await self.post(
      f"messenger/v1/accounts/"
      f"{self.user_id}/chats/{chat_id}/read"
    )
