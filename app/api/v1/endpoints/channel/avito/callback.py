__all__ = ['router']

import hashlib

from typing import Optional
from typing import Union
from typing import Any

from pydantic import ValidationError

from fastapi import APIRouter
from fastapi import status
from fastapi import Query
from fastapi import Depends
from fastapi.responses import HTMLResponse
from fastapi.responses import RedirectResponse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import settings
from app.rc import sync
from app.api.utils import get_state

from app.db.models import ChannelType
from app.db.models import AvitoOAuthState
from app.db.models import Channel

from app.base_client import BaseAPIClient
from app.base_client import APIClientError
from app.base_client import validate

from app.channels.input.avito.schemes.tokens import TokensModel
from app.channels.input.avito.schemes.account import AccountModel


router = APIRouter()
client = BaseAPIClient("https://api.avito.ru/")


@validate(TokensModel)
async def exchange_code(code: str) -> Any:
  return await client.post(
    "token",
    data={
      "client_id": settings.AVITO["CLIENT_ID"],
      "client_secret": settings.AVITO["CLIENT_SECRET"],
      "grant_type": "authorization_code",
      "code": code
    }
  )


@validate(AccountModel)
async def get_self_account_info(access_token: str) -> Any:
  return await client.get(
    "core/v1/accounts/self",
    headers={
      "Authorization": f"Bearer {access_token}"
    }
  )


async def exchange_code_for_tokens(code: str) -> tuple[Optional[dict], Optional[dict]]:
  try:
    tokens = await exchange_code(code)
    account = await get_self_account_info(tokens.access_token)
    return (
      account.model_dump(mode='json'),
      tokens.model_dump(mode='json')
    )
  except ValidationError as exc:
    print(exc)
  except APIClientError as exc:
    print(exc.value)
  return None, None


async def get_channel(session: AsyncSession, uniqueness: str) -> Optional[Channel]:
  return (
    await (
      session.scalar(
        select(Channel).where(
          Channel.uniqueness == uniqueness
        )
      )
    )
  )


async def add_channel(
    session: AsyncSession,
    db_state: AvitoOAuthState,
    user_data: dict,
    system_data: dict
) -> None:
  uniqueness = user_data["profile_url"]
  session.add(
    Channel(
      name="avito",
      type=ChannelType.INPUT,
      uniqueness=uniqueness,
      user_data=user_data,
      system_data=system_data,
      chat_types=settings.AVITO_DEFAULT_CHAT_TYPES,
      assistant_id=db_state.assistant_id,
      hash=hashlib.sha256(f"avito:input:{db_state.assistant_id}-:-{uniqueness}".encode()).hexdigest(),
    )
  )
  await session.commit()


@router.get("", response_model=None)
@sync("state")
async def callback(
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_state('session'))
) -> Union[HTMLResponse, RedirectResponse]:
  if not code or not state:
    return HTMLResponse(
      content='Отсутствуют необходимые параметры.',
      status_code=status.HTTP_400_BAD_REQUEST
    )
  if db_state := await session.scalar(
    select(AvitoOAuthState)
    .where(AvitoOAuthState.state == state)
  ):
    await session.delete(db_state)
    if not db_state.is_expired():
      user_data, system_data = await exchange_code_for_tokens(code)
      if user_data and system_data:
        channel = await get_channel(session, user_data["profile_url"])
        if not channel:
          await add_channel(session, db_state, user_data, system_data)
          if db_state.redirect_url:
            return RedirectResponse(
              db_state.redirect_url,
              status_code=status.HTTP_301_MOVED_PERMANENTLY
            )
          return HTMLResponse(content='OAuth successful')
        return HTMLResponse(content='Аккаунт уже добавлен')
      return HTMLResponse(content='Произошла ошибка при плоучении access_token.')
  return HTMLResponse(content='Значение параметра state недействительно.')
